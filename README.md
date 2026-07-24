# JeyNMS - Network Management System

A production-ready Network Management System (NMS) that polls network devices via **SNMP**, exports metrics through **Prometheus** and **OpenTelemetry**, and visualizes everything in **Grafana**.

## Architecture

```
┌─────────────┐     SNMP      ┌──────────────────┐
│   Network   │◄──────────────│  SNMP Collector  │
│   Devices   │               │  (FastAPI/Python)│
└─────────────┘               └────────┬─────────┘
                                         │
                    ┌────────────────────┼────────────────────┐
                    │                    │                    │
                    ▼                    ▼                    ▼
            ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
            │  Prometheus  │    │ OTel Collector│   │   REST API   │
            │   :9090      │    │   :4317/:8889 │   │    :8080     │
            └──────┬───────┘    └──────┬───────┘    └──────────────┘
                   │                   │
                   └─────────┬─────────┘
                             ▼
                    ┌──────────────┐
                    │   Grafana    │
                    │    :3000     │
                    └──────────────┘
```

## Components

| Service | Port | Description |
|---------|------|-------------|
| **SNMP Collector** | 8080, 9464 | Polls devices, exposes REST API + Prometheus metrics |
| **OpenTelemetry Collector** | 4317, 8889 | Receives OTLP traces/metrics, exports to Prometheus |
| **Prometheus** | 9090 | Time-series database and alerting |
| **Grafana** | 3000 | Dashboards and visualization |
| **SNMP Simulator** | 161/udp | Test device for local development |

## Quick Start

### Prerequisites

- Docker & Docker Compose
- (Optional) Python 3.12+ for local development

### Run the full stack

```bash
docker compose up --build -d
```

Wait ~30 seconds for services to start, then open:

| URL | Credentials |
|-----|-------------|
| [Grafana](http://localhost:3000) | admin / admin |
| [Prometheus](http://localhost:9090) | — |
| [Collector API](http://localhost:8080/docs) | — |

The **JeyNMS Network Overview** dashboard is auto-provisioned in Grafana under **Network Management**.

### Verify SNMP polling

```bash
# Health check
curl http://localhost:8080/health

# List devices
curl http://localhost:8080/api/v1/devices

# Trigger manual poll
curl -X POST http://localhost:8080/api/v1/devices/router-core-01/poll

# View Prometheus metrics
curl http://localhost:8080/metrics
```

## Adding Network Devices

Edit `config/devices.yaml`:

```yaml
devices:
  - name: switch-dc1-01
    host: 192.168.1.10
    port: 161
    community: public
    version: 2c
    poll_interval: 30
    enabled: true
    labels:
      site: datacenter-a
      role: access-switch
      vendor: cisco
```

Reload without restart:

```bash
curl -X POST http://localhost:8080/api/v1/reload
```

## Metrics

### Prometheus (direct from collector)

| Metric | Description |
|--------|-------------|
| `jeynms_device_up` | Device reachability (1=up, 0=down) |
| `jeynms_device_uptime_seconds` | sysUpTime from SNMP |
| `jeynms_interface_oper_status` | Interface up/down status |
| `jeynms_interface_in_octets_total` | Inbound traffic counter |
| `jeynms_interface_out_octets_total` | Outbound traffic counter |
| `jeynms_interface_in_errors_total` | Inbound error counter |
| `jeynms_snmp_poll_duration_seconds` | Poll latency histogram |

### OpenTelemetry

Traces and metrics are exported via OTLP to the OTel Collector, which re-exports metrics on `:8889` for Prometheus scraping.

## Alerting

Prometheus alert rules are defined in `prometheus/alerts.yml`:

- **DeviceDown** — SNMP poll failure for 2+ minutes
- **InterfaceDown** — Interface oper status = down for 5+ minutes
- **HighInterfaceErrors** — Error rate > 10/s
- **SnmpPollSlow** — p95 poll latency > 5 seconds

View active alerts at http://localhost:9090/alerts

## Local Development

```bash
cd collector
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt

# Point to local OTel (optional)
set OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317
set DEVICES_CONFIG=../config/devices.yaml

python -m src.main
```

## Project Structure

```
jeynms/
├── collector/              # SNMP collector service (Python)
│   ├── src/
│   │   ├── snmp/           # SNMP client & OID definitions
│   │   ├── api.py          # FastAPI REST endpoints
│   │   ├── poller.py       # Background polling engine
│   │   ├── metrics.py      # Prometheus metric definitions
│   │   └── telemetry.py    # OpenTelemetry setup
│   └── Dockerfile
├── config/
│   └── devices.yaml        # Device inventory
├── otel/                   # OpenTelemetry Collector config
├── prometheus/             # Prometheus scrape & alert rules
├── grafana/                # Dashboards & datasource provisioning
├── simulator/              # SNMP test agent
└── docker-compose.yml
```

## License

MIT
