"""Vòng lặp Helpdesk Agent viết tay, theo demo s1_03 (vòng lặp + ngân sách bước)
và s1_04 (bộ phát hiện lặp do harness đếm, không hỏi model "xong chưa").

Một vòng gồm 5 chặng; chỉ chặng 2 là của model, còn lại là harness (code của mình):
  1. dựng ngữ cảnh -> 2. model chọn hành động -> 3. harness gọi tool
  -> 4. ghi kết quả vào lịch sử + trace -> 5. xét điều kiện dừng
"""
import json
from dataclasses import dataclass, field

from common.llm import assistant_msg, chat, tool_msg
from helpdesk.classifier import classify_intent
from helpdesk.fake_model import fake_agent
from helpdesk.prompts import agent_system
from helpdesk.schemas import IntentResult
from helpdesk.tools import SCHEMAS, TOOLS

HANDOFF_MSG = ("Dạ xin lỗi anh/chị, em chưa xử lý được yêu cầu này. Em đã chuyển cho nhân viên "
               "của Vườn Đào Xuân An, nhân viên sẽ liên hệ lại sớm ạ.")
# Intent cần nhân viên (tool ghi / RAG / người duyệt sẽ có ở các buổi sau).
NEEDS_HUMAN = {"doi_tra_khieu_nai", "hoi_chinh_sach", "thay_doi_don"}


@dataclass
class AgentResult:
    status: str                 # done | budget_exhausted | loop_detected
    answer: str                 # câu gửi cho khách
    steps: int                  # số lần gọi model trong vòng lặp
    intent: IntentResult
    handoff: bool               # harness đánh dấu cần nhân viên xử lý tiếp
    trace: list = field(default_factory=list)


def _short(obj, limit=300):
    s = json.dumps(obj, ensure_ascii=False)
    return s if len(s) <= limit else s[:limit] + "..."


def execute(call, tools):
    """Harness thực thi: chỉ chạy tool có trong registry; lỗi trả về cho model, không làm sập vòng lặp."""
    fn = tools.get(call["name"])
    if fn is None:
        return {"error": f"Tool '{call['name']}' không tồn tại", "goi_y": f"Chỉ dùng: {', '.join(tools)}"}
    try:
        return fn(**call["args"])
    except TypeError as e:
        return {"error": f"Sai tham số cho {call['name']}: {e}", "goi_y": "Xem lại schema tham số của tool"}
    except Exception as e:  # noqa: BLE001  tool hỏng bất ngờ cũng chỉ là một observation
        return {"error": f"Tool {call['name']} lỗi: {e}", "goi_y": "Đừng gọi lại; báo khách và chuyển nhân viên"}


def call_key(call):
    """Khoá nhận diện một hành động: cùng tên tool + cùng tham số (thứ tự key không quan trọng)."""
    return call["name"] + json.dumps(call["args"], sort_keys=True, ensure_ascii=False)


def run_agent(question, budget=6, max_repeats=2, tools=TOOLS, schemas=SCHEMAS, fake=fake_agent) -> AgentResult:
    """max_repeats: số lần tối đa một (tool, args) được chạy; None hoặc 0 thì tắt bộ phát hiện lặp."""
    intent = classify_intent(question)                                    # tính năng 1
    trace = [f"intent: {intent.model_dump_json()}"]
    messages = [{"role": "system", "content": agent_system(intent)},
                {"role": "user", "content": question}]
    seen = {}                                                             # (tool, args) -> số lần đã gọi

    def stop(status, answer, step):
        handoff = status != "done" or intent.intent in NEEDS_HUMAN
        trace.append(f"stop: {status} sau {step} bước" + (" -> chuyển nhân viên" if handoff else ""))
        return AgentResult(status, answer, step, intent, handoff, trace)

    for step in range(1, budget + 1):                                     # điều kiện dừng: ngân sách bước
        reply = chat(messages, schemas, fake=fake)                        # model chọn hành động tiếp theo
        messages.append(assistant_msg(reply))
        if not reply["tool_calls"]:                                       # điều kiện dừng: trả lời cuối
            trace.append(f"step {step}: trả lời cuối")
            return stop("done", (reply["content"] or "").strip() or HANDOFF_MSG, step)
        for call in reply["tool_calls"]:                                  # harness gọi tool
            key = call_key(call)
            seen[key] = seen.get(key, 0) + 1
            if max_repeats and seen[key] > max_repeats:                   # bộ phát hiện lặp
                trace.append(f"step {step}: {call['name']}({_short(call['args'])}) lặp lần {seen[key]} "
                             f"> max_repeats={max_repeats}, không chạy")
                return stop("loop_detected", HANDOFF_MSG, step)
            result = execute(call, tools)
            trace.append(f"step {step}: {call['name']}({_short(call['args'])}) -> {_short(result)}")
            messages.append(tool_msg(call["id"], result))
    # Hết ngân sách mà chưa có câu trả lời: báo thật, không giả vờ đã xong.
    return stop("budget_exhausted", HANDOFF_MSG, budget)
