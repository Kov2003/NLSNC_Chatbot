import io
import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import retrieval
from retrieval import (
    PDF_DIR,
    RuleDataError,
    load_rules,
    retrieval_mode,
    retrieve,
    retrieve_whole_article,
)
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

    def test_hybrid_retrieval_matches_semantic_paraphrase_and_filters_unrelated(self):
        write_pdf(self.pdf_dir / "quy-tac.pdf", [(
            "Điều 10. Mũ bảo hiểm",
            "1. Người đi mô tô phải đội mũ bảo hiểm cài quai đúng quy cách.",
            "Điều 11. Đèn tín hiệu",
            "1. Khi đèn đỏ phải dừng lại trước vạch dừng.",
        )])

        def fake_urlopen(request, timeout=30):
            body = json.loads(request.data)
            vectors = []
            for item in body["requests"]:
                text = item["content"]["parts"][0]["text"]
                task_type = item["taskType"]
                if task_type == "RETRIEVAL_DOCUMENT":
                    vectors.append([1.0, 0.0, 0.0] if "Mũ bảo hiểm" in text else [0.0, 1.0, 0.0])
                elif "nón" in text:
                    vectors.append([0.95, 0.0, 0.31])
                else:
                    vectors.append([0.0, 0.0, 1.0])
            return io.BytesIO(json.dumps({"embeddings": [{"values": v} for v in vectors]}).encode("utf-8"))

        with (
            patch.dict("os.environ", {"GEMINI_API_KEY": "test-key"}, clear=False),
            patch("retrieval.EMBEDDING_DIM", 3),
            patch("retrieval.urlopen", side_effect=fake_urlopen),
        ):
            self.assertEqual(retrieval_mode(), "hybrid")
            paraphrase_hits = retrieve("Đội nón bảo hộ thế nào?", limit=1)
            self.assertEqual(len(paraphrase_hits), 1)
            self.assertEqual(paraphrase_hits[0]["article"], 10)
            self.assertEqual(retrieve("Món phở bò nấu thế nào?"), [])

    def test_hybrid_caches_document_embeddings_and_embeds_only_new_passages(self):
        write_pdf(self.pdf_dir / "phan-1.pdf", [(
            "Điều 1. Quy tắc chung",
            "1. Người tham gia giao thông phải đi bên phải theo chiều đi của mình.",
        )])
        doc_batches = []

        def fake_urlopen(request, timeout=30):
            body = json.loads(request.data)
            requests = body["requests"]
            if requests[0]["taskType"] == "RETRIEVAL_DOCUMENT":
                doc_batches.append([item["content"]["parts"][0]["text"] for item in requests])
            vectors = [[1.0, 0.0, 0.0] for _ in requests]
            return io.BytesIO(json.dumps({"embeddings": [{"values": v} for v in vectors]}).encode("utf-8"))

        with (
            patch.dict("os.environ", {"GEMINI_API_KEY": "test-key"}, clear=False),
            patch("retrieval.EMBEDDING_DIM", 3),
            patch("retrieval.urlopen", side_effect=fake_urlopen),
        ):
            self.assertEqual(len(retrieve("đi bên phải", limit=1)), 1)
            self.assertEqual(len(doc_batches), 1)
            self.assertEqual(len(doc_batches[0]), 1)

            # Simulate process restart: memory index cleared, disk cache preserved.
            retrieval._cached_index = None
            self.assertEqual(len(retrieve("đi bên phải", limit=1)), 1)
            self.assertEqual(len(doc_batches), 1)

            # Add another PDF: only the new passage should be sent to batchEmbedContents.
            write_pdf(self.pdf_dir / "phan-2.pdf", [(
                "Điều 2. Nhường đường",
                "1. Phải nhường đường cho xe đi trên đường ưu tiên.",
            )])
            self.assertEqual(len(retrieve("đường ưu tiên", limit=2)), 2)
            self.assertEqual(len(doc_batches), 2)
            self.assertEqual(len(doc_batches[1]), 1)
            self.assertIn("Nhường đường", doc_batches[1][0])

    def test_hybrid_falls_back_to_tfidf_when_embedding_api_fails(self):
        write_pdf(self.pdf_dir / "van-hanh.pdf", [(
            "Điều 19. Kiểm tra dây đai",
            "1. Kiểm tra dây đai trước khi vận hành.",
        )])
        with (
            patch.dict("os.environ", {"GEMINI_API_KEY": "test-key"}, clear=False),
            patch(
                "retrieval.urlopen",
                side_effect=HTTPError("https://example.org", 429, "rate limit", None, None),
            ),
        ):
            self.assertEqual(retrieval_mode(), "tfidf")
            hits = retrieve("Kiểm tra dây đai trước khi vận hành", limit=1)
            self.assertEqual(len(hits), 1)
            self.assertEqual(hits[0]["article"], 19)

    def test_pdf_parse_disk_cache_avoids_reparsing_unchanged_pdfs(self):
        write_pdf(self.pdf_dir / "luat-mau.pdf", [(
            "Điều 5. Quy tắc mẫu",
            "1. Chấp hành hiệu lệnh của người điều khiển giao thông.",
        )])
        with patch("retrieval.parse_pdf", wraps=retrieval.parse_pdf) as parse_spy:
            self.assertEqual(len(load_rules()), 1)
            self.assertEqual(parse_spy.call_count, 1)

            # Clear in-memory caches to simulate a process restart; disk cache should serve it.
            retrieval._cached_index = None
            retrieval._read_pdf.cache_clear()
            self.assertEqual(len(load_rules()), 1)
            self.assertEqual(parse_spy.call_count, 1)

    def test_parses_qcvn_dotted_clauses_and_appendix_items(self):
        write_pdf(self.pdf_dir / "qcvn.pdf", [
            (
                "Điều 83. Điều khoản chuyển tiếp",
                "83.1. Báo hiệu đường bộ phải đúng quy chuẩn.",
                "83.2. Thay thế trước ngày 20/8/2030.",
            ),
            (
                "Phụ lục G",
                "Ý NGHĨA - SỬ DỤNG VẠCH KẺ ĐƯỜNG",
                "G2.6. Vạch chỉ dẫn sắp đến chỗ có bố trí vạch đi bộ qua đường",
                "Vạch 7.6: Vạch có dạng hình thoi, màu trắng.",
            ),
        ])
        rules = load_rules()
        self.assertEqual(
            [(r["article"], r["clause"]) for r in rules],
            [(83, 1), (83, 2), ("Phụ lục G", "G2.6")],
        )
        hits = retrieve("vạch hình thoi đi bộ qua đường", limit=1)
        self.assertEqual(len(hits), 1)
        self.assertEqual((hits[0]["article"], hits[0]["clause"]), ("Phụ lục G", "G2.6"))

    def test_matches_common_vietnamese_traffic_synonyms(self):
        write_pdf(self.pdf_dir / "bien-bao.pdf", [(
            "Phụ lục B",
            "Ý NGHĨA - SỬ DỤNG BIỂN BÁO CẤM",
            'B.31 Biển số P.131 "Cấm đỗ xe"',
            "a) Để báo nơi cấm đỗ xe, đặt biển số P.131.",
        )])
        hits = retrieve("biển báo cấm đậu xe là gì", limit=1)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["clause"], "B.31")


if __name__ == "__main__":
    unittest.main()
