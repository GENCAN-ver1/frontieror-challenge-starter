# Main alpha: Barnhart smoke test and model comparison

The checked-in solver is a deterministic control, not an AI-generated result.
It routes commodities in descending rejection-penalty order and never exceeds
a physical arc's residual capacity. It rejects anything it cannot safely route.

## Run the controlled comparison

1. Confirm GENCAN's dashboard says Main and initialize the current Testing data
   with `uv run frontieror init`. Clone or copy the authenticated project locally
   as separate private workspaces, one per arm. Do not publish credentials or data.
2. Verify the same official problem definition, public instance and checker hashes
   in every workspace. The first problem is `barnhart2000` (one public instance,
   60 seconds). Smoke-test the deterministic control with
   `uv run frontieror test barnhart2000 --docker`. Verify nonempty output, a
   published checker pass, and the raw objective and elapsed seconds.
3. In a separate workspace per model, set `[agent].model` in `frontieror.toml`
   to one of `openai/gpt-5-nano`, `codex/gpt-5.6-sol`, `codex/gpt-5.6-terra`,
   or `codex/gpt-5.6-luna`. Keep `max_attempts = 5`, the same prompts,
   environment and early-stop criterion. The official arm requires OpenRouter
   credentials. The other arms use the authenticated Codex CLI. The provider
   transport/harness is intentionally recorded as a confound.
4. Run `uv run frontieror find-algorithms barnhart2000 --force --docker`,
   then `uv run frontieror test barnhart2000 --docker`. This intentionally
   overwrites the candidate in that arm's workspace only. Keep each attempt's
   logs, solver digest and checker result in its isolated workspace.
5. Report pass count / total, checker-recomputed objective (lower is better),
   solver runtime, model generation time, and attempts consumed. Never claim
   a public run produces a leaderboard rank. No upload in this rehearsal.

Local synthetic checks: `python -m unittest discover -s tests -v`.
