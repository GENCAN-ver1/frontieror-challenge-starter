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


def expected_problems(project, slugs: list[str]):
    problems = load_problems(project)
    expected = {problem.slug for problem in problems}
    if not expected or len(expected) != len(problems) or len(set(slugs)) != len(slugs) or set(slugs) != expected:
        raise ValueError(f"Expected dashboard slugs {sorted(slugs)} differ from downloaded suite {sorted(expected)}")
    return problems


def snapshot(project, problems) -> dict[str, str]:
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


def machine() -> dict[str, str]:
    return {"host": socket.gethostname(), "platform": platform.platform(), "python": sys.version}


def verify(slugs: list[str]) -> Path:
    project = load_project()
    problems = expected_problems(project, slugs)
    destination = project.runs_dir / "self-hosted-preflight.json"
    manifest = json.loads(destination.read_text())
    if not isinstance(manifest, dict) or manifest.get("mode") != "native-public-rehearsal":
        raise ValueError("Not a native public rehearsal manifest")
    if any(manifest.get(key) != value for key, value in machine().items()):
        raise ValueError("Manifest was generated on a different machine or runtime")
    if manifest.get("sha256") != snapshot(project, problems):
        raise ValueError("Manifest does not match current inputs and solvers; rerun rehearsal")
    return destination


def rehearse(slugs: list[str]) -> Path:
    project = load_project()
    destination = project.runs_dir / "self-hosted-preflight.json"
    destination.unlink(missing_ok=True)
    problems = expected_problems(project, slugs)
    hashes = snapshot(project, problems)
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
    if snapshot(project, problems) != hashes:
        raise ValueError("Inputs or solvers changed during rehearsal")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".tmp")
    temporary.write_text(json.dumps({
        "mode": "native-public-rehearsal", **machine(), "sha256": hashes, "checks": checks,
    }, indent=2, sort_keys=True) + "\n")
    temporary.replace(destination)
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug", nargs="+", help="All exact problem slugs from the intended Testing round")
    parser.add_argument("--verify", action="store_true", help="Verify an existing manifest without replay")
    args = parser.parse_args()
    try:
        manifest = verify(args.slug) if args.verify else rehearse(args.slug)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"Self-hosted rehearsal failed: {exc}\n")
    action = "Verified existing native public rehearsal" if args.verify else "Checker-verified native public rehearsal"
    print(f"{action}: {manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
