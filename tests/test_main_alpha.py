import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]

def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj

solver = module("mainalpha_solver", ROOT / "algorithms/barnhart2000/solve.py")
adapter = module("mainalpha_adapter", ROOT / "agent/codex_source.py")
FIXTURE = {
    "network": {"arcs": [
        {"arc_id": 1, "from_node": 1, "to_node": 2, "capacity": 5},
        {"arc_id": 2, "from_node": 2, "to_node": 3, "capacity": 5},
        {"arc_id": 3, "from_node": 1, "to_node": 3, "capacity": 2},
    ]},
    "commodities": {"commodity_list": [
        {"commodity_id": 0, "origin": 1, "destination": 3, "demand": 3, "artificial_arc_cost": 7},
        {"commodity_id": 1, "origin": 1, "destination": 3, "demand": 2, "artificial_arc_cost": 6},
        {"commodity_id": 2, "origin": 1, "destination": 3, "demand": 3, "artificial_arc_cost": 1},
    ]},
}

class MainTests(unittest.TestCase):
    def test_cli_and_capacity(self):
        with tempfile.TemporaryDirectory() as d:
            instance, output = pathlib.Path(d, "in.json"), pathlib.Path(d, "out.json")
            instance.write_text(json.dumps(FIXTURE))
            subprocess.run([sys.executable, str(ROOT / "algorithms/barnhart2000/solve.py"),
                            "--problem", "barnhart2000", "--instance", str(instance),
                            "--output", str(output), "--time-limit", "60"], check=True)
            result = json.loads(output.read_text())
        self.assertEqual(result["objective_value"], 3)
        self.assertEqual([r["rejected"] for r in result["commodities"]], [False, False, True])
        load = {}
        for c, row in zip(FIXTURE["commodities"]["commodity_list"], result["commodities"]):
            current = c["origin"]
            for arc in row["path_arcs"]:
                self.assertEqual(arc["from"], current)
                current = arc["to"]
                load[arc["arc_id"]] = load.get(arc["arc_id"], 0) + c["demand"]
            if not row["rejected"]:
                self.assertEqual(current, c["destination"])
        for arc in FIXTURE["network"]["arcs"]:
            self.assertLessEqual(load.get(arc["arc_id"], 0), arc["capacity"])

    def test_zero_budget_emits_full_feasible_rejection(self):
        result = solver.solve(FIXTURE, 0)
        self.assertEqual(result["objective_value"], 36)
        self.assertTrue(all(r["rejected"] for r in result["commodities"]))

    def test_adapter_exact_model_and_conversation(self):
        def run(argv, **kwargs):
            self.assertEqual(argv[argv.index("--model") + 1], "gpt-5.6-sol")
            self.assertIn("instance schema", kwargs["input"])
            self.assertIn("--ephemeral", argv)
            pathlib.Path(argv[argv.index("--output-last-message") + 1]).write_text("solver reply")
            return subprocess.CompletedProcess(argv, 0, "", "")
        with patch.object(adapter.shutil, "which", return_value="/usr/bin/codex"), patch.object(adapter.subprocess, "run", side_effect=run):
            self.assertEqual(adapter.ask("gpt-5.6-sol", [{"role": "user", "content": "instance schema"}]), "solver reply")

    def test_adapter_does_not_fall_back_to_wrong_model(self):
        with self.assertRaises(ValueError):
            adapter.ask("gpt-6.3-astra", [])

if __name__ == "__main__":
    unittest.main()
