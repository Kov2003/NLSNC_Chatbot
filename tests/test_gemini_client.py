import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from gemini_client import GeminiError, generate_answer


PASSAGES = [{
    "id": "dieukhoan-1",
    "text": "Đoạn quy định mẫu.",
    "document": "Văn bản mẫu",
    "article": 1,
    "pdf_path": "local-fixture.pdf",
    "source_url": "https://example.org",
}]


def model_response(result: dict) -> io.BytesIO:
    response = {"candidates": [{"content": {"parts": [{"text": json.dumps(result)}]}}]}
    return io.BytesIO(json.dumps(response).encode("utf-8"))


class GeminiClientTest(unittest.TestCase):
    @patch("gemini_client.urlopen")
    def test_sends_question_and_evidence_and_returns_verified_citation(self, open_url):
        result = {"status": "answered", "answer": "Câu trả lời mẫu.", "source_ids": ["dieukhoan-1"]}
        open_url.return_value = model_response(result)

        self.assertEqual(generate_answer("Câu hỏi mẫu?", PASSAGES, api_key="example-key"), result)

        request = open_url.call_args.args[0]
        self.assertTrue(request.full_url.endswith("/gemini-3.5-flash-lite:generateContent"))
        self.assertNotIn("example-key", request.full_url)
        self.assertEqual(request.get_header("X-goog-api-key"), "example-key")
        body = json.loads(request.data)
        user_input = json.loads(body["contents"][0]["parts"][0]["text"])
        self.assertEqual(user_input["question"], "Câu hỏi mẫu?")
        self.assertEqual(user_input["passages"], [{
            "id": "dieukhoan-1",
            "text": "Đoạn quy định mẫu.",
            "document": "Văn bản mẫu",
            "article": 1,
        }])
        self.assertEqual(body["generationConfig"]["responseMimeType"], "application/json")

    @patch("gemini_client.urlopen")
    def test_rejects_citation_outside_retrieval_results(self, open_url):
        open_url.return_value = model_response({
            "status": "answered",
            "answer": "Căn cứ được mô hình tạo thêm.",
            "source_ids": ["dieukhoan-1", "dieukhoan-2"],
        })

        with self.assertRaises(GeminiError):
            generate_answer("Câu hỏi mẫu?", PASSAGES, api_key="example-key")

    @patch("gemini_client.urlopen")
    def test_empty_passages_skip_http(self, open_url):
        result = generate_answer("Câu hỏi ngoài phạm vi?", [], api_key="example-key")

        self.assertEqual(result["status"], "insufficient")
        self.assertEqual(result["source_ids"], [])
        open_url.assert_not_called()

    @patch("gemini_client.urlopen")
    def test_api_failure_uses_localized_error_without_sensitive_details(self, open_url):
        open_url.side_effect = HTTPError("https://example.org", 429, "example-key", None, None)

        with self.assertRaisesRegex(GeminiError, "hạn mức") as context:
            generate_answer("Câu hỏi mẫu?", PASSAGES, api_key="example-key")

        self.assertNotIn("example-key", str(context.exception))


if __name__ == "__main__":
    unittest.main()
