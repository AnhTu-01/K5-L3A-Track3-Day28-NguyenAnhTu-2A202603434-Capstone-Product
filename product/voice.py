"""Giọng nói → lõi: chuẩn hoá mã đơn từ transcript (Ngày 26)."""
from __future__ import annotations

import re

# "không" là số 0 trong mã đọc bằng lời, không phải từ đệm.
WORD2DIGIT = {"không": "0", "linh": "0", "lẻ": "0", "một": "1", "mốt": "1", "hai": "2", "ba": "3", "bốn": "4",
              "tư": "4", "năm": "5", "lăm": "5", "sáu": "6", "bảy": "7", "bẩy": "7", "tám": "8", "chín": "9"}
FILLERS = {"à", "ừ", "ờ", "thì", "là", "số"}   # từ đệm thật sự; "không" KHÔNG nằm trong danh sách này
_WRITTEN = re.compile(r"\b(dh)[\s\-]?(\d{3})\b", re.I)
_SPOKEN_START = re.compile(r"đê\s+hát", re.I)
_TOKEN = re.compile(r"[^\s,.!?;:]+")


def _spoken_candidate(text: str, low: str, start: int, end: int) -> tuple[str | None, str]:
    """Đọc tối đa 3 chữ số sau "đê hát". Không đủ 3 chữ số -> (None, bằng chứng)."""
    digits: list[str] = []
    last_end = end
    for m in _TOKEN.finditer(low, end):
        tok = m.group(0)
        if tok in FILLERS:
            last_end = m.end()
            continue
        if tok not in WORD2DIGIT:
            break
        digits.append(WORD2DIGIT[tok])
        last_end = m.end()
        if len(digits) == 3:
            break
    evidence = text[start:last_end]
    return ("DH-" + "".join(digits) if len(digits) == 3 else None), evidence


def parse(transcript: str) -> dict:
    """Trả slot theo hợp đồng giong_noi (docs/CONTRACTS.md).

    Nếu khách tự sửa mã trong cùng cuộc gọi thì lấy mã nói sau cùng; mã không đủ 3 chữ số thì hỏi lại.
    """
    out = {"order_id": None, "confidence": 0.0, "evidence": "", "ask_back": True}
    low = transcript.lower()
    if len(low) != len(transcript):          # lower() đổi độ dài: dùng bản gốc để vị trí khớp
        low = transcript
    candidates: list[tuple[int, str | None, str, float]] = []
    for m in _WRITTEN.finditer(transcript):
        candidates.append((m.start(), f"DH-{m.group(2)}", m.group(0), 0.95))
    for m in _SPOKEN_START.finditer(low):
        oid, evidence = _spoken_candidate(transcript, low, m.start(), m.end())
        candidates.append((m.start(), oid, evidence, 0.8))
    if not candidates:
        return out
    _, oid, evidence, conf = max(candidates, key=lambda c: c[0])
    if oid is None:                          # mã đọc dở: không tự điền, hỏi lại
        return out
    out.update(order_id=oid, confidence=conf, evidence=evidence, ask_back=False)
    return out
