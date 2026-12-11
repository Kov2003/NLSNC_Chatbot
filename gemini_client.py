"""Thành viên 3 triển khai gửi câu hỏi và căn cứ cho Gemini."""

DEFAULT_MODEL = "gemini-3.5-flash-lite"


class GeminiError(RuntimeError):
    """Lỗi gọi API hoặc phản hồi Gemini không hợp lệ."""


def generate_answer(
    question: str,
    passages: list[dict],
    api_key: str | None = None,
    model: str | None = None,
) -> dict:
    """Trả từ điển có ba trường status, answer và source_ids."""
    raise NotImplementedError("Thành viên 3 sẽ triển khai kết nối Gemini.")
