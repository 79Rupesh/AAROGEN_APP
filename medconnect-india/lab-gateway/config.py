import os
from pydantic import BaseModel


class GatewayConfig(BaseModel):
    ENVIRONMENT: str = os.getenv("GATEWAY_ENV", "development")
    LABORATORY_ID: str = os.getenv("GATEWAY_LAB_ID", "a19c80d9-17b5-4289-8b94-21353281e6fd")
    STATION_ID: str = os.getenv("GATEWAY_STATION_ID", "EDGE-STATION-01")
    CLOUD_API_URL: str = os.getenv("CLOUD_API_URL", "http://127.0.0.1:8000/api/v1")
    GATEWAY_API_TOKEN: str = os.getenv("GATEWAY_API_TOKEN", "")
    SQLITE_BUFFER_PATH: str = os.getenv("SQLITE_BUFFER_PATH", "gateway_buffer.db")
    SERIAL_PORT: str = os.getenv("SERIAL_PORT", "COM1")
    SERIAL_BAUDRATE: int = 9600
    TCP_MLLP_PORT: int = 2575  # Standard HL7 MLLP port
    PRINT_SPOOL_DIR: str = os.getenv("PRINT_SPOOL_DIR", "./print_spool")

    def validate_security(self) -> None:
        if self.ENVIRONMENT.lower() == "production" and not self.GATEWAY_API_TOKEN:
            raise RuntimeError("FATAL: GATEWAY_API_TOKEN is mandatory in production mode.")


gateway_config = GatewayConfig()
