"""Regression tests for automatic indexing with synthetic Vietnamese PDFs."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from retrieval import index_warnings, load_rules, retrieve


def write_pdf(path: Path, pages: list[tuple[str, ...]]) -> None:
    """Create a text PDF with a single-byte font and a Unicode extraction map."""
    chars = sorted({char for lines in pages for line in lines for char in line})
    codes = {char: f"{index:02X}" for index, char in enumerate(chars, start=32)}
    mappings = "\n".join(
        f"<{code}> <{char.encode('utf-16-be').hex().upper()}>"
        for char, code in codes.items()
    )
    unicode_map = DecodedStreamObject()
    unicode_map.set_data(
        (
            "begincmap\n1 begincodespacerange\n<00> <FF>\nendcodespacerange\n"
            f"{len(codes)} beginbfchar\n{mappings}\nendbfchar\nendcmap\n"
        ).encode("ascii")
    )

    writer = PdfWriter()
    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
        NameObject("/ToUnicode"): writer._add_object(unicode_map),
    })
    resources = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)}),
    })
    for lines in pages:
        page = writer.add_blank_page(width=595, height=842)
        if not lines:
            continue
        page[NameObject("/Resources")] = resources
        content = DecodedStreamObject()
        drawing = ["BT /F1 12 Tf 50 800 Td 18 TL"]
        for line in lines:
            encoded = "".join(codes[char] for char in line)
            drawing.append(f"<{encoded}> Tj T*")
        drawing.append("ET")
        content.set_data("\n".join(drawing).encode("ascii"))
        page[NameObject("/Contents")] = writer._add_object(content)

    writer.write(path)


class AutoPdfTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.data = Path(temp.name)
        self.pdf_dir = self.data / "pdfs"
        self.pdf_dir.mkdir()
        self.enterContext(patch("retrieval.PDF_DIR", self.pdf_dir))

    def test_indexes_only_pdfs_in_the_data_subdirectory(self):
        path = self.pdf_dir / "barie.pdf"
        write_pdf(path, [("Điều 1. Barie tự động", "1. Kiểm tra barie tự động.")])
        write_pdf(self.data / "ngoai-thu-muc.pdf", [("Điều 2. Bảo trì", "1. Kiểm tra đèn báo.")])
        (self.data / "traffic_rules.json").write_text("không phải JSON", encoding="utf-8")

        self.assertEqual([item["document"] for item in load_rules()], [path.name])
        self.assertEqual(index_warnings(), ())

    def test_detects_added_replaced_and_deleted_pdfs(self):
        first = self.pdf_dir / "bao-duong.pdf"
        write_pdf(first, [(
            "Điều 33. Bảo dưỡng xích",
            "1. Bảo dưỡng xích sau mỗi đợt vận hành.",
        )])
        old_rule = retrieve("Khi nào bảo dưỡng xích?", limit=1)[0]
        self.assertEqual(Path(old_rule["pdf_path"]), first)
        self.assertEqual(retrieve("Sổ nhật ký phản quang để ở đâu?"), [])

        added = self.pdf_dir / "phuong-tien.pdf"
        write_pdf(added, [(
            "Điều 33. Sổ nhật ký phản quang",
            "1. Sổ nhật ký phản quang được đặt trong tủ trực.",
        )])
        new_rule = retrieve("Sổ nhật ký phản quang để ở đâu?", limit=1)[0]
        self.assertEqual(Path(new_rule["pdf_path"]), added)
        self.assertEqual(new_rule["article"], old_rule["article"])
        self.assertNotEqual(new_rule["id"], old_rule["id"])

        replacement = self.data / "replacement.pdf"
        write_pdf(replacement, [(
            "Điều 33. Chuông cảnh báo hổ phách",
            "1. Chuông cảnh báo hổ phách được kiểm tra sau mỗi đợt vận hành.",
        )])
        replacement.replace(added)
        self.assertEqual(retrieve("Sổ nhật ký phản quang để ở đâu?"), [])
        self.assertEqual(
            Path(retrieve("Khi nào kiểm tra chuông cảnh báo hổ phách?", limit=1)[0]["pdf_path"]),
            added,
        )

        added.unlink()
        self.assertEqual(retrieve("Khi nào kiểm tra chuông cảnh báo hổ phách?"), [])
        self.assertEqual([item["id"] for item in load_rules()], [old_rule["id"]])

    def test_keeps_points_and_reference_pages_for_a_clause(self):
        path = self.pdf_dir / "trang-tiep-theo.pdf"
        write_pdf(path, [
            (
                "1",
                "Điều 33. Kiểm tra phương tiện",
                "1. Kiểm tra các bộ phận trước khi vận hành:",
                "a) Kiểm tra chuông báo;",
            ),
            (
                "2",
                "b) Kiểm tra đèn hiệu.",
                "2. Ghi kết quả vào nhật ký.",
            ),
        ])
        rules = load_rules()
        self.assertEqual([(rule["article"], rule["clause"]) for rule in rules], [(33, 1), (33, 2)])
        first, second = rules
        self.assertIn("a) Kiểm tra chuông báo;", first["text"])
        self.assertIn("b) Kiểm tra đèn hiệu.", first["text"])
        self.assertNotIn("Ghi kết quả", first["text"])
        self.assertEqual((first["pdf_page"], first["pdf_end_page"]), (1, 2))
        self.assertEqual((second["pdf_page"], second["pdf_end_page"]), (2, 2))
        self.assertEqual(Path(first["pdf_path"]), path)
        self.assertIsNone(first["source_url"])

    def test_ranks_clause_body_above_shared_article_title(self):
        path = self.pdf_dir / "nhat-ky.pdf"
        write_pdf(path, [
            (
                "Điều 33. Sổ nhật ký phản quang",
                "1. Sổ nhật ký phản quang được đặt trong tủ trực:",
                "a) Sổ chính đặt ở ngăn trên;",
            ),
            (
                "2",
                "b) Sổ dự phòng đặt ở ngăn dưới.",
                "2. Ghi lại tình trạng sổ.",
            ),
        ])
        result = retrieve("Sổ nhật ký phản quang được đặt ở đâu?", limit=1)[0]
        self.assertEqual((result["article"], result["clause"]), (33, 1))
        self.assertEqual(result["pdf_end_page"], 2)

    def test_retrieves_explicit_article_and_clause_by_number(self):
        path = self.pdf_dir / "bao-tri.pdf"
        write_pdf(path, [(
            "Điều 80. Bảo trì",
            "1. Vệ sinh linh kiện sau khi sử dụng.",
            "2. Nhật ký bảo trì được ghi tại trạm.",
        )])
        result = retrieve("Khoản 1 Điều 80 quy định gì?", limit=1)[0]
        self.assertEqual((result["article"], result["clause"]), (80, 1))

    def test_unreadable_pdfs_do_not_hide_valid_results(self):
        path = self.pdf_dir / "van-ban-hop-le.pdf"
        write_pdf(path, [("Điều 12. Nhật ký bảo dưỡng", "1. Cập nhật nhật ký bảo dưỡng hằng tuần.")])
        corrupt = self.pdf_dir / "tep-hong.pdf"
        corrupt.write_bytes(b"PDF download interrupted")
        blank = self.pdf_dir / "ban-scan-khong-co-chu.pdf"
        write_pdf(blank, [()])

        self.assertEqual(Path(retrieve("Khi nào cập nhật nhật ký bảo dưỡng?", limit=1)[0]["pdf_path"]), path)
        warnings = "\n".join(index_warnings())
        self.assertIn(corrupt.name, warnings)
        self.assertIn(blank.name, warnings)
