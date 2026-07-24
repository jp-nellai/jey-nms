from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    otel_exporter_otlp_endpoint: str = "http://localhost:4317"
    otel_service_name: str = "jeynms-snmp-collector"
    snmp_community: str = "public"
    poll_interval: int = 30
    devices_config: str = "/app/config/devices.yaml"
    prometheus_port: int = 9464
    api_port: int = 8080
    metrics_prefix: str = "jeynms"

    class Config:
        env_file = ".env"


settings = Settings()
