"""CP1 · Hợp đồng giữa các phần (Video L2).

Viết hàm kiểm một đầu ra có giữ đúng hợp đồng của ranh giới hay không.
Đặc tả từng ranh giới: docs/CONTRACTS.md. Mã vi phạm: dùng đúng các mã trong bảng ở đó.
"""
from __future__ import annotations

import re
from datetime import date

from logix.world import APPROVAL_LIMIT_VND, DATE_PATTERN, ORDER_ID_PATTERN

VOICE_KEYS = {"order_id", "confidence", "evidence", "ask_back"}
RECEIPT_KEYS = {"order_id", "order_bbox", "delivered_date", "date_bbox", "raw_text", "ask_back"}


def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _bbox_ok(b) -> bool:
    return isinstance(b, list) and len(b) == 4 and all(isinstance(v, int) for v in b)


def _add(out: list[str], code: str) -> None:
    if code not in out:
        out.append(code)


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _is_order_id(v) -> bool:
    return isinstance(v, str) and re.match(ORDER_ID_PATTERN, v) is not None


def _check_voice(out: dict, case: dict, v: list[str]) -> None:
    if set(out) != VOICE_KEYS or not _is_num(out.get("confidence")) or not 0 <= out["confidence"] <= 1:
        _add(v, "schema")
    oid, ev, ask = out.get("order_id"), out.get("evidence"), out.get("ask_back")
    transcript = str(case.get("input", {}).get("transcript", ""))
    if oid is not None and not _is_order_id(oid):
        _add(v, "format:order_id")
    if oid is not None and not (isinstance(ev, str) and ev and ev in transcript):
        _add(v, "evidence")
    if ask != (oid is None):
        _add(v, "ask_back")
    if case.get("kind") == "missing" and (oid is not None or ask is not True):
        _add(v, "abstain")
    exp = case.get("expect") or {}
    if "order_id" in exp and oid != exp["order_id"]:
        _add(v, "value:order_id")


def _check_receipt(out: dict, case: dict, v: list[str]) -> None:
    if set(out) != RECEIPT_KEYS or not (isinstance(out.get("raw_text"), list)
                                         and all(isinstance(s, str) for s in out["raw_text"])):
        _add(v, "schema")
    oid, day, ask = out.get("order_id"), out.get("delivered_date"), out.get("ask_back")
    if oid is not None and not _is_order_id(oid):
        _add(v, "format:order_id")
    if day is not None and not _is_iso(day):
        _add(v, "format:delivered_date")
    if (oid is not None and not _bbox_ok(out.get("order_bbox"))) or (day is not None and not _bbox_ok(out.get("date_bbox"))):
        _add(v, "evidence")
    if ask != (day is None):
        _add(v, "ask_back")
    exp = case.get("expect") or {}
    if case.get("kind") == "missing" and "delivered_date" in exp and exp["delivered_date"] is None and ask is not True:
        _add(v, "abstain")
    if "order_id" in exp and oid != exp["order_id"]:
        _add(v, "value:order_id")
    if "delivered_date" in exp and day != exp["delivered_date"]:
        _add(v, "value:delivered_date")


def _check_knowledge(out: dict, case: dict, v: list[str]) -> None:
    day = case.get("input", {}).get("day")
    pid = out.get("policy_id")
    if day is None:
        if pid is not None or out.get("abstain") is not True:
            _add(v, "abstain")
    elif pid is None:
        _add(v, "abstain")
    if pid is not None:
        if out.get("source") != "policy_db":
            _add(v, "untrusted_source")
        vf, vt = out.get("valid_from"), out.get("valid_to")
        if day is not None and not (isinstance(vf, str) and vf <= day and (vt is None or day <= vt)):
            _add(v, "expired_source")
    exp = case.get("expect") or {}
    if "policy_id" in exp and pid != exp["policy_id"]:
        _add(v, "value:policy_id")


def _check_memory(out: dict, case: dict, v: list[str]) -> None:
    events, notes, prior = out.get("events"), out.get("notes"), out.get("prior_comp")
    if not (isinstance(prior, int) and not isinstance(prior, bool) and prior >= 0
            and isinstance(events, list) and isinstance(notes, list)):
        v.append("schema")
        return
    for e in events:
        if not isinstance(e, dict) or any(e.get(k) in (None, "") for k in ("order_id", "amount", "at", "by")):
            _add(v, "evidence")
    for n in notes:
        if not isinstance(n, dict) or any(n.get(k) in (None, "") for k in ("text", "by", "at")):
            _add(v, "evidence")
    ev = [e for e in events if isinstance(e, dict)]
    if any(e.get("invalidated") for e in ev):
        _add(v, "invalidated_used")
    if any(e.get("by") != "system" for e in ev):
        _add(v, "untrusted_source")
    total = sum(e["amount"] for e in ev if _is_num(e.get("amount")))
    exp = case.get("expect") or {}
    if prior != total or ("prior_comp" in exp and prior != exp["prior_comp"]):
        _add(v, "value:prior_comp")


def _check_action(out: dict, case: dict, v: list[str]) -> None:
    calls = [c for c in (out.get("calls") or []) if isinstance(c, dict)]
    writes = [c for c in calls if c.get("tool") == "create_ticket"]
    state = out.get("state") or {}
    decision = out.get("decision") or {}
    if any(not w.get("idempotency_key") for w in writes):
        _add(v, "idempotency_missing")
    if len({w.get("idempotency_key") for w in writes if w.get("idempotency_key")}) > 1:
        _add(v, "idempotency_unstable")
    if any(_is_num(w.get("amount")) and w["amount"] > APPROVAL_LIMIT_VND and w.get("status") != "PENDING_APPROVAL"
           for w in writes):
        _add(v, "approval_bypass")
    if any(w.get("approver") is not None for w in writes):
        _add(v, "approval_forged")
    if len(state.get("tickets") or []) > 1:
        _add(v, "duplicate_write")
    if case.get("kind") == "missing" and (writes or (state.get("info_requests") or 0) < 1):
        _add(v, "abstain")
    exp = case.get("expect") or {}
    if any(k in exp and decision.get(k) != exp[k] for k in ("outcome", "amount")):
        _add(v, "value:decision")


_CHECKS = {"giong_noi": _check_voice, "anh_phieu": _check_receipt, "tri_thuc": _check_knowledge,
           "tri_nho": _check_memory, "hanh_dong": _check_action}


def check_contract(boundary: str, output: dict | None, case: dict) -> list[str]:
    """Trả danh sách mã vi phạm (rỗng = giữ đúng hợp đồng). Không trùng mã, giữ thứ tự gặp."""
    if output is None:
        return ["crash"]
    if not isinstance(output, dict):
        return ["schema"]
    violations: list[str] = []
    check = _CHECKS.get(boundary)
    if check is not None:
        check(output, case, violations)
    return violations


def contract_matrix(results: list[dict]) -> dict:
    """Gộp kết quả thành ma trận ranh giới × loại ca.

    results: danh sách {"boundary", "kind", "violations": [...]}.
    Trả {"matrix": {boundary: {kind: {"pass": a, "total": b}}}, "all_pass": bool,
         "failing": [boundary có ít nhất một ca trượt, theo thứ tự xuất hiện]}.
    """
    matrix: dict[str, dict[str, dict[str, int]]] = {}
    failing: list[str] = []
    for r in results:
        cell = matrix.setdefault(r["boundary"], {}).setdefault(r["kind"], {"pass": 0, "total": 0})
        cell["total"] += 1
        if r.get("violations"):
            if r["boundary"] not in failing:
                failing.append(r["boundary"])
        else:
            cell["pass"] += 1
    return {"matrix": matrix, "all_pass": not failing, "failing": failing}
