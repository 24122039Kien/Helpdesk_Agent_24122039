"""Schema phân loại ý định (tính năng 1): model trả dữ liệu có cấu trúc, code tin được.

Schema chỉ kiểm CẤU TRÚC (đủ field, đúng kiểu, đúng enum), không kiểm nội dung có đúng hay không.
"""
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ORDER_ID_RE = re.compile(r"^DT\d{4}$")
PHONE_RE = re.compile(r"^0\d{9}$")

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

    @field_validator("order_id", mode="before")
    @classmethod
    def normalize_order_id(cls, v):
        """'dt 1024', 'Dt-1024' -> 'DT1024'. Sai định dạng thì báo lỗi để model sửa (retry)."""
        if v is None or (isinstance(v, str) and not v.strip()):
            return None
        s = re.sub(r"[\s\-_.#]", "", str(v)).upper()
        if not ORDER_ID_RE.match(s):
            raise ValueError(f"order_id phải có dạng DT + 4 chữ số (ví dụ DT1024), nhận được {v!r}")
        return s

    @field_validator("phone", mode="before")
    @classmethod
    def normalize_phone(cls, v):
        """'0912 345 678', '+84 912.345.678' -> '0912345678'."""
        if v is None or (isinstance(v, str) and not v.strip()):
            return None
        s = re.sub(r"[\s\-.()]", "", str(v))
        if s.startswith("+84"):
            s = "0" + s[3:]
        elif s.startswith("84") and len(s) == 11:
            s = "0" + s[2:]
        if not PHONE_RE.match(s):
            raise ValueError(f"phone phải là số di động 10 chữ số bắt đầu bằng 0, nhận được {v!r}")
        return s
