"""Chạy: py debug_followup.py  (đặt cạnh app.py). Hỏi 2 câu nối tiếp và in ra từng bước để biết lỗi ở đâu."""
import os

from dotenv import load_dotenv

load_dotenv()
import app
import gemini_client

key = os.environ.get("GEMINI_API_KEY", "").strip()

_parse = gemini_client._parse_answer


def spy_parse(response, allowed_ids):
    result = _parse(response, allowed_ids)
    print("   Gemini status:", result["status"])
    return result


gemini_client._parse_answer = spy_parse

_generate = app.generate_answer


def spy_generate(question, passages, **kwargs):
    print("   gửi Gemini:", len(passages), "đoạn, history =", len(kwargs.get("history") or []), "lượt")
    return _generate(question, passages, **kwargs)


app.generate_answer = spy_generate

history = []
for question in ["biển cấm đậu á bạn", "vậy xe máy có áp dụng với biển đó không"]:
    print("=" * 70)
    print("HỎI:", question)
    exchange = app.answer_question(question, key, history)
    history.append(exchange)
    print("   chế độ:", exchange["mode"], "| follow_up:", exchange.get("follow_up"))
    print("   tìm theo:", exchange.get("search_query"))
    print("   nguồn:", [(s["article"], s["clause"]) for s in exchange["sources"]])
    print("   trả lời:", exchange["answer"][:500])
    if exchange.get("notice"):
        print("   thông báo:", exchange["notice"])
