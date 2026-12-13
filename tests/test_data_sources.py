"""Kiểm tra bộ PDF luật đi kèm trong data/pdfs (nhánh feat/data)."""

import unittest
from pathlib import Path

from pypdf import PdfReader


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PDF_DIR = DATA_DIR / "pdfs"

# Tên tệp -> một cụm chữ phải đọc được trong lớp văn bản của tệp.
EXPECTED = {
    "55-vbhn-vpqh.pdf": "TRẬT TỰ, AN TOÀN GIAO THÔNG ĐƯỜNG BỘ",
    "168-2024-nd-cp.pdf": "168/2024/NĐ-CP",
    "238-2026-nd-cp.pdf": "238/2026/NĐ-CP",
}


def page_text(page) -> str:
    return page.extract_text() or ""


class DataSourceTests(unittest.TestCase):
    def test_three_pdfs_exist(self):
        for name in EXPECTED:
            with self.subTest(pdf=name):
                self.assertTrue((PDF_DIR / name).is_file(), f"Thiếu tệp data/pdfs/{name}")

    def test_pdfs_open_and_have_text_layer(self):
        for name, marker in EXPECTED.items():
            with self.subTest(pdf=name):
                reader = PdfReader(PDF_DIR / name)
                self.assertFalse(reader.is_encrypted, "PDF không được đặt mật khẩu")
                self.assertGreater(len(reader.pages), 0)
                first = page_text(reader.pages[0])
                self.assertTrue(first.strip(), "Trang đầu không có lớp chữ; cần PDF có chữ hoặc chạy OCR")
                self.assertIn(marker, first)

    def test_articles_are_readable(self):
        for name in EXPECTED:
            with self.subTest(pdf=name):
                reader = PdfReader(PDF_DIR / name)
                text = " ".join(page_text(page) for page in reader.pages)
                self.assertIn("Điều 1.", text, "Không đọc được tiêu đề Điều 1")

    def test_decree_168_parts_in_order(self):
        """Nghị định 168 ghép từ Công báo số 75 + 76 rồi số 77 + 78, đúng thứ tự trang."""
        reader = PdfReader(PDF_DIR / "168-2024-nd-cp.pdf")
        first_page = {}
        for number, page in enumerate(reader.pages, 1):
            text = page_text(page)
            for issue in ("Số 75 + 76", "Số 77 + 78"):
                if issue in text:
                    first_page.setdefault(issue, number)
        self.assertIn("Số 75 + 76", first_page)
        self.assertIn("Số 77 + 78", first_page)
        self.assertLess(first_page["Số 75 + 76"], first_page["Số 77 + 78"])

    def test_readme_lists_every_pdf(self):
        readme = (DATA_DIR / "README.md").read_text(encoding="utf-8")
        for name in EXPECTED:
            with self.subTest(pdf=name):
                self.assertIn(name, readme, f"data/README.md chưa ghi nguồn cho {name}")


if __name__ == "__main__":
    unittest.main()
