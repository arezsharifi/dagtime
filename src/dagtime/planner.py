"""Build and analyze task schedules represented as directed acyclic graphs."""

from __future__ import annotations

from dataclasses import dataclass
import heapq
from types import MappingProxyType
from typing import Iterable, Mapping


class DependencyCycleError(ValueError):
    """Raised when dependencies contain a cycle.

    ``blocked_tasks`` contains the sorted tasks that could not be removed by
    topological sorting. It can include tasks downstream of a cycle.
    """

    def __init__(self, blocked_tasks: tuple[str, ...]) -> None:
        self.blocked_tasks = blocked_tasks
        names = ", ".join(blocked_tasks)
        super().__init__(f"dependencies contain a cycle; unresolved tasks: {names}")


@dataclass(frozen=True, slots=True)
class Schedule:
    """An immutable result of scheduling a project plan."""

    order: tuple[str, ...]
    earliest_start: Mapping[str, int]
    earliest_finish: Mapping[str, int]
    project_duration: int
    critical_path: tuple[str, ...]


class ProjectPlan:
    """A collection of duration-bearing tasks and prerequisite edges.

    Edges use the form ``(prerequisite, task)``. Duplicate edges are ignored.
    Task names are kept exactly as supplied, but names consisting only of
    whitespace are invalid.
    """

    def __init__(
        self,
        tasks: Mapping[str, int],
        dependencies: Iterable[tuple[str, str]],
    ) -> None:
        """Create a plan, rejecting invalid tasks and unknown dependencies."""
        if not isinstance(tasks, Mapping):
            raise TypeError("tasks must be a mapping of names to durations")

        durations: dict[str, int] = {}
        for name, duration in tasks.items():
            self._validate_name(name, "task name")
            if isinstance(duration, bool) or not isinstance(duration, int):
                raise ValueError(f"duration for {name!r} must be an integer")
            if duration < 0:
                raise ValueError(f"duration for {name!r} must be non-negative")
            durations[name] = duration

        incoming: dict[str, set[str]] = {name: set() for name in durations}
        outgoing: dict[str, set[str]] = {name: set() for name in durations}
        for edge in dependencies:
            if not isinstance(edge, (tuple, list)) or len(edge) != 2:
                raise ValueError("each dependency must contain exactly two task names")
            prerequisite, task = edge
            self._validate_name(prerequisite, "prerequisite name")
            self._validate_name(task, "dependent task name")
            if prerequisite not in durations:
                raise ValueError(f"unknown prerequisite task: {prerequisite!r}")
            if task not in durations:
                raise ValueError(f"unknown dependent task: {task!r}")
            incoming[task].add(prerequisite)
            outgoing[prerequisite].add(task)

        self._durations = durations
        self._incoming = incoming
        self._outgoing = outgoing

    @staticmethod
    def _validate_name(name: object, label: str) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"{label} must be a non-empty string")

    @property
    def tasks(self) -> Mapping[str, int]:
        """Read-only mapping of task names to durations."""
        return MappingProxyType(self._durations)

    def schedule(self) -> Schedule:
        """Calculate a deterministic schedule or raise for a cyclic plan.

        The algorithm takes O((V + E) log V) time due to the heap used to
        produce a stable lexicographic topological order.
        """
        indegree = {name: len(prerequisites) for name, prerequisites in self._incoming.items()}
        ready = [name for name, count in indegree.items() if count == 0]
        heapq.heapify(ready)
        order: list[str] = []

        while ready:
            name = heapq.heappop(ready)
            order.append(name)
            for dependent in sorted(self._outgoing[name]):
                indegree[dependent] -= 1
                if indegree[dependent] == 0:
                    heapq.heappush(ready, dependent)

        if len(order) != len(self._durations):
            blocked = tuple(sorted(name for name, count in indegree.items() if count > 0))
            raise DependencyCycleError(blocked)

        starts: dict[str, int] = {}
        finishes: dict[str, int] = {}
        parent: dict[str, str | None] = {}
        for name in order:
            prerequisites = sorted(self._incoming[name])
            if not prerequisites:
                start = 0
                parent[name] = None
            else:
                # Sorted iteration gives the lexical predecessor on a tie.
                chosen = prerequisites[0]
                start = finishes[chosen]
                for prerequisite in prerequisites[1:]:
                    candidate = finishes[prerequisite]
                    if candidate > start:
                        chosen = prerequisite
                        start = candidate
                parent[name] = chosen
            starts[name] = start
            finishes[name] = start + self._durations[name]

        if not finishes:
            return Schedule((), MappingProxyType({}), MappingProxyType({}), 0, ())

        project_duration = max(finishes.values())
        end = min(name for name, finish in finishes.items() if finish == project_duration)
        path: list[str] = []
        current: str | None = end
        while current is not None:
            path.append(current)
            current = parent[current]
        path.reverse()

        return Schedule(
            order=tuple(order),
            earliest_start=MappingProxyType(starts),
            earliest_finish=MappingProxyType(finishes),
            project_duration=project_duration,
            critical_path=tuple(path),
        )
