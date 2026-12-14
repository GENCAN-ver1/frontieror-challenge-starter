"""Offline Self-hosted rehearsal against the downloaded public suite only."""

import argparse
import hashlib
import json
import platform
import socket
import sys
from pathlib import Path

from frontieror.config import load_project
from frontieror.data import load_image, load_problems
from frontieror.testing import Runner

from agent.gates import require_verified


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rehearse(slugs: list[str]) -> Path:
    project = load_project()
    destination = project.runs_dir / "self-hosted-preflight.json"
    destination.unlink(missing_ok=True)
    problems = load_problems(project)
    expected = {problem.slug for problem in problems}
    if not expected or len(expected) != len(problems) or len(set(slugs)) != len(slugs) or set(slugs) != expected:
        raise ValueError(f"Expected dashboard slugs {sorted(slugs)} differ from downloaded suite {sorted(expected)}")

    def snapshot() -> dict[str, str]:
        paths = [project.root / name for name in ("frontieror.toml", "uv.lock")]
        for problem in problems:
            folder = project.algorithms_dir / problem.slug
            if not (folder / "solve.py").is_file() or not problem.checker or not problem.instances:
                raise ValueError(f"{problem.slug}: missing solver, checker or public instances")
            paths.extend(p for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
            paths.extend(p for p in (project.problems_dir / problem.slug).rglob("*")
                         if p.is_file() and "__pycache__" not in p.parts)
        paths.extend(p for p in project.image_dir.rglob("*") if p.is_file())
        return {str(p.relative_to(project.root)): digest(p) for p in sorted(paths)}

    hashes = snapshot()
    runner = Runner(project, load_image(project), log=print)
    checks = {}
    for problem in problems:
        results = []
        for instance in problem.instances:
            keep = project.runs_dir / "preflight" / problem.slug / instance.name
            results.append(runner.run(project.algorithms_dir / problem.slug, problem, instance, keep))
        require_verified((instance.name for instance in problem.instances), results)
        checks[problem.slug] = [
            {"instance": r.instance, "objective": r.objective, "wall_s": r.wall_s, "time_limit_s": r.time_limit_s}
            for r in results
        ]
    if snapshot() != hashes:
        raise ValueError("Inputs or solvers changed during rehearsal")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".tmp")
    temporary.write_text(json.dumps({
        "mode": "native-public-rehearsal", "host": socket.gethostname(), "platform": platform.platform(),
        "python": sys.version, "sha256": hashes, "checks": checks,
    }, indent=2, sort_keys=True) + "\n")
    temporary.replace(destination)
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug", nargs="+", help="All exact problem slugs from the intended Testing round")
    args = parser.parse_args()
    try:
        manifest = rehearse(args.slug)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"Self-hosted rehearsal failed: {exc}\n")
    print(f"Checker-verified native public rehearsal: {manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
