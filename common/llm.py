"""Wrapper gọi LLM, chỉnh từ common/llm.py trong demo của khoá.

Mặc định: OFFLINE. Mỗi chỗ gọi truyền một hàm `fake(messages, tools)` đóng vai model theo
luật cố định, nên chạy lần nào cũng giống nhau, không cần key, không cần mạng.

Model thật: `python main.py ... --real` (hoặc đặt HELPDESK_REAL=1). Cấu hình đọc từ .env ở gốc repo:
    OPENAI_BASE_URL=...   # endpoint OpenAI-compatible của khoa
    OPENAI_API_KEY=...    # key thầy cấp (KHÔNG commit)
    LLM_MODEL=...         # tên model

Mọi lời gọi đều trả về cùng một dạng:
    {"content": str | None, "tool_calls": [{"id": str, "name": str, "args": dict}]}
"""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_env(path=ROOT / ".env"):
    """Đọc .env kiểu KEY=VALUE, không cần thêm thư viện."""
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


_load_env()
REAL = os.environ.get("HELPDESK_REAL") == "1"
MODEL = os.environ.get("LLM_MODEL", "")
_JSON_SCHEMA_OK = True          # đổi thành False nếu server không hỗ trợ response_format json_schema


def set_real(on: bool = True):
    """Bật/tắt model thật (main.py gọi khi có cờ --real)."""
    global REAL
    REAL = on


def mode():
    return f"REAL model: {MODEL}" if REAL else "OFFLINE fake model"


def _client():
    missing = [k for k in ("OPENAI_BASE_URL", "OPENAI_API_KEY", "LLM_MODEL") if not os.environ.get(k)]
    if missing:
        raise RuntimeError(f"Thiếu {', '.join(missing)} trong .env (xem .env.example)")
    from openai import OpenAI
    return OpenAI(base_url=os.environ["OPENAI_BASE_URL"], api_key=os.environ["OPENAI_API_KEY"],
                  timeout=60, max_retries=2)


def tool_schema(name, description, properties, required=None):
    """Tạo định nghĩa tool theo kiểu OpenAI."""
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": properties,
                       "required": list(properties) if required is None else required}}}


def chat(messages, tools=None, fake=None, json_schema=None):
    """Gửi messages cho model (mặc định là model giả) và trả về reply đã chuẩn hoá."""
    global _JSON_SCHEMA_OK
    if not REAL:
        return fake(messages, tools)
    from openai import BadRequestError
    kw = {"model": MODEL, "messages": messages, "temperature": 0}
    if tools:
        kw["tools"] = tools
    if json_schema and _JSON_SCHEMA_OK:
        kw["response_format"] = {"type": "json_schema",
                                 "json_schema": {"name": "out", "schema": json_schema}}
    client = _client()
    try:
        resp = client.chat.completions.create(**kw)
    except BadRequestError:
        if "response_format" not in kw:
            raise
        # Server không nhận json_schema: bỏ ràng buộc, dựa vào prompt + validate + retry.
        _JSON_SCHEMA_OK = False
        kw.pop("response_format")
        resp = client.chat.completions.create(**kw)
    msg = resp.choices[0].message
    calls = [{"id": c.id, "name": c.function.name, "args": _parse_args(c.function.arguments)}
             for c in (msg.tool_calls or [])]
    return {"content": msg.content, "tool_calls": calls}


def _parse_args(raw):
    """Tham số tool là chuỗi JSON; chuỗi hỏng thì giữ lại để harness báo lỗi cho model."""
    try:
        args = json.loads(raw or "{}")
        return args if isinstance(args, dict) else {"_raw": raw}
    except json.JSONDecodeError:
        return {"_raw": raw}


def assistant_msg(reply):
    """Đổi reply thành message để nối vào lịch sử."""
    m = {"role": "assistant", "content": reply["content"]}
    if reply["tool_calls"]:
        m["tool_calls"] = [{"id": c["id"], "type": "function",
                            "function": {"name": c["name"], "arguments": json.dumps(c["args"], ensure_ascii=False)}}
                           for c in reply["tool_calls"]]
    return m


def tool_msg(call_id, result):
    return {"role": "tool", "tool_call_id": call_id, "content": json.dumps(result, ensure_ascii=False)}


def last_user(messages):
    return next(m["content"] for m in reversed(messages) if m["role"] == "user")


def tool_results(messages):
    """Mọi kết quả tool đã thấy, dạng JSON đã parse."""
    return [json.loads(m["content"]) for m in messages if m["role"] == "tool"]
