import os
import sqlite3
import hashlib
import json
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional


class SQLiteBuffer:
    """Local, offline-resilient durable message store with idempotency & deduplication."""

    def __init__(self, db_path: str = "gateway_buffer.db", max_buffer_rows: int = 10000):
        self.db_path = os.path.normpath(db_path)
        self.max_buffer_rows = max_buffer_rows
        self._init_db()
        try:
            os.chmod(self.db_path, 0o600)
        except OSError:
            pass

    @contextmanager
    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_db(self):
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS buffered_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    dedup_hash TEXT UNIQUE NOT NULL,
                    analyzer_serial TEXT,
                    barcode TEXT NOT NULL,
                    parameter_code TEXT NOT NULL,
                    parameter_name TEXT,
                    raw_value TEXT NOT NULL,
                    numeric_value REAL,
                    unit TEXT,
                    status TEXT DEFAULT 'PENDING_SYNC',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    synced_at TIMESTAMP
                );
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS ix_buf_status ON buffered_results(status);")
            conn.execute("CREATE INDEX IF NOT EXISTS ix_buf_barcode ON buffered_results(barcode);")

    def buffer_raw_result(
        self,
        barcode: str,
        parameter_code: str,
        raw_value: str,
        parameter_name: str = "",
        numeric_value: Optional[float] = None,
        unit: Optional[str] = None,
        analyzer_serial: str = "UNKNOWN"
    ) -> bool:
        """Buffers raw result with SHA-256 deduplication. Returns True if new, False if duplicate."""
        clean_barcode = barcode.strip().upper()
        clean_param = parameter_code.strip().upper()
        clean_val = raw_value.strip()

        # Idempotency hash: Analyzer + Barcode + Parameter + Value
        dedup_input = f"{analyzer_serial}:{clean_barcode}:{clean_param}:{clean_val}"
        dedup_hash = hashlib.sha256(dedup_input.encode("utf-8")).hexdigest()

        with self._get_connection() as conn:
            try:
                conn.execute("""
                    INSERT INTO buffered_results (
                        dedup_hash, analyzer_serial, barcode, parameter_code,
                        parameter_name, raw_value, numeric_value, unit, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'PENDING_SYNC')
                """, (
                    dedup_hash, analyzer_serial, clean_barcode, clean_param,
                    parameter_name or clean_param, clean_val, numeric_value, unit
                ))
                return True
            except sqlite3.IntegrityError:
                # Duplicate transmission from analyzer suppressed
                return False

    def fetch_pending_sync(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.execute("""
                SELECT id, barcode, parameter_code, parameter_name, raw_value, numeric_value, unit, analyzer_serial
                FROM buffered_results
                WHERE status = 'PENDING_SYNC'
                ORDER BY id ASC
                LIMIT ?
            """, (limit,))
            return [dict(row) for row in cursor.fetchall()]

    def mark_synced(self, item_ids: List[int]):
        now = datetime.now(timezone.utc).isoformat()
        with self._get_connection() as conn:
            conn.executemany(
                "UPDATE buffered_results SET status = 'SYNCED', synced_at = ? WHERE id = ?",
                [(now, i) for i in item_ids]
            )
            # Bounded retention: purge oldest SYNCED rows if total rows exceed max_buffer_rows
            conn.execute("""
                DELETE FROM buffered_results
                WHERE status = 'SYNCED'
                  AND id NOT IN (
                      SELECT id FROM buffered_results ORDER BY id DESC LIMIT ?
                  )
            """, (self.max_buffer_rows,))
