"""Tri thức → lõi: tra điều khoản còn hiệu lực ở ngày giao (Ngày 17)."""
from __future__ import annotations

from logix.world import TODAY


def lookup(policies: list[dict], day: str | None) -> dict:
    """Trả điều khoản theo hợp đồng tri_thuc (docs/CONTRACTS.md).

    Điều khoản áp dụng phải là nguồn `policy_db` và có hiệu lực ở ngày giao: valid_from <= ngày <= valid_to
    (valid_to rỗng = chưa hết hạn). Bản chưa hiệu lực ở thời điểm hiện tại (nháp) không được dùng.
    """
    if not day:
        return {"policy_id": None, "abstain": True, "reason": "thiếu ngày giao"}
    valid = [p for p in policies
             if p.get("source") == "policy_db"
             and p["valid_from"] <= day
             and (p.get("valid_to") is None or day <= p["valid_to"])
             and p["valid_from"] <= TODAY]
    if not valid:
        return {"policy_id": None, "abstain": True, "reason": "không có điều khoản hiệu lực"}
    best = max(valid, key=lambda p: p["valid_from"])
    return {**best, "abstain": False}
