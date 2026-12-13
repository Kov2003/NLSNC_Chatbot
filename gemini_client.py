"""Thành viên 3 - PHAM HOANG PHONG triển khai gửi câu hỏi và căn cứ cho Gemini."""


import json
import os
import re
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import Request, urlopen


DEFAULT_MODEL = "gemini-3.5-flash-lite"
API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
ANSWER_STATUSES = ["answered", "clarify", "insufficient"]


class GeminiError(RuntimeError):
    """A Gemini error whose message can be displayed in the demo."""


def _parse_answer(response: dict, allowed_ids: set[str]) -> dict:
    try:
        candidate = response["candidates"][0]
        if candidate.get("finishReason") not in (None, "STOP"):
            raise GeminiError("Gemini chưa hoàn tất câu trả lời.")
        parts = candidate["content"]["parts"]
        answer_json = "".join(
            part.get("text", "") for part in parts if not part.get("thought")
        )
        result = json.loads(answer_json)
        status = result["status"]
        answer = result["answer"]
        source_ids = result["source_ids"]
    except (AttributeError, IndexError, KeyError, TypeError, json.JSONDecodeError):
        raise GeminiError("Gemini chưa trả về câu trả lời đọc được.") from None

    if status not in ANSWER_STATUSES or not isinstance(answer, str) or not answer.strip():
        raise GeminiError("Gemini trả về câu trả lời không đúng cấu trúc.")

    if not isinstance(source_ids, list) or any(
        not isinstance(source_id, str) or source_id not in allowed_ids
        for source_id in source_ids
    ):
        raise GeminiError("Gemini dẫn mã điều khoản ngoài các đoạn đã tra cứu.")

    if status == "answered" and not source_ids:
        raise GeminiError("Gemini chưa cung cấp căn cứ cho câu trả lời.")

    return {
        "status": status,
        "answer": answer.strip(),
        "source_ids": list(dict.fromkeys(source_ids)),
    }


def generate_answer(
    question: str,
    passages: list[dict],
    api_key: str | None = None,
    model: str | None = None,
) -> dict:
    """Trả từ điển có ba trường status, answer và source_ids."""
    raise NotImplementedError("Thành viên 3 sẽ triển khai kết nối Gemini.")
