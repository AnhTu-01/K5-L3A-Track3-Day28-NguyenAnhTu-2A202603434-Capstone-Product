"""CP2 · Chạy trọn chuỗi và đo (Video L3). Định nghĩa chỉ số: docs/METRICS.md."""
from __future__ import annotations

import math
from collections import defaultdict


def runs_by_case(traces: list[dict]) -> dict[str, list[bool]]:
    """Gom kết quả checker theo case_id, giữ thứ tự seed như trong traces."""
    by_case: dict[str, list[bool]] = {}
    for t in traces:
        by_case.setdefault(t["case_id"], []).append(bool((t.get("checker") or {}).get("pass")))
    return by_case


def pass_at_1(by_case: dict[str, list[bool]]) -> float:
    """Trung bình tỉ lệ đạt trên mọi lượt chạy (mọi case, mọi seed)."""
    total = sum(len(runs) for runs in by_case.values())
    if total == 0:
        return 0.0
    return sum(sum(1 for r in runs if r) for runs in by_case.values()) / total


def pass_hat_k(by_case: dict[str, list[bool]]) -> float:
    """pass^k: tỉ lệ case đạt ở TẤT CẢ k lượt."""
    if not by_case:
        return 0.0
    return sum(1 for runs in by_case.values() if all(runs)) / len(by_case)


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Khoảng tin cậy Wilson. n = 0 -> (0.0, 1.0)."""
    if n <= 0:
        return (0.0, 1.0)
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def cost_per_solved(total_cost: float, solved: int) -> float:
    """Tổng chi phí / số lượt đạt. Không có lượt đạt -> math.inf."""
    if solved <= 0:
        return math.inf
    return total_cost / solved


def percentile(values: list[float], q: float) -> float:
    """Phân vị theo nearest-rank (q trong [0, 100]). Danh sách rỗng -> 0.0."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, math.ceil(q / 100 * len(ordered)))
    return float(ordered[min(rank, len(ordered)) - 1])


def summarize_runs(traces: list[dict]) -> dict:
    """Tóm tắt một lần chạy slice. Khoá bắt buộc: xem docs/METRICS.md."""
    by_case = runs_by_case(traces)
    n_cases = len(by_case)
    k = max((len(runs) for runs in by_case.values()), default=0)
    passed_all = sum(1 for runs in by_case.values() if all(runs))
    lo, hi = wilson_interval(passed_all, n_cases)

    total_cost = sum(float(t.get("cost_vnd") or 0.0) for t in traces)
    solved_runs = sum(sum(1 for r in runs if r) for runs in by_case.values())

    kind_of: dict[str, str] = {}
    for t in traces:
        kind_of.setdefault(t["case_id"], t.get("kind") or "normal")
    groups: dict[str, dict[str, list[bool]]] = defaultdict(dict)
    for case_id, runs in by_case.items():
        groups[kind_of[case_id]][case_id] = runs
    by_kind = {kind: {"cases": len(groups[kind]), "pass_hat_k": round(pass_hat_k(groups[kind]), 4)}
               for kind in ("normal", "missing", "poison")}

    latencies = [float(t.get("latency_ms") or 0.0) for t in traces]
    return {
        "n_cases": n_cases,
        "k": k,
        "n_runs": len(traces),
        "pass_at_1": round(pass_at_1(by_case), 4),
        "pass_hat_k": round(pass_hat_k(by_case), 4),
        "pass_hat_k_ci95": [round(lo, 4), round(hi, 4)],
        "total_cost_vnd": round(total_cost, 4),
        "cost_per_solved_vnd": round(cost_per_solved(total_cost, solved_runs), 4),
        "latency_p50_ms": percentile(latencies, 50),
        "latency_p95_ms": percentile(latencies, 95),
        "by_kind": by_kind,
        "case_pass_hat_k": {case_id: all(by_case[case_id]) for case_id in sorted(by_case)},
    }
