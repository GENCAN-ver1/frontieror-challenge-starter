"""Project-owned, fail-closed promotion checks."""

from collections import Counter
from collections.abc import Iterable

from frontieror.testing import InstanceResult


def require_verified(expected: Iterable[str], results: Iterable[InstanceResult]) -> None:
    """Accept exactly one checker-verified passing result per expected instance."""
    wanted = Counter(expected)
    observed = list(results)
    if not wanted or any(count != 1 for count in wanted.values()):
        raise ValueError("Expected suite must contain unique instance names and be nonempty")
    if Counter(item.instance for item in observed) != wanted:
        raise ValueError("Validation report does not cover the complete expected suite")
    failed = [item.instance for item in observed if not item.ok or not item.checked]
    if failed:
        raise ValueError("Not checker-verified and passing: " + ", ".join(failed))
