"""Capacity-feasible, deterministic Main smoke-test solver."""
import argparse
import json
import time
from collections import defaultdict, deque
from pathlib import Path


def route(graph, remaining, src, dst, demand, deadline):
    if src == dst:
        return None
    queue = deque([src])
    prev = {src: None}
    while queue and dst not in prev:
        if time.monotonic() >= deadline:
            return None
        node = queue.popleft()
        for arc in graph[node]:
            aid, left, right = arc
            if right not in prev and remaining[aid] >= demand:
                prev[right] = arc
                queue.append(right)
    if dst not in prev:
        return None
    path = []
    while dst != src:
        aid, left, right = prev[dst]
        path.append({"arc_id": aid, "from": left, "to": right})
        dst = left
    return path[::-1]


def solve(instance, time_limit_s):
    started = time.monotonic()
    deadline = started + max(0.0, time_limit_s - min(5, time_limit_s * .2))
    arcs, remaining = defaultdict(list), {}
    for a in instance["network"]["arcs"]:
        aid, left, right = a["arc_id"], a["from_node"], a["to_node"]
        if a.get("cost", 0) == 0:
            arcs[left].append((aid, left, right))
            remaining[aid] = a["capacity"]
    for edges in arcs.values():
        edges.sort()
    commodities = instance["commodities"]["commodity_list"]
    def penalty(c):
        return c["demand"] * c["artificial_arc_cost"]
    choices = {}
    for c in sorted(commodities, key=lambda c: (-penalty(c), c["commodity_id"])):
        cid = c["commodity_id"]
        if time.monotonic() >= deadline:
            break
        if penalty(c) <= 0:
            continue
        path = route(arcs, remaining, c["origin"], c["destination"], c["demand"], deadline)
        if path:
            choices[cid] = path
            for a in path:
                remaining[a["arc_id"]] -= c["demand"]
    return {
        "objective_value": sum(penalty(c) for c in commodities if c["commodity_id"] not in choices),
        "commodities": [{"commodity_id": c["commodity_id"], "rejected": c["commodity_id"] not in choices,
                         "path_arcs": choices.get(c["commodity_id"], [])} for c in commodities],
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--problem", required=True, choices=["barnhart2000"])
    p.add_argument("--instance", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--time-limit", type=float, default=60)
    args = p.parse_args()
    solution = solve(json.loads(args.instance.read_text()), args.time_limit)
    args.output.write_text(json.dumps(solution, allow_nan=False))
