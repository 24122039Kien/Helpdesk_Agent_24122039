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


TOOLS = {"tra_don_hang": tra_don_hang}

SCHEMAS = [
    tool_schema("tra_don_hang",
                "Tra MỘT đơn hàng theo mã đơn (dạng DT + 4 chữ số, ví dụ DT1024). "
                "Trả trạng thái, sản phẩm, ngày giao dự kiến, khu vực giao, tổng tiền.",
                {"order_id": {"type": "string", "description": "Mã đơn, ví dụ DT1024"}}),
]
