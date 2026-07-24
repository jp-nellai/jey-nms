import logging
from dataclasses import dataclass, field
from typing import Any

from pysnmp.hlapi import (
    CommunityData,
    ContextData,
    ObjectIdentity,
    ObjectType,
    SnmpEngine,
    UdpTransportTarget,
    getCmd,
    nextCmd,
)

logger = logging.getLogger(__name__)


@dataclass
class SnmpResult:
    oid: str
    value: Any
    index: str | None = None


@dataclass
class SnmpDeviceResult:
    host: str
    success: bool
    scalars: dict[str, Any] = field(default_factory=dict)
    tables: dict[str, list[SnmpResult]] = field(default_factory=dict)
    error: str | None = None
    response_time_ms: float = 0.0


class SnmpClient:
    """SNMP v2c client for polling network devices."""

    def __init__(
        self,
        community: str = "public",
        timeout: float = 5.0,
        retries: int = 2,
    ):
        self.community = community
        self.timeout = timeout
        self.retries = retries

    def get_scalar(self, host: str, port: int, oid: str) -> SnmpResult | None:
        try:
            iterator = getCmd(
                SnmpEngine(),
                CommunityData(self.community, mpModel=1),
                UdpTransportTarget((host, port), timeout=self.timeout, retries=self.retries),
                ContextData(),
                ObjectType(ObjectIdentity(oid)),
            )
            error_indication, error_status, _, var_binds = next(iterator)

            if error_indication or error_status:
                logger.warning("SNMP GET failed for %s:%s oid=%s: %s %s", host, port, oid, error_indication, error_status)
                return None

            for var_bind in var_binds:
                return SnmpResult(oid=str(var_bind[0]), value=self._normalize_value(var_bind[1]))
        except Exception as exc:
            logger.exception("SNMP GET exception for %s:%s oid=%s: %s", host, port, oid, exc)
        return None

    def walk_table(self, host: str, port: int, oid: str) -> list[SnmpResult]:
        results: list[SnmpResult] = []
        try:
            iterator = nextCmd(
                SnmpEngine(),
                CommunityData(self.community, mpModel=1),
                UdpTransportTarget((host, port), timeout=self.timeout, retries=self.retries),
                ContextData(),
                ObjectType(ObjectIdentity(oid)),
                lexicographicMode=False,
            )

            for error_indication, error_status, _, var_binds in iterator:
                if error_indication or error_status:
                    break
                for var_bind in var_binds:
                    oid_str = str(var_bind[0])
                    index = oid_str.rsplit(".", 1)[-1] if "." in oid_str else None
                    results.append(
                        SnmpResult(
                            oid=oid_str,
                            value=self._normalize_value(var_bind[1]),
                            index=index,
                        )
                    )
        except Exception as exc:
            logger.exception("SNMP WALK exception for %s:%s oid=%s: %s", host, port, oid, exc)
        return results

    def poll_device(
        self,
        host: str,
        port: int,
        scalar_oids: dict[str, str],
        table_oids: dict[str, str],
    ) -> SnmpDeviceResult:
        import time

        start = time.perf_counter()
        scalars: dict[str, Any] = {}
        tables: dict[str, list[SnmpResult]] = {}

        for name, oid in scalar_oids.items():
            result = self.get_scalar(host, port, oid)
            if result:
                scalars[name] = result.value

        for name, oid in table_oids.items():
            tables[name] = self.walk_table(host, port, oid)

        elapsed_ms = (time.perf_counter() - start) * 1000
        success = bool(scalars) or any(tables.values())

        return SnmpDeviceResult(
            host=host,
            success=success,
            scalars=scalars,
            tables=tables,
            error=None if success else "No SNMP data received",
            response_time_ms=elapsed_ms,
        )

    @staticmethod
    def _normalize_value(value: Any) -> Any:
        if hasattr(value, "prettyPrint"):
            text = value.prettyPrint()
            if text.isdigit():
                return int(text)
            try:
                return float(text)
            except ValueError:
                return text
        return str(value)
