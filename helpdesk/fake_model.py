"""Model giả chạy offline: đóng vai LLM bằng luật cố định để demo và test không cần mạng.

Mỗi hàm có chữ ký fake(messages, tools) và trả về cùng dạng với common.llm.chat().
"""
import json
import re

from common.llm import last_user
from helpdesk.text import strip_accents

ORDER_RE = re.compile(r"\bdt\s*-?\s*(\d{4})\b", re.IGNORECASE)
PHONE_RE = re.compile(r"(?:\+84|\b0)(?:[\s.\-]?\d){9}\b")

# Thứ tự quan trọng: khiếu nại > thay đổi đơn > chính sách > tồn kho > tra đơn.
INTENT_KEYWORDS = [
    ("doi_tra_khieu_nai", ["gay", "dap", "heo", "hong", "doi cay", "tra hang", "khieu nai", "giao sai"]),
    ("thay_doi_don", ["doi ngay", "doi dia chi", "huy don", "giao sang", "doi sang"]),
    ("hoi_chinh_sach", ["phi ship", "ship", "bao hanh", "thanh toan", "chinh sach", "mien phi"]),
    ("kiem_tra_ton_kho", ["con", "ton kho", "gia bao nhieu", "bao nhieu tien", "co ban", "het hang"]),
    ("tra_don_hang", ["don hang", "giao chua", "dang o dau", "trang thai"]),
]


def _has_word(plain, phrase):
    """So khớp theo ranh giới từ: 'hong' không được khớp nhầm vào 'khong'."""
    return re.search(rf"\b{re.escape(phrase)}\b", plain) is not None


def extract_order_id(text):
    m = ORDER_RE.search(text)
    return f"DT{m.group(1)}" if m else None


def extract_phone(text):
    m = PHONE_RE.search(text)
    return m.group(0) if m else None


def guess_intent(text):
    plain = strip_accents(text)
    for intent, words in INTENT_KEYWORDS:
        if any(_has_word(plain, w) for w in words):
            return intent
    return "tra_don_hang" if extract_order_id(text) else "khac"


def fake_classifier(messages, tools):
    """Phân loại bằng regex + từ khoá, trả JSON như model thật làm với structured output."""
    text = last_user(messages)
    out = {"intent": guess_intent(text), "order_id": extract_order_id(text),
           "phone": extract_phone(text), "reason": "luật từ khoá của model giả"}
    return {"content": json.dumps(out, ensure_ascii=False), "tool_calls": []}
