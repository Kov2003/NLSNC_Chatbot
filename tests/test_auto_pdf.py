"""Test PDF clause parsing with a synthetic Vietnamese PDF."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from retrieval import parse_pdf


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


class PdfParserTests(unittest.TestCase):
    def test_keeps_points_and_reference_pages_for_a_clause(self):
        path = Path(self.enterContext(TemporaryDirectory())) / "trang-tiep-theo.pdf"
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
        rules = parse_pdf(path)
        self.assertEqual([(rule["article"], rule["clause"]) for rule in rules], [(33, 1), (33, 2)])
        first, second = rules
        self.assertIn("a) Kiểm tra chuông báo;", first["text"])
        self.assertIn("b) Kiểm tra đèn hiệu.", first["text"])
        self.assertNotIn("Ghi kết quả", first["text"])
        self.assertEqual((first["pdf_page"], first["pdf_end_page"]), (1, 2))
        self.assertEqual((second["pdf_page"], second["pdf_end_page"]), (2, 2))
        self.assertEqual(Path(first["pdf_path"]), path)
        self.assertIsNone(first["source_url"])
