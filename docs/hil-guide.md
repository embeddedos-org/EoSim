# Hardware-in-the-Loop (HIL) Guide

This guide covers connecting EoSim to real development boards for hardware-in-the-loop testing.

## Overview

EoSim's HIL mode bridges the gap between simulation and real hardware testing. It connects to development boards via debug probes (SWD/JTAG) using OpenOCD, allowing you to:

- Flash firmware to real targets
- Monitor registers and memory in real-time
- Read registers, memory and serial output from a Python script

## Prerequisites

- **OpenOCD** — Install from [openocd.org](https://openocd.org/) or your package manager
- **Debug probe** — One of the supported probes (see below)
- **Development board** — Any board with a debug header
- **USB cable** — To connect the debug probe to your computer
- **pyserial** — Install with `pip install "embeddedos-eosim[hil]"`

### Supported Debug Probes

| Probe | Interface | Notes |
|-------|-----------|-------|
| ST-Link V2/V3 | SWD/JTAG | Built into STM32 Nucleo and Discovery boards |
| J-Link | SWD/JTAG | Segger J-Link (all variants) |
| CMSIS-DAP | SWD | Standard ARM debug interface |
| FTDI | JTAG | Olimex ARM-USB-OCD-H configuration |

The `--adapter` names are `stlink`, `stlink-v2`, `stlink-v3`, `jlink`,
`cmsis-dap` and `ftdi`. The `--target` names are `stm32f4`, `stm32f7`,
`stm32h7`, `stm32l4`, `nrf52`, `nrf5340`, `nrf9160`, `esp32`, `samd21`, `psoc6`,
`rp2040`, `lpc55`, `imx8m` and `k64f`. Any other value is passed to OpenOCD as a
configuration file name.

## Quick Start

### 1. Connect your hardware

Connect the debug probe to your development board's debug header (SWD or JTAG). Connect the probe to your computer via USB.

### 2. Detect connected probes

```bash
eosim hil detect
```

This prints the path of OpenOCD, the serial ports, and the development boards it
recognizes by USB ID.

### 3. Connect to the target

```bash
eosim hil connect --adapter stlink --target stm32f4
```

This starts OpenOCD, connects to its GDB port and prints the session state until
you press Ctrl+C. Add `--serial /dev/ttyACM0 --baudrate 115200` to bridge the
board's serial port.

### 4. Flash firmware

```bash
eosim hil flash firmware.elf --adapter stlink --target stm32f4
```

OpenOCD programs the image, verifies it and resets the target. Use an ELF or HEX
file: a raw `.bin` carries no address, and the command has no option to set one.

### 5. Monitor in real-time

```bash
eosim hil monitor --adapter stlink --target stm32f4
```

The monitor halts the CPU and prints its registers twice a second.

## Wiring Guide

### SWD Connection (4 wires)

```
Debug Probe          Target Board
───────────          ────────────
SWCLK  ────────────  SWCLK
SWDIO  ────────────  SWDIO
GND    ────────────  GND
3.3V   ────────────  VDD (optional, if board is self-powered)
```

### JTAG Connection (5+ wires)

```
Debug Probe          Target Board
───────────          ────────────
TCK    ────────────  TCK
TMS    ────────────  TMS
TDI    ────────────  TDI
TDO    ────────────  TDO
GND    ────────────  GND
TRST   ────────────  TRST (optional)
```

### Serial Console (for UART output)

```
USB-Serial Adapter   Target Board
──────────────────   ────────────
TX     ────────────  RX
RX     ────────────  TX
GND    ────────────  GND
```

## Scripted Checks

`eosim test` runs simulations only; there is no `hil` engine for a platform
file. Use a session from Python to check real hardware:

```python
from eosim.integrations.hil_session import HILSession

session = HILSession()
session.start(adapter="stlink", target="stm32f4", serial_port="/dev/ttyACM0")
try:
    session.flash("firmware.elf")
    session.halt()
    print(session.read_registers())
    print(session.read_memory(0x08000000, 16))
finally:
    session.stop()
```

## Troubleshooting

### Probe not detected

- Check USB connection and cable
- Ensure OpenOCD is installed: `openocd --version`
- On Linux, ensure udev rules are installed for your probe
- On Windows, ensure the correct USB driver is installed (WinUSB/libusb)

### Connection fails

- Verify SWD/JTAG wiring (especially GND)
- Check that the target is powered
- Ensure no other debugger is connected to the target

### Flash verification fails

- Ensure the firmware binary matches the target architecture
- Flash an ELF or HEX file; a raw `.bin` has no load address

### No serial output

- Verify TX/RX wiring (they should be crossed: probe TX → target RX)
- Check baud rate matches firmware configuration
- Ensure `--serial` names the correct port (`eosim hil detect` lists them)
