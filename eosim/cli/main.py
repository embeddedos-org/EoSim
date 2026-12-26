# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""EoSim CLI - primary entry point."""

import csv
import glob
import io
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import click
import yaml

from eosim import __version__

EOSIM_ROOT = Path(__file__).parent.parent.parent


def _resolve_platforms_dir() -> Path:
    """Locate the platform registry.

    It ships inside the package (eosim/platforms) so a wheel is self-contained.
    It previously lived at the repository root and was addressed as
    EOSIM_ROOT/"platforms", where EOSIM_ROOT is site-packages once installed -
    so every `eosim run` from a wheel died with FileNotFoundError on
    site-packages/platforms. An editable install hid this, because there
    EOSIM_ROOT is the checkout.

    The repo-root path is still tried, for anyone running an older layout.
    """
    packaged = Path(__file__).parent.parent / "platforms"
    if packaged.is_dir():
        return packaged
    return EOSIM_ROOT / "platforms"


PLATFORMS_DIR = _resolve_platforms_dir()


def _find_platform(name):
    """Find platform by name across all subdirs, falling back to directory name."""
    for sub in PLATFORMS_DIR.iterdir():
        for yml in sub.glob("*.yml"):
            try:
                with open(yml, encoding="utf-8") as f:
                    data = yaml.safe_load(f)
                if data and data.get("name") == name:
                    return yml, data
            except Exception:
                pass
    # Fallback: match by directory name
    candidate = PLATFORMS_DIR / name / "platform.yml"
    if candidate.exists():
        try:
            with open(candidate, encoding="utf-8") as f:
                data = yaml.safe_load(f)
            if data:
                return candidate, data
        except Exception:
            pass
    return None, None


def _load_registry():
    """Load the full platform registry."""
    from eosim.core.registry import PlatformRegistry

    return PlatformRegistry(str(PLATFORMS_DIR))


@click.group()
@click.version_option(version=__version__, prog_name="eosim")
def cli():
    """EoSim - World-class embedded simulation platform (150+ platforms, 40 domains)."""
    pass


@cli.command("list")
@click.option("--arch", default="", help="Filter by architecture")
@click.option("--vendor", default="", help="Filter by vendor")
@click.option("--class", "platform_class", default="", help="Filter by platform class")
@click.option("--engine", default="", help="Filter by engine")
@click.option("--domain", default="", help="Filter by domain")
@click.option(
    "--group-by",
    "group_by_field",
    default="",
    help="Group results by field (arch, vendor, class, engine, domain)",
)
@click.option(
    "--format",
    "fmt",
    default="table",
    type=click.Choice(["table", "json", "csv"]),
    help="Output format",
)
def list_platforms(arch, vendor, platform_class, engine, domain, group_by_field, fmt):
    """List available simulation platforms."""
    reg = _load_registry()
    platforms = reg.filter(
        arch=arch,
        vendor=vendor,
        platform_class=platform_class,
        engine=engine,
        domain=domain,
    )

    if group_by_field:
        field_map = {"class": "platform_class"}
        actual_field = field_map.get(group_by_field, group_by_field)
        groups = {}
        for p in platforms:
            key = getattr(p, actual_field, "") or "(unset)"
            groups.setdefault(key, []).append(p)
        for group_name in sorted(groups.keys()):
            click.echo(
                "\n[%s: %s] (%d platforms)" % (group_by_field, group_name, len(groups[group_name]))
            )
            _print_platforms(groups[group_name])
        return

    if fmt == "json":
        data = [
            {
                "name": p.name,
                "arch": p.arch,
                "engine": p.engine,
                "vendor": p.vendor,
                "class": p.platform_class,
                "soc": p.soc,
                "domain": p.domain,
            }
            for p in platforms
        ]
        click.echo(json.dumps(data, indent=2))
    elif fmt == "csv":
        buf = io.StringIO()
        # lineterminator="\n", not the csv default "\r\n": this text is
        # handed to click.echo and written through text-mode stdout, which
        # on Windows translates "\n" to "\r\n" itself. With the default a
        # row ends "\r\r\n" and CSV readers see a blank record between
        # every pair of real ones. One "\n" here becomes exactly one RFC
        # 4180 "\r\n" on Windows, and stays "\n" elsewhere.
        writer = csv.writer(buf, lineterminator="\n")
        writer.writerow(["name", "arch", "engine", "vendor", "class", "soc", "domain"])
        for p in platforms:
            writer.writerow([p.name, p.arch, p.engine, p.vendor, p.platform_class, p.soc, p.domain])
        click.echo(buf.getvalue(), nl=False)
    else:
        click.echo("Available platforms (%d):\n" % len(platforms))
        _print_platforms(platforms)


def _print_platforms(platforms):
    """Print platform list in table format."""
    click.echo(
        "  %-25s %-10s %-10s %-12s %-10s %s"
        % ("NAME", "ARCH", "ENGINE", "VENDOR", "CLASS", "DESCRIPTION")
    )
    click.echo("  " + "-" * 90)
    for p in sorted(platforms, key=lambda x: x.name):
        click.echo(
            "  %-25s %-10s %-10s %-12s %-10s %s"
            % (
                p.name,
                p.arch,
                p.engine,
                p.vendor or "-",
                p.platform_class or "-",
                p.display_name or "",
            )
        )


@cli.command()
@click.argument("query")
def search(query):
    """Search platforms by name, vendor, SoC, or architecture."""
    reg = _load_registry()
    results = reg.search(query)
    if not results:
        click.echo(f"No platforms matching: {query}")
        return
    click.echo("Search results for '%s' (%d matches):\n" % (query, len(results)))
    for p in results:
        click.echo(
            "  %-25s %-10s %-10s %-12s %s"
            % (p.name, p.arch, p.engine, p.vendor or "-", p.soc or "-")
        )


@cli.command()
def stats():
    """Show platform registry statistics."""
    reg = _load_registry()
    st = reg.stats()
    click.echo("EoSim Platform Statistics (%d platforms)\n" % reg.count())
    for category, counts in st.items():
        display_name = {"platform_class": "class"}.get(category, category)
        click.echo(f"  {display_name}:")
        for value, count in counts.items():
            click.echo("    %-20s %d" % (value, count))
        click.echo()


@cli.command()
@click.argument("platform")
def info(platform):
    """Show detailed platform information."""
    cfg_path, data = _find_platform(platform)
    if not data:
        click.echo("Platform not found: " + platform, err=True)
        sys.exit(1)
    print(yaml.dump(data, default_flow_style=False))


@cli.command()
@click.argument("platform")
@click.option(
    "--headless/--interactive", default=True, help="Run headless (default) or interactive"
)
@click.option("--timeout", default=60, help="Timeout in seconds")
@click.option("--log-dir", default="out/logs", help="Log output directory")
@click.option(
    "--firmware",
    type=click.Path(exists=True, dir_okay=False),
    default=None,
    help="Firmware image to load and execute (e.g. an EoS build). Without "
    "it the native engine has nothing to run.",
)
@click.option(
    "--dry-run",
    is_flag=True,
    default=False,
    help="Print the qemu command without executing it (explicit opt-in). "
    "QEMU platforms only: on any other engine it is refused, not ignored.",
)
@click.option(
    "--expect",
    default=None,
    help="QEMU platforms: text the guest must print for the run to pass. For "
    "firmware that never exits (an RTOS image) the run then passes on timeout "
    "only if the text was printed; without it a timeout is a failure.",
)
def run(platform, headless, timeout, log_dir, firmware, dry_run, expect):
    """Run a simulation for the specified platform."""
    cfg_path, p = _find_platform(platform)
    if not p:
        click.echo("Platform not found: " + platform, err=True)
        sys.exit(1)

    engine = p.get("engine", "renode")
    arch = p.get("arch", "unknown")
    if dry_run and engine in ("eosim", "renode"):
        # Only the QEMU path knows how to print its command instead of running
        # it. The native and Renode paths used to ignore the flag and run the
        # simulation. An unknown engine still ends at "Unknown engine" below.
        click.echo(
            f"--dry-run only applies to QEMU platforms; {platform} uses the "
            f"{engine} engine. Nothing was executed.",
            err=True,
        )
        sys.exit(2)
    click.echo(f"EoSim: launching {platform} ({arch}) via {engine}")

    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, platform + ".log")

    if engine == "renode":
        _run_renode(p, platform, headless, timeout, log_file, firmware)
    elif engine == "qemu":
        _run_qemu(
            p, platform, headless, timeout, log_file, firmware, dry_run=dry_run, expect=expect
        )
    elif engine == "eosim":
        _run_eosim(p, platform, headless, timeout, log_file, firmware)
    else:
        click.echo("Unknown engine: " + engine, err=True)
        sys.exit(1)


def _partial_output(exc):
    """Return the (stdout, stderr) captured before a subprocess timeout.

    subprocess.run() attaches what it read before killing the child to the
    TimeoutExpired it raises. That is bytes even with text=True (on POSIX),
    and None when nothing was read.
    """

    def _text(data):
        if data is None:
            return ""
        if isinstance(data, bytes):
            return data.decode("utf-8", errors="replace")
        return data

    return _text(exc.stdout), _text(exc.stderr)


def _run_renode(p, platform, headless, timeout, log_file, firmware=None):
    """Run using the Renode engine."""
    renode = shutil.which("renode")
    if not renode:
        click.echo("Renode not found. Install: https://renode.io")
        click.echo("Falling back to EoSim native engine...")
        _run_eosim(p, platform, headless, timeout, log_file, firmware)
        return
    resc = PLATFORMS_DIR / platform / p.get("resc", "sim.resc")
    cmd = [renode, "--disable-xwt", "--plain", str(resc)]
    if headless:
        cmd.append("--hide-log")
    click.echo("Running: " + " ".join(cmd))
    try:
        result = subprocess.run(cmd, timeout=timeout, capture_output=True, text=True)
        with open(log_file, "w", encoding="utf-8") as f:
            f.write(result.stdout)
            f.write(result.stderr)
        click.echo("Log: " + log_file)
        if result.returncode == 0:
            click.echo("PASSED")
        else:
            click.echo("FAILED (exit %d)" % result.returncode)
            sys.exit(1)
    except subprocess.TimeoutExpired as exc:
        stdout, stderr = _partial_output(exc)
        with open(log_file, "w", encoding="utf-8") as f:
            f.write(stdout)
            f.write(stderr)
        click.echo("Timeout after %ds — partial output:" % timeout, err=True)
        click.echo(stdout + stderr, nl=False)
        click.echo("Log: " + log_file)
        click.echo("FAILED (timeout after %ds)" % timeout, err=True)
        sys.exit(1)
    except FileNotFoundError:
        click.echo("Engine not found, falling back to EoSim native engine")
        _run_eosim(p, platform, headless, timeout, log_file, firmware)


def _qemu_firmware_args(p, firmware):
    """Return the qemu arguments that load ``firmware``.

    By default the image is a ``-kernel``. A platform whose machine boots from
    flash through its ROM (Espressif's ``esp32``) sets ``qemu.firmware_drive``
    to a ``-drive`` value containing ``{firmware}``. QEMU separates drive
    options with commas and reads ``,,`` as a literal comma, so commas in the
    path are doubled: a path cannot add options of its own.
    """
    drive = p.get("qemu", {}).get("firmware_drive")
    if not drive:
        return ["-kernel", firmware]
    return ["-drive", drive.replace("{firmware}", firmware.replace(",", ",,"))]


def _espressif_tools_dir():
    """Espressif's tools directory: ``$IDF_TOOLS_PATH``, else ``~/.espressif``."""
    tools = os.environ.get("IDF_TOOLS_PATH") or os.path.join("~", ".espressif")
    return os.path.expanduser(tools)


def _find_qemu(qemu_bin):
    """Return the path of ``qemu_bin``, or None if it is not installed.

    PATH first, so an explicit choice wins. Then Espressif's tools directory:
    ``idf_tools.py install qemu-xtensa`` (or ``qemu-riscv32``) unpacks its QEMU
    fork to ``tools/qemu-*/<version>/qemu/bin`` and does not put it on PATH,
    yet only that fork has the ``esp32`` machine. Of several installed
    versions the highest wins, compared number by number so 10.0 beats 9.0.
    Espressif's Windows build names the binary ``<name>.exe``.
    """
    found = shutil.which(qemu_bin)
    if found:
        return found
    bin_dir = os.path.join(
        glob.escape(_espressif_tools_dir()), "tools", "qemu-*", "*", "qemu", "bin"
    )
    candidates = [
        c
        for name in (qemu_bin, qemu_bin + ".exe")
        for c in glob.glob(os.path.join(bin_dir, glob.escape(name)))
        if os.path.isfile(c) and os.access(c, os.X_OK)
    ]
    if not candidates:
        return None

    def version(path):
        return tuple(int(n) for n in re.findall(r"\d+", Path(path).parents[2].name))

    return max(candidates, key=version)


def _run_qemu(p, platform, headless, timeout, log_file, firmware=None, dry_run=False, expect=None):
    """Run using the QEMU engine.

    Honest execution contract (EoSim#38): the engine never reports PASSED
    without executing qemu.
    - qemu not installed -> exit 2, "QEMU NOT INSTALLED" (nothing executed).
    - qemu installed -> the constructed command is actually executed with the
      timeout; output streams to the log file; qemu's exit code propagates.
    - dry_run=True -> print-only behavior, exit 0 (explicit opt-in only).
    - expect="text" -> the guest must print the text. A timeout passes only
      if it did (firmware that never exits); a clean exit without it fails.
    """
    arch = p.get("arch", "x86_64")
    qemu_map = {
        "arm64": "qemu-system-aarch64",
        "aarch64": "qemu-system-aarch64",
        "arm": "qemu-system-arm",
        "riscv64": "qemu-system-riscv64",
        "x86_64": "qemu-system-x86_64",
        "mipsel": "qemu-system-mipsel",
    }
    qemu_bin = qemu_map.get(arch, "qemu-system-" + arch)
    qemu = _find_qemu(qemu_bin)
    machine = p.get("qemu", {}).get("machine", "virt")
    cpu = p.get("qemu", {}).get("cpu", "")
    memory = p.get("runtime", {}).get("memory_mb", 512)
    cmd = [qemu or qemu_bin, "-machine", machine, "-m", str(memory), "-nographic", "-no-reboot"]
    if cpu:
        cmd += ["-cpu", cpu]
    if firmware:
        cmd += _qemu_firmware_args(p, firmware)
    click.echo("Running: " + " ".join(cmd))

    if dry_run:
        with open(log_file, "w", encoding="utf-8") as f:
            f.write("DRY RUN — qemu was not executed (explicit --dry-run).\n")
            f.write(" ".join(cmd) + "\n")
        click.echo("DRY RUN — qemu was not executed.")
        return

    if not qemu:
        with open(log_file, "w", encoding="utf-8") as f:
            f.write(f"QEMU NOT INSTALLED for {arch} — nothing was executed.\n")
        click.echo(f"QEMU NOT INSTALLED for {arch} — nothing was executed.", err=True)
        if machine.startswith("esp32"):
            # Upstream QEMU (and so the distro package) has no esp32 machine.
            click.echo(
                f"Install Espressif's QEMU: idf_tools.py install qemu-{arch}. Looked on "
                f"PATH and in {os.path.join(_espressif_tools_dir(), 'tools')}. "
                "Or pass --dry-run.",
                err=True,
            )
        else:
            click.echo(
                f"Install: sudo apt install qemu-system-{arch}, or pass --dry-run.", err=True
            )
        sys.exit(2)

    try:
        result = subprocess.run(cmd, timeout=timeout, capture_output=True, text=True)
    except subprocess.TimeoutExpired as exc:
        stdout, stderr = _partial_output(exc)
        with open(log_file, "w", encoding="utf-8") as f:
            f.write(f"TIMEOUT after {timeout}s: {' '.join(cmd)}\n")
            f.write(stdout)
            f.write(stderr)
        click.echo(stdout + stderr, nl=False)
        click.echo("Log: " + log_file)
        if expect and expect in stdout + stderr:
            click.echo(f'PASSED (guest printed "{expect}"; stopped after {timeout}s)')
            return
        if expect:
            click.echo(f'Expected text not printed: "{expect}"', err=True)
        click.echo(f"TIMEOUT after {timeout}s — qemu did not exit.", err=True)
        sys.exit(1)
    with open(log_file, "w", encoding="utf-8") as f:
        f.write("=== QEMU Log ===\n")
        f.write("Command: " + " ".join(cmd) + "\n\n")
        f.write(result.stdout or "")
        f.write(result.stderr or "")
    click.echo("Log: " + log_file)
    if (
        result.returncode == 0
        and expect
        and expect not in (result.stdout or "") + (result.stderr or "")
    ):
        click.echo(f'FAILED (qemu exited without printing "{expect}")', err=True)
        sys.exit(1)
    if result.returncode == 0:
        click.echo("PASSED")
    else:
        click.echo("FAILED (qemu exit %d)" % result.returncode, err=True)
        sys.exit(1)


def _run_eosim(p, platform, headless, timeout, log_file, firmware=None):
    """Run using the EoSim native engine."""
    from eosim.engine.native import VirtualMachine

    arch = p.get("arch", "arm")
    memory = p.get("runtime", {}).get("memory_mb", 128)
    click.echo("EoSim native engine: %s (%s, %dMB)" % (platform, arch, memory))
    vm = VirtualMachine(name=platform, arch=arch, ram_mb=min(memory, 64))

    if firmware:
        if not vm.load_firmware(firmware):
            click.echo("Could not load firmware: %s" % firmware, err=True)
            sys.exit(1)
        click.echo("Firmware: %s (%d bytes)" % (firmware, os.path.getsize(firmware)))

    result = vm.run(max_cycles=10000, timeout_s=float(timeout))

    with open(log_file, "w", encoding="utf-8") as f:
        f.write("=== EoSim Native Log ===\n")
        f.write("Platform: %s\nArch: %s\n" % (platform, arch))
        f.write("Firmware: %s\n\n" % (firmware or "(none)"))
        f.write(result.get("boot_log", ""))
    click.echo("Log: " + log_file)

    reason = result.get("reason", "unknown")
    if result.get("success"):
        click.echo("PASSED (%d cycles, %s)" % (result.get("cycles", 0), reason))
        return
    if reason == "no-firmware":
        # Previously this path printed "PASSED (10000 cycles)" after stepping
        # over zeroed memory with no image loaded. It is not a pass.
        click.echo("NO FIRMWARE - nothing was executed. Pass --firmware <image>.", err=True)
        sys.exit(2)
    click.echo("FAILED (%s after %d cycles)" % (reason, result.get("cycles", 0)), err=True)
    sys.exit(1)


JUNIT_REPORT = os.path.join("out", "reports", "junit.xml")


def _write_check_junit(platform, results, path=JUNIT_REPORT):
    """Write one JUnit <testsuite> for PLATFORM, one <testcase> per check result.

    Built with ElementTree rather than eosim.artifacts.generate_junit(): that
    helper models one test case per platform run, with a fixed failure text, and
    interpolates names into attributes unescaped (#133), while check names such
    as "timeout <= 30s" contain characters that must be escaped.
    """
    import xml.etree.ElementTree as ET

    failures = sum(1 for r in results if not r.passed)
    suite = ET.Element("testsuite", name=platform, tests=str(len(results)), failures=str(failures))
    for r in results:
        case = ET.SubElement(suite, "testcase", classname=platform, name=r.name)
        if not r.passed:
            ET.SubElement(case, "failure", message=r.message)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    ET.ElementTree(suite).write(path, encoding="utf-8", xml_declaration=True)
    return path


@cli.command()
@click.argument("platform")
@click.option("--timeout", default=60, help="Boot timeout")
@click.option("--junit/--no-junit", default=False, help="Write JUnit XML to " + JUNIT_REPORT)
def test(platform, timeout, junit):
    """Run validation tests for a platform."""
    cfg_path, p = _find_platform(platform)
    if not p:
        click.echo("Platform not found: " + platform, err=True)
        sys.exit(1)
    test_cfg = cfg_path.parent / "tests.yml" if cfg_path else None
    checks = []
    if test_cfg and test_cfg.exists():
        with open(test_cfg, encoding="utf-8") as f:
            t = yaml.safe_load(f)
        checks = t.get("checks", [])
    click.echo("EoSim test: %s (%d checks)" % (platform, len(checks)))
    for c in checks:
        ctype = c.get("type", "")
        click.echo("  [CHECK] {}: {}".format(ctype, c.get("value", c.get("seconds", ""))))
    if not checks:
        click.echo("Result: 0/0 passed")
        if junit:
            click.echo("JUnit XML: " + _write_check_junit(platform, []))
        return

    # Previously every listed check was counted as passed without the
    # simulation ever running. Run the platform's engine and evaluate each
    # check against the real result.
    from eosim.core.platform import Platform
    from eosim.engine.backend import get_engine
    from eosim.tests.runner import run_checks

    plat = Platform.from_yaml(str(cfg_path))
    sim_result = get_engine(plat).run(plat, timeout=timeout)
    results = run_checks(sim_result, checks)
    passed = 0
    for r in results:
        click.echo("  [{}] {}: {}".format("PASS" if r.passed else "FAIL", r.name, r.message))
        passed += r.passed
    click.echo("Result: %d/%d passed" % (passed, len(results)))
    if junit:
        click.echo("JUnit XML: " + _write_check_junit(platform, results))
    if passed != len(results):
        sys.exit(1)


@cli.command()
@click.argument("platform_config", required=False, type=click.Path())
@click.option("--all", "validate_all", is_flag=True, help="Validate all platform configs")
def validate(platform_config, validate_all):
    """Validate a platform configuration file."""
    from eosim.core.schema import validate_platform

    if validate_all:
        passed = 0
        failed = 0
        for sub in sorted(PLATFORMS_DIR.iterdir()):
            cfg = sub / "platform.yml"
            if not cfg.exists() or sub.name == "templates":
                continue
            with open(cfg, encoding="utf-8") as f:
                p = yaml.safe_load(f)
            errors = validate_platform(p)
            if errors:
                failed += 1
                click.echo(f"FAILED: {sub.name}")
                for e in errors:
                    click.echo("  ERROR: " + e)
            else:
                passed += 1
        click.echo("Validated: %d passed, %d failed" % (passed, failed))
        if failed > 0:
            sys.exit(1)
        return

    if not platform_config:
        click.echo("Error: provide a platform config file or use --all", err=True)
        sys.exit(1)

    if not os.path.exists(platform_config):
        click.echo("File not found: " + platform_config, err=True)
        sys.exit(1)

    with open(platform_config, encoding="utf-8") as f:
        p = yaml.safe_load(f)
    errors = validate_platform(p)
    if errors:
        for e in errors:
            click.echo("ERROR: " + e)
        sys.exit(1)
    click.echo("Valid: " + platform_config)


@cli.command("simulate")
@click.option("--platform", required=True, help="Platform to simulate")
@click.option("--duration", default=60, help="Simulation duration in seconds")
@click.option("--headless/--interactive", default=True, help="Run headless (default)")
@click.option("--nested-install", is_flag=True, help="Test EoSim install inside guest")
def simulate(platform, duration, headless, nested_install):
    """Run a simulation for the specified platform (alias for 'run')."""
    cfg_path, p = _find_platform(platform)
    if not p:
        click.echo("Platform not found: " + platform, err=True)
        sys.exit(1)

    engine = p.get("engine", "renode")
    arch = p.get("arch", "unknown")
    click.echo(f"EoSim: simulating {platform} ({arch}) via {engine}")

    log_dir = "out/logs"
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, platform + ".log")

    if engine == "renode":
        _run_renode(p, platform, headless, duration, log_file)
    elif engine == "qemu":
        _run_qemu(p, platform, headless, duration, log_file)
    elif engine == "eosim":
        _run_eosim(p, platform, headless, duration, log_file)
    else:
        click.echo("Unknown engine: " + engine, err=True)
        sys.exit(1)

    if nested_install:
        click.echo(f"Nested install test: simulated for {platform}")


@cli.command("list-platforms")
def list_platforms_alias():
    """List available simulation platforms (alias)."""
    reg = _load_registry()
    platforms = reg.all()
    click.echo("Available platforms (%d):\n" % len(platforms))
    _print_platforms(platforms)


@cli.command()
@click.argument("platform")
@click.option("--output", default="out/artifacts", help="Output directory")
def artifact(platform, output):
    """Export simulation artifacts."""
    os.makedirs(output, exist_ok=True)
    manifest = {
        "platform": platform,
        "version": __version__,
        "artifacts": ["logs", "traces", "reports"],
    }
    manifest_path = os.path.join(output, platform + "-manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    click.echo("Artifacts exported to: " + output)


@cli.command()
def doctor():
    """Check EoSim environment health."""
    from eosim.core.host import HostEnvironment

    env = HostEnvironment.detect()

    click.echo("EoSim Doctor\n")
    click.echo("Host Environment:")
    info = env.platform_info()
    for key, val in info.items():
        click.echo("  %-20s %s" % (key, val))
    click.echo()

    click.echo("Simulation Engines:")
    checks = [
        ("EoSim native", "built-in", False),
        ("EoSim (x86_64)", "available", False),
        ("EoSim (aarch64)", "available", False),
        ("EoSim (arm)", "available", False),
        ("EoSim (riscv64)", "available", False),
        ("Renode", env.resolve_renode(), False),
    ]
    for name, path, required in checks:
        if path:
            click.echo("  %-20s OK (%s)" % (name, path))
        else:
            status = "MISSING" if required else "not found (optional)"
            click.echo("  %-20s %s" % (name, status))

    click.echo("\nPython Packages:")
    # (distribution name shown to the user, module it installs). They differ
    # for PyYAML: importing "pyyaml" always fails, so the line always said
    # MISSING (#139).
    for pkg, module in [("click", "click"), ("pyyaml", "yaml"), ("pytest", "pytest")]:
        try:
            __import__(module)
            click.echo("  %-20s installed" % pkg)
        except ImportError:
            click.echo("  %-20s MISSING" % pkg)

    click.echo("\nPlatform Registry:")
    reg = _load_registry()
    click.echo("  %-20s %d" % ("Total platforms", reg.count()))
    click.echo("  %-20s %s" % ("Vendors", ", ".join(reg.vendors()) or "none"))
    click.echo("  %-20s %s" % ("Architectures", ", ".join(reg.arches()) or "none"))


# --- Domain subcommands ---


@cli.group()
def domain():
    """Simulation domain categories and profiles."""
    pass


@domain.command("list")
def domain_list():
    """List all simulation domain categories."""
    from eosim.core.domains import DOMAIN_CATALOG

    click.echo("Simulation Domains (%d):\n" % len(DOMAIN_CATALOG))
    for name, profile in sorted(DOMAIN_CATALOG.items()):
        click.echo("  %-15s %s" % (name, profile.display_name))
        click.echo("  %-15s %s" % ("", profile.description))
        click.echo()


@domain.command("info")
@click.argument("name")
def domain_info(name):
    """Show detailed domain profile."""
    from eosim.core.domains import get_domain

    d = get_domain(name)
    if not d:
        click.echo(f"Unknown domain: {name}", err=True)
        sys.exit(1)
    click.echo(f"Domain: {d.display_name}")
    click.echo(f"Description: {d.description}")
    if d.safety_levels:
        click.echo("Safety Levels: {}".format(", ".join(d.safety_levels)))
    click.echo("Standards: {}".format(", ".join(d.standards)))
    click.echo("Typical Arches: {}".format(", ".join(d.typical_arches)))
    click.echo("Typical Classes: {}".format(", ".join(d.typical_classes)))
    if d.test_scenarios:
        click.echo("Test Scenarios: {}".format(", ".join(d.test_scenarios)))


# --- Modeling subcommands ---


@cli.group()
def modeling():
    """Simulation modeling methods and parameters."""
    pass


@modeling.command("list")
def modeling_list():
    """List all modeling methods."""
    from eosim.core.modeling import MODELING_CATALOG

    click.echo("Modeling Methods (%d):\n" % len(MODELING_CATALOG))
    for name, method in sorted(MODELING_CATALOG.items()):
        engines = ", ".join(method.engine_support)
        click.echo("  %-20s %s (engines: %s)" % (name, method.display_name, engines))


@modeling.command("info")
@click.argument("name")
def modeling_info(name):
    """Show detailed modeling method info."""
    from eosim.core.modeling import get_modeling

    m = get_modeling(name)
    if not m:
        click.echo(f"Unknown modeling method: {name}", err=True)
        sys.exit(1)
    click.echo(f"Method: {m.display_name}")
    click.echo(f"Description: {m.description}")
    click.echo("Supported Engines: {}".format(", ".join(m.engine_support)))
    click.echo("Use Cases: {}".format(", ".join(m.use_cases)))
    if m.parameters:
        click.echo("Parameters:")
        for pname, ptype in m.parameters.items():
            click.echo("  %-20s %s" % (pname, ptype))


# --- EoS integration subcommands ---


@cli.group()
def eos():
    """EoS integration — build, test, and validate EoS through EoSim."""
    pass


@eos.command("find")
def eos_find():
    """Find EoS source code on this system."""
    from eosim.integrations.eos_runner import find_eos_source

    src = find_eos_source()
    if src:
        click.echo("EoS source found: " + src)
    else:
        click.echo("EoS source not found. Set EOS_SOURCE env var or clone to ./eos")


@eos.command("build")
@click.option("--source", default=None, help="EoS source directory")
def eos_build(source):
    """Build EoS from source."""
    from eosim.integrations.eos_runner import build_eos, find_eos_source

    src = source or find_eos_source()
    if not src:
        click.echo("EoS source not found", err=True)
        sys.exit(1)
    click.echo("Building EoS from: " + src)
    ok, log = build_eos(src)
    if ok:
        click.echo("BUILD: PASSED")
    else:
        click.echo("BUILD: FAILED")
        click.echo(log[-500:] if len(log) > 500 else log)
        sys.exit(1)


@eos.command("test")
@click.option("--source", default=None, help="EoS source directory")
@click.option("--verbose", "-v", is_flag=True, help="Show test output")
def eos_test(source, verbose):
    """Build and run all EoS unit tests."""
    from eosim.integrations.eos_runner import find_eos_source, run_eos_tests

    src = source or find_eos_source()
    if not src:
        click.echo("EoS source not found", err=True)
        sys.exit(1)
    click.echo("EoSim: Building and testing EoS from: " + src)
    click.echo("")
    suite = run_eos_tests(src)
    click.echo(suite.summary())
    if verbose:
        for r in suite.results:
            if r.output and not r.passed:
                click.echo(f"\n--- {r.name} ---")
                click.echo(r.output[-300:])
    if suite.failed > 0:
        sys.exit(1)


@eos.command("test-suite")
@click.option("--source", default=None, help="eApps source directory")
def eos_test_suite(source):
    """Run eApps Python tests."""
    from eosim.integrations.eos_runner import run_eosuite_tests

    candidates = [
        source,
        os.path.join(os.getcwd(), "..", "eApps"),
        os.path.expanduser("~/EoS/eApps"),
        "C:/Users/spatchava/EoS/eApps",
        "/mnt/c/Users/spatchava/EoS/eApps",
    ]
    src = None
    for c in candidates:
        if c and os.path.isdir(c) and os.path.exists(os.path.join(c, "tests")):
            src = c
            break
    if not src:
        click.echo("eApps source not found", err=True)
        sys.exit(1)
    click.echo("EoSim: Testing eApps from: " + src)
    suite = run_eosuite_tests(src)
    click.echo(suite.summary())
    if suite.failed > 0:
        for r in suite.results:
            if r.output and not r.passed:
                click.echo(f"\n--- {r.name} ---")
                click.echo(r.output[-300:])
        sys.exit(1)


@cli.command("ecosystem")
@click.option("--workspace", default=None, help="EoS workspace root")
@click.option("--simulate/--no-simulate", default=True, help="Run simulations")
@click.option(
    "--only",
    multiple=True,
    help="Test only these repos (repeatable, e.g. --only eos --only ebuild)",
)
@click.option(
    "--list",
    "list_only",
    is_flag=True,
    help="List the repos that would be tested, and how, then exit",
)
def ecosystem(workspace, simulate, only, list_only):
    """Test ALL EoS repos — build, test, simulate, validate."""
    from eosim.integrations.ecosystem import detect_kind, find_repos, run_ecosystem_tests

    click.echo("EoSim Ecosystem Validation")
    click.echo("")
    repos = find_repos(workspace)
    if not repos:
        click.echo("No EoS repos found. Set --workspace or EOS_WORKSPACE env var.", err=True)
        sys.exit(1)

    if only:
        unknown = sorted(set(only) - set(repos))
        if unknown:
            click.echo("Not in the workspace: %s" % ", ".join(unknown), err=True)
            click.echo("Available: %s" % ", ".join(sorted(repos)), err=True)
            sys.exit(1)
        repos = {k: v for k, v in repos.items() if k in only}

    click.echo("Found %d repo(s):" % len(repos))
    for name in sorted(repos):
        click.echo("    %-28s %s" % (name, detect_kind(repos[name])))
    click.echo("")
    if list_only:
        return

    report = run_ecosystem_tests(workspace, simulate=simulate, only=list(only) or None)
    click.echo(report.summary())
    if report.repos_failed > 0:
        sys.exit(1)


@cli.command()
@click.argument("platform", required=False)
def gui(platform):
    """Launch the EoSim simulation UI.

    PLATFORM optionally pre-selects the product built for that platform
    (e.g. `eosim gui stm32f4`); without it the UI opens unselected.
    """
    if platform:
        cfg_path, data = _find_platform(platform)
        if not data:
            click.echo("Platform not found: " + platform, err=True)
            sys.exit(1)

    import tkinter as tk

    from eosim.gui.tk_app import TkSimulatorApp

    root = tk.Tk()
    root.title("EoSim — Embedded Simulator")
    root.geometry("1200x750")
    root.minsize(900, 600)

    app = TkSimulatorApp(root, platform=platform)
    app.pack(fill=tk.BOTH, expand=True)

    root.protocol("WM_DELETE_WINDOW", lambda: (app.on_close(), root.destroy()))
    root.mainloop()


# --- HIL subcommands ---


@cli.group()
def hil():
    """Hardware-in-the-loop — connect to real development boards."""
    pass


@hil.command("detect")
def hil_detect():
    """Detect connected debug probes and serial ports."""
    from eosim.integrations.openocd import OpenOCDManager
    from eosim.integrations.serial_bridge import SerialBridge

    click.echo("EoSim HIL — Device Detection\n")

    openocd = OpenOCDManager.find_openocd()
    if openocd:
        click.echo(f"OpenOCD: {openocd}")
    else:
        click.echo("OpenOCD: NOT FOUND (install from https://openocd.org/)")

    click.echo("\nSerial Ports:")
    if SerialBridge.available():
        ports = SerialBridge.list_ports()
        if ports:
            for p in ports:
                click.echo("  %-15s %s" % (p["device"], p["description"]))
        else:
            click.echo("  (none found)")

        boards = SerialBridge.detect_dev_boards()
        if boards:
            click.echo("\nDetected Dev Boards:")
            for b in boards:
                click.echo("  %-15s %s" % (b["device"], b["board"]))
    else:
        click.echo("  pyserial not installed — run: pip install pyserial")


@hil.command("connect")
@click.option("--adapter", default="stlink", help="Debug adapter (stlink, jlink, cmsis-dap)")
@click.option("--target", default="stm32f4", help="Target MCU (stm32f4, nrf52, etc.)")
@click.option("--serial", "serial_port", default="", help="Serial port (COM3, /dev/ttyUSB0)")
@click.option("--baudrate", default=115200, help="Serial baud rate")
@click.option("--gdb-port", default=3333, help="GDB port")
def hil_connect(adapter, target, serial_port, baudrate, gdb_port):
    """Connect to a real development board via OpenOCD."""
    from eosim.integrations.hil_session import HILSession

    click.echo(f"EoSim HIL — Connecting to {target} via {adapter}")
    session = HILSession()
    try:
        session.start(
            adapter=adapter,
            target=target,
            serial_port=serial_port,
            baudrate=baudrate,
            gdb_port=gdb_port,
        )
        click.echo("Connected! GDB on port %d" % gdb_port)
        if serial_port:
            click.echo("Serial bridge: %s @ %d baud" % (serial_port, baudrate))

        state = session.get_state()
        click.echo("\nSession state:")
        for k, v in state.items():
            click.echo("  %-20s %s" % (k, v))

        click.echo("\nPress Ctrl+C to disconnect...")
        try:
            import time

            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
    except Exception as e:
        click.echo(f"Connection failed: {e}", err=True)
        sys.exit(1)
    finally:
        session.stop()
        click.echo("Disconnected.")


@hil.command("flash")
@click.argument("firmware", type=click.Path(exists=True))
@click.option("--adapter", default="stlink", help="Debug adapter")
@click.option("--target", default="stm32f4", help="Target MCU")
def hil_flash(firmware, adapter, target):
    """Flash firmware to a real target via OpenOCD."""
    from eosim.integrations.openocd import OpenOCDManager

    click.echo(f"EoSim HIL — Flashing {firmware} to {target} via {adapter}")
    mgr = OpenOCDManager()
    try:
        ok = mgr.flash(firmware, adapter=adapter, target=target)
        if ok:
            click.echo("Flash: PASSED")
        else:
            click.echo("Flash: FAILED")
            sys.exit(1)
    except Exception as e:
        click.echo(f"Flash error: {e}", err=True)
        sys.exit(1)


@hil.command("monitor")
@click.option("--adapter", default="stlink", help="Debug adapter")
@click.option("--target", default="stm32f4", help="Target MCU")
@click.option("--gdb-port", default=3333, help="GDB port")
def hil_monitor(adapter, target, gdb_port):
    """Live register/memory monitoring (text mode)."""
    from eosim.integrations.hil_session import HILSession

    click.echo(f"EoSim HIL Monitor — {target} via {adapter} (Ctrl+C to quit)\n")
    session = HILSession()
    try:
        session.start(adapter=adapter, target=target, gdb_port=gdb_port)
        session.halt()
        import time

        while True:
            regs = session.read_registers()
            if regs:
                click.echo("\033[2J\033[H")
                click.echo(f"=== {target} Registers ===")
                for name, val in sorted(regs.items()):
                    click.echo("  %-6s 0x%08X" % (name, val))
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        session.stop()


# --- Bridge subcommands (external tool integrations) ---


@cli.group()
def bridge():
    """External tool bridges — X-Plane, Gazebo, OpenFOAM."""
    pass


@bridge.command("status")
def bridge_status():
    """Show status of all external tool bridges."""
    from eosim.engine.backend import (
        AirSimEngine,
        CARLAEngine,
        GazeboEngine,
        OpenFOAMEngine,
        ROS2Engine,
        XPlaneEngine,
    )

    click.echo("EoSim Bridge Status\n")
    click.echo(
        "  %-15s %s" % ("X-Plane", "available" if XPlaneEngine.available() else "not connected")
    )
    click.echo(
        "  %-15s %s" % ("Gazebo", "available" if GazeboEngine.available() else "not installed")
    )
    click.echo(
        "  %-15s %s" % ("OpenFOAM", "available" if OpenFOAMEngine.available() else "not installed")
    )
    click.echo(
        "  %-15s %s" % ("CARLA", "available" if CARLAEngine.available() else "not connected")
    )
    click.echo(
        "  %-15s %s" % ("AirSim", "available" if AirSimEngine.available() else "not connected")
    )
    click.echo("  %-15s %s" % ("ROS 2", "available" if ROS2Engine.available() else "not installed"))


@bridge.group("xplane")
def bridge_xplane():
    """X-Plane flight simulator bridge."""
    pass


@bridge_xplane.command("connect")
@click.option("--host", default="127.0.0.1", help="X-Plane host")
@click.option("--port", default=49000, help="X-Plane UDP port")
def xplane_connect(host, port):
    """Connect to X-Plane simulator."""
    from eosim.integrations.xplane import XPlaneConnection

    click.echo("Connecting to X-Plane at %s:%d..." % (host, port))
    conn = XPlaneConnection(host=host, port=port)
    if conn.connect():
        click.echo("Connected to X-Plane")
        status = conn.get_status()
        for k, v in status.items():
            click.echo("  %-20s %s" % (k, v))
        conn.disconnect()
    else:
        click.echo("Failed to connect to X-Plane", err=True)
        sys.exit(1)


@bridge.group("gazebo")
def bridge_gazebo():
    """Gazebo simulation bridge."""
    pass


@bridge_gazebo.command("connect")
@click.option("--host", default="127.0.0.1", help="Gazebo host")
@click.option("--port", default=11345, help="Gazebo port")
def gazebo_connect(host, port):
    """Connect to Gazebo simulator."""
    from eosim.integrations.gazebo import GazeboConnection

    click.echo("Connecting to Gazebo at %s:%d..." % (host, port))
    conn = GazeboConnection(host=host, port=port)
    if conn.connect():
        click.echo("Connected to Gazebo")
        status = conn.get_status()
        for k, v in status.items():
            click.echo("  %-20s %s" % (k, v))
        conn.disconnect()
    else:
        click.echo("Failed to connect to Gazebo", err=True)
        sys.exit(1)


@bridge.group("openfoam")
def bridge_openfoam():
    """OpenFOAM CFD solver bridge."""
    pass


@bridge_openfoam.command("run")
@click.option("--case-dir", required=True, help="OpenFOAM case directory")
@click.option("--solver", default="simpleFoam", help="Solver name")
def openfoam_run(case_dir, solver):
    """Run an OpenFOAM simulation."""
    from eosim.integrations.openfoam import OpenFOAMRunner

    click.echo(f"Running OpenFOAM solver '{solver}' on case: {case_dir}")
    runner = OpenFOAMRunner(case_dir=case_dir)
    runner.set_solver(solver)
    result = runner.run()
    if result["success"]:
        click.echo("Solver completed successfully")
        if result.get("converged"):
            click.echo("Solution converged")
    else:
        click.echo("Solver failed")
        click.echo(result.get("log", "")[-500:])
        sys.exit(1)


if __name__ == "__main__":
    cli()


# --- API Server command ---


@cli.command("api")
@click.option("--host", default="0.0.0.0", help="API server host")
@click.option("--port", default=8080, help="API server port")
def api_server(host, port):
    """Start the EoSim REST API server."""
    click.echo(f"EoSim API Server starting on {host}:{port}")
    click.echo("Swagger UI: http://%s:%d/docs" % (host if host != "0.0.0.0" else "localhost", port))
    from eosim.api.server import EoSimAPIServer

    server = EoSimAPIServer(host=host, port=port)
    server.run()


# --- Simulators command ---


@cli.group("simulator")
def simulator_group():
    """Simulator management — list types, products, scenarios."""
    pass


@simulator_group.command("list")
def simulator_list():
    """List all available simulator types."""
    from eosim.engine.native.simulators import SimulatorFactory

    sims = SimulatorFactory.list_simulators()
    click.echo("Available Simulators (%d):\n" % len(sims))
    for s in sims:
        click.echo("  " + s)


@simulator_group.command("products")
def simulator_products():
    """List all product templates."""
    from eosim.gui.product_templates import PRODUCT_CATALOG

    click.echo("Product Templates (%d):\n" % len(PRODUCT_CATALOG))
    click.echo("  %-25s %-25s %-15s %s" % ("NAME", "DISPLAY", "DOMAIN", "SIMULATOR"))
    click.echo("  " + "-" * 90)
    for name, t in sorted(PRODUCT_CATALOG.items()):
        click.echo("  %-25s %-25s %-15s %s" % (name, t.display_name, t.domain, t.simulator_class))


@simulator_group.command("run")
@click.argument("product_type")
@click.option("--ticks", default=100, help="Number of simulation ticks")
@click.option("--scenario", default="", help="Load a named scenario")
def simulator_run(product_type, ticks, scenario):
    """Run a product simulator interactively."""
    from eosim.engine.native.simulators import SIMULATOR_MAP, SimulatorFactory

    if product_type not in SIMULATOR_MAP:
        click.echo(f"Unknown product type: {product_type}", err=True)
        click.echo("Available: " + ", ".join(sorted(SIMULATOR_MAP.keys())[:20]) + " ...")
        sys.exit(1)

    class VM:
        peripherals = {}

        def add_peripheral(self, name, dev):
            self.peripherals[name] = dev

    vm = VM()
    sim = SimulatorFactory.create(product_type, vm)
    click.echo(f"Simulator: {sim.DISPLAY_NAME} ({sim.PRODUCT_TYPE})")
    click.echo(f"Peripherals: {len(vm.peripherals)}")

    if scenario:
        sim.load_scenario(scenario)
        click.echo(f"Scenario: {scenario}")

    click.echo(f"Running {ticks} ticks...\n")
    for i in range(ticks):
        sim.tick()
        if (i + 1) % (ticks // 5 or 1) == 0:
            click.echo(f"  Tick {i + 1}: {sim.get_status_text()}")

    click.echo("\nFinal state:")
    for k, v in sim.get_state().items():
        if k != "scenario":
            click.echo(f"  {k}: {v}")
