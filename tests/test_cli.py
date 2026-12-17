"""
Integration tests verifying execution and output formatting of the Camber CLI.
"""

from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
import unittest


class TestCamberCLI(unittest.TestCase):
    """Test suite executing CLI commands via subprocess."""

    @classmethod
    def setUpClass(cls):
        cls.root_dir = Path.cwd()
        cls.cli_entry = cls.root_dir / "camber"

    def _run_cli(self, *args) -> subprocess.CompletedProcess:
        cmd = [sys.executable, str(self.cli_entry)] + list(args)
        return subprocess.run(
            cmd,
            cwd=str(self.root_dir),
            capture_output=True,
            text=True,
            check=False,
        )

    def test_cli_help(self):
        """Verify --help returns exit code 0 and lists subcommands."""
        proc = self._run_cli("--help")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("compile", proc.stdout)
        self.assertIn("graph", proc.stdout)
        self.assertIn("simulate", proc.stdout)
        self.assertIn("audit", proc.stdout)
        self.assertIn("carbon", proc.stdout)
        self.assertIn("verify", proc.stdout)

    def test_compile_rejects_missing_source_files(self):
        from engine.cli import cmd_compile

        from contextlib import redirect_stderr, redirect_stdout
        from io import StringIO
        import os

        with tempfile.TemporaryDirectory() as empty:
            previous = Path.cwd()
            try:
                os.chdir(empty)
                with patch("engine.cli.BicepCompiler.check_installed", return_value=(True, "test compiler")):
                    with redirect_stderr(StringIO()) as errors, redirect_stdout(StringIO()):
                        self.assertEqual(cmd_compile(None), 1)
                self.assertIn("No Bicep source files", errors.getvalue())
            finally:
                os.chdir(previous)

    def test_cli_graph(self):
        """Verify graph subcommand computes stages and returns 0."""
        proc = self._run_cli("graph")
        self.assertEqual(proc.returncode, 0, f"Error: {proc.stderr}")
        self.assertIn("PARALLEL DEPLOYMENT STAGES & CRITICAL PATH", proc.stdout)
        self.assertIn("CRITICAL", proc.stdout)

    def test_cli_simulate(self):
        """Verify simulate subcommand runs discrete event simulation."""
        proc = self._run_cli("simulate", "--concurrency", "15", "--seed", "42")
        self.assertEqual(proc.returncode, 0, f"Error: {proc.stderr}")
        self.assertIn("DISCRETE-EVENT SIMULATION GANTT TIMELINE", proc.stdout)
        self.assertIn("Total Simulated Deployment Time", proc.stdout)

    def test_cli_rejects_invalid_simulation_rates(self):
        for command in ("simulate", "verify"):
            for flag in ("--throttle-rate", "--failure-rate"):
                for value in ("-0.01", "1.01", "nan", "inf"):
                    with self.subTest(command=command, flag=flag, value=value):
                        proc = self._run_cli(command, f"{flag}={value}")
                        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
                        self.assertIn("probability between 0 and 1", proc.stderr)
                        self.assertNotIn("GATE 1", proc.stdout)
                        self.assertNotIn("Running discrete-event simulation", proc.stdout)

    def test_cli_never_treats_permanent_throttling_as_success(self):
        proc = self._run_cli("simulate", "--throttle-rate", "1", "--failure-rate", "0")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("0/25", proc.stdout)
        self.assertNotIn("25/25", proc.stdout)
        self.assertIn("Simulated HTTP 429 Responses", proc.stdout)

    def test_cli_accepts_zero_fault_rates(self):
        proc = self._run_cli("simulate", "--throttle-rate", "0", "--failure-rate", "0")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("Total Simulated Deployment Time", proc.stdout)

    def test_cli_audit(self):
        """Verify audit subcommand evaluates security policies."""
        proc = self._run_cli("audit")
        self.assertEqual(proc.returncode, 0, f"Error: {proc.stderr}")
        self.assertIn("SOVEREIGN SECURITY & COMPLIANCE REPORT CARD", proc.stdout)
        self.assertIn("100.0%", proc.stdout)

    def test_cli_carbon(self):
        """Verify carbon subcommand outputs economic and sustainability metrics."""
        proc = self._run_cli("carbon")
        self.assertEqual(proc.returncode, 0, f"Error: {proc.stderr}")
        self.assertIn("REGIONAL CLOUD ECONOMICS & GRID CARBON FOOTPRINT", proc.stdout)
        self.assertIn("Total Monthly OPEX", proc.stdout)
        self.assertIn("eastus: 93.2% to switzerlandnorth, 89.8% to swedencentral", proc.stdout)
        self.assertIn("westeurope: 92.5% to switzerlandnorth, 88.8% to swedencentral", proc.stdout)
        self.assertIn("equal-electricity grid estimate", proc.stdout)


if __name__ == "__main__":
    unittest.main()
