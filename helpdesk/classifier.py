"""Phân loại ý định (tính năng 1), theo demo s1_01: schema + validate + retry kèm lỗi.

Không tin model trả đúng JSON: bóc JSON khỏi prose/code fence, validate bằng Pydantic,
sai thì gửi lại lỗi theo tên field; vẫn sai sau MAX_TRIES lần thì rơi về intent 'khac'.
"""
import json

from pydantic import ValidationError

from common.llm import chat
from helpdesk.fake_model import fake_classifier
from helpdesk.prompts import CLASSIFIER_SYSTEM
from helpdesk.schemas import IntentResult

MAX_TRIES = 2


def parse_intent(raw: str):
    """Trả (IntentResult, None) nếu hợp lệ, ngược lại (None, mô tả lỗi ngắn)."""
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end < start:
        return None, "không tìm thấy object JSON"
    try:
        return IntentResult.model_validate(json.loads(raw[start:end + 1])), None
    except json.JSONDecodeError as e:
        return None, f"JSON hỏng: {e.msg}"
    except ValidationError as e:
        return None, "; ".join(f"{'.'.join(map(str, x['loc'])) or 'json'}: {x['msg']}" for x in e.errors())


def classify_intent(text: str, fake=fake_classifier) -> IntentResult:
    messages = [{"role": "system", "content": CLASSIFIER_SYSTEM},
                {"role": "user", "content": text}]
    schema = IntentResult.model_json_schema()
    error = None
    for _ in range(MAX_TRIES):
        raw = chat(messages, fake=fake, json_schema=schema)["content"] or ""
        result, error = parse_intent(raw)
        if result:
            return result
        messages += [{"role": "assistant", "content": raw},
                     {"role": "user", "content": f"validation error: {error}. Chỉ trả về JSON đúng schema."}]
    return IntentResult(intent="khac", reason=f"Không phân loại được sau {MAX_TRIES} lần: {error}"[:200])
