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
