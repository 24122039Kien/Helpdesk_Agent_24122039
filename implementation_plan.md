# Implementation Plan · Lab Buổi 1 · Helpdesk Agent tối thiểu

> Khoá Agentic Engineering, Khoa CNTT, ĐH KHTN (HCMUS). MSSV 24122039.
> Doanh nghiệp hư cấu: **Vườn Đào Xuân An**, shop bán đào Tết online.

## 0. Đề bài và tiêu chí hoàn thành

| # | Yêu cầu của đề | Xong khi |
|---|---|---|
| 1 | Chọn doanh nghiệp hư cấu, ghi vào README.md 5 loại yêu cầu khách hay gửi | README có mô tả shop, 5 loại yêu cầu, mỗi loại có câu ví dụ |
| 2 | Schema Pydantic phân loại ý định: `intent`, `order_id`, `phone` (tính năng 1) | `IntentResult` validate được, có test, classifier trả object hợp lệ cả offline lẫn `--real` |
| 3 | 2 Tool đọc dữ liệu giả JSON: tra đơn hàng, tra tồn kho (tính năng 2) | `tra_don_hang`, `tra_ton_kho` chạy trên `data/*.json`; lỗi trả về có gợi ý; có test |
| 4 | Vòng lặp có ngân sách bước và bộ phát hiện lặp, dựa trên s1_03 và s1_04 | Agent dừng đúng 1 trong 3 trạng thái `done` / `budget_exhausted` / `loop_detected`; có test cho cả 3 |
| 5 | Chạy 3 câu hỏi mẫu, lưu output vào `runs/buoi1.txt`, commit | File có output của model thật (`--real`), đã commit và push |

Tiêu chí chung: `pytest` xanh khi chạy offline (không cần key), repo public trên GitHub, mỗi yêu cầu nhỏ có commit riêng.

## 1. Quyết định thiết kế

| Hạng mục | Lựa chọn | Lý do |
|---|---|---|
| Kiểu vòng lặp | Viết tay bằng Python thuần, sao theo `s1_03_agent_loop.py` và `s1_04_stop_conditions.py` | Đúng yêu cầu đề, thấy rõ ranh giới model và harness |
| Gọi LLM | `common/llm.py` lấy từ demo của khoá, chỉnh để đọc API của khoa (OpenAI-compatible) | Giữ nguyên dạng reply `{"content", "tool_calls"}` như demo |
| Chế độ chạy | Mặc định **offline** (model giả theo luật cố định); thêm `--real` để gọi model thật | Test và demo không tốn token; runs/buoi1.txt dùng model thật |
| Cấu hình | `.env` (gitignore): `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `LLM_MODEL` | Client `openai` tự đọc 2 biến đầu; key không bao giờ vào git |
| Ngôn ngữ | Trả lời khách bằng tiếng Việt; tên hàm/biến tiếng Anh, riêng tên tool và intent viết tiếng Việt không dấu | Tên tool và intent là "từ vựng nghiệp vụ", model đọc dễ hiểu |
| Dữ liệu | `data/orders.json`, `data/inventory.json` (giả, tự viết) | Đề yêu cầu dữ liệu giả JSON |

## 2. Cấu trúc repo dự kiến

```
Helpdesk_Agent_24122039/
├── README.md                 # Shop, 5 loại yêu cầu, cách chạy
├── CLAUDE.md                 # Hướng dẫn cho Claude Code khi làm việc trên repo
├── implementation_plan.md    # File này
├── requirements.txt          # pydantic, openai, pytest
├── .env.example              # Mẫu cấu hình, KHÔNG chứa key thật
├── .gitignore                # .env, .venv, __pycache__, ...
├── main.py                   # CLI: hỏi 1 câu, chạy 3 câu mẫu, demo phát hiện lặp
├── common/
│   ├── __init__.py
│   └── llm.py                # chat(), tool_schema(), assistant_msg(), tool_msg(), mode()
├── helpdesk/
│   ├── __init__.py
│   ├── schemas.py            # IntentResult (Pydantic)        — yêu cầu 2
│   ├── classifier.py         # classify_intent(): schema + validate + retry — yêu cầu 2
│   ├── tools.py              # tra_don_hang, tra_ton_kho, TOOLS, SCHEMAS — yêu cầu 3
│   ├── prompts.py            # System prompt của classifier và agent
│   ├── fake_model.py         # Model giả offline cho classifier và agent loop
│   └── agent.py              # run_agent(): vòng lặp + ngân sách + phát hiện lặp — yêu cầu 4
├── data/
│   ├── orders.json
│   └── inventory.json
├── runs/
│   └── buoi1.txt             # Output 3 câu hỏi mẫu — yêu cầu 5
└── tests/
    ├── test_schemas.py
    ├── test_tools.py
    └── test_agent.py
```

Cấu trúc này chừa chỗ cho các buổi sau: buổi 2 thêm `helpdesk/memory.py` và tool tạo ticket, buổi 3 thêm `skills/` và `evals/`, buổi 4 thêm `docs/` (RAG) và MCP server, buổi 5 thêm duyệt hoàn tiền và audit log.

## 3. Chi tiết từng yêu cầu

### Bước 0 · Khởi tạo

- `.gitignore`: `.env`, `.venv/`, `__pycache__/`, `.pytest_cache/`, `*.pyc`.
- `requirements.txt`: `pydantic>=2`, `openai>=1`, `pytest`.
- `.env.example`:
  ```
  OPENAI_BASE_URL=https://<api-cua-khoa>/v1
  OPENAI_API_KEY=dien-key-thay-cap-vao-day
  LLM_MODEL=<ten-model>
  ```
- `common/llm.py`: lấy từ `demo_agentic_engineering/common/llm.py`, thay đổi:
  - Đọc `.env` ở gốc repo; bỏ nhánh OpenRouter, dùng `OPENAI_BASE_URL` và `OPENAI_API_KEY`.
  - Model đọc từ `LLM_MODEL`; bật chế độ thật bằng `--real` hoặc `HELPDESK_REAL=1`.
  - Thêm `timeout` cho client. Báo lỗi rõ ràng khi thiếu biến môi trường.
  - Hàm `chat()` vẫn trả `{"content": str | None, "tool_calls": [{"id", "name", "args"}]}`.

### Yêu cầu 1 · README.md và 5 loại yêu cầu

Mô tả shop: Vườn Đào Xuân An bán đào thế, đào cành, đào chậu mini, đào bích, đào phai; giao nội thành từ 15 đến 29 tháng Chạp; có chính sách bảo hành nụ và đổi cây.

| Intent | Ý nghĩa | Ví dụ khách gửi | Lab 1 xử lý thế nào |
|---|---|---|---|
| `tra_don_hang` | Hỏi trạng thái hoặc ngày giao đơn | "Đơn DT1024 giao chưa shop?" | Tool `tra_don_hang` |
| `kiem_tra_ton_kho` | Hỏi còn hàng, giá, kích thước | "Còn đào thế 1m5 không?" | Tool `tra_ton_kho` |
| `doi_tra_khieu_nai` | Cây hỏng, giao sai, muốn đổi | "Cây giao tới bị gãy cành" | Tra đơn nếu có mã, báo chuyển nhân viên (tool đổi trả làm ở buổi 3, 5) |
| `hoi_chinh_sach` | Phí ship, bảo hành nụ, thanh toán | "Ship ra Long Biên mất phí không?" | Báo chưa hỗ trợ, chuyển nhân viên (RAG ở buổi 4) |
| `thay_doi_don` | Đổi ngày giao, địa chỉ, huỷ đơn | "Đổi ngày giao sang 27 Tết" | Tra đơn, báo cần nhân viên xác nhận (tool ghi ở buổi 2) |
| `khac` | Ngoài phạm vi | "Viết giúp bài thơ Tết" | Từ chối lịch sự |

Commit:
1. `docs(readme): giới thiệu shop Vườn Đào Xuân An`
2. `docs(readme): liệt kê 5 loại yêu cầu khách hay gửi`

### Yêu cầu 2 · Schema Pydantic phân loại ý định (tính năng 1)

`helpdesk/schemas.py`:

```python
Intent = Literal["tra_don_hang", "kiem_tra_ton_kho", "doi_tra_khieu_nai",
                 "hoi_chinh_sach", "thay_doi_don", "khac"]

class IntentResult(BaseModel):
    model_config = ConfigDict(extra="forbid")          # -> additionalProperties: false
    intent: Intent
    order_id: str | None = Field(None, description="Mã đơn dạng DT + 4 chữ số, ví dụ DT1024")
    phone: str | None = Field(None, description="SĐT di động Việt Nam 10 số, bắt đầu bằng 0")
    reason: str = Field(description="Lý do phân loại, một câu ngắn")
```

- `field_validator` chuẩn hoá trước khi kiểm tra:
  - `order_id`: viết hoa, bỏ khoảng trắng (`dt 1024` → `DT1024`), sau đó phải khớp `^DT\d{4}$`.
  - `phone`: bỏ dấu cách, chấm, gạch; `+84` hoặc `84` thành `0`; sau đó phải khớp `^0\d{9}$`.
- Các field đều có trong `required` (giá trị có thể `null`) để chạy được strict mode của structured output.

`helpdesk/classifier.py`, theo `s1_01`:

- `classify_intent(text) -> IntentResult`: gọi `chat(..., json_schema=IntentResult.model_json_schema())`.
- Bóc JSON khỏi prose hoặc code fence nếu có, rồi `model_validate`.
- Lỗi validate thì gửi lại thông báo lỗi theo tên field; tối đa 2 lần thử. Vẫn hỏng thì trả `intent="khac"` kèm reason ghi lỗi, không làm sập agent.
- Dự phòng: nếu API của khoa không hỗ trợ `response_format=json_schema` thì bỏ tham số này, dùng prompt kèm schema và đi qua cùng đường validate + retry.
- Model giả: dùng regex để bắt mã đơn và SĐT, dùng từ khoá để đoán intent.

Commit:
1. `feat(schema): thêm IntentResult với intent, order_id, phone`
2. `feat(schema): chuẩn hoá mã đơn và số điện thoại`
3. `feat(classifier): phân loại ý định bằng structured output + retry`
4. `test(schema): kiểm tra validate và chuẩn hoá`

### Yêu cầu 3 · Hai tool đọc dữ liệu giả JSON (tính năng 2)

Dữ liệu giả (Tết Đinh Mùi 2027, mùng 1 Tết là 06/02/2027):

- `data/orders.json`: khoảng 8 đơn `DT1021`–`DT1032`, đủ các trạng thái `cho_xac_nhan`, `dang_chuan_bi`, `dang_giao`, `da_giao`, `da_huy`. Mỗi đơn có `ten_khach`, `phone`, `san_pham` (sku, số lượng), `ngay_giao_du_kien`, `dia_chi`, `tong_tien`.
- `data/inventory.json`: khoảng 8 SKU (đào thế 1m2/1m5/2m, đào cành, đào chậu mini, đào bích, đào phai, chậu sứ). Mỗi SKU có `sku`, `ten`, `chieu_cao`, `gia`, `so_luong_con`, `mo_ta`. Có ít nhất 1 SKU hết hàng.

`helpdesk/tools.py`:

| Tool | Tham số | Kết quả thành công | Kết quả lỗi |
|---|---|---|---|
| `tra_don_hang` | `order_id: str` | JSON gọn: mã, trạng thái, sản phẩm, ngày giao, tổng tiền; SĐT che bớt `0912***678` | `{"error": "...", "goi_y": "Mã đơn có dạng DTxxxx, hãy hỏi lại khách"}` |
| `tra_ton_kho` | `ten_san_pham: str` | Danh sách SKU khớp (tối đa 5): tên, chiều cao, giá, số lượng còn | `{"error": "...", "goi_y": "Các loại đang bán: ..."}` |

- Tìm kiếm không phân biệt dấu và hoa thường (dùng `unicodedata`), khớp theo từ khoá.
- Observation nhỏ, chỉ giữ field cần để quyết định (slide 60: "Observation tốt").
- Lỗi luôn có `goi_y` cho biết nên làm gì khác, để model không gọi lặp lại (slide 77: nguyên nhân gốc của lặp vô hạn).
- `TOOLS` là registry tên → hàm; `SCHEMAS` sinh bằng `tool_schema()`.

Commit:
1. `data: thêm dữ liệu giả đơn hàng và tồn kho`
2. `feat(tools): thêm tool tra_don_hang`
3. `feat(tools): thêm tool tra_ton_kho`
4. `test(tools): kiểm tra hai tool tra cứu`

### Yêu cầu 4 · Vòng lặp có ngân sách bước và bộ phát hiện lặp

`helpdesk/agent.py`, ghép `s1_03` với `s1_04`:

```python
def run_agent(question, budget=6, max_repeats=2) -> AgentResult:
    intent = classify_intent(question)                      # tính năng 1
    messages = [system(SYSTEM + intent JSON), user(question)]
    seen = {}
    for step in range(1, budget + 1):                       # dừng kiểu 2: hết ngân sách
        reply = chat(messages, SCHEMAS, fake=fake_agent)    # chỉ bước này là của model
        messages.append(assistant_msg(reply))
        if not reply["tool_calls"]:                         # dừng kiểu 1: trả lời cuối
            return AgentResult("done", ...)
        for call in reply["tool_calls"]:
            key = call["name"] + json.dumps(call["args"], sort_keys=True)
            seen[key] = seen.get(key, 0) + 1
            if seen[key] > max_repeats:                     # bộ phát hiện lặp
                return AgentResult("loop_detected", ...)    # chuyển cho nhân viên
            result = execute(call)                          # harness kiểm tên tool + args
            messages.append(tool_msg(call["id"], result))
    return AgentResult("budget_exhausted", ...)             # báo thật, không bịa
```

- `AgentResult` (dataclass): `status`, `answer`, `steps`, `intent`, `trace` (danh sách các dòng `step k: tool(args) -> result`).
- `execute()`: tool không có trong registry trả `{"error": "unknown tool"}`; sai tham số (`TypeError`) trả lỗi có gợi ý; không bao giờ để exception làm sập vòng lặp.
- Khi `budget_exhausted` hoặc `loop_detected`, khách nhận câu tiếng Việt: "Xin lỗi, em chưa xử lý được yêu cầu này, em đã chuyển cho nhân viên...". Trạng thái thật ghi trong trace.
- System prompt (`prompts.py`): vai trò nhân viên CSKH của shop; chỉ nói thông tin lấy từ tool, không bịa; intent nào chưa có tool thì nói rõ là sẽ chuyển nhân viên; trả lời ngắn gọn, xưng "em" và gọi "anh/chị".
- `main.py` có `--demo-loop`: dùng tool luôn timeout và model giả cứ gọi lại, so sánh chạy có và không có bộ phát hiện lặp, giống `s1_04`.

Commit:
1. `feat(agent): vòng lặp agent có ngân sách bước (theo s1_03)`
2. `feat(agent): bộ phát hiện lặp theo (tool, args) (theo s1_04)`
3. `feat(cli): thêm main.py để hỏi agent từ dòng lệnh`
4. `test(agent): kiểm tra 3 điều kiện dừng`

### Yêu cầu 5 · Chạy 3 câu hỏi mẫu, lưu runs/buoi1.txt

3 câu hỏi phủ cả 2 tool và trường hợp "báo khi không làm được":

1. `Đơn DT1024 của tôi giao chưa vậy shop? SĐT 0912 345 678` → `tra_don_hang` → `done`
2. `Shop còn đào thế cao khoảng 1m5 không, giá bao nhiêu?` → `tra_ton_kho` → `done`
3. `Cây đào đơn DT1031 giao tới bị gãy cành, tôi muốn đổi cây khác` → `doi_tra_khieu_nai`, tra đơn rồi báo chuyển nhân viên

Lệnh: `python main.py --samples --real --out runs/buoi1.txt`

Mỗi câu ghi: câu hỏi, JSON intent, trace từng bước, trạng thái dừng, số bước, câu trả lời. Đầu file ghi thời gian chạy, tên model, `budget`, `max_repeats`. File ghi bằng UTF-8.

Commit:
1. `feat(cli): chế độ --samples ghi kết quả ra file`
2. `run: lưu output 3 câu hỏi mẫu vào runs/buoi1.txt`
3. `docs(readme): hướng dẫn cài đặt và chạy`

## 4. Quy trình git

- Mỗi yêu cầu chia thành nhiều commit nhỏ như trên; **push sau mỗi yêu cầu**.
- Commit message theo Conventional Commits, mô tả bằng tiếng Việt, **không** có dòng `Co-Authored-By`.
- Trước mỗi commit chạy `pytest -q` (offline) và `git status` để chắc chắn `.env` không bị add.
- Bước 0 có 3 commit: `chore: khởi tạo repo`, `docs: thêm CLAUDE.md và implementation_plan.md`, `feat(llm): thêm common/llm.py`.

## 5. Rủi ro và cách xử lý

| Rủi ro | Cách xử lý |
|---|---|
| API của khoa không hỗ trợ `json_schema` hoặc tool calling | Fallback prompt + validate + retry cho classifier; nếu không có tool calling thì báo lại để chọn hướng khác |
| Console Windows lỗi in tiếng Việt | `sys.stdout.reconfigure(encoding="utf-8")` trong `main.py`; file output ghi UTF-8 |
| Model thật trả lời khác lần chạy trước | `temperature=0`; trace ghi đủ để giải thích |
| Lộ API key | `.env` trong `.gitignore`; kiểm tra `git status` trước mỗi commit |
| Chưa có key khi tới bước 5 | Bước 1–4 chạy offline hoàn toàn; bước 5 chờ bạn điền `.env` |

## 6. Cần từ bạn

- Trước bước 5: điền `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `LLM_MODEL` vào `.env` (chép từ `.env.example`).
- Muốn đổi tên shop, mã đơn hay dữ liệu giả thì báo trước bước 3.
