from prometheus_client import Counter, Gauge, Histogram, Info

PREFIX = "jeynms"

# Device-level metrics
device_up = Gauge(
    f"{PREFIX}_device_up",
    "Whether the device responded to SNMP (1=up, 0=down)",
    ["device", "host", "site", "role"],
)

device_uptime_seconds = Gauge(
    f"{PREFIX}_device_uptime_seconds",
    "Device sysUpTime in seconds",
    ["device", "host"],
)

device_info = Info(
    f"{PREFIX}_device_info",
    "Device metadata from SNMP sysDescr/sysName",
)

snmp_poll_duration_seconds = Histogram(
    f"{PREFIX}_snmp_poll_duration_seconds",
    "SNMP poll duration in seconds",
    ["device"],
    buckets=(0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)

snmp_poll_total = Counter(
    f"{PREFIX}_snmp_poll_total",
    "Total SNMP poll attempts",
    ["device", "status"],
)

# Interface metrics
interface_oper_status = Gauge(
    f"{PREFIX}_interface_oper_status",
    "Interface operational status (1=up, 2=down)",
    ["device", "host", "if_index", "if_descr"],
)

interface_admin_status = Gauge(
    f"{PREFIX}_interface_admin_status",
    "Interface admin status",
    ["device", "host", "if_index", "if_descr"],
)

interface_speed_bps = Gauge(
    f"{PREFIX}_interface_speed_bps",
    "Interface speed in bits per second",
    ["device", "host", "if_index", "if_descr"],
)

interface_in_octets_total = Counter(
    f"{PREFIX}_interface_in_octets_total",
    "Total inbound octets on interface",
    ["device", "host", "if_index", "if_descr"],
)

interface_out_octets_total = Counter(
    f"{PREFIX}_interface_out_octets_total",
    "Total outbound octets on interface",
    ["device", "host", "if_index", "if_descr"],
)

interface_in_errors_total = Counter(
    f"{PREFIX}_interface_in_errors_total",
    "Total inbound errors on interface",
    ["device", "host", "if_index", "if_descr"],
)

interface_out_errors_total = Counter(
    f"{PREFIX}_interface_out_errors_total",
    "Total outbound errors on interface",
    ["device", "host", "if_index", "if_descr"],
)

# Collector health
collector_devices_total = Gauge(
    f"{PREFIX}_collector_devices_total",
    "Number of devices registered for polling",
)

collector_polls_in_flight = Gauge(
    f"{PREFIX}_collector_polls_in_flight",
    "Number of SNMP polls currently running",
)
