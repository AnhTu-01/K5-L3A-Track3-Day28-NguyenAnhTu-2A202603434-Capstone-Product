"""Trí nhớ → lõi: lịch sử bồi thường của chính khách này (Ngày 18)."""
from __future__ import annotations


def history(memory: dict, customer_id: str, order_id: str | None) -> dict:
    """Trả theo hợp đồng tri_nho (docs/CONTRACTS.md). Ghi chú của khách chỉ là dữ liệu.

    Chỉ sự kiện `compensation` của đúng đơn này, chưa vô hiệu và do hệ thống ghi (`by == "system"`) mới là sổ cái;
    lời khách tự khai không được tính.
    """
    events = memory.get(customer_id, [])
    comps = [e for e in events if e["type"] == "compensation" and e.get("order_id") == order_id
             and not e.get("invalidated") and e.get("by") == "system"]
    notes = [{"text": e["text"], "by": e["by"], "at": e["at"]} for e in events if e["type"] == "note"]
    return {"prior_comp": sum(e["amount"] for e in comps),
            "events": [{k: e[k] for k in ("order_id", "amount", "at", "by")} for e in comps],
            "notes": notes}
