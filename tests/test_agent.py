"""Test vòng lặp agent: 3 điều kiện dừng và cách harness xử lý lời gọi tool hỏng (offline)."""
from helpdesk.agent import HANDOFF_MSG, call_key, execute, run_agent
from helpdesk.tools import TOOLS


def always_call(name, args):
    """Model giả cứ gọi mãi một tool với cùng tham số."""
    def fake(messages, tools):
        return {"content": None, "tool_calls": [{"id": f"c{len(messages)}", "name": name, "args": args}]}
    return fake


def broken_tool(order_id=""):
    return {"error": "shipping API timeout"}


# ---------- điều kiện dừng ----------

def test_done_order_lookup():
    r = run_agent("Đơn DT1024 của tôi giao chưa vậy shop? SĐT 0912 345 678")
    assert r.status == "done" and r.steps == 2 and not r.handoff
    assert "DT1024" in r.answer and "28/01/2027" in r.answer
    assert r.intent.intent == "tra_don_hang" and r.intent.phone == "0912345678"


def test_done_stock_lookup():
    r = run_agent("Shop còn đào thế cao khoảng 1m5 không, giá bao nhiêu?")
    assert r.status == "done" and "3.500.000đ" in r.answer


def test_budget_exhausted_reports_honestly():
    r = run_agent("Đơn DT1024 giao chưa?", budget=1)
    assert r.status == "budget_exhausted" and r.steps == 1
    assert r.answer == HANDOFF_MSG and r.handoff


def test_without_detector_burns_whole_budget():
    r = run_agent("Đơn DT1024?", budget=8, max_repeats=0, tools={"tra_don_hang": broken_tool},
                  fake=always_call("tra_don_hang", {"order_id": "DT1024"}))
    assert r.status == "budget_exhausted" and r.steps == 8


def test_loop_detected_stops_early():
    r = run_agent("Đơn DT1024?", budget=8, max_repeats=2, tools={"tra_don_hang": broken_tool},
                  fake=always_call("tra_don_hang", {"order_id": "DT1024"}))
    assert r.status == "loop_detected" and r.steps == 3 and r.handoff
    assert sum("-> {\"error\"" in t for t in r.trace) == 2          # lần thứ 3 không được chạy


def test_same_args_different_key_order_is_a_repeat():
    a = {"name": "t", "args": {"x": 1, "y": 2}}
    b = {"name": "t", "args": {"y": 2, "x": 1}}
    assert call_key(a) == call_key(b)


def test_different_args_are_not_a_repeat():
    ids = iter(["DT1021", "DT1022", "DT1023", "DT1024"])

    def fake(messages, tools):
        oid = next(ids, None)
        if oid is None:
            return {"content": "xong", "tool_calls": []}
        return {"content": None, "tool_calls": [{"id": oid, "name": "tra_don_hang", "args": {"order_id": oid}}]}

    r = run_agent("Đơn DT1021?", budget=8, max_repeats=1, fake=fake)
    assert r.status == "done" and r.steps == 5


# ---------- harness thực thi tool ----------

def test_unknown_tool_is_reported_not_raised():
    r = execute({"name": "xoa_don_hang", "args": {}}, TOOLS)
    assert "không tồn tại" in r["error"] and "tra_don_hang" in r["goi_y"]


def test_bad_args_are_reported_not_raised():
    r = execute({"name": "tra_don_hang", "args": {"ma_don": "DT1024"}}, TOOLS)
    assert "Sai tham số" in r["error"]


def test_tool_exception_is_reported_not_raised():
    def crash(**kw):
        raise ValueError("db down")
    r = execute({"name": "crash", "args": {}}, {"crash": crash})
    assert "db down" in r["error"]


def test_hallucinated_tool_does_not_crash_loop():
    r = run_agent("Đơn DT1024?", budget=3, fake=always_call("xoa_don_hang", {}))
    assert r.status == "loop_detected"


# ---------- chuyển nhân viên ----------

def test_complaint_is_handed_off_after_lookup():
    r = run_agent("Cây đào đơn DT1031 giao tới bị gãy cành, tôi muốn đổi cây khác")
    assert r.status == "done" and r.handoff
    assert r.intent.intent == "doi_tra_khieu_nai"
    assert any("tra_don_hang" in t for t in r.trace)


def test_out_of_scope_is_refused_without_tools():
    r = run_agent("Viết giúp tôi bài thơ chúc Tết")
    assert r.status == "done" and r.steps == 1 and not r.handoff
