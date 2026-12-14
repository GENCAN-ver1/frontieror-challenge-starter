import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from agent.gates import require_verified
from agent.main import find_algorithm


def result(name, *, ok=True, checked=True):
    return SimpleNamespace(instance=name, ok=ok, checked=checked, message="failed", status="infeasible")


class GatesTest(unittest.TestCase):
    def test_full_report(self):
        require_verified(["one", "two"], [result("two"), result("one")])

    def test_bad_reports(self):
        for expected, observed in [
            ([], []), (["a"], []), (["a", "b"], [result("a")]),
            (["a", "b"], [result("a"), result("a")]), (["a"], [result("a", ok=False)]),
            (["a"], [result("a", checked=False)]),
        ]:
            with self.subTest(expected=expected, observed=observed), self.assertRaises(ValueError):
                require_verified(expected, observed)

    @patch("agent.main.ask", return_value="candidate")
    @patch("agent.main.prompts")
    def test_agent_promotion(self, prompts, ask):
        prompts.extract_code.return_value = "def solve(instance, time_limit_s): return {}"
        problem = SimpleNamespace(name="Public fixture", slug="fixture", checker=True,
                                  instances=[SimpleNamespace(name="a")])
        tools = Mock()
        settings = {"model": "fixture", "max_attempts": 1}
        invalid = result("a", ok=False)
        tools.test.return_value = SimpleNamespace(results=[invalid], failures=[invalid])
        with self.assertRaises(RuntimeError):
            find_algorithm(problem, tools, settings)
        tools.save.assert_not_called()
        tools.test.return_value = SimpleNamespace(results=[result("a")], failures=[])
        find_algorithm(problem, tools, settings)
        tools.save.assert_called_once_with(prompts.extract_code.return_value)


if __name__ == "__main__":
    unittest.main()
