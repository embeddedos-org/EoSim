# EoSim Examples

This directory contains example configurations for EoSim.

## Cluster Demos

The `cluster-demo/` directory contains multi-node cluster definitions:

- **`cluster.yml`** — IoT sensor-gateway cluster (3 nodes: an `arm64-linux` gateway and 2 `arm-mcu` sensors)
- **`automotive.yml`** — Automotive ECU cluster (3 nodes: gateway, body controller and dashboard)

### Loading a Cluster Demo

The CLI has no cluster command: `eosim run --help` lists no `--cluster` option.
Cluster files are read and checked through the Python API in
[`eosim/core/cluster.py`](../eosim/core/cluster.py), which loads a definition
and validates its node names and platform names. It does not start the nodes.

```python
from eosim.core.cluster import Cluster
from eosim.core.registry import PlatformRegistry

known = {p.name: p for p in PlatformRegistry("eosim/platforms").all()}
cluster = Cluster.from_yaml("examples/cluster-demo/cluster.yml")
print(cluster.validate(known) or "OK")
```

`automotive.yml` currently fails this check: its `gateway-ecu` node uses
`arm64-eos`, which is not a platform in the registry.

## Creating Your Own Examples

See the [Platform Authoring Guide](../docs/platform-authoring.md) for details on creating platform configs and cluster definitions.
