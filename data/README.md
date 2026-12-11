# Dữ liệu luật

Thành viên 1 phụ trách đưa PDF vào thư mục `data/` và thêm mục tra cứu vào `traffic_rules.json`. Phạm vi MVP gồm đèn tín hiệu, chuyển làn, mũ bảo hiểm và chở người bằng xe máy.

Có thể bắt đầu từ [Văn bản hợp nhất 55/VBHN-VPQH trên Cổng Chính phủ](https://vanban.chinhphu.vn/?docid=217295&pageid=27160). Đối chiếu nguồn, số trang và thông tin hiệu lực trước khi thêm từng mục. `pdf_page` tính từ trang đầu của tệp PDF, bắt đầu bằng 1.

Ví dụ định dạng cho một mục trong mảng JSON.

```json
{
  "id": "55-vbhn-vpqh-13-2",
  "topic": "Chuyển làn",
  "document": "Luật Trật tự, an toàn giao thông đường bộ (55/VBHN-VPQH)",
  "pdf_file": "55-vbhn-vpqh.pdf",
  "pdf_page": 13,
  "article": 13,
  "clause": 2,
  "point": null,
  "source_url": "https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/3/55-vbhn-vpqh.pdf#page=13",
  "effective_from": "2025-01-01",
  "keywords": ["chuyển làn", "đổi làn", "xi nhan"]
}
```

Đặt `id` duy nhất cho mỗi mục. Dùng `point: null` khi lấy trọn khoản hoặc ghi ký hiệu như `"a"` khi lấy một điểm. `pdf_file` là tên tệp trong `data/`. Module tra cứu sẽ đọc văn bản từ PDF và thêm trường `text` vào mỗi đoạn tìm được.
