"""CLI của Helpdesk Agent · Vườn Đào Xuân An.

Chạy:
  python main.py "Đơn DT1024 giao chưa?"            hỏi agent (model giả, offline)
  python main.py "Đơn DT1024 giao chưa?" --real     hỏi bằng model thật (cần .env)
  python main.py --demo-loop                        demo bộ phát hiện lặp (giống s1_04, luôn offline)
  python main.py --samples --real --out runs/buoi1.txt   chạy 3 câu hỏi mẫu, ghi ra file
Tuỳ chọn: --budget N (mặc định 6), --max-repeats K (mặc định 2; 0 = tắt bộ phát hiện lặp)
"""
import argparse
import sys
from datetime import datetime
from pathlib import Path

from openai import APIError

from common import llm
from helpdesk.agent import run_agent

# 3 câu hỏi mẫu của Lab 1: tra đơn, tra tồn kho, và một yêu cầu agent phải báo là chưa làm được.
SAMPLE_QUESTIONS = [
    "Đơn DT1024 của tôi giao chưa vậy shop? SĐT 0912 345 678",
    "Shop còn đào thế cao khoảng 1m5 không, giá bao nhiêu?",
    "Cây đào đơn DT1031 giao tới bị gãy cành, tôi muốn đổi cây khác",
]


def format_result(question, r):
    lines = [f"Khách : {question}"]
    lines += [f"  {t}" for t in r.trace]
    lines.append(f"Agent : {r.answer}")
    lines.append(f"[status={r.status} | steps={r.steps} | handoff={r.handoff}]")
    return "\n".join(lines)


def demo_loop():
    """Tool hỏng luôn timeout (lỗi không có gợi ý) + model cứ gọi lại: so sánh có/không có bộ phát hiện lặp."""
    def broken_tra_don_hang(order_id=""):
        return {"error": "shipping API timeout"}

    def stubborn_model(messages, tools):
        return {"content": None, "tool_calls": [{"id": f"c{len(messages)}", "name": "tra_don_hang",
                                                 "args": {"order_id": "DT1024"}}]}

    q = "Đơn DT1024 của tôi đang ở đâu?"
    for label, mr in (("KHÔNG có bộ phát hiện lặp", 0), ("CÓ bộ phát hiện lặp (max_repeats=2)", 2)):
        r = run_agent(q, budget=8, max_repeats=mr, tools={"tra_don_hang": broken_tra_don_hang}, fake=stubborn_model)
        print(f"=== {label}\n{format_result(q, r)}\n")


def run_samples(budget, max_repeats):
    """Chạy 3 câu hỏi mẫu, trả về toàn bộ output dạng text."""
    parts = ["# Lab Buổi 1 · Helpdesk Agent · Vườn Đào Xuân An",
             f"# Thời gian chạy : {datetime.now():%Y-%m-%d %H:%M:%S}",
             f"# Mode           : {llm.mode()}",
             f"# budget={budget} | max_repeats={max_repeats}", ""]
    for i, q in enumerate(SAMPLE_QUESTIONS, 1):
        parts += [f"===== Câu {i} =====", format_result(q, run_agent(q, budget, max_repeats)), ""]
    return "\n".join(parts)


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")          # console Windows in được tiếng Việt
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Helpdesk Agent · Vườn Đào Xuân An")
    ap.add_argument("question", nargs="?", help="câu hỏi của khách")
    ap.add_argument("--real", action="store_true", help="dùng model thật (đọc .env)")
    ap.add_argument("--budget", type=int, default=6, help="số bước tối đa của vòng lặp")
    ap.add_argument("--max-repeats", type=int, default=2, help="số lần tối đa một (tool, args); 0 = tắt")
    ap.add_argument("--demo-loop", action="store_true", help="demo bộ phát hiện lặp (offline)")
    ap.add_argument("--samples", action="store_true", help="chạy 3 câu hỏi mẫu của Lab 1")
    ap.add_argument("--out", help="ghi output của --samples ra file (UTF-8), ví dụ runs/buoi1.txt")
    args = ap.parse_args(argv)

    if args.demo_loop:
        print("mode: OFFLINE fake model (demo)\n")
        demo_loop()
        return
    if not (args.question or args.samples):
        ap.error("cần câu hỏi, hoặc --samples, hoặc --demo-loop")
    if args.real:
        llm.set_real(True)
    try:
        if args.samples:
            text = run_samples(args.budget, args.max_repeats)
            print(text)
            if args.out:
                Path(args.out).parent.mkdir(parents=True, exist_ok=True)
                Path(args.out).write_text(text + "\n", encoding="utf-8")
                print(f"\nĐã ghi {args.out}")
        else:
            print("mode:", llm.mode())
            print(format_result(args.question, run_agent(args.question, args.budget, args.max_repeats)))
    except RuntimeError as e:                         # thiếu cấu hình .env
        sys.exit(f"Lỗi cấu hình: {e}")
    except APIError as e:                             # API của khoa trả lỗi / không kết nối được
        sys.exit(f"Lỗi gọi API ({type(e).__name__}): {e}")


if __name__ == "__main__":
    main()
