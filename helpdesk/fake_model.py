"""Model giả chạy offline: đóng vai LLM bằng luật cố định để demo và test không cần mạng.

Mỗi hàm có chữ ký fake(messages, tools) và trả về cùng dạng với common.llm.chat().
"""
import json
import re

from common.llm import last_user, tool_results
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


# ---------------- model giả cho vòng lặp agent ----------------

HANDOFF_NOTE = {
    "doi_tra_khieu_nai": "Em rất tiếc về sự cố. Yêu cầu đổi cây của anh/chị đã được chuyển cho nhân viên xử lý ạ.",
    "thay_doi_don": "Việc thay đổi đơn cần nhân viên xác nhận, em đã chuyển yêu cầu của anh/chị ạ.",
}


def _vn_date(iso):
    y, m, d = iso.split("-")
    return f"{d}/{m}/{y}"


def _vnd(n):
    return f"{n:,}".replace(",", ".") + "đ"


def _call(name, args, n):
    return {"content": None, "tool_calls": [{"id": f"call_{n}", "name": name, "args": args}]}


def _answer(text):
    return {"content": text, "tool_calls": []}


def _answer_order(r, intent):
    if "error" in r:
        return _answer(f"Dạ em chưa tra được đơn: {r['error']}. Anh/chị kiểm tra lại giúp em mã đơn dạng DTxxxx ạ.")
    text = (f"Dạ đơn {r['order_id']} ({', '.join(r['san_pham'])}) hiện ở trạng thái \"{r['trang_thai_mo_ta']}\", "
            f"ngày giao dự kiến {_vn_date(r['ngay_giao_du_kien'])}, khu vực {r['khu_vuc_giao']}.")
    return _answer(text + (" " + HANDOFF_NOTE[intent] if intent in HANDOFF_NOTE else ""))


def _answer_stock(r):
    if "error" in r:
        return _answer("Dạ shop chưa có sản phẩm anh/chị hỏi. " + r["goi_y"].split(". Hãy")[0] + ".")
    parts = [f"{p['ten']} giá {_vnd(p['gia_vnd'])}, "
             + (f"còn {p['so_luong_con']} cây" if p["so_luong_con"] else "hiện đã hết hàng")
             for p in r["ket_qua"]]
    return _answer("Dạ " + "; ".join(parts) + " ạ.")


def fake_agent(messages, tools):
    """Đóng vai model trong vòng lặp: bước đầu chọn tool theo ý định, có kết quả thì trả lời."""
    text = last_user(messages)
    intent, order_id = guess_intent(text), extract_order_id(text)
    seen = tool_results(messages)
    if not seen:
        if order_id and intent in ("tra_don_hang", "doi_tra_khieu_nai", "thay_doi_don"):
            return _call("tra_don_hang", {"order_id": order_id}, 1)
        if intent == "kiem_tra_ton_kho":
            return _call("tra_ton_kho", {"ten_san_pham": text}, 1)
        if intent in ("tra_don_hang", "doi_tra_khieu_nai", "thay_doi_don"):
            return _answer("Dạ anh/chị cho em xin mã đơn (dạng DTxxxx) để em kiểm tra ạ.")
        if intent == "hoi_chinh_sach":
            return _answer("Dạ em chưa tra cứu được chính sách này, em đã chuyển câu hỏi cho nhân viên "
                           "để trả lời anh/chị sớm ạ.")
        return _answer("Dạ em chỉ hỗ trợ được các câu hỏi về đơn hàng và sản phẩm đào Tết của shop ạ.")
    last = seen[-1]
    if intent == "kiem_tra_ton_kho":
        return _answer_stock(last)
    return _answer_order(last, intent)
