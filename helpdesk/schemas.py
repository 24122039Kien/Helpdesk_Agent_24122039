"""Schema phân loại ý định (tính năng 1): model trả dữ liệu có cấu trúc, code tin được.

Schema chỉ kiểm CẤU TRÚC (đủ field, đúng kiểu, đúng enum), không kiểm nội dung có đúng hay không.
"""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Intent = Literal[
    "tra_don_hang",        # hỏi trạng thái / ngày giao đơn
    "kiem_tra_ton_kho",    # hỏi còn hàng, giá, kích thước
    "doi_tra_khieu_nai",   # cây hỏng, giao sai, muốn đổi
    "hoi_chinh_sach",      # phí ship, bảo hành nụ, thanh toán
    "thay_doi_don",        # đổi ngày giao, địa chỉ, huỷ đơn
    "khac",                # ngoài phạm vi helpdesk
]


class IntentResult(BaseModel):
    """Kết quả phân loại một tin nhắn của khách."""

    model_config = ConfigDict(extra="forbid")      # JSON Schema có additionalProperties: false

    intent: Intent = Field(description="Loại yêu cầu của khách")
    order_id: str | None = Field(None, description="Mã đơn dạng DT + 4 chữ số, ví dụ DT1024; null nếu khách không nêu")
    phone: str | None = Field(None, description="SĐT di động Việt Nam 10 số bắt đầu bằng 0; null nếu khách không nêu")
    reason: str = Field(description="Lý do phân loại, một câu ngắn", max_length=200)
