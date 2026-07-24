import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from src.config import settings
from src.devices import DeviceRegistry
from src.poller import SnmpPoller
from src.telemetry import setup_telemetry

logger = logging.getLogger(__name__)

registry = DeviceRegistry(settings.devices_config)
poller = SnmpPoller()


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_telemetry()
    registry.load()
    await poller.start(registry.get_enabled(), settings.poll_interval)
    logger.info("JeyNMS collector started")
    yield
    await poller.stop()
    logger.info("JeyNMS collector stopped")


app = FastAPI(
    title="JeyNMS Network Management System",
    description="SNMP collector with OpenTelemetry, Prometheus, and Grafana integration",
    version="1.0.0",
    lifespan=lifespan,
)

FastAPIInstrumentor.instrument_app(app)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.otel_service_name}


@app.get("/api/v1/devices")
async def list_devices() -> list[dict[str, Any]]:
    return registry.to_dict()


@app.get("/api/v1/devices/{name}")
async def get_device(name: str) -> dict[str, Any]:
    device = registry.get(name)
    if not device:
        raise HTTPException(status_code=404, detail=f"Device '{name}' not found")
    return {
        "name": device.name,
        "host": device.host,
        "port": device.port,
        "community": device.community,
        "version": device.version,
        "poll_interval": device.poll_interval,
        "enabled": device.enabled,
        "labels": device.labels,
    }


@app.get("/api/v1/devices/{name}/status")
async def get_device_status(name: str) -> dict[str, Any]:
    device = registry.get(name)
    if not device:
        raise HTTPException(status_code=404, detail=f"Device '{name}' not found")

    result = poller.last_results.get(name)
    if not result:
        return {"device": name, "polled": False, "message": "No poll data yet"}

    return {
        "device": name,
        "polled": True,
        "success": result.success,
        "response_time_ms": result.response_time_ms,
        "scalars": result.scalars,
        "interface_count": len(result.tables.get("if_descr", [])),
        "error": result.error,
    }


@app.post("/api/v1/devices/{name}/poll")
async def trigger_poll(name: str) -> dict[str, Any]:
    device = registry.get(name)
    if not device:
        raise HTTPException(status_code=404, detail=f"Device '{name}' not found")

    result = await poller.poll_device_now(device)
    return {
        "device": name,
        "success": result.success,
        "response_time_ms": result.response_time_ms,
        "error": result.error,
    }


@app.post("/api/v1/reload")
async def reload_config() -> dict[str, str]:
    registry.load()
    return {"status": "reloaded", "devices": str(len(registry.get_all()))}


@app.get("/metrics")
async def prometheus_metrics() -> PlainTextResponse:
    return PlainTextResponse(generate_latest(), media_type=CONTENT_TYPE_LATEST)
