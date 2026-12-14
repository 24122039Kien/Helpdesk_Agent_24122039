"""Tool chỉ đọc trên dữ liệu giả JSON (tính năng 2).

Nguyên tắc (bài giảng buổi 1):
- Observation gọn: chỉ trả field cần để quyết định, không trả nguyên bản ghi.
- Lỗi luôn kèm `goi_y`: nói rõ nên làm gì khác, để model không gọi lặp lại cùng một lời gọi hỏng.
"""
import json
import re
from pathlib import Path

from common.llm import tool_schema
from helpdesk.schemas import ORDER_ID_RE
from helpdesk.text import strip_accents

DATA_DIR = Path(__file__).resolve().parents[1] / "data"

TRANG_THAI = {
    "cho_xac_nhan": "Chờ shop xác nhận",
    "dang_chuan_bi": "Đang chuẩn bị cây",
    "dang_giao": "Đang giao",
    "da_giao": "Đã giao",
    "da_huy": "Đã huỷ",
}


def _load(name):
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def _mask_phone(phone):
    return phone[:4] + "***" + phone[-3:]


def tra_don_hang(order_id: str = "") -> dict:
    """Tra một đơn theo mã. Trả trạng thái, sản phẩm, ngày giao; không lộ địa chỉ đầy đủ."""
    oid = re.sub(r"[\s\-_.#]", "", str(order_id)).upper()
    if not ORDER_ID_RE.match(oid):
        return {"error": f"Mã đơn '{order_id}' sai định dạng",
                "goi_y": "Mã đơn có dạng DT + 4 chữ số, ví dụ DT1024. Hãy hỏi lại khách mã đơn, đừng đoán."}
    order = next((o for o in _load("orders.json") if o["order_id"] == oid), None)
    if order is None:
        return {"error": f"Không tìm thấy đơn {oid}",
                "goi_y": "Đừng gọi lại với cùng mã. Hãy nhờ khách kiểm tra lại mã đơn trong tin nhắn xác nhận."}
    result = {
        "order_id": oid,
        "trang_thai": order["trang_thai"],
        "trang_thai_mo_ta": TRANG_THAI[order["trang_thai"]],
        "san_pham": [f"{i['ten']} x{i['so_luong']}" for i in order["san_pham"]],
        "ngay_giao_du_kien": order["ngay_giao_du_kien"],
        "khu_vuc_giao": order["khu_vuc"],
        "tong_tien_vnd": order["tong_tien"],
        "phone_dat_hang": _mask_phone(order["phone"]),
    }
    if order.get("ghi_chu"):
        result["ghi_chu"] = order["ghi_chu"]
    return result


STOPWORDS = {"shop", "con", "khong", "gia", "bao", "nhieu", "cay", "loai", "cao", "khoang", "tam", "co",
             "ban", "mua", "muon", "toi", "cho", "hoi", "va", "nao", "hang"}
HEIGHT_RE = re.compile(r"(\d+)[.,]?(\d*)\s*m(?!m)(\d*)|(\d+)\s*cm")
MAX_RESULTS = 5


def _parse_heights(plain):
    """'1m5', '1m50', '1.5m', '2m', '150cm' -> chiều cao theo cm."""
    out = []
    for m in HEIGHT_RE.finditer(plain):
        if m.group(4):
            out.append(int(m.group(4)))
        else:
            frac = m.group(2) or m.group(3)                 # '1.5m' hoặc '1m5'
            out.append(int(m.group(1)) * 100 + (int(frac.ljust(2, "0")[:2]) if frac else 0))
    return out


def tra_ton_kho(ten_san_pham: str = "") -> dict:
    """Tìm sản phẩm theo từ khoá (không phân biệt dấu) và chiều cao; trả giá và số lượng còn."""
    plain = strip_accents(str(ten_san_pham))
    heights = _parse_heights(plain)
    words = {w for w in re.findall(r"[a-z]+", HEIGHT_RE.sub(" ", plain)) if w not in STOPWORDS}
    products = _load("inventory.json")
    scored = []
    for p in products:
        text = set(re.findall(r"[a-z]+", strip_accents(p["ten"] + " " + p["loai"])))
        score = len(words & text) + sum(1 for h in heights if abs(h - p["chieu_cao_cm"]) <= 10)
        if score:
            scored.append((score, p))
    if not scored:
        return {"error": f"Không có sản phẩm khớp '{ten_san_pham}'",
                "goi_y": "Shop đang bán: " + "; ".join(p["ten"] for p in products)
                         + ". Hãy gọi lại với tên gần đúng một sản phẩm ở trên, hoặc hỏi khách muốn loại nào."}
    best = max(s for s, _ in scored)
    matches = [p for s, p in scored if s == best]
    return {
        "so_ket_qua": len(matches),
        "ket_qua": [{"sku": p["sku"], "ten": p["ten"], "chieu_cao_cm": p["chieu_cao_cm"], "gia_vnd": p["gia_vnd"],
                     "so_luong_con": p["so_luong_con"],
                     "tinh_trang": "con_hang" if p["so_luong_con"] > 0 else "het_hang"}
                    for p in matches[:MAX_RESULTS]],
    }


TOOLS = {"tra_don_hang": tra_don_hang, "tra_ton_kho": tra_ton_kho}

SCHEMAS = [
    tool_schema("tra_don_hang",
                "Tra MỘT đơn hàng theo mã đơn (dạng DT + 4 chữ số, ví dụ DT1024). "
                "Trả trạng thái, sản phẩm, ngày giao dự kiến, khu vực giao, tổng tiền.",
                {"order_id": {"type": "string", "description": "Mã đơn, ví dụ DT1024"}}),
    tool_schema("tra_ton_kho",
                "Tra tồn kho và giá theo tên sản phẩm (có thể kèm chiều cao), ví dụ 'đào thế 1m5', 'đào cành', "
                "'chậu sứ'. Trả danh sách sản phẩm khớp với giá, số lượng còn và tình trạng còn/hết hàng.",
                {"ten_san_pham": {"type": "string", "description": "Tên hoặc loại sản phẩm, ví dụ 'đào thế 1m5'"}}),
]
