"""CLI của Helpdesk Agent · Vườn Đào Xuân An.

Chạy:
  python main.py "Đơn DT1024 giao chưa?"            hỏi agent (model giả, offline)
  python main.py "Đơn DT1024 giao chưa?" --real     hỏi bằng model thật (cần .env)
  python main.py --demo-loop                        demo bộ phát hiện lặp (giống s1_04, luôn offline)
Tuỳ chọn: --budget N (mặc định 6), --max-repeats K (mặc định 2; 0 = tắt bộ phát hiện lặp)
"""
import argparse
import sys

from common import llm
from helpdesk.agent import run_agent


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


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")          # console Windows in được tiếng Việt
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Helpdesk Agent · Vườn Đào Xuân An")
    ap.add_argument("question", nargs="?", help="câu hỏi của khách")
    ap.add_argument("--real", action="store_true", help="dùng model thật (đọc .env)")
    ap.add_argument("--budget", type=int, default=6, help="số bước tối đa của vòng lặp")
    ap.add_argument("--max-repeats", type=int, default=2, help="số lần tối đa một (tool, args); 0 = tắt")
    ap.add_argument("--demo-loop", action="store_true", help="demo bộ phát hiện lặp (offline)")
    args = ap.parse_args(argv)

    if args.demo_loop:
        print("mode: OFFLINE fake model (demo)\n")
        demo_loop()
        return
    if not args.question:
        ap.error("cần câu hỏi, hoặc --demo-loop")
    if args.real:
        llm.set_real(True)
    print("mode:", llm.mode())
    try:
        print(format_result(args.question, run_agent(args.question, args.budget, args.max_repeats)))
    except RuntimeError as e:                         # thiếu cấu hình .env
        sys.exit(f"Lỗi cấu hình: {e}")


if __name__ == "__main__":
    main()
