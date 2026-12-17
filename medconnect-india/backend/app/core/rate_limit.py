"""Distributed Redis-backed rate limiter with atomic RESP2 counters and PostgreSQL fallback."""

from __future__ import annotations

import asyncio
import ssl
from dataclasses import dataclass
from typing import Optional
from urllib.parse import urlparse

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import logger


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    count: int
    limit: int
    retry_after_seconds: int
    backend: str


def _resp_encode(*parts: str) -> bytes:
    chunks = [f"*{len(parts)}\r\n".encode("ascii")]
    for part in parts:
        raw = str(part).encode("utf-8")
        chunks.append(f"${len(raw)}\r\n".encode("ascii") + raw + b"\r\n")
    return b"".join(chunks)


async def _read_resp_line(reader: asyncio.StreamReader) -> bytes:
    line = await reader.readline()
    if not line:
        raise ConnectionError("Redis closed connection")
    return line.rstrip(b"\r\n")


async def _read_resp_value(reader: asyncio.StreamReader):
    line = await _read_resp_line(reader)
    prefix = line[:1]
    body = line[1:]
    if prefix == b"+":
        return body.decode("utf-8")
    if prefix == b"-":
        raise RuntimeError(f"Redis error: {body.decode('utf-8', 'replace')}")
    if prefix == b":":
        return int(body)
    if prefix == b"$":
        length = int(body)
        if length == -1:
            return None
        data = await reader.readexactly(length)
        await reader.readexactly(2)
        return data.decode("utf-8", "replace")
    if prefix == b"*":
        count = int(body)
        if count == -1:
            return None
        return [await _read_resp_value(reader) for _ in range(count)]
    raise RuntimeError(f"Unexpected RESP prefix: {prefix!r}")


async def redis_atomic_incr(redis_url: str, key: str, window_seconds: int,
                            timeout_seconds: float = 1.5) -> tuple[int, int]:
    # Bound the whole exchange, including drain, authentication and shutdown.
    async with asyncio.timeout(timeout_seconds):
        return await _increment(redis_url, key, window_seconds, timeout_seconds)


async def _increment(
    redis_url: str,
    key: str,
    window_seconds: int,
    timeout_seconds: float = 1.5,
) -> tuple[int, int]:
    """Atomically increments a rate-limit key with TTL in Redis via MULTI/INCR/TTL/EXEC."""
    parsed = urlparse(redis_url)
    if parsed.scheme not in {"redis", "rediss"} or not parsed.hostname:
        raise ValueError("Invalid Redis endpoint")
    host = parsed.hostname
    port = parsed.port or 6379
    use_tls = parsed.scheme == "rediss"
    ssl_ctx = ssl.create_default_context() if use_tls else None

    reader, writer = await asyncio.wait_for(
        asyncio.open_connection(host, port, ssl=ssl_ctx),
        timeout=timeout_seconds,
    )
    try:
        if parsed.password:
            auth_args = ["AUTH", parsed.username, parsed.password] if parsed.username else ["AUTH", parsed.password]
            writer.write(_resp_encode(*auth_args))
            await writer.drain()
            await asyncio.wait_for(_read_resp_value(reader), timeout=timeout_seconds)

        if parsed.path and len(parsed.path) > 1:
            writer.write(_resp_encode("SELECT", parsed.path.lstrip("/")))
            await writer.drain()
            await asyncio.wait_for(_read_resp_value(reader), timeout=timeout_seconds)

        # Atomic MULTI block: INCR, EXPIRE NX (or conditional TTL), and TTL
        writer.write(
            _resp_encode("MULTI")
            + _resp_encode("INCR", key)
            + _resp_encode("EXPIRE", key, str(window_seconds), "NX")
            + _resp_encode("TTL", key)
            + _resp_encode("EXEC")
        )
        await writer.drain()
        for _ in range(4):  # +OK, +QUEUED x3
            await asyncio.wait_for(_read_resp_value(reader), timeout=timeout_seconds)
        exec_res = await asyncio.wait_for(_read_resp_value(reader), timeout=timeout_seconds)
        count = int(exec_res[0])
        ttl = int(exec_res[2]) if int(exec_res[2]) > 0 else window_seconds
        return count, ttl
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except (OSError, asyncio.TimeoutError):
            logger.debug("Redis socket closed during shutdown")


async def check_redis_health(redis_url: str, timeout_seconds: float = 1.5) -> bool:
    async with asyncio.timeout(timeout_seconds):
        return await _ping(redis_url, timeout_seconds)


async def _ping(redis_url: str, timeout_seconds: float) -> bool:
    """Probes Redis readiness using RESP2 PING when REDIS_URL is configured."""
    if not redis_url or not redis_url.strip():
        return False
    parsed = urlparse(redis_url.strip())
    if parsed.scheme not in {"redis", "rediss"} or not parsed.hostname:
        raise ValueError("Invalid Redis endpoint")
    host = parsed.hostname
    port = parsed.port or 6379
    use_tls = parsed.scheme == "rediss"
    ssl_ctx = ssl.create_default_context() if use_tls else None

    reader, writer = await asyncio.wait_for(
        asyncio.open_connection(host, port, ssl=ssl_ctx),
        timeout=timeout_seconds,
    )
    try:
        if parsed.password:
            auth_args = ["AUTH", parsed.username, parsed.password] if parsed.username else ["AUTH", parsed.password]
            writer.write(_resp_encode(*auth_args))
            await writer.drain()
            await asyncio.wait_for(_read_resp_value(reader), timeout=timeout_seconds)

        writer.write(_resp_encode("PING"))
        await writer.drain()
        pong = await asyncio.wait_for(_read_resp_value(reader), timeout=timeout_seconds)
        return str(pong).upper() == "PONG"
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except (OSError, asyncio.TimeoutError):
            logger.debug("Redis socket closed during shutdown")


async def check_rate_limit(
    bucket_key: str,
    limit: int,
    window_seconds: int,
    *,
    session: Optional[AsyncSession] = None,
    fail_closed_on_redis_outage: bool = False,
) -> RateLimitResult:
    """Checks distributed rate limit using Redis when configured, with defined outage behavior."""
    redis_url = getattr(settings, "REDIS_URL", "").strip()
    if redis_url:
        try:
            count, ttl = await redis_atomic_incr(redis_url, f"rl:{bucket_key}", window_seconds)
            return RateLimitResult(
                allowed=count <= limit,
                count=count,
                limit=limit,
                retry_after_seconds=max(1, ttl),
                backend="redis",
            )
        except Exception as exc:
            logger.warning("Redis rate limiter unavailable (%s); applying fallback policy", exc.__class__.__name__)
            if fail_closed_on_redis_outage or session is None:
                return RateLimitResult(
                    allowed=False,
                    count=limit + 1,
                    limit=limit,
                    retry_after_seconds=window_seconds,
                    backend="redis-fail-closed",
                )

    if session is not None:
        count = await session.scalar(
            text(
                """
                INSERT INTO ip_rate_limits AS r (ip_address, request_count, window_start, updated_at)
                VALUES (:key, 1, now(), now())
                ON CONFLICT (ip_address) DO UPDATE SET
                    request_count = CASE
                        WHEN r.window_start < now() - (:win || ' seconds')::interval THEN 1
                        ELSE r.request_count + 1
                    END,
                    window_start = CASE
                        WHEN r.window_start < now() - (:win || ' seconds')::interval THEN now()
                        ELSE r.window_start
                    END,
                    updated_at = now()
                RETURNING request_count
                """
            ),
            {"key": bucket_key[:64], "win": str(window_seconds)},
        )
        return RateLimitResult(
            allowed=int(count or 1) <= limit,
            count=int(count or 1),
            limit=limit,
            retry_after_seconds=window_seconds,
            backend="postgres",
        )

    return RateLimitResult(allowed=True, count=1, limit=limit, retry_after_seconds=window_seconds, backend="noop")
