import asyncio
import logging
from typing import Any

from src.devices import Device
from src.metrics import (
    collector_devices_total,
    collector_polls_in_flight,
    device_info,
    device_up,
    device_uptime_seconds,
    interface_admin_status,
    interface_in_errors_total,
    interface_in_octets_total,
    interface_oper_status,
    interface_out_errors_total,
    interface_out_octets_total,
    interface_speed_bps,
    snmp_poll_duration_seconds,
    snmp_poll_total,
)
from src.snmp.client import SnmpClient, SnmpDeviceResult
from src.snmp.oids import INTERFACE_TABLE_OIDS, SYSTEM_OIDS
from src.telemetry import get_meter, get_tracer

logger = logging.getLogger(__name__)


class SnmpPoller:
    """Background SNMP polling engine with OTel instrumentation."""

    def __init__(self, snmp_client: SnmpClient | None = None):
        self.snmp = snmp_client or SnmpClient()
        self._running = False
        self._task: asyncio.Task | None = None
        self._last_results: dict[str, SnmpDeviceResult] = {}
        self._interface_cache: dict[str, dict[str, dict[str, Any]]] = {}

        tracer = get_tracer()
        meter = get_meter()

        self._otel_poll_counter = meter.create_counter(
            "snmp.polls.total",
            description="SNMP poll count via OpenTelemetry",
        )
        self._otel_poll_duration = meter.create_histogram(
            "snmp.poll.duration",
            unit="ms",
            description="SNMP poll duration via OpenTelemetry",
        )
        self._tracer = tracer

    @property
    def last_results(self) -> dict[str, SnmpDeviceResult]:
        return self._last_results

    async def start(self, devices: list[Device], default_interval: int = 30) -> None:
        if self._running:
            return
        self._running = True
        collector_devices_total.set(len(devices))
        self._task = asyncio.create_task(self._poll_loop(devices, default_interval))
        logger.info("SNMP poller started for %d devices", len(devices))

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("SNMP poller stopped")

    async def poll_device_now(self, device: Device) -> SnmpDeviceResult:
        return await asyncio.to_thread(self._poll_and_record, device)

    async def _poll_loop(self, devices: list[Device], default_interval: int) -> None:
        while self._running:
            enabled = [d for d in devices if d.enabled]
            if not enabled:
                await asyncio.sleep(default_interval)
                continue

            min_interval = min(d.poll_interval for d in enabled)
            await asyncio.gather(
                *[self.poll_device_now(d) for d in enabled],
                return_exceptions=True,
            )
            await asyncio.sleep(min_interval)

    def _poll_and_record(self, device: Device) -> SnmpDeviceResult:
        site = device.labels.get("site", "unknown")
        role = device.labels.get("role", "unknown")

        with self._tracer.start_as_current_span(
            "snmp.poll",
            attributes={
                "device.name": device.name,
                "device.host": device.host,
                "device.site": site,
            },
        ) as span:
            collector_polls_in_flight.inc()
            try:
                result = self.snmp.poll_device(
                    host=device.host,
                    port=device.port,
                    scalar_oids=SYSTEM_OIDS,
                    table_oids=INTERFACE_TABLE_OIDS,
                )
                duration_sec = result.response_time_ms / 1000.0

                snmp_poll_duration_seconds.labels(device=device.name).observe(duration_sec)
                self._otel_poll_duration.record(result.response_time_ms, {"device": device.name})

                if result.success:
                    snmp_poll_total.labels(device=device.name, status="success").inc()
                    self._otel_poll_counter.add(1, {"device": device.name, "status": "success"})
                    self._record_device_metrics(device, result, site, role)
                    self._record_interface_metrics(device, result)
                    span.set_attribute("snmp.success", True)
                else:
                    snmp_poll_total.labels(device=device.name, status="failure").inc()
                    self._otel_poll_counter.add(1, {"device": device.name, "status": "failure"})
                    device_up.labels(
                        device=device.name, host=device.host, site=site, role=role
                    ).set(0)
                    span.set_attribute("snmp.success", False)
                    span.set_attribute("snmp.error", result.error or "unknown")

                self._last_results[device.name] = result
                return result
            finally:
                collector_polls_in_flight.dec()

    def _record_device_metrics(
        self, device: Device, result: SnmpDeviceResult, site: str, role: str
    ) -> None:
        device_up.labels(device=device.name, host=device.host, site=site, role=role).set(1)

        uptime_ticks = result.scalars.get("sys_uptime")
        if uptime_ticks is not None:
            device_uptime_seconds.labels(device=device.name, host=device.host).set(
                int(uptime_ticks) / 100
            )

        device_info.labels(device=device.name, host=device.host).info(
            {
                "sys_name": str(result.scalars.get("sys_name", "")),
                "sys_descr": str(result.scalars.get("sys_descr", ""))[:200],
                "sys_location": str(result.scalars.get("sys_location", "")),
                "site": site,
                "role": role,
                "vendor": device.labels.get("vendor", "unknown"),
            }
        )

    def _record_interface_metrics(self, device: Device, result: SnmpDeviceResult) -> None:
        tables = result.tables
        if not tables.get("if_index") and not tables.get("if_descr"):
            # Build index map from if_descr entries
            pass

        # Group table rows by interface index
        indices: set[str] = set()
        for rows in tables.values():
            for row in rows:
                if row.index:
                    indices.add(row.index)

        descr_map = {r.index: r.value for r in tables.get("if_descr", []) if r.index}
        admin_map = {r.index: r.value for r in tables.get("if_admin_status", []) if r.index}
        oper_map = {r.index: r.value for r in tables.get("if_oper_status", []) if r.index}
        speed_map = {r.index: r.value for r in tables.get("if_speed", []) if r.index}
        in_oct_map = {r.index: r.value for r in tables.get("if_in_octets", []) if r.index}
        out_oct_map = {r.index: r.value for r in tables.get("if_out_octets", []) if r.index}
        in_err_map = {r.index: r.value for r in tables.get("if_in_errors", []) if r.index}
        out_err_map = {r.index: r.value for r in tables.get("if_out_errors", []) if r.index}

        cache_key = device.name
        prev = self._interface_cache.get(cache_key, {})

        for if_index in sorted(indices):
            if_descr = str(descr_map.get(if_index, f"if{if_index}"))
            labels = dict(
                device=device.name,
                host=device.host,
                if_index=if_index,
                if_descr=if_descr,
            )

            if if_index in oper_map:
                interface_oper_status.labels(**labels).set(int(oper_map[if_index]))
            if if_index in admin_map:
                interface_admin_status.labels(**labels).set(int(admin_map[if_index]))
            if if_index in speed_map:
                interface_speed_bps.labels(**labels).set(int(speed_map[if_index]))

            self._update_counter(
                interface_in_octets_total, labels, in_oct_map, prev, if_index, "in_octets"
            )
            self._update_counter(
                interface_out_octets_total, labels, out_oct_map, prev, if_index, "out_octets"
            )
            self._update_counter(
                interface_in_errors_total, labels, in_err_map, prev, if_index, "in_errors"
            )
            self._update_counter(
                interface_out_errors_total, labels, out_err_map, prev, if_index, "out_errors"
            )

        self._interface_cache[cache_key] = {
            **prev,
            **{
                idx: {
                    "in_octets": in_oct_map.get(idx, 0),
                    "out_octets": out_oct_map.get(idx, 0),
                    "in_errors": in_err_map.get(idx, 0),
                    "out_errors": out_err_map.get(idx, 0),
                }
                for idx in indices
            },
        }

    @staticmethod
    def _update_counter(
        counter_metric,
        labels: dict,
        current_map: dict,
        prev_cache: dict,
        if_index: str,
        field: str,
    ) -> None:
        current = int(current_map.get(if_index, 0))
        previous = int(prev_cache.get(if_index, {}).get(field, current))
        delta = current - previous
        if delta < 0:
            # Counter wrap
            delta = current
        if delta > 0:
            counter_metric.labels(**labels).inc(delta)
