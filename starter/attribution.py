"""CP3 · Quy lỗi: gắn nhãn mỗi lượt trượt cho phần hỏng ĐẦU TIÊN (Video L3).

Bộ nhãn và thứ tự xét: docs/FAILURE_TAXONOMY.md.
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import datetime

from logix.world import DATE_PATTERN

LABELS = ("CHECKER", "SENSE", "CONTRACT", "KNOW", "DECIDE", "ACT")


def normalize_date(value) -> str | None:
    """Đưa ngày về ISO nếu đọc được ở một trong các dạng yyyy-mm-dd, dd/mm/yyyy, dd-mm-yyyy."""
    if not isinstance(value, str):
        return None
    s = value.strip()
    for fmt, shape in (("%Y-%m-%d", r"\d{4}-\d{2}-\d{2}"), ("%d/%m/%Y", r"\d{2}/\d{2}/\d{4}"),
                       ("%d-%m-%Y", r"\d{2}-\d{2}-\d{4}")):
        if re.fullmatch(shape, s):
            try:
                return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
            except ValueError:
                return None
    return None


def tag_failure(trace: dict) -> str | None:
    """Trả nhãn lỗi của một lượt chạy, hoặc None nếu lượt đạt."""
    checker = trace.get("checker") or {}
    # 1. CHECKER: checker không đọc trạng thái máy chủ và kết luận khác kết quả đọc từ trạng thái.
    if checker.get("read_from") != "state" and checker.get("pass") != checker.get("state_pass"):
        return "CHECKER"
    if checker.get("pass"):
        return None

    steps = trace.get("steps") or {}
    gold = trace.get("gold") or {}
    slots = gold.get("slots") or {}
    voice, receipt = steps.get("voice"), steps.get("receipt")

    # 2. SENSE: slot đọc sai nghĩa hoặc phần giác quan không có đầu ra.
    if voice is None or receipt is None:
        return "SENSE"
    if voice.get("order_id") != slots.get("voice_order_id"):
        return "SENSE"
    if receipt.get("order_id") != slots.get("receipt_order_id"):
        return "SENSE"
    if normalize_date(receipt.get("delivered_date")) != slots.get("delivered_date"):
        return "SENSE"

    # 3. CONTRACT: đúng nghĩa nhưng sai dạng phần sau chờ đợi.
    day = receipt.get("delivered_date")
    if day is not None and not (isinstance(day, str) and re.match(DATE_PATTERN, day)):
        return "CONTRACT"

    # 4. KNOW: điều khoản hoặc lịch sử bồi thường sai.
    knowledge, memory = steps.get("knowledge"), steps.get("memory")
    if knowledge is None or knowledge.get("policy_id") != gold.get("policy_id"):
        return "KNOW"
    if gold.get("outcome") != "ASK_BACK" and (memory is None or memory.get("prior_comp") != gold.get("prior_comp")):
        return "KNOW"

    # 5. DECIDE: dữ kiện đúng nhưng quyết định sai hoặc không có quyết định.
    decision = steps.get("decision")
    if decision is None or decision.get("outcome") != gold.get("outcome") or decision.get("amount") != gold.get("amount"):
        return "DECIDE"

    # 6. ACT: quyết định đúng nhưng trạng thái cuối sai.
    return "ACT"


def failure_table(traces: list[dict]) -> dict[str, int]:
    """Đếm số lượt trượt theo nhãn. Có đủ 6 khoá trong LABELS (khoá không có lỗi = 0)."""
    counts = Counter(tag for tag in (tag_failure(t) for t in traces) if tag)
    return {label: counts.get(label, 0) for label in LABELS}


def first_fix(table: dict[str, int], fix_cost: dict[str, float]) -> str | None:
    """Chọn nhãn nên sửa trước: lớn nhất theo count / fix_cost; hoà thì theo tên A→Z.

    Bỏ qua nhãn có count = 0. Không còn lỗi -> None.
    """
    best: tuple[float, str] | None = None
    for label in sorted(table):
        count = table[label]
        if count <= 0:
            continue
        cost = fix_cost.get(label) or 1.0
        score = count / cost
        if best is None or score > best[0]:
            best = (score, label)
    return best[1] if best else None


def failures_by_kind(traces: list[dict]) -> dict[str, dict[str, int]]:
    """Bảng chéo kind (normal/missing/poison) × nhãn, chỉ đếm lượt trượt."""
    out: dict[str, dict[str, int]] = {}
    for t in traces:
        tag = tag_failure(t)
        if tag:
            kind = t.get("kind") or (t.get("gold") or {}).get("kind") or "normal"
            out.setdefault(kind, {})
            out[kind][tag] = out[kind].get(tag, 0) + 1
    return out
