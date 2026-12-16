# FrontierOR Main Testing — oag run 2026-12-16

Portal: GENCAN confirmed Main track (2026-12-16, read-only check).
Init data: all six Testing problems present from 2026-12-15 init
(barnhart2000, bodur2017, cordeau2006, fischetti1998, hoffman1993, nagy2015);
no rerun needed.
Base: baseline/main-alpha @ 9409e80326da9a7756b6fc7102eb04749e1d6842.
Branch: oag/main-testing. No submit/upload performed.

## barnhart2000 deterministic control — BLOCKED on Docker CPU limits

- Instance: tiny_instance.json
  sha256 483f7ac69127be4feb8faad5ffa5f63d3687d3480c392a33f36b6f11e0600835
- Checker: feasibility_check.py
  sha256 700cb64243c5cf03575878db6d5c60a7e923e2fe3e07211a402cda3f40473599
- Docker: 27.5.1 (static binaries, vfs storage, bridge=none; overlay/iptables
  unavailable in this VM)
- Official images pulled:
  - public.ecr.aws/c1l9o3a2/sandbox-python-base:3.14
    sha256:e59b38645ee017d0b323465814b721f2fbafe5274ef4b62f60182720b899418c
  - public.ecr.aws/c1l9o3a2/sandbox-python-base:3.12
    sha256:c9ba726323f599753fb0f44f463b78f83f4a76bb041926ea66f90d6f03e7ec9b
- Command: `uv run frontieror test barnhart2000 --docker`
- Result: 0 of 1 passed — container never started:
  `docker: Error response from daemon: NanoCPUs can not be set, as your
  kernel does not support CPU CFS scheduler or the cgroup is not mounted.`
  Exit code 125, 0.3 s of 60 s. The toolkit passes `--cpus 2`; this VM's
  cgroup2 hierarchy does not delegate the cpu controller, so Docker refuses
  NanoCPUs. No checker verdict, objective, or solver runtime exists for this
  run, and no native run is counted as an official-image pass.

## Remaining

1. Rerun the control on a host where Docker can set CPU limits
   (cgroup cpu controller delegated), then record checker verdict,
   recomputed objective, and runtime.
2. Only after the control passes: four-arm comparison
   (openai/gpt-5-nano via OpenRouter — needs OpenRouter key;
   codex/gpt-5.6-sol, -terra, -luna via Codex CLI) in separate worktrees,
   fixed prompt / 5-attempt cap / Docker settings, then extend to the
   other five Testing problems.
3. Local public-instance results only; no official score/rank claimed.
   No `frontieror submit` without Bowen's explicit go-ahead.
