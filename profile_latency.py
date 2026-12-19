"""Đo thời gian THẬT của từng bước để biết app chậm ở đâu.

Chạy (đặt cạnh app.py, cần GEMINI_API_KEY trong .env):   py profile_latency.py
"""
import os
import time
import urllib.request

from dotenv import load_dotenv

load_dotenv()
import gemini_client
import retrieval

network = []
_real_urlopen = urllib.request.urlopen


def _timed_urlopen(request, *args, **kwargs):
    started = time.perf_counter()
    try:
        return _real_urlopen(request, *args, **kwargs)
    finally:
        url = getattr(request, "full_url", str(request)).split("?")[0]
        network.append((url.rsplit("/", 1)[-1], time.perf_counter() - started))


urllib.request.urlopen = _timed_urlopen
for module in (gemini_client, retrieval):
    if hasattr(module, "urlopen"):
        module.urlopen = _timed_urlopen

import app  # noqa: E402

key = os.environ.get("GEMINI_API_KEY", "").strip()

started = time.perf_counter()
retrieval._index()
print(f"Nạp chỉ mục lần đầu : {time.perf_counter() - started:5.2f}s  (chế độ tìm kiếm: {retrieval.retrieval_mode()})")
started = time.perf_counter()
retrieval._index()
print(f"Nạp chỉ mục lần sau : {time.perf_counter() - started:5.2f}s  (phải gần 0)")
cache_file = retrieval._embedding_cache_path()
print("Cache embedding đang có:", f"{cache_file.stat().st_size // 1024} KB" if cache_file.exists() else "chưa có")

QUESTIONS = [
    "Người ngồi sau xe máy có phải đội mũ bảo hiểm không?",
    "biển cấm đậu xe là gì",
    "Người ngồi sau xe máy có phải đội mũ bảo hiểm không?",  # hỏi lại: đo hiệu quả cache
]
for question in QUESTIONS:
    network.clear()
    started = time.perf_counter()
    exchange = app.answer_question(question, key, [])
    total = time.perf_counter() - started
    network_time = sum(seconds for _, seconds in network)
    print("=" * 72)
    print("HỎI:", question)
    print(f"  tổng {total:.2f}s = mạng {network_time:.2f}s + cục bộ/chờ {total - network_time:.2f}s")
    for name, seconds in network:
        print(f"    gọi mạng {name:<22} {seconds:5.2f}s")
    print("  các bước trong app:", {k: round(v, 2) for k, v in (exchange.get("timings") or {}).items()})
    print("  chế độ:", exchange["mode"], "| số nguồn:", len(exchange["sources"]))
