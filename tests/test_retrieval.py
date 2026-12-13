from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from retrieval import PDF_DIR, RuleDataError, load_rules, retrieve, retrieve_whole_article
from test_auto_pdf import write_pdf


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.pdf_dir = Path(self.enterContext(TemporaryDirectory())) / "pdfs"
        self.pdf_dir.mkdir()
        self.enterContext(patch("retrieval.PDF_DIR", self.pdf_dir))

    def test_returns_no_passages_for_unrelated_or_blank_queries(self):
        write_pdf(self.pdf_dir / "van-hanh.pdf", [(
            "Điều 19. Kiểm tra dây đai",
            "1. Kiểm tra dây đai trước khi vận hành.",
        )])
        self.assertEqual(retrieve("Món phở bò nấu thế nào?"), [])
        self.assertEqual(retrieve("  "), [])

    def test_finds_rules_for_two_explicit_topics(self):
        write_pdf(self.pdf_dir / "quy-trinh.pdf", [(
            "Điều 1. Kiểm tra dây đai",
            "1. Kiểm tra dây đai trước mỗi chuyến.",
            "Điều 2. Ghi nhật ký vận hành",
            "1. Ghi nhật ký vận hành khi kết thúc chuyến.",
        )])
        passages = retrieve("Kiểm tra dây đai và ghi nhật ký vận hành khi nào?", limit=2)
        self.assertEqual({(passage["article"], passage["clause"]) for passage in passages}, {(1, 1), (2, 1)})

    def test_resolves_shared_article_by_filename_or_full_stem(self):
        maintenance = self.pdf_dir / "so-tay-bao-tri.pdf"
        operations = self.pdf_dir / "huong-dan-van-hanh.pdf"
        write_pdf(maintenance, [(
            "Điều 9. Nhật ký bảo dưỡng",
            "1. Nhật ký bảo dưỡng được lưu tại trạm.",
            "2. Thay linh kiện sau mỗi đợt kiểm tra.",
        )])
        write_pdf(operations, [(
            "Điều 9. Giao nhận phương tiện",
            "1. Giao nhận phương tiện ở khu đỗ.",
        )])

        bare_question = "Điều 9 quy định gì?"
        self.assertIsNone(retrieve_whole_article(bare_question))
        self.assertEqual({passage["document"] for passage in retrieve(bare_question)}, {maintenance.name, operations.name})

        for source in ("SO-TAY-BAO-TRI.PDF", "sổ tay bảo trì"):
            with self.subTest(source=source):
                passages = retrieve(f"Khoản 1 Điều 9 trong {source}")
                self.assertEqual(
                    [(item["document"], item["article"], item["clause"]) for item in passages],
                    [(maintenance.name, 9, 1)],
                )
                passages = retrieve_whole_article(f"Cho tôi xem toàn văn Điều 9 trong {source}")
                self.assertEqual([item["clause"] for item in passages], [1, 2])
                self.assertEqual({item["document"] for item in passages}, {maintenance.name})

    def test_whole_article_rejects_narrow_queries(self):
        write_pdf(self.pdf_dir / "nhat-ky.pdf", [(
            "Điều 11. Nhật ký vận hành",
            "1. Ghi chép việc kiểm tra phương tiện.",
            "a) Ghi lúc bắt đầu;",
            "b) Ghi lúc kết thúc.",
            "2. Lưu nhật ký tại trạm.",
        )])
        for question in (
            "Khoản 1 Điều 11 quy định gì?",
            "Trích nguyên văn điểm b khoản 1 Điều 11",
            "Điều 11 quy định gì về nhật ký?",
            "Điều 11 và Điều 12 quy định gì?",
        ):
            with self.subTest(question=question):
                self.assertIsNone(retrieve_whole_article(question))

        passages = retrieve_whole_article("Cho tôi xem toàn văn Điều 11")
        self.assertEqual([item["clause"] for item in passages], [1, 2])
        self.assertIn("a) Ghi lúc bắt đầu;", passages[0]["text"])
        self.assertIn("b) Ghi lúc kết thúc.", passages[0]["text"])

    def test_missing_pdfs_report_data_error(self):
        with self.assertRaises(RuleDataError):
            load_rules()

    def test_indexes_all_articles_of_existing_law_from_its_pdf(self):
        original = PDF_DIR / "55-vbhn-vpqh.pdf"
        copied = self.pdf_dir / "luat-duong-bo.pdf"
        copyfile(original, copied)
        rules = load_rules()
        self.assertEqual({item["article"] for item in rules}, set(range(1, 90)))
        self.assertEqual({item["document"] for item in rules}, {copied.name})

        final_clauses = [item for item in rules if item["article"] == 89]
        self.assertEqual([item["clause"] for item in final_clauses], list(range(1, 8)))
        self.assertEqual((final_clauses[1]["pdf_page"], final_clauses[1]["pdf_end_page"]), (71, 72))

        passages = retrieve("Khoản 1 Điều 33", limit=1)
        self.assertEqual(len(passages), 1)
        first = passages[0]
        self.assertEqual((first["article"], first["clause"], first["pdf_page"]), (33, 1, 23))
        self.assertEqual(Path(first["pdf_path"]), copied)
        self.assertIsNone(first["source_url"])
        points = [line[:2] for line in first["text"].splitlines() if line[:2] in {"a)", "b)", "c)", "d)"}]
        self.assertEqual(points, ["a)", "b)", "c)", "d)"])



if __name__ == "__main__":
    unittest.main()
