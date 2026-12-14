# Cluster Demo Examples

Multi-node cluster definitions. They are loaded and validated by the Python API
in [`eosim/core/cluster.py`](../../eosim/core/cluster.py)
(`Cluster.from_yaml`, `Cluster.validate`), which checks node names and platform
names but does not start the nodes. The CLI has no cluster command; see
[../README.md](../README.md#loading-a-cluster-demo) for a snippet.

## IoT Sensor-Gateway (`cluster.yml`)

A 3-node IoT cluster:

| Node | Platform | Role | Architecture |
|------|----------|------|-------------|
| `gateway` | `arm64-linux` | Aggregator | ARM64 |
| `sensor-1` | `arm-mcu` | Sensor | ARM Cortex-M |
| `sensor-2` | `arm-mcu` | Sensor | ARM Cortex-M |

The file declares UART links from `gateway` to each sensor (no baud rate set).

## Automotive ECU (`automotive.yml`)

A 3-node automotive ECU cluster:

| Node | Platform | Role | Architecture |
|------|----------|------|-------------|
| `gateway-ecu` | `arm64-eos` | Central gateway | (not in the registry) |
| `body-ecu` | `arm-mcu` | Body controller | ARM Cortex-M |
| `dashboard` | `arm-vexpress` | Instrument cluster | ARM Cortex-A15 |

The file declares UART links at 115200 baud from `gateway-ecu` to the other two
nodes. `Cluster.validate` currently reports `unknown platform: arm64-eos`,
because no platform of that name is in the registry.

## Cluster YAML Format

```yaml
name: my-cluster
nodes:
  - name: node-name
    platform: platform-name
    role: node-role

links:
  - type: uart
    from: node-a
    to: node-b
    config:
      baud: 115200
```

See [Platform Authoring Guide](../../docs/platform-authoring.md) for more on cluster definitions.
