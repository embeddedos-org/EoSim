# SPDX-License-Identifier: MIT
"""Unit tests for CLI commands using Click's CliRunner."""
import csv
import io
from types import SimpleNamespace
from unittest.mock import patch, MagicMock
from click.testing import CliRunner


class TestCLIList:
    def test_list_runs(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['list'])
        assert result.exit_code == 0
        assert 'Available platforms' in result.output

    def test_list_json(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['list', '--format', 'json'])
        assert result.exit_code == 0
        assert '[' in result.output  # JSON array

    def test_list_csv(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['list', '--format', 'csv'])
        assert result.exit_code == 0
        assert 'name,arch,engine' in result.output

    def test_list_filter_domain(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['list', '--domain', 'automotive'])
        assert result.exit_code == 0

    def test_list_filter_arch(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['list', '--arch', 'arm64'])
        assert result.exit_code == 0

    def test_list_group_by(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['list', '--group-by', 'arch'])
        assert result.exit_code == 0


class TestCLISearch:
    def test_search_found(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['search', 'stm32'])
        assert result.exit_code == 0
        assert 'stm32' in result.output.lower()

    def test_search_not_found(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['search', 'zzzznonexistent'])
        assert result.exit_code == 0
        assert 'No platforms' in result.output


class TestCLIStats:
    def test_stats(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['stats'])
        assert result.exit_code == 0
        assert 'Platform Statistics' in result.output


class TestCLIInfo:
    def test_info_existing(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['info', 'esp32'])
        assert result.exit_code == 0
        assert 'esp32' in result.output.lower()

    def test_info_missing(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['info', 'nonexistent_platform_xyz'])
        assert result.exit_code != 0


class TestCLIValidate:
    def test_validate_all(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['validate', '--all'])
        assert result.exit_code == 0
        assert 'Validated' in result.output
        assert 'passed' in result.output

    def test_validate_no_arg(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['validate'])
        assert result.exit_code != 0

    def test_validate_missing_file(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['validate', '/nonexistent/file.yml'])
        assert result.exit_code != 0


class TestCLIDoctor:
    def test_doctor(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['doctor'])
        assert result.exit_code == 0
        assert 'EoSim Doctor' in result.output
        assert 'Platform Registry' in result.output

    @staticmethod
    def _package_line(output, name):
        lines = [ln.split() for ln in output.splitlines()]
        found = [ln for ln in lines if ln and ln[0] == name]
        assert len(found) == 1, output
        return found[0][1]

    def test_doctor_reports_installed_pyyaml_as_installed(self):
        """PyYAML's module is `yaml`; doctor imported `pyyaml` and always
        said MISSING (#139)."""
        import yaml  # noqa: F401  (the precondition of this test)

        from eosim.cli.main import cli
        result = CliRunner().invoke(cli, ['doctor'])
        assert result.exit_code == 0
        assert self._package_line(result.output, 'pyyaml') == 'installed'

    def test_doctor_reports_a_package_that_cannot_be_imported(self, monkeypatch):
        """The check must be able to say MISSING: hide pytest's module from
        the import system and expect its line, and only its line, to change.

        pytest is the row that can be missing in a real install (it is a dev
        extra). PyYAML cannot: eosim/cli/main.py imports yaml at module
        level, so without it the command never reaches doctor."""
        import builtins
        real_import = builtins.__import__

        def fake_import(name, *args, **kwargs):
            if name == 'pytest':
                raise ImportError(name)
            return real_import(name, *args, **kwargs)

        from eosim.cli.main import cli
        with monkeypatch.context() as patch:
            patch.setattr(builtins, '__import__', fake_import)
            result = CliRunner().invoke(cli, ['doctor'])
        assert result.exit_code == 0
        assert self._package_line(result.output, 'pytest') == 'MISSING'
        assert self._package_line(result.output, 'click') == 'installed'
        assert self._package_line(result.output, 'pyyaml') == 'installed'

    @staticmethod
    def _engine_rows(output):
        import re

        section = output.split("Simulation Engines:")[1].split("\n\n")[0]
        rows = [re.split(r"\s{2,}", ln.strip(), maxsplit=1) for ln in section.splitlines()]
        return {row[0]: row[1] for row in rows if len(row) == 2}

    def test_doctor_probes_each_qemu_binary(self, tmp_path, monkeypatch):
        """The architecture rows were the constant "available", so a machine
        with no qemu-system-aarch64 read OK and `eosim run` then said QEMU was
        not installed (#142). Only the binary on PATH may read OK."""
        import os
        import stat

        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        qemu = bin_dir / "qemu-system-aarch64"
        qemu.write_text("#!/bin/sh\n")
        qemu.chmod(qemu.stat().st_mode | stat.S_IXUSR)
        monkeypatch.setenv("PATH", str(bin_dir))
        monkeypatch.setenv("IDF_TOOLS_PATH", str(tmp_path / "no-espressif"))

        from eosim.cli.main import cli
        result = CliRunner().invoke(cli, ['doctor'])
        assert result.exit_code == 0
        rows = self._engine_rows(result.output)
        assert rows["QEMU (aarch64)"] == "OK (%s)" % os.path.join(str(bin_dir), "qemu-system-aarch64")
        for arch in ("x86_64", "arm", "riscv64"):
            assert rows["QEMU (%s)" % arch] == "not found (optional)", result.output
        assert rows["EoSim native"] == "OK (built-in)"


class TestCLIDomain:
    def test_domain_list(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['domain', 'list'])
        assert result.exit_code == 0
        assert 'Simulation Domains' in result.output
        assert 'automotive' in result.output.lower()

    def test_domain_info(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['domain', 'info', 'automotive'])
        assert result.exit_code == 0
        assert 'ISO 26262' in result.output

    def test_domain_info_missing(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['domain', 'info', 'nonexistent'])
        assert result.exit_code != 0


class TestCLIModeling:
    def test_modeling_list(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['modeling', 'list'])
        assert result.exit_code == 0
        assert 'Modeling Methods' in result.output

    def test_modeling_info(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['modeling', 'info', 'deterministic'])
        assert result.exit_code == 0
        assert 'Deterministic' in result.output

    def test_modeling_info_missing(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['modeling', 'info', 'nonexistent'])
        assert result.exit_code != 0


class TestCLIBridge:
    def test_bridge_status(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['bridge', 'status'])
        assert result.exit_code == 0
        assert 'Bridge Status' in result.output


class TestCLISimulator:
    def test_simulator_list(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['simulator', 'list'])
        assert result.exit_code == 0
        assert 'Available Simulators' in result.output

    def test_simulator_products(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['simulator', 'products'])
        assert result.exit_code == 0
        assert 'Product Templates' in result.output

    def test_simulator_run(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['simulator', 'run', 'vehicle', '--ticks', '10'])
        assert result.exit_code == 0
        assert 'Tick' in result.output

    def test_simulator_run_with_scenario(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['simulator', 'run', 'vehicle', '--ticks', '10', '--scenario', 'highway_cruise'])
        assert result.exit_code == 0
        assert 'highway_cruise' in result.output

    def test_simulator_run_unknown(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['simulator', 'run', 'nonexistent_xyz'])
        assert result.exit_code != 0


class TestCLIVersion:
    def test_version(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['--version'])
        assert result.exit_code == 0
        # Pinned to the package version rather than a literal: the CLI hardcoded
        # 2.0.0 while pyproject/eosim.__version__ said 3.0.1.
        from eosim import __version__
        assert __version__ in result.output


class TestCLIRun:
    def test_run_eosim_engine_without_firmware_exits_2(self, tmp_path):
        """`eosim run <platform>` with no image executes nothing.

        This asserted exit_code == 0, which is why `eosim run stm32f4` printed
        "PASSED (10000 cycles)" while stepping over zeroed memory.
        """
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['run', 'esp32', '--timeout', '5',
                                      '--log-dir', str(tmp_path)])
        assert result.exit_code == 2
        assert 'NO FIRMWARE' in result.output

    def test_run_eosim_engine_with_firmware(self, tmp_path):
        """The same command with --firmware runs the image to its halt."""
        import struct

        from eosim.cli.main import cli
        img = tmp_path / 'fw.bin'
        img.write_bytes(b''.join(struct.pack('<I', w)
                                 for w in (0xE3A00001, 0xE7FFDEFE)))
        runner = CliRunner()
        result = runner.invoke(cli, ['run', 'esp32', '--timeout', '5',
                                      '--log-dir', str(tmp_path),
                                      '--firmware', str(img)])
        assert result.exit_code == 0
        assert 'PASSED' in result.output

    def test_run_missing_platform(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['run', 'nonexistent_xyz'])
        assert result.exit_code != 0


class TestCLITest:
    def test_test_command(self):
        # `eosim test` now runs the engine and evaluates the checks, so give it
        # a simulation result that satisfies esp32's boot_success/timeout checks.
        from eosim.cli.main import cli
        from eosim.engine.backend import SimResult
        engine = MagicMock()
        engine.run.return_value = SimResult(success=True, boot_detected=True, duration_s=1.0)
        runner = CliRunner()
        with patch('eosim.engine.backend.get_engine', return_value=engine):
            result = runner.invoke(cli, ['test', 'esp32'])
        assert result.exit_code == 0
        assert 'EoSim test' in result.output
        assert 'Result: 2/2 passed' in result.output

    def test_test_missing(self):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['test', 'nonexistent_xyz'])
        assert result.exit_code != 0


class TestCLIArtifact:
    def test_artifact(self, tmp_path):
        from eosim.cli.main import cli
        runner = CliRunner()
        result = runner.invoke(cli, ['artifact', 'esp32', '--output', str(tmp_path)])
        assert result.exit_code == 0
        assert 'Artifacts exported' in result.output


class TestCLIListCSVQuoting:
    """Regression tests for the CSV platform listing (#129).

    The listing used to build rows by joining fields with commas, so a field
    containing a comma, a quote or a newline broke the row structure. These
    pin the two halves of the fix: RFC 4180 quoting, and a row terminator
    that survives Windows stdout newline translation.
    """

    HOSTILE = SimpleNamespace(
        name='esp32,rev3',
        arch='say "hi"',
        engine='line1\nline2',
        vendor='Espressif, Inc.',
        platform_class='mcu',
        soc='esp32',
        domain='iot',
    )

    def _csv_text(self):
        """The exact text the command hands to click.echo.

        Deliberately captured *before* any stdout layer. Neither
        ``result.output`` nor ``result.stdout_bytes`` can be used here:

        * ``Result.stdout`` ends in ``.replace("\\r\\n", "\\n")``, which erases
          the row terminator entirely.
        * ``stdout_bytes`` is the wrong side of the boundary. CliRunner wraps
          its buffer in a ``TextIOWrapper`` with the default ``newline=None``,
          so on Windows the "\\n" -> os.linesep translation has *already*
          happened by the time the bytes are captured. A test that emulates
          that translation itself therefore applies it twice on Windows and
          fails on correct output.

        What this command controls is the string it emits. That is what gets
        asserted.
        """
        from eosim.cli.main import cli
        reg = MagicMock()
        reg.filter.return_value = [self.HOSTILE]
        chunks = []
        with patch('eosim.cli.main._load_registry', return_value=reg), \
                patch('click.echo', side_effect=lambda msg='', **kw: chunks.append(msg)):
            result = CliRunner().invoke(cli, ['list', '--format', 'csv'])
        assert result.exit_code == 0, result.exception
        return ''.join(chunks)

    def test_special_characters_survive_a_csv_round_trip(self):
        """A comma, a quote and a newline must come back out unchanged."""
        rows = list(csv.reader(io.StringIO(self._csv_text(), newline='')))
        assert rows[0] == ['name', 'arch', 'engine', 'vendor', 'class', 'soc', 'domain']
        assert len(rows) == 2, rows
        assert rows[1] == [
            self.HOSTILE.name,
            self.HOSTILE.arch,
            self.HOSTILE.engine,
            self.HOSTILE.vendor,
            self.HOSTILE.platform_class,
            self.HOSTILE.soc,
            self.HOSTILE.domain,
        ]

    def test_rows_end_with_lf_so_stdout_adds_the_cr_once(self):
        """No blank records once text-mode stdout turns \\n into \\r\\n.

        csv.writer's default terminator is already "\\r\\n". Written through a
        translating stdout that becomes "\\r\\r\\n", and a CSV reader sees a
        blank record after every real one. Emitting "\\n" and letting stdout
        add the "\\r" yields exactly one RFC 4180 "\\r\\n".
        """
        text = self._csv_text()
        assert '\r' not in text, repr(text)

        raw = io.BytesIO()
        tw = io.TextIOWrapper(raw, newline='\r\n', encoding='utf-8')
        tw.write(text)
        tw.flush()
        on_the_wire = raw.getvalue()

        assert b'\r\r\n' not in on_the_wire, on_the_wire
        rows = list(csv.reader(io.StringIO(on_the_wire.decode('utf-8'), newline='')))
        assert [] not in rows, rows
        assert len(rows) == 2, rows
