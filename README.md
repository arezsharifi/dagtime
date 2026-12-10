# dagtime

`dagtime` is a small, dependency-free project planner for exploring how task dependencies affect completion time. Give each task a non-negative integer duration and list its prerequisites; the planner returns a deterministic task order, earliest start and finish times, total project duration, and one critical path.

This is an educational library, not a resource-constrained scheduler: tasks can run in parallel whenever their dependencies allow, and there is no limit on the number of concurrent tasks.

## Requirements

- Python 3.11 or newer
- No runtime dependencies

## Quick start

Install the project in editable mode, then run the example:

```console
python -m pip install -e .
python - <<'PY'
from dagtime import ProjectPlan

plan = ProjectPlan(
    tasks={"design": 2, "build": 4, "review": 3, "release": 1},
    dependencies=[("design", "build"), ("design", "review"),
                  ("build", "release"), ("review", "release")],
)
result = plan.schedule()
print(result.order)           # ('design', 'build', 'review', 'release')
print(result.project_duration)  # 7
print(result.critical_path)   # ('design', 'build', 'release')
PY
```

Each dependency is a `(prerequisite, task)` pair. Task names must be non-empty strings, and durations must be non-negative integers; booleans are not accepted as durations. Repeated dependency pairs are ignored. Dependencies that refer to unknown tasks are rejected.

## Scheduling behavior

The planner uses Kahn's topological sorting algorithm with a min-heap, so independent tasks are ordered lexicographically for reproducible results. For each task, its earliest start is the greatest earliest-finish time among its prerequisites (or zero if it has none). Its earliest finish is its earliest start plus its duration. The project duration is the largest earliest-finish time.

A critical path is a chain of dependencies whose duration equals the project duration. If multiple choices tie, lexical ordering makes the selected path deterministic. An empty plan has duration zero and an empty path. If a cycle prevents scheduling, `DependencyCycleError` reports the tasks that remain unresolved by topological sorting; those tasks may include tasks downstream of a cycle.

The returned `Schedule` is immutable, and its time mappings are read-only.

## Run the tests

```console
python -m unittest discover -s tests -v
```

The tests add the local `src/` directory to the import path, so they can run from a checkout without installing the package.

## License

This project is provided under the MIT License. See `LICENSE`.