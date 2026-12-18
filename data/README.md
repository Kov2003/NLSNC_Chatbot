# Dữ liệu quy tắc giao thông đường bộ

[PDF 55/VBHN-VPQH](pdfs/55-vbhn-vpqh.pdf) là bản hợp nhất Luật Trật tự, an toàn giao thông đường bộ do Văn phòng Quốc hội ban hành ngày 23/03/2026. Bản này được tải từ [Cổng Thông tin điện tử Chính phủ](https://vanban.chinhphu.vn/?docid=217295&pageid=27160).

Ứng dụng đọc trực tiếp lớp văn bản trong mọi PDF ở `data/pdfs/`, tách theo điều và khoản rồi xếp hạng theo TF-IDF.

Khi nhiều PDF có cùng số điều, có thể ghi tên tệp, chẳng hạn **Khoản 1 Điều 9 trong 55-vbhn-vpqh.pdf**.

## Dữ liệu xử phạt

- [Nghị định 168/2024/NĐ-CP](pdfs/168-2024-nd-cp.pdf) gồm hai phần PDF có lớp chữ từ Công báo số 75 + 76 và số 77 + 78, ghép theo đúng thứ tự trang. [Nguồn Công báo](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-168-2024-nd-cp-43733.htm)
- [Nghị định 238/2026/NĐ-CP](pdfs/238-2026-nd-cp.pdf) là PDF có lớp chữ từ Công báo số 391. Nghị định có hiệu lực từ 15/08/2026 và sửa đổi một số điều của Nghị định 168. [Nguồn Công báo](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-238-2026-nd-cp-469913/66580.htm)
- [QCVN 41:2024/BGTVT](pdfs/qcvn-41-2024-bgtvt.pdf) là Quy chuẩn kỹ thuật quốc gia về báo hiệu đường bộ (ban hành theo Thông tư 51/2024/TT-BGTVT), đã tinh gọn giữ trang 1–205 gồm toàn bộ điều khoản quy tắc và Phụ lục A–I (ý nghĩa biển báo, vạch kẻ đường).

Nội dung của từng PDF được tra cứu theo cùng một cách. Khi cần đối chiếu văn bản gốc và văn bản sửa đổi, có thể hỏi theo tên từng PDF.

## Thêm PDF bằng thư mục dữ liệu

1. Đặt tệp văn bản luật có lớp chữ vào `data/pdfs/`. Dùng tên tệp đủ rõ để người xem nhận ra văn bản.
2. Mở trang Streamlit để nạp PDF và lập chỉ mục trước câu hỏi đầu tiên. Ứng dụng tách nội dung theo tiêu đề `Điều` và số khoản, giữ các điểm liệt kê cùng nội dung khoản.
3. Xem **Căn cứ pháp lý** để đối chiếu tên PDF, số điều, khoản và trang. Link Công báo của các tệp demo nằm ở mục **Dữ liệu xử phạt**.

Chỉ mục tự cập nhật ở lượt hỏi tiếp theo sau khi thêm, sửa hoặc xóa tệp. PDF scan cần OCR. Nếu bố cục tệp khiến ứng dụng chưa tách được điều khoản, nó được báo trong mục **PDF cần kiểm tra**.

- [Bản hợp nhất đăng trên Công báo](https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-55-vbhn-vpqh-469185.htm)
- [Luật 36/2024/QH15](https://vanban.chinhphu.vn/?docid=211194&pageid=27160)
- [Luật sửa đổi 118/2025/QH15](https://vanban.chinhphu.vn/?docid=216534&pageid=27160)
