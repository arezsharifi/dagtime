"""Tests for dagtime's graph validation and scheduling behavior."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from dagtime import DependencyCycleError, ProjectPlan


class ProjectPlanTests(unittest.TestCase):
    def test_parallel_tasks_and_deterministic_critical_path(self) -> None:
        plan = ProjectPlan(
            tasks={"D": 1, "C": 2, "B": 2, "A": 3},
            dependencies=[("A", "C"), ("A", "B"), ("C", "D"), ("B", "D")],
        )
        result = plan.schedule()

        self.assertEqual(result.order, ("A", "B", "C", "D"))
        self.assertEqual(dict(result.earliest_start), {"A": 0, "B": 3, "C": 3, "D": 5})
        self.assertEqual(dict(result.earliest_finish), {"A": 3, "B": 5, "C": 5, "D": 6})
        self.assertEqual(result.project_duration, 6)
        self.assertEqual(result.critical_path, ("A", "B", "D"))

    def test_disconnected_tasks_and_zero_duration(self) -> None:
        result = ProjectPlan({"z": 0, "a": 4, "b": 2}, []).schedule()
        self.assertEqual(result.order, ("a", "b", "z"))
        self.assertEqual(result.project_duration, 4)
        self.assertEqual(result.critical_path, ("a",))

    def test_empty_plan(self) -> None:
        result = ProjectPlan({}, []).schedule()
        self.assertEqual(result.order, ())
        self.assertEqual(result.project_duration, 0)
        self.assertEqual(result.critical_path, ())
        self.assertEqual(dict(result.earliest_start), {})

    def test_duplicate_edges_are_ignored(self) -> None:
        result = ProjectPlan({"a": 2, "b": 3}, [("a", "b"), ("a", "b")]).schedule()
        self.assertEqual(result.project_duration, 5)

    def test_cycle_reports_unresolved_tasks(self) -> None:
        plan = ProjectPlan(
            {"a": 1, "b": 1, "c": 1, "downstream": 1},
            [("a", "b"), ("b", "a"), ("b", "c"), ("c", "downstream")],
        )
        with self.assertRaises(DependencyCycleError) as raised:
            plan.schedule()
        self.assertEqual(raised.exception.blocked_tasks, ("a", "b", "c", "downstream"))

    def test_invalid_durations_and_names(self) -> None:
        for duration in (-1, True, 2.5):
            with self.subTest(duration=duration):
                with self.assertRaises(ValueError):
                    ProjectPlan({"task": duration}, [])
        for name in ("", "   ", 7):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    ProjectPlan({name: 1}, [])

    def test_invalid_or_unknown_dependencies(self) -> None:
        for edges in ([("missing", "task")], [("task", "missing")], [("task",)], ["ab"]):
            with self.subTest(edges=edges):
                with self.assertRaises(ValueError):
                    ProjectPlan({"task": 1}, edges)

    def test_schedule_mappings_are_read_only(self) -> None:
        result = ProjectPlan({"task": 1}, []).schedule()
        with self.assertRaises(TypeError):
            result.earliest_start["task"] = 3  # type: ignore[index]
        with self.assertRaises(TypeError):
            ProjectPlan({"task": 1}, []).tasks["other"] = 2  # type: ignore[index]


if __name__ == "__main__":
    unittest.main()
