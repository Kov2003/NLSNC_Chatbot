# Đóng góp cho MVP CT999

Mục tiêu MVP là trả lời câu hỏi về đèn tín hiệu, chuyển làn, mũ bảo hiểm và chở người bằng xe máy, kèm căn cứ pháp lý.

## Phân công

| Thành viên | Nhánh | Tệp chính | Phần việc |
| --- | --- | --- | --- |
| 1 · Dữ liệu luật | `feat/data` | `data/pdfs/*.pdf`, `data/README.md` | Thêm PDF chính thức có lớp chữ, ghi tên văn bản, nguồn và hiệu lực đã đối chiếu. |
| 2 · Đọc PDF và tra cứu | `feat/retrieval` | `pdf_ingest.py`, `retrieval.py`, `tests/test_auto_pdf.py` | Tách điều khoản, lập chỉ mục TF-IDF, tìm đoạn phù hợp và làm mới chỉ mục khi PDF thay đổi. |
| 3 · Gemini API | `feat/gemini` | `gemini_client.py`, `tests/test_gemini_client.py` | Gửi câu hỏi kèm căn cứ, kiểm tra phản hồi và xử lý lỗi. Kiểm thử với phản hồi API giả lập. |
| 4 · Giao diện và tích hợp | `feat/ui` | `app.py`, `tests/test_app_startup.py` | Tích hợp tra cứu và Gemini vào Streamlit, hiển thị căn cứ và kiểm tra luồng khởi động. |

## Mở pull request

1. Clone repo, cập nhật `main` rồi tạo nhánh theo bảng. Thành viên chưa có quyền push vào repo có thể fork để tạo nhánh.
2. Commit phần việc và push nhánh lên GitHub. Nếu thêm thư viện, cập nhật `requirements.txt` trong cùng pull request. Giữ khóa Gemini trong tệp `.env` trên máy, dùng `.env.example` làm mẫu.
3. Mở pull request vào `main`, ghi nội dung đã làm và cách kiểm tra. Nhờ một thành viên khác review và chờ kiểm tra **CI** xanh trước khi merge.

GitHub Actions chạy kiểm tra khi có pull request vào `main` và khi có commit trên `main`. Sau khi bản trên `main` vượt qua kiểm tra, tải `chatbot-mvp.zip` trong mục **Artifacts** của lượt chạy.

## Giao tiếp giữa các module

1. **Dữ liệu luật.** Đặt PDF có lớp chữ trong `data/pdfs/`. `traffic_rules.json` là mẫu cho phương án khai báo thủ công.
2. **Đọc PDF.** `parse_pdf(path)` trả các đoạn có `id`, `text`, `document`, `topic`, `article`, `clause`, `point`, `pdf_page` và `pdf_end_page`. Mã đoạn phân biệt được các văn bản có cùng số điều. `source_url` có thể là `None`.
3. **Tra cứu.** `retrieve(question, limit=4)` trả các đoạn phù hợp theo thứ tự ưu tiên hoặc danh sách rỗng. Chỉ mục được cập nhật khi PDF được thêm, sửa hoặc xóa.
4. **Gemini.** `generate_answer(question, passages, api_key=None, model=None)` trả `status`, `answer` và `source_ids`. Trạng thái gồm `answered`, `clarify` và `insufficient`. `source_ids` lấy từ `passages`. Lỗi gọi API hoặc phản hồi sai cấu trúc báo bằng `GeminiError`.
5. **Giao diện.** Streamlit nạp chỉ mục khi mở trang, gọi tra cứu khi có câu hỏi và gọi Gemini khi có khóa API và đoạn phù hợp. Nếu thiếu khóa hoặc Gemini gặp lỗi, hiển thị đoạn tra cứu trực tiếp. Nếu danh sách rỗng, báo thiếu căn cứ.
