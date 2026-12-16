# GENCAN FrontierOR | Main track

GENCAN competes on **Main only**. The sole active competition baseline is [`baseline/main-alpha`](https://github.com/GENCAN-ver1/frontieror-challenge-starter/tree/baseline/main-alpha). Use a separate branch from that baseline for Testing results. The default Git branch is not the competition track.

## Testing runbook

1. Reuse the current initialized workspace. Run `uv run frontieror init` only on first setup or to fetch a new round. Check that the portal reports Main.
2. On the baseline checkout, run `uv run frontieror test barnhart2000 --docker`. The deterministic control does not require a model key. Record the checker verdict, recomputed objective and elapsed time.
3. Compare model-generated algorithms in separate checkouts using the [benchmark plan](https://github.com/GENCAN-ver1/frontieror-challenge-starter/blob/baseline/main-alpha/benchmark/main-alpha.md). Keep prompts and attempt limits fixed. Run the checker before expanding to the rest of Testing.
4. Commit only team-owned code, configuration and sanitized results. Never commit `.env`, tokens or downloaded competition data. Testing is local-only until Bowen authorizes a competition submission.

The official [Main example](https://frontieror-challenge.com/docs/main/example-code) documents initialization and Docker parity. The starter's OpenRouter adapter needs a key only when generating algorithms.

## Project structure

| Path | What it is |
| --- | --- |
| `agent/` | Your agent. Start from `main.py`. |
| `algorithms/` | One folder per problem with `solve.py`. This is what gets submitted. |
| `frontieror.toml` | Your agent's settings and extra PyPI packages. |
| `toolkit/` | The `frontieror` command. Don't change it. |

## Commands

Run these commands as `uv run frontieror <command>`:

- **`init`** signs in through the browser and saves an API token in `.env`, replacing any token you had (`--token`
  uses one you already have). It also asks for your OpenRouter key, downloads the problems and their published checkers
  into `data/` and builds the algorithm environment in `.envs/`. Run it again when a new round opens.
- **`find-algorithms [slug...] [--force] [--jobs N] [--docker] [--yes]`** runs your agent on every problem without an
  algorithm. Logs and attempts go to `runs/<slug>/`. `--force` redoes problems that already have one; `--jobs` works
  on several at once. If `data/` is from an earlier round, it warns and asks first; `--yes` runs without asking.
- **`test [slug...] [--docker]`** runs each algorithm on the public instances and checks its output: the format, and
  feasibility with the problem's checker when it is published.
- The competition upload is outside this Testing runbook. See the [official Main submission flow](https://frontieror-challenge.com/docs/main/submission-flow) only after approval.

## How algorithms run

In the sandbox, each algorithm is run with the following command-line arguments:

```bash
python solve.py --problem <slug> --instance <instance.json> --output <solution.json> --time-limit <seconds>
```

- Python 3.14 with numpy, scipy, pandas, networkx, ortools, pulp, highspy and pyomo, plus your extra packages.
- 2 CPUs, 4 GB of memory, no network. The algorithm's folder is read-only.
- An algorithm still running at the time limit scores 0. Leave a margin.
- The output follows the problem's solution schema, with a numeric `objective_value` that matches the decisions.

`test` checks that the algorithm finishes in time and that its output has the right format. When the problem's
checker is published, as in the testing stage and Stage 1, `test` then runs it on the solution, as the sandbox does: it
verifies every constraint and recomputes the objective. A local test does not produce a competition score.

By default, algorithms and checkers run directly on your machine, without the sandbox's isolation. `--docker` runs
them in the challenge's Docker images with the sandbox's limits: algorithms in python-3.14, checkers in python-3.12.

## Extra packages

Add PyPI packages to `frontieror.toml` (at most 50), then run `init` again:

```toml
[environment]
requirements = ["pyscipopt==6.2.1"]
```

They're sent with every Main-track submission.

## The prompt

`agent/prompts.py` adapts [FrontierOR](https://github.com/Minw913/FrontierOR)'s one-shot prompt to the challenge:
open-source solvers instead of Gurobi, 2 CPUs, and a `solve` function instead of a whole program.

## Developing the toolkit

```bash
uv run --all-packages pytest toolkit
uv run ruff format
uv run ruff check
```
