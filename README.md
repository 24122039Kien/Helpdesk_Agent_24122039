# Helpdesk Agent · Vườn Đào Xuân An

Project môn **Agentic Engineering** (Khoa CNTT, ĐH KHTN – ĐHQG-HCM) · MSSV 24122039.

Helpdesk Agent trả lời khách hàng cho một doanh nghiệp hư cấu. Mỗi buổi lab mở rộng chính agent này: buổi 1 có phân loại ý định và tra cứu, các buổi sau thêm memory, skill, eval, RAG, MCP và kiểm soát an toàn.

## Doanh nghiệp: Vườn Đào Xuân An

Vườn Đào Xuân An là shop **bán đào Tết online** (doanh nghiệp hư cấu) ở Hà Nội.

- **Sản phẩm**: đào thế (1m2, 1m5, 2m), đào cành, đào chậu mini để bàn, đào bích, đào phai, chậu sứ trưng đào.
- **Mùa cao điểm**: từ 15 đến 29 tháng Chạp. Tết Đinh Mùi 2027, mùng 1 Tết là ngày 06/02/2027.
- **Giao hàng**: nội thành Hà Nội, khách chọn ngày giao. Mỗi đơn có mã dạng `DT` + 4 chữ số, ví dụ `DT1024`.
- **Dịch vụ sau bán**: bảo hành nụ (cây không ra hoa đúng Tết thì đổi), đổi cây nếu giao tới bị gãy hoặc dập.

Khách liên hệ chủ yếu qua chat. Lượng tin nhắn dồn vào khoảng 2 tuần trước Tết, nên cần một agent trả lời các câu hỏi lặp lại và chuyển phần còn lại cho nhân viên.

## 5 loại yêu cầu khách hay gửi

Mỗi loại là một giá trị `intent` trong schema phân loại ý định. Câu nằm ngoài 5 loại được gán `khac`.

| # | Intent | Khách muốn gì | Ví dụ tin nhắn | Agent xử lý (Lab 1) |
|---|---|---|---|---|
| 1 | `tra_don_hang` | Hỏi trạng thái, ngày giao của đơn đã đặt | "Đơn DT1024 của tôi giao chưa vậy shop?" | Gọi tool `tra_don_hang` |
| 2 | `kiem_tra_ton_kho` | Hỏi còn hàng không, giá, kích thước | "Shop còn đào thế cao 1m5 không, giá bao nhiêu?" | Gọi tool `tra_ton_kho` |
| 3 | `doi_tra_khieu_nai` | Cây giao tới bị gãy, dập, sai loại; muốn đổi cây | "Cây đào đơn DT1031 giao tới bị gãy cành, tôi muốn đổi" | Tra đơn nếu có mã, rồi chuyển nhân viên |
| 4 | `hoi_chinh_sach` | Phí ship, khu vực giao, bảo hành nụ, thanh toán | "Ship ra Long Biên có mất phí không?" | Báo chưa hỗ trợ, chuyển nhân viên |
| 5 | `thay_doi_don` | Đổi ngày giao, địa chỉ, huỷ đơn | "Đơn DT1027 đổi ngày giao sang 27 Tết được không?" | Tra đơn, báo cần nhân viên xác nhận |
| – | `khac` | Ngoài phạm vi helpdesk | "Viết giúp tôi bài thơ chúc Tết" | Từ chối lịch sự |

Ở Lab 1, agent chỉ có 2 tool **đọc**. Các loại 3, 4, 5 cần tool ghi, RAG hoặc người duyệt, sẽ thêm ở các buổi sau. Trong lúc chưa có, agent phải **nói rõ là chưa làm được** và chuyển cho nhân viên, không tự bịa câu trả lời.

## Cài đặt

Yêu cầu Python 3.10 trở lên.

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

Muốn dùng model thật thì chép `.env.example` thành `.env` rồi điền `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `LLM_MODEL` (API OpenAI-compatible của khoa). File `.env` đã được gitignore.

## Cách chạy

| Lệnh | Việc làm |
|---|---|
| `python main.py "Đơn DT1024 giao chưa?"` | Hỏi agent bằng model giả (offline, không cần key) |
| `python main.py "Đơn DT1024 giao chưa?" --real` | Hỏi agent bằng model thật |
| `python main.py --samples --real --out runs/buoi1.txt` | Chạy 3 câu hỏi mẫu của Lab 1, ghi ra file |
| `python main.py --demo-loop` | So sánh chạy có và không có bộ phát hiện lặp (giống demo s1_04) |
| `pytest -q` | Chạy toàn bộ test (offline) |

Tuỳ chọn: `--budget N` là số bước tối đa của vòng lặp (mặc định 6); `--max-repeats K` là số lần tối đa một lời gọi `(tool, args)` được chạy (mặc định 2, đặt 0 để tắt bộ phát hiện lặp).

## Kiến trúc (Lab 1)

```
câu hỏi ─► classify_intent ─► IntentResult {intent, order_id, phone}     (tính năng 1)
                 │
                 ▼
        vòng lặp agent (tối đa --budget bước)
        ┌─► model chọn hành động: gọi tool hoặc trả lời
        │   harness kiểm tra lặp (tool, args) ─► quá --max-repeats thì dừng
        │   harness chạy tool: tra_don_hang / tra_ton_kho                (tính năng 2)
        └── nối kết quả tool vào lịch sử
                 │
                 ▼
   done | budget_exhausted | loop_detected  (+ cờ handoff: chuyển nhân viên)
```

| File | Vai trò |
|---|---|
| [helpdesk/schemas.py](helpdesk/schemas.py) | Schema Pydantic `IntentResult`, chuẩn hoá mã đơn và SĐT |
| [helpdesk/classifier.py](helpdesk/classifier.py) | Structured output + validate + retry (theo s1_01) |
| [helpdesk/tools.py](helpdesk/tools.py) | `tra_don_hang`, `tra_ton_kho` trên [data/](data/) |
| [helpdesk/agent.py](helpdesk/agent.py) | Vòng lặp có ngân sách bước (s1_03) và bộ phát hiện lặp (s1_04) |
| [helpdesk/fake_model.py](helpdesk/fake_model.py) | Model giả để chạy offline và test |
| [common/llm.py](common/llm.py) | Gọi API OpenAI-compatible, mặc định model giả |
| [runs/buoi1.txt](runs/buoi1.txt) | Output 3 câu hỏi mẫu chạy bằng model thật |

Điều kiện dừng do harness kiểm tra, không hỏi model "xong chưa". Khi hết ngân sách hoặc phát hiện lặp, agent báo thật với khách là chưa xử lý được và chuyển cho nhân viên.
