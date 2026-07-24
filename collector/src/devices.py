import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)


@dataclass
class Device:
    name: str
    host: str
    port: int = 161
    community: str = "public"
    version: str = "2c"
    poll_interval: int = 30
    enabled: bool = True
    labels: dict[str, str] = field(default_factory=dict)


class DeviceRegistry:
    """Loads and manages SNMP device inventory from YAML config."""

    def __init__(self, config_path: str):
        self.config_path = Path(config_path)
        self._devices: dict[str, Device] = {}

    def load(self) -> None:
        if not self.config_path.exists():
            logger.warning("Device config not found: %s", self.config_path)
            return

        with open(self.config_path, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        self._devices.clear()
        for entry in data.get("devices", []):
            device = Device(
                name=entry["name"],
                host=entry["host"],
                port=entry.get("port", 161),
                community=entry.get("community", "public"),
                version=entry.get("version", "2c"),
                poll_interval=entry.get("poll_interval", 30),
                enabled=entry.get("enabled", True),
                labels=entry.get("labels", {}),
            )
            self._devices[device.name] = device
            logger.info("Registered device: %s (%s)", device.name, device.host)

    def get_all(self) -> list[Device]:
        return list(self._devices.values())

    def get_enabled(self) -> list[Device]:
        return [d for d in self._devices.values() if d.enabled]

    def get(self, name: str) -> Device | None:
        return self._devices.get(name)

    def to_dict(self) -> list[dict[str, Any]]:
        return [
            {
                "name": d.name,
                "host": d.host,
                "port": d.port,
                "community": d.community,
                "version": d.version,
                "poll_interval": d.poll_interval,
                "enabled": d.enabled,
                "labels": d.labels,
            }
            for d in self._devices.values()
        ]
