# CLAUDE.md

Hướng dẫn cho Claude Code khi làm việc trên repo này.

## Dự án

Helpdesk Agent cho **Vườn Đào Xuân An**, một shop bán đào Tết online hư cấu. Đây là project của khoá Agentic Engineering (Khoa CNTT, ĐH KHTN). Mỗi buổi lab mở rộng chính agent này:

| Buổi | Thêm gì |
|---|---|
| 1 | Phân loại ý định ra JSON (Pydantic), 2 tool tra cứu, vòng lặp có ngân sách bước và phát hiện lặp |
| 2 | Nhớ hội thoại nhiều lượt, tool chuẩn hoá, tool tạo ticket |
| 3 | Skill xử lý đổi trả, bộ eval 10 case chạy một lệnh |
| 4 | RAG trả lời chính sách có trích dẫn, MCP server bọc API đơn hàng |
| 5 | Hoàn tiền/đổi trả qua người duyệt, chặn prompt injection, audit log |

Kế hoạch chi tiết của lab hiện tại: [implementation_plan.md](implementation_plan.md).

Code mẫu tham chiếu của khoá (không nằm trong repo): `../demo_agentic_engineering.zip`, các file `session1/s1_0x_*.py` và `common/llm.py`. Code của repo bám theo phong cách các demo đó.

## Lệnh thường dùng

```bash
python -m venv .venv && .venv\Scripts\activate      # Windows
pip install -r requirements.txt

pytest -q                                           # chạy offline, không cần key
python main.py "Đơn DT1024 giao chưa?"              # hỏi agent, model giả
python main.py "Đơn DT1024 giao chưa?" --real       # model thật (cần .env)
python main.py --samples --real --out runs/buoi1.txt
python main.py --demo-loop                          # demo bộ phát hiện lặp (offline)
```

Tuỳ chọn của vòng lặp: `--budget N` (mặc định 6), `--max-repeats K` (mặc định 2).

## Kiến trúc

- `common/llm.py`: wrapper gọi LLM. Mặc định **offline**: mỗi chỗ gọi truyền một hàm `fake` đóng vai model. `--real` hoặc `HELPDESK_REAL=1` thì gọi API OpenAI-compatible của khoa. `chat()` luôn trả `{"content": str | None, "tool_calls": [{"id", "name", "args"}]}`.
- `helpdesk/schemas.py`: `IntentResult` (`intent`, `order_id`, `phone`, `reason`).
- `helpdesk/classifier.py`: structured output + validate + retry tối đa 2 lần, theo `s1_01`.
- `helpdesk/tools.py`: tool chỉ đọc trên `data/*.json`. `TOOLS` (tên → hàm) và `SCHEMAS` (OpenAI tool schema) phải luôn khớp nhau.
- `helpdesk/agent.py`: `run_agent()`, vòng lặp viết tay theo `s1_03` cộng bộ phát hiện lặp theo `s1_04`. Ba trạng thái dừng: `done`, `budget_exhausted`, `loop_detected`.
- `helpdesk/fake_model.py`: model giả cho classifier và agent; phải cập nhật khi đổi tên tool hoặc tham số.

## Nguyên tắc harness (từ bài giảng, không được phá)

1. **Model đề xuất, harness thực thi.** Chỉ chạy tool có trong `TOOLS`; tool lạ hoặc sai tham số thì trả lỗi về cho model, không raise làm sập vòng lặp.
2. **Điều kiện dừng do code kiểm tra**: ngân sách bước và bộ phát hiện lặp. Không hỏi model "xong chưa".
3. **Không bịa.** Hết ngân sách hoặc phát hiện lặp thì báo thật cho khách và chuyển nhân viên; trạng thái thật ghi trong trace.
4. **Observation gọn**: tool trả JSON nhỏ, chỉ field cần để quyết định. Lỗi luôn kèm `goi_y` để model biết làm gì khác.
5. **Schema kiểm cấu trúc, không kiểm nội dung**: validate bằng Pydantic, nhưng vẫn test hành vi bằng dữ liệu cụ thể.

## Quy ước

- Python 3.10 trở lên (máy dev dùng 3.12). Phụ thuộc: `pydantic`, `openai`, `pytest`; không thêm framework agent (LangChain, LangGraph) trừ khi lab yêu cầu.
- Tên hàm/biến tiếng Anh. Tên tool, intent và field dữ liệu nghiệp vụ dùng tiếng Việt không dấu (`tra_don_hang`, `so_luong_con`). Docstring và comment tiếng Việt.
- Agent trả lời khách bằng tiếng Việt, xưng "em" và gọi "anh/chị".
- Mã đơn có dạng `DT` + 4 chữ số. SĐT là số di động Việt Nam 10 số, bắt đầu bằng `0`.
- Mọi file đọc/ghi dùng `encoding="utf-8"`. `main.py` gọi `sys.stdout.reconfigure(encoding="utf-8")` để console Windows in được tiếng Việt.
- Test phải chạy offline, không gọi mạng.

## Git

- Repo public: `github.com/24122039Kien/Helpdesk_Agent_24122039`, branch `main`.
- Đề yêu cầu **mỗi yêu cầu nhỏ là commit riêng**: chia nhỏ commit theo implementation plan và **push sau mỗi yêu cầu**.
- Commit message theo Conventional Commits, mô tả bằng tiếng Việt, ví dụ `feat(tools): thêm tool tra_don_hang`.
- **Không** thêm dòng `Co-Authored-By` vào commit.
- Trước khi commit: chạy `pytest -q`, xem `git status`, và chắc chắn `.env` không bị add.

## Bí mật

- Key API của khoa nằm trong `.env` (đã gitignore): `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `LLM_MODEL`. Mẫu ở `.env.example`.
- Không bao giờ in key ra log hoặc ghi vào `runs/`, không commit `.env`.
