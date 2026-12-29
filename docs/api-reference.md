# EoSim API Reference

EoSim can be used as a Python library for programmatic simulation, platform management, and test automation.

## Core Module (`eosim.core`)

### Platform

The central data model representing a simulation target.

```python
from eosim.core import Platform

# Paths on this page are relative to the root of a clone.
platform = Platform.from_yaml("eosim/platforms/stm32f4/platform.yml")

print(platform.name)            # "stm32f4"
print(platform.arch)            # "arm"
print(platform.engine)          # "eosim"
print(platform.vendor)          # "ST"
print(platform.soc)             # "STM32F407"
print(platform.domain)          # "industrial"
print(platform.platform_class)  # "mcu"
print(platform.modeling)        # "deterministic"

# Nested configs
print(platform.runtime.memory_mb)   # 128
print(platform.runtime.timeout_s)   # None (not set in this file)
print(platform.boot.firmware)       # None (not set in this file)
print(platform.qemu.machine)        # "lm3s6965evb"
```

#### Platform Fields

| Field | Type | Description |
|-------|------|-------------|
| `name` | `str` | Platform identifier |
| `display_name` | `str` | Human-readable name |
| `arch` | `str` | CPU architecture |
| `engine` | `str` | Preferred simulation engine |
| `vendor` | `str` | Hardware vendor |
| `soc` | `str` | System-on-chip identifier |
| `platform_class` | `str` | Platform classification (mcu, sbc, soc, ...) |
| `domain` | `str` | Simulation domain (automotive, medical, ...) |
| `modeling` | `str` | Modeling method (deterministic, cfd, ...) |
| `boot` | `BootConfig` | Kernel, rootfs, initrd, firmware paths |
| `qemu` | `QemuConfig` | QEMU machine, CPU, extra args |
| `runtime` | `RuntimeConfig` | Memory, headless mode, UART, timeout |
| `domain_config`, `modeling_config` | `dict` | Free-form domain and modeling settings |
| `resc` | `str` | Renode script path |
| `source_dir` | `str` | Path to platform config directory |

#### Nested Config Types

**BootConfig:** `kernel`, `rootfs`, `initrd`, `firmware`, `append` (all `None` by default)

**QemuConfig:** `machine` (default: `"virt"`), `cpu`, `extra_args`, `gdb_port`, `qmp_port`, `start_paused` (False), `firmware_drive`; the others default to `None`

**RuntimeConfig:** `memory_mb` (512), `headless` (True), `uart` (`None`), `timeout_s` (`None`)

### discover_platforms()

Scan a directory for platform YAML configurations.

```python
from eosim.core import discover_platforms

platforms = discover_platforms("eosim/platforms/")
# Returns: Dict[str, Platform]

for name, platform in platforms.items():
    print(f"{name}: {platform.arch} ({platform.engine})")
```

### PlatformRegistry

Filterable, searchable catalog of platforms.

```python
from eosim.core import PlatformRegistry

# Create from a directory
registry = PlatformRegistry("eosim/platforms/")

# Or from a pre-loaded dict, such as the result of discover_platforms()
registry = PlatformRegistry.from_dict(platforms)

# List all
all_platforms = registry.all()      # List[Platform]
count = registry.count()            # int

# Get by name
stm32 = registry.get("stm32f4")    # Optional[Platform]

# Filter by fields
arm_mcus = registry.filter(arch="arm", platform_class="mcu")
st_boards = registry.filter(vendor="ST")
auto_platforms = registry.filter(domain="automotive")

# Fuzzy search across name, vendor, soc, arch
results = registry.search("raspberry")

# Group by any field
by_arch = registry.group_by("arch")     # Dict[str, List[Platform]]
by_vendor = registry.group_by("vendor")

# Statistics
stats = registry.stats()
# Returns: {"arch": {"arm": 15, "arm64": 8, ...}, "vendor": {...}, ...}

# Unique values
registry.vendors()    # ["Espressif", "Nordic", "Raspberry Pi", "ST", ...]
registry.arches()     # ["arc", "arm", "arm64", "mipsel", "riscv64", ...]
registry.classes()    # ["automotive", "devboard", "mcu", "sbc", ...]
```

---

## Schema Validation (`eosim.core.schema`)

### validate_platform()

Validate a platform configuration dictionary against the schema.

```python
from eosim.core.schema import validate_platform
import yaml

with open("eosim/platforms/stm32f4/platform.yml") as f:
    data = yaml.safe_load(f)

errors = validate_platform(data)
if errors:
    for err in errors:
        print(f"  ERROR: {err}")
else:
    print("Valid!")
```

### Valid Values

| Constant | Values |
|----------|--------|
| `VALID_ARCHES` | `arm64`, `aarch64`, `arm`, `riscv64`, `riscv32`, `x86_64`, `mipsel`, `powerpc`, `xtensa`, `tricore`, `arc`, `microblaze`, `mips` |
| `VALID_ENGINES` | `renode`, `qemu`, `eosim`, `qemu-live`, `hil`, `xplane`, `gazebo`, `openfoam` |
| `VALID_CLASSES` | `mcu`, `mpu`, `soc`, `sbc`, `fpga`, `virtual`, `desktop`, `server`, `devboard`, `automotive`, `safety`, `industrial`, `medical`, `aerospace` |
| `VALID_DOMAINS` | `automotive`, `medical`, `industrial`, `consumer`, `aerospace`, `iot`, `robotics`, `defense`, `energy`, `telecom`, `aerodynamics`, `physiology`, `finance`, `weather`, `gaming` |
| `VALID_MODELING` | `hybrid`, `agent-based`, `cfd`, `monte-carlo`, `finite-element`, `particle-based`, `deterministic`, `continuous`, `discrete-event`, `stochastic` |

---

## Engine Layer (`eosim.engine`)

### SimResult

Result of a simulation run.

```python
from eosim.engine import SimResult

result = SimResult(
    platform="stm32f4",
    engine="eosim",
    success=True,
    exit_code=0,
    stdout="Booting EoS...\nReady.\n",
    duration_s=2.5,
    log_file="out/logs/stm32f4.log",
)
```

### get_engine()

Select the best available engine for a platform.

```python
from eosim.core import Platform
from eosim.engine import get_engine

platform = Platform.from_yaml("eosim/platforms/stm32f4/platform.yml")
engine = get_engine(platform)

result = engine.run(platform)
print(result.success)
print(result.stdout)
```

### Engine Classes

All engines share a common interface:

| Engine | Import | Description |
|--------|--------|-------------|
| `EoSimEngine` | `from eosim.engine import EoSimEngine` | Native Python VM (always available) |
| `RenodeEngine` | `from eosim.engine import RenodeEngine` | Renode simulation backend |
| `QemuEngine` | `from eosim.engine import QemuEngine` | QEMU system emulation |

```python
engine.available()            # bool — is this engine installed?
engine.run(platform)          # SimResult
```

---

## Native Engine (`eosim.engine.native`)

### VirtualMachine

The EoSim native simulation VM.

```python
from eosim.engine.native import VirtualMachine

vm = VirtualMachine()
vm.load_firmware("firmware.bin")       # False if the file does not exist
outcome = vm.run(max_cycles=100000, timeout_s=30)

print(outcome["success"], outcome["reason"])
print(vm.get_uart_output())  # UART output buffer
print(vm.dump_state())       # CPU registers, peripherals and memory regions, as text
```

---

## Cluster Module (`eosim.core.cluster`)

Multi-node simulation with inter-node communication.

```python
from eosim.core.cluster import Cluster

cluster = Cluster.from_yaml("examples/cluster-demo/cluster.yml")

print(cluster.name)
for node in cluster.nodes:
    print(f"  {node.name}: {node.platform} ({node.role})")

for link in cluster.links:
    print(f"  {link.from_node} --[{link.type}]--> {link.to_node}")

# Validate against platform registry
errors = cluster.validate(platforms)
```

---

## Domain Profiles (`eosim.core.domains`)

```python
from eosim.core.domains import get_domain, list_domains, suggest_platforms

domains = list_domains()

auto = get_domain("automotive")
print(auto.safety_levels)
print(auto.standards)
print(auto.typical_arches)
```

---

## Modeling Methods (`eosim.core.modeling`)

```python
from eosim.core.modeling import get_modeling, list_modeling_methods, validate_modeling_for_engine

methods = list_modeling_methods()

cfd = get_modeling("cfd")
print(cfd.description)
print(cfd.engine_support)
print(cfd.parameters)

warnings = validate_modeling_for_engine("cfd", "openfoam")  # [] when supported
```

---

## Test Framework (`eosim.tests`)

### run_checks()

Validate a `SimResult` against a list of test checks.

```python
from eosim.tests import run_checks, CheckResult

checks = [
    {"type": "serial_contains", "value": "Booting EoS"},
    {"type": "exit_code", "value": "0"},
    {"type": "timeout", "seconds": 60},
]

results = run_checks(result, checks)   # result: the SimResult of a run
for r in results:
    print(f"  {'PASS' if r.passed else 'FAIL'}: {r.name} — {r.message}")
```

---

## Artifacts (`eosim.artifacts`)

```python
from eosim.artifacts import collect_artifacts, generate_junit

# Write <platform>-report.json for a SimResult
artifacts = collect_artifacts(result, output_dir="out/artifacts")

# Generate JUnit XML for CI integration
# (one dict per run: platform, success, duration_s)
generate_junit(
    [{"platform": result.platform, "success": result.success, "duration_s": result.duration_s}],
    output="out/reports/junit.xml",
)
```

---

## Job Queue (`eosim.core.jobs`)

Persistent job queue for batch simulation management.

```python
from eosim.core.jobs import JobQueue

queue = JobQueue("out/jobs")          # one JSON file per job in this directory
job = queue.submit(platform="stm32f4", engine="eosim")

print(queue.get(job.job_id).status)   # "pending"

pending = [j for j in queue.list_jobs() if j.status == "pending"]
queue.update(job.job_id, status="completed")
```

---

## Host Environment (`eosim.core.host`)

Detect host OS capabilities and resolve tool paths.

```python
from eosim.core.host import HostEnvironment

host = HostEnvironment.detect()
print(host.os_name)          # "linux", "windows", "macos"
print(host.arch)             # e.g. "x86_64"
print(host.platform_info())  # dict: os, arch, python, shell

qemu = host.resolve_binary("qemu-system-arm")  # path, or None if not installed
renode = host.resolve_renode()                 # path, or None if not installed
```
