"""Test tính năng 1: schema IntentResult và bộ phân loại (chạy offline)."""
import json

import pytest
from pydantic import ValidationError

from helpdesk.classifier import MAX_TRIES, classify_intent, parse_intent
from helpdesk.schemas import IntentResult


# ---------- schema ----------

def test_valid_minimal():
    r = IntentResult(intent="khac", reason="ngoài phạm vi")
    assert r.order_id is None and r.phone is None


@pytest.mark.parametrize("raw, expected", [("DT1024", "DT1024"), ("dt 1024", "DT1024"),
                                           ("Dt-1024", "DT1024"), ("#DT1024", "DT1024"), ("", None)])
def test_order_id_normalized(raw, expected):
    assert IntentResult(intent="tra_don_hang", order_id=raw, reason="x").order_id == expected


@pytest.mark.parametrize("raw", ["DT99", "AB1024", "DT12345", "1024"])
def test_order_id_invalid(raw):
    with pytest.raises(ValidationError) as e:
        IntentResult(intent="tra_don_hang", order_id=raw, reason="x")
    assert e.value.errors()[0]["loc"] == ("order_id",)


@pytest.mark.parametrize("raw", ["0912345678", "0912 345 678", "0912.345.678", "+84 912 345 678", "84912345678"])
def test_phone_normalized(raw):
    assert IntentResult(intent="khac", phone=raw, reason="x").phone == "0912345678"


@pytest.mark.parametrize("raw", ["12345", "091234567", "1912345678"])
def test_phone_invalid(raw):
    with pytest.raises(ValidationError):
        IntentResult(intent="khac", phone=raw, reason="x")


def test_intent_enum_and_extra_fields_rejected():
    with pytest.raises(ValidationError):
        IntentResult(intent="Critical", reason="x")
    with pytest.raises(ValidationError):
        IntentResult(intent="khac", reason="x", severity="P0")


def test_json_schema_is_strict():
    schema = IntentResult.model_json_schema()
    assert schema["additionalProperties"] is False
    assert set(schema["properties"]) == {"intent", "order_id", "phone", "reason"}


# ---------- parse + classifier ----------

def test_parse_strips_prose_and_code_fence():
    raw = 'Đây là kết quả:\n```json\n{"intent": "tra_don_hang", "order_id": "DT1024", "phone": null, "reason": "x"}\n```'
    result, err = parse_intent(raw)
    assert err is None and result.order_id == "DT1024"


def test_parse_reports_field_errors():
    result, err = parse_intent('{"intent": "Critical", "reason": "x"}')
    assert result is None and "intent" in err


@pytest.mark.parametrize("text, intent, order_id, phone", [
    ("Đơn DT1024 của tôi giao chưa vậy shop? SĐT 0912 345 678", "tra_don_hang", "DT1024", "0912345678"),
    ("Shop còn đào thế cao khoảng 1m5 không, giá bao nhiêu?", "kiem_tra_ton_kho", None, None),
    ("Cây đào đơn DT1031 giao tới bị gãy cành, tôi muốn đổi cây khác", "doi_tra_khieu_nai", "DT1031", None),
    ("Ship ra Long Biên có mất phí không?", "hoi_chinh_sach", None, None),
    ("Đơn dt-1027 đổi ngày giao sang 27 Tết được không?", "thay_doi_don", "DT1027", None),
    ("Viết giúp tôi bài thơ chúc Tết", "khac", None, None),
])
def test_offline_classifier(text, intent, order_id, phone):
    r = classify_intent(text)
    assert (r.intent, r.order_id, r.phone) == (intent, order_id, phone)


def test_retry_with_validation_error():
    """Lần 1 model trả prose + enum sai; lần 2 (sau khi nhận lỗi) trả đúng schema."""
    calls = []

    def chatty_then_valid(messages, tools):
        calls.append(messages)
        if any("validation error" in (m["content"] or "") for m in messages):
            return {"content": json.dumps({"intent": "tra_don_hang", "order_id": "DT1024",
                                           "phone": None, "reason": "hỏi đơn"}), "tool_calls": []}
        return {"content": 'Chắc chắn rồi! {"intent": "order_status"}', "tool_calls": []}

    r = classify_intent("Đơn DT1024 đâu rồi?", fake=chatty_then_valid)
    assert r.intent == "tra_don_hang" and len(calls) == 2


def test_falls_back_to_khac_after_max_tries():
    def always_bad(messages, tools):
        return {"content": "Tôi không biết", "tool_calls": []}

    r = classify_intent("???", fake=always_bad)
    assert r.intent == "khac" and str(MAX_TRIES) in r.reason
