# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- **`esp32-qemu` platform: run an ESP32 flash image in Espressif's QEMU.** The `esp32` machine (from Espressif's QEMU fork; upstream QEMU has none) runs the ESP32 boot ROM, which loads the image from flash as a board does. Two additions to `eosim run` make that usable. A platform's `qemu.firmware_drive` is a `-drive` template; with it `--firmware` is attached as that drive instead of `-kernel`, and commas in the path are doubled (QEMU's escape), so a path cannot add drive options. `--expect TEXT` requires the guest to print TEXT: firmware that never exits, such as an RTOS image, passes on timeout only if it did, and a clean exit without it fails. Without `--expect` a timeout is still a failure. Checked end to end with the EoS ESP32 scheduler image (eos `sim/qemu_esp32`): `eosim run esp32-qemu --firmware sched.flash.bin --expect "SCHEDULER TEST PASSED"` passed, and the same command on an image that prints `SCHEDULER TEST FAILED` exited 1. The machine fixes its CPU and supports at most 4 MB of RAM, so the platform sets neither `cpu` nor more memory.
- **`eosim run` finds Espressif's QEMU where Espressif installs it.** `idf_tools.py install qemu-xtensa` (and ESP-IDF's installer) unpack the QEMU fork to `~/.espressif/tools/qemu-xtensa/<version>/qemu/bin` and do not add it to PATH, so `eosim run esp32-qemu` reported `QEMU NOT INSTALLED` (exit 2) on a machine that had it. A QEMU binary missing from PATH is now looked for under `$IDF_TOOLS_PATH` (default `~/.espressif`)`/tools/qemu-*/*/qemu/bin`; PATH still wins, of several installed versions the highest wins, a `~` in `IDF_TOOLS_PATH` is expanded, and the Windows build's `.exe` name is matched. When it is missing everywhere, an `esp32*` machine's hint names Espressif's installer and the directory searched instead of `sudo apt install`, whose upstream QEMU has no `esp32` machine.

- **BCI harness specification (BIO1, spec only).** `docs/bci-harness-spec.md` specifies the EoSim brain–computer-interface simulation harness for the eBCI-Lite headband: a synthetic ADS1299-shaped 8-channel EEG stream (`eai_bci_sample_t`-compatible, 256 Hz default) feeding the eAI `bci/` decoder, per-channel electrode-fault injection (open / dropout / high-impedance, impedance NaN, never invented) and stale-data injection, with a fail-closed safe state that flags intent invalid and stops reporting instead of synthesising intent. No harness code ships in this change — the implementation (proposed home `eosim/platforms/bci/` plus `tests/simulation/test_bci_harness.py`) is a later slice. The harness is simulated, certifies nothing, and simulates no certified medical device.

### Changed
- **MCP failed tool calls carry `isError`:** a `tools/call` that fails (unknown tool, arguments rejected by the schema, or a tool that returns `ok: false`) now sets `isError: true` on its result, so MCP clients can tell a failed call from a successful one. The JSON text in `content` is unchanged. (#53)
- **MCP tool arguments are validated against the published `inputSchema`:** types, ranges, string lengths, enums, required fields and unknown fields are checked before a tool runs, and a call outside the schema returns an error naming the field. Arguments that are not a JSON object (including `[]`, `false`, `0` and `""`) are rejected; only missing arguments count as `{}`. Whole numbers such as `200.0` are accepted for integer fields, as JSON Schema allows, and reach the tool as integers. (#53)

### Fixed
- **Mining simulator: the gas alarm stops the drill and the conveyor (#151).** `alarm_active` was a flag nothing read: with the gas level above 25 ppm the drill kept its 120 rpm, the conveyor kept 2.5 m/s and ore kept accumulating. The first tick with the level above the threshold now trips the mine: drill and conveyor stop in that tick, before its ore is counted, and a new state key, `gas_trip`, reads `True`. The trip latches until `reset()`: it holds when the gas clears, through `setup()`, and through any scenario loaded afterwards. While it is set `drilling_operation`, `conveyor_run` and `blast_sequence` are recorded in `state["scenario"]` and drive nothing (no depth, no ore, no blast gas); `ventilation_control` and `gas_detection` still run. `alarm_active` keeps its meaning, the level against the threshold tick by tick, so the two keys differ once the gas has cleared. The threshold is `MiningSimulator.GAS_ALARM_PPM`. Not changed: ventilation does not respond to gas (the model has no rule for it); a scenario loaded over another still leaves the earlier one's outputs as they were; `reset()` must still be followed by `setup()` before the next `tick()` (#150). Tests: `tests/unit/test_mining_gas_trip.py`.
- **Oil & gas simulator: the emergency shutdown holds (#152).** `emergency_shutdown` set `esd_active`, closed the valve and stopped the compressor, but any scenario loaded afterwards drove them again: `compressor_station` ran the compressor at 3600 rpm and raised the pressure, `pipeline_flow` opened the valve to 80 %, all while the state still read `esd_active: True`. The shutdown now latches until `reset()`: while it is set no scenario changes the valve, the compressor, the pressure or the pipeline integrity; a scenario loaded during the shutdown is recorded in `state["scenario"]` and has no effect. The latch is set when `emergency_shutdown` is loaded, not on the next tick, and it is kept on the simulator, not in the state dict, so `setup()` does not clear it; only `reset()` does. `flow_rate_bpd` is 0 whenever the valve is closed (it was noise around zero, negative about half the time) and is never negative. Not changed: `gas_detection_ppm` still triggers nothing, and `reset()` must still be followed by `setup()` before the next `tick()` (#150). Tests: `tests/unit/test_oil_gas_esd.py`.
- **Energy simulator: island mode has a way out (#171).** `islanding` set `mode = "ISLAND"` and `island_mode = True` and nothing set them back, so the simulator reported `ISLAND` through every later scenario, `grid_sync` ("Synchronize inverter to grid frequency") included. The grid is now one input the mode follows: `islanding` removes it, `grid_sync` restores it, and the other scenarios leave it as it is (an islanded system stays islanded through `load_shedding`). No state key changes, and `grid_power_w` stays 0 on reconnection: the simulator does not model grid power. Three tests in `tests/unit/test_energy_simulator.py`: the `grid_sync` one fails without the fix; the other two pin rules that held before it. Not changed: `reset()` followed by `tick()` without `setup()` still raises (#150).
- **AR/VR simulator: `high_fidelity_render` reports its own frame rate and latency.** The scenario set `fps` to about 72 and `latency_ms` to about 15, but `tick()` then overwrote both with the headset's normal 90 fps and 11 ms, so the rendering benchmark read the same as an idle headset; only its extra battery drain showed. The normal values are now drawn before the scenario runs, so the scenario's values stand; every other scenario keeps 90 fps and 11 ms. Pinned by `tests/unit/test_arvr_render_fps.py` over 200 seeds.
- **Network simulator: `ddos_mitigation` reports the attack's packet rate.** The scenario set `packets_per_sec` to about 500000, but `tick()` then overwrote it with the normal 10000 +/- 500 packets/s, so the DDoS run read like ordinary traffic while its CPU load and dropped-packet count climbed. The normal rate is now drawn before the scenario runs, so the scenario's rate stands; every other scenario keeps the normal rate. Pinned by `tests/unit/test_network_ddos_rate.py` over 200 seeds.
- **Vehicle simulator: `cold_start` keeps its -10 °C coolant.** `load_scenario("cold_start")` set the coolant sensor to the scenario's `coolant_temp` of -10 °C, but that sensor has a 0 °C floor, so the first tick clamped it to 0 °C: `coolant_temp_c`, and the coolant byte of CAN frame `0x600`, never went below 0 °C again. Loading a scenario now lowers the floor to the temperature the scenario starts the coolant at when that is below 0 °C (-10 °C for `cold_start`, or a coolant still cold from it), as the coolant cannot cool below where it started. Scenarios that start warm keep the 0 °C floor.
- **Robot-arm simulator: `E_STOP` stops the joints (#141).** In the `obstacle_avoidance` scenario a proximity reading inside the safe distance set `mode` to `E_STOP` and nothing else: every tick still commanded each joint toward the move's target, so the state reported a stop while the arm kept moving. While the mode is `E_STOP` the simulator now commands each joint to its present position; the move's target is kept and the move resumes when the reading is outside the safe distance again. This stop is released by distance and does not latch -- it behaves as a protective stop, and the `E_STOP` label is unchanged. The joints still travel during the tick in which the obstacle is first seen (peripherals step before the scenario is evaluated). The same order delays the release by one tick: on the tick the reading clears, the mode reads `RUNNING` and the joints start moving on the next one. The servo is held at the actuator (`ServoController.holding`, off by default and set only by this simulator), so a target written to its register while the mode is `E_STOP` does not move a joint; before that, one register write per tick moved a joint at full speed with the mode reading `E_STOP` and the reported torque at zero. Pinned by `tests/unit/test_robot_estop.py`.
- **Job files keep non-ASCII platform names as UTF-8 (#155).** `JobQueue.submit()`/`update()` opened job files with `encoding="utf-8"` but `json.dump()` defaulted to `ensure_ascii=True`, so the on-disk payload was ASCII-only and the write encoding was unobservable. Both calls now pass `ensure_ascii=False`, so a platform name such as "STM32 Núcleo-F446RE" is stored as UTF-8. Covered by `tests/unit/test_core.py::test_non_ascii_platform_round_trips`, which now also asserts the on-disk form.
- **The industrial PLC emergency stop now holds (#143).** After `emergency_stop`, loading another scenario re-enabled the motor and it ran at full speed while the state still read `mode: E_STOP` / `e_stop: True`, and the stop touched the motor only — an open valve and an energised relay stayed as they were. `load_scenario()` now refuses to enable any output while the stop is set, the stop itself closes `valve0` and releases `relay0`, and `tick()` re-asserts the off state after every scenario step, so no scenario can re-enable an output until `reset()`. Covered by `tests/unit/test_industrial_estop.py` (the two repro runs from the issue).
- **`eosim doctor` no longer reports PyYAML as missing when it is installed (#139).** The package check imported each name as written, and PyYAML's module is `yaml`, not `pyyaml`, so the line read `pyyaml MISSING` on every machine, including ones where the same command then printed the registry it had just loaded from YAML. Each package is now imported by its module name. `tests/unit/test_cli.py` checks the line both ways: installed when `import yaml` works, and MISSING for a package hidden from the import system.
- **Weather scenarios set the conditions they name.** `WeatherSimulator.load_scenario()` recorded only the scenario name, and `tick()` reads every value back from the station and anemometer, so `clear_sky`, `thunderstorm`, `hurricane` and `fog_formation` all kept the default 20 °C, 55 %, 1013.25 hPa and 5 m/s (a hurricane at 1013 hPa and 5 m/s). Loading one of them now writes its temperature, humidity, pressure and wind speed to those peripherals (`WeatherStation.set_conditions()`, `Anemometer.set_wind()`). `cold_front`, which gives only drop rates, is unchanged. Covered by `tests/unit/test_weather_scenarios.py` over 50 seeds per scenario.
- **Nuclear `steady_state` scenario runs the reactor at its configured power:** `_apply_scenario()` had no branch for `steady_state`, so loading "Full power steady-state operation" left the control rods fully inserted and the reactor reported about 0 % power with the coolant near 30 °C. The scenario now holds the rods at `100 - power_pct` (0 % inserted for the configured 100 %), and the reactor runs at 100 % power. Checked over 200 random seeds.
- **`eosim ecosystem` no longer calls a partly skipped sweep `PASSED`.** `EcosystemReport.summary()` printed `VERDICT: PASSED (N repo(s) skipped — see above)` whenever at least one repo passed and the rest were skipped, so a run that tested 8 of 19 repositories headlined as a pass — and that headline is the line that gets pasted into a status update. A skipped repo was not tested, and `PASSED` is now reserved for a run in which everything discovered actually ran; the partial case reads `INCOMPLETE (N repo(s) skipped — see above)`. The fully skipped case already read `NOTHING WAS TESTED` and is unchanged, as are `ALL PASSED` and `FAILURES DETECTED`. **The exit code is deliberately not changed by this commit:** `eosim ecosystem` still exits 0 unless `repos_failed > 0`, so no existing CI gate changes behaviour. Making a skipped repo able to fail a gate needs a `--strict`/`--require` decision on the command's interface and is not settled here.

- **Traffic controller never authorises conflicting approaches, and its scenarios act:** `tick()` recomputed the phase from the cycle position *after* `_apply_scenario()` had set its inputs, so every scenario input was discarded in the same tick, and emergency pre-emption published `green_all` — green on all four approaches at once — on 20 of 30 ticks. The free-running cycle reached only `{green_ns, yellow_ns, green_ew}`: no `yellow_ew` and no `all_red`. Phase resolution now has a single owner, with an explicit per-ring interval table (green → yellow → all-red) parameterised by `yellow_time_s` and `all_red_time_s`. Pre-emption walks every conflicting movement through yellow and all-red before releasing green to one ring alone; the pedestrian interlude is served from the all-red step; a controller fault shows flashing yellow/red. State publishes a per-approach signal map beside the phase name, plus `conflicting_greens()`. Swept over every scenario, 600 ticks each: 0 violations. (#106, #107)

- **The satellite's `eclipse_power` scenario runs through an eclipse.** `load_scenario("eclipse_power")` set the `ECLIPSE` mode and `in_eclipse`, but `SatelliteSimulator.tick()` recomputes `in_eclipse` from the orbit position (`tick_count % 5400 > 3600`), so outside the last third of an orbit the next tick cleared it and switched back to `NOMINAL`: the scenario never drained the battery or cut solar power. Loading the scenario now moves the orbit to the start of the eclipse, which then lasts its 1800 ticks; other scenarios keep the orbit as it was. Covered by `tests/unit/test_satellite_eclipse.py`.

- **Traffic clearance intervals are never skipped or shortened:** re-targeting pre-emption while a ring already held green put the new ring straight to green and dropped the old one from green to red with no yellow and no all-red; pre-emption arriving during a normal yellow skipped the rest of that yellow; and cancelling a request during the pre-emption yellow dropped the rest of it. The active stage now tracks which ring it belongs to and restarts clearance when the target changes (a repeat request for the same ring keeps its progress), and recovery is based on the clearance that was running rather than only on which ring holds a green.

- **Traffic scenarios hand back the inputs they drive:** `load_scenario()` changed only the scenario name, so a previous scenario's inputs kept steering the controller — one tick of `fault_mode` latched `fault_active` and published `flash_yellow` forever, leaving `emergency_vehicle` before its step 20 stranded `emergency_override`, and `rush_hour` stranded its extended `green_time_s`. Scenarios now record the inputs they write and restore them on a scenario change, leaving inputs a caller set independently alone.

- **`net_capture` reads no ports from a later IPv4 fragment:** only the first fragment of a datagram carries the TCP/UDP header, but `_parse_ip()` took bytes at the header offset from every fragment, so the first four payload bytes of a later fragment were reported as source and destination ports. A fragment carrying `12 34 56 78` there was summarised as `4660 -> 22136`, and those invented ports also split the flow into two `top_talkers` entries. A fragment with a non-zero offset is now summarised as `<proto> fragment offset=<n>` with no ports, and is attributed to the bare address pair.

- **Medical monitor reports its highest-priority alarm:** `MedicalSimulator._evaluate_alarms()` gave each alarm a priority but stopped at the first condition in a fixed order, so a lower-priority alarm hid a higher one: a heart rate of 130 bpm (`HR_ABNORMAL`, priority 2) masked an SpO2 of 80 % (`SPO2_CRITICAL`, priority 3), and a disconnected SpO2 probe (`SENSOR_DISCONNECT`, 2) masked an occluded IV pump (`PUMP_OCCLUSION`, 3). Every active condition is now collected and the one with the highest priority is reported; equal priorities keep the old order.

- **Native pulse oximeter keeps its pulse rate:** `PulseOximeter.simulate_tick()` added zero-mean noise to the pulse rate and then truncated it with `int()`, which rounds toward zero, so every negative sample cost a whole beat while small positive ones were dropped. The rate sank from 72 bpm to the 40 bpm floor within about 100 ticks, and the wearable simulator showed that falling heart rate. The rate is now rounded to the nearest beat.

- **GDB client reads the AArch64 `cpsr`:** the `g` reply gives `x0`-`x30`, `sp` and `pc` 8 bytes each but `cpsr` only 4 (it is 32-bit in `aarch64-core.xml`), while `GDBRemoteClient` took 8 bytes for every register, so `read_all_registers()` stopped before `cpsr` and the live CPU view never updated it. Registers now carry their own sizes, and `write_register()` sends `cpsr` as 4 bytes.

- **HIL serial bridge keeps non-ASCII text intact:** `SerialBridge` decoded every read from the port on its own, so a UTF-8 character whose bytes arrived in two reads (for example when the line was idle, the blocking `read(1)` returns only the first byte) reached the UART terminal as two or more `U+FFFD` replacement characters: `°C` became `��C`. The read loop now uses one incremental decoder for the whole stream.

- **OpenOCD target scripts for `samd21` and `k64f`:** `samd21` (SAM D21, Cortex-M0+) pointed at `target/atsame5x.cfg`, the SAM D5x/E5x script, whose `atsame5` flash driver only knows Cortex-M4 parts, so `eosim hil flash --target samd21` could not probe the chip. `k64f` (Kinetis K64, Cortex-M4) pointed at `target/klx.cfg`, the Cortex-M0+ Kinetis KL script. They now use `target/at91samdXX.cfg` and `target/kx.cfg`.

- **Native engine `B` lands on its target:** the ARM `B` decoder added `imm24 * 4` to the address of the branch instead of the address + 8, so every branch landed 4 bytes short, and a backward branch sign-extended into a 34-bit offset, so `B .` and every loop jumped far outside memory. The target is now (the address of the `B` + 8 + `imm24 * 4`) mod 2^32, so a branch to address 0 also lands on 0.

- **Native engine runs the image it was given:** `VirtualMachine.load_firmware()` and `load_binary()` added the image as a new memory region, but the memory bus reads the first region by base address that contains an address, so the image was never read when its base lay inside an existing region: in the flash that `flash_mb` maps at `0x08000000`, anywhere in RAM, or over an image loaded earlier. The CPU then executed blank memory as NOPs (or the old image). An image that fits in an existing RAM or flash region is now written into it, and an earlier image that the new one overlaps is replaced.

- **`eosim test` runs the simulation:** it previously printed every check in `tests.yml` and reported "N/N passed" without running anything. It now runs the platform engine, evaluates each check against the result, prints PASS/FAIL per check, and exits 1 if any check fails.

- **Release Docker image builds again:** the Dockerfile still copied `platforms/` from the repository root after the registry moved into `eosim/platforms`, so the v3.0.2 release failed at the image build (`"/platforms": not found`) and the GitHub Release and PyPI jobs never ran. The registry ships inside the wheel, so the stale copies are removed. The release smoke test now overrides the `eosim` entrypoint to run `python -c`.

- **Native ADC saturates at 0 and full scale:** `ADCChannel.set_voltage()` stored the converted code without the clamp that `set_channel()` applies, so a voltage below 0 mV gave a negative register value and one above the reference gave a code wider than the converter's resolution (5000 mV read 6204 on a 12-bit, 3300 mV channel). The energy simulator feeds its `solar_adc` noisy solar power, so at night it often read a negative code. Out-of-range voltages now read 0 or the maximum code.

- **Wearable workout scenario marks the workout active:** `WearableSimulator.load_scenario("workout_detection")` matched the first branch (`step_counting` or `workout_detection`), so the later `workout_detection` branch that sets `workout_active` and `workout_type` never ran: the scenario drove the IMU and heart rate like a workout but `get_state()` kept `workout_active: False` and an empty `workout_type`. Both are now set to `True` and `"running"`.

- **Energy `charge_discharge` scenario drives the battery:** `_apply_scenario()` set `bms.charging` from the scenario's 400-step cycle, but `tick()` then overwrote it from the solar surplus in the same tick, so the scenario never charged at night or discharged at midday. The surplus still sets the current; the direction comes from the cycle while the scenario runs. Without the scenario nothing changes.

- **Barometric sensor stays real above 44330 m:** `PressureSensor.set_altitude()` used `101.325 * (1 - h / 44330) ** 5.255`, whose base is negative above 44330 m, so the pressure became a complex number and every register read raised `TypeError`; the launch vehicle's `liftoff` scenario passes that height after about 1170 ticks. Near zero pressure the per-tick noise also pushed the pressure below zero, which made the computed altitude complex. The pressure is now floored at 0 kPa in both places, so above 44330 m the sensor reads 0 kPa; readings below that height are unchanged.

### Fixed
- **`/api/v1/platforms` and `/api/v1/metrics` no longer return 500:** both called `PlatformRegistry().discover()`, which does not exist. They now load the packaged platform registry that the CLI uses.

### Fixed
- **`eosim hil flash` honours `--adapter`/`--target` and firmware paths with spaces:** the adapter and target were never passed to OpenOCD (it ran with empty `-f ""` configs), and the firmware path was placed unquoted in the Tcl `program` command, which OpenOCD splits on whitespace. `OpenOCDManager.flash()` now accepts `adapter`/`target` and escapes the path as a single Tcl word.

### Fixed
- **`eosim eos test-suite` reports FAIL when pytest is missing or crashes:** the pytest result was PASS whenever no "N failed" count was parsed, so `No module named pytest`, collection errors, internal errors and "no tests ran" all passed, and the command always exited 0. The result now follows pytest's exit code, and the command exits 1 (printing the tail of the pytest output) when the suite fails.

### Fixed
- **`eosim run` keeps console output on timeout and fails:** on a Renode timeout it printed "saving log" but wrote no log, discarded the output captured so far and exited 0; on a QEMU timeout the log held only the command line. Both now write the partial stdout/stderr to the log, print it, and exit 1.

## [3.0.1] - 2026-05-27

### Added — Production Release & Enhancements
- **Internationalization (i18n):** Support for 10 languages (English, Spanish, Mandarin, Hindi, French, Arabic, Portuguese, German, Japanese, Korean) with RTL support for Arabic.
- **Production API Configuration:** Defined unified production endpoints (`api.eosim.io`, `docs.eosim.io`, `status.eosim.io`) with automatic geo-location routing (US/EU/AP).
- **Browser Extension:** Manifest V3 extension for Chrome, Edge, and Firefox supporting real-time telemetry, 10-language UI, and global hotkeys.
- **Mobile PWA:** Progressive Web App with GPS-based regional routing, full offline mode, and 10-language support.
- **Native App Configurations:** Kotlin + Swift configs for Android & iOS with FaceID, ATS/Network security, and multi-language support.
- **Production-grade API Server:** FastAPI with full CORS limits, request tracking, Gzip compression, Swagger UI, and ReDoc.
- **DevOps Hardening:** Production Kubernetes Deployment manifests, enterprise Helm chart (v3.0.1), multi-stage Docker configurations, and a developer `Makefile`.
- **Testing:** Added 93 new unit tests covering i18n, production configuration, and mobile app models. All 1,612 tests passing with 75.08% code coverage.

## [3.0.0] - 2026-05-13

### Production Release — Unified EmbeddedOS-org v3.0.0
This is the synchronized production release across all 18 EmbeddedOS-org repos.
- Refreshed governance: LICENSE, NOTICE, CITATION.cff, SECURITY.md
- CI/CD pipelines hardened: release.yml, book-build.yml, video-build.yml, deploy-pages.yml
- Release artifacts produced for: Linux x64/arm64, macOS x64/arm64, Windows x64, Docker, plus per-repo embedded/mobile/extension targets
- mdBook documentation built and deployed to GitHub Pages
- Promo video rendered and attached as a release asset

## [2.0.0] — 2026-04-27

### Added — World-Class Enhancement Release
- **Architectures (+13):** AVR, PIC, MSP430, SH, SPARC, M68K, CEVA, Tensilica, NIOS II, OpenRISC, LoongArch, RX
- **Domains (+25):** Agriculture, Maritime, Mining, Construction, Retail, Education, Sports, Nuclear, Railway, Smart City, Space, Quantum, Photonics, Neuromorphic, HVAC, Printing, Elevator, Traffic, Water, Oil & Gas, Forestry, Fisheries, Logistics, Cybersecurity, AR/VR
- **Simulators (+30):** TelecomSimulator, DefenseSimulator, SubmarineSimulator, NetworkSimulator, SmartCitySimulator, RailwaySimulator, AgricultureSimulator, MaritimeSimulator, MiningSimulator, ConstructionSimulator, RetailSimulator, EducationSimulator, NuclearSimulator, RoverSimulator, LaunchVehicleSimulator, SmartGridSimulator, PrinterSimulator, HVACSimulator, ElevatorSimulator, TrafficSimulator, WaterSimulator, OilGasSimulator, LogisticsSimulator, ARVRSimulator, CybersecuritySimulator, QuantumSimulator, SportsSimulator, ForestrySimulator, FisheriesSimulator, AutomotiveV2XSimulator
- **Platforms (+87):** Microchip/Atmel (8), Texas Instruments (7), Silicon Labs (4), Renesas (6), NXP (6), Other MCU (10), FPGA (6), AI Accelerators (6), Application Processors (8), Automotive (6), Specialty Sim (8), Consumer (6), Network/Telecom (6). Total: 150+ platform definitions.
- **Peripherals (+60):** Environment sensors, Industrial sensors, Navigation sensors, Imaging sensors, Industrial actuators, Environment actuators, Industrial buses, Network buses, Extended wireless, Advanced composites.
- **Engine Integrations (+7):** CARLA, AirSim, ROS 2 node bridge, Verilator VCD/FST trace reader, MATLAB Engine API bridge, ns-3 network simulator bridge, Docker container-based simulation.
- **REST API & Plugin System:** FastAPI REST server with Swagger/ReDoc, WebSocket real-time state streaming, Plugin discovery and loading.
- **Analysis Modules:** Power consumption modeling, Thermal simulation, Functional safety (ISO 26262, IEC 61508), Security analysis (ISO 21434) threat modeling, WCET analysis.
- **Digital Twin:** Real-time state mirroring, Predictive simulation, Historical state recording and JSON export.
- **Code Generation:** C code stub generation from peripheral models.
- **Network Topology:** Multi-node network simulation.
- **GUI Renderers (+20):** Domain-specific 3D renderers for all new domains.
- **Documentation:** Comprehensive README with 150+ platform catalog, Doxygen configuration for HTML + PDF generation, 9 new documentation guides.
- **Infrastructure:** `.gitignore`, `Makefile`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, GitHub Actions CI workflow (`ci.yml`), GitHub Actions nightly regression workflow (`nightly.yml`), GitHub Actions release workflow (`release.yml`), GitHub issue templates, `Dockerfile`, `docker-compose.yml`, `tests/conftest.py` with shared fixtures.

### Changed
- Version bumped to 2.0.0 (Production/Stable)
- Schema expanded: 26 architectures, 40 domains, 20 modeling methods, 25 platform classes
- SIMULATOR_MAP expanded from 38 to 170+ entries

### Fixed
- `docs/architecture.md` — replaced corrupted PowerShell artifacts with proper Markdown

## [0.1.0] - 2026-03-31

### Added
- Initial release of eosim
- Custom EoSim native simulation engine (zero external dependencies)
- Engine priority: EoSim native > Renode > dry-run
- Renode engine backend
- 41 platform configurations across 12 architectures
- CPU, memory, and 6 peripheral simulators (UART, GPIO, Timer, SPI, I2C, NVIC)
- pip-installable package with CLI (`eosim` command)
- GUI simulator with Tkinter-based 3D product renderers
- QEMU integration with QMP, GDB, ELF loader, and state bridge
- Hardware-in-the-loop (HIL) session management
- Complete CI/CD pipeline with nightly, weekly, EoSim sanity, and simulation test runs
- Full cross-platform support (Linux, Windows, macOS)
- ISO/IEC standards compliance documentation
- MIT license

[Unreleased]: https://github.com/embeddedos-org/EoSim/compare/v3.0.1...HEAD
[3.0.1]: https://github.com/embeddedos-org/EoSim/releases/tag/v3.0.1
[3.0.0]: https://github.com/embeddedos-org/EoSim/releases/tag/v3.0.0
[2.0.0]: https://github.com/embeddedos-org/EoSim/releases/tag/v2.0.0
[0.1.0]: https://github.com/embeddedos-org/EoSim/releases/tag/v0.1.0
