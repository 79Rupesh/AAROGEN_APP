import time
import httpx
from typing import Dict, Any, List
from config import gateway_config
from buffer.sqlite_buffer import SQLiteBuffer


class SyncAgent:
    """Outbound synchronization client transmitting buffered offline results to Cloud API."""

    def __init__(self, buffer: SQLiteBuffer):
        self.buffer = buffer
        self.api_url = f"{gateway_config.CLOUD_API_URL}/laboratories/{gateway_config.LABORATORY_ID}/results/ingest"

    async def sync_batch(self, limit: int = 50) -> int:
        gateway_config.validate_security()
        pending = self.buffer.fetch_pending_sync(limit)
        if not pending:
            return 0

        synced_ids: List[int] = []
        headers = {
            "X-Gateway-Station-ID": gateway_config.STATION_ID,
            "X-Gateway-Lab-ID": gateway_config.LABORATORY_ID,
        }
        if not gateway_config.GATEWAY_API_TOKEN:
            raise RuntimeError("Gateway authentication token is required for outbound cloud synchronization.")
        headers["Authorization"] = f"Bearer {gateway_config.GATEWAY_API_TOKEN}"

        async with httpx.AsyncClient(timeout=10.0) as client:
            for item in pending:
                payload = {
                    "barcode": item["barcode"],
                    "parameter_code": item["parameter_code"],
                    "parameter_name": item["parameter_name"] or item["parameter_code"],
                    "raw_value": item["raw_value"],
                    "numeric_value": item["numeric_value"],
                    "unit": item["unit"],
                    "analyzer_serial": item["analyzer_serial"]
                }
                try:
                    res = await client.post(self.api_url, json=payload, headers=headers)
                    if res.status_code in (200, 201):
                        synced_ids.append(item["id"])
                    elif res.status_code in (401, 403):
                        # Authentication failure: halt sync immediately
                        break
                except Exception:
                    # Cloud unreachable; keep in SQLite buffer for later sync
                    break

        if synced_ids:
            self.buffer.mark_synced(synced_ids)

        return len(synced_ids)
