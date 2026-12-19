# import os
# from pathlib import Path

# import streamlit as st
# from dotenv import load_dotenv

# from gemini_client import DEFAULT_MODEL, GeminiError, generate_answer
# from retrieval import RuleDataError, index_warnings, retrieval_mode, retrieve, retrieve_whole_article


# SAMPLE_QUESTIONS = (
#     ("Đèn vàng", "Đèn chuyển vàng khi xe đã qua vạch dừng thì xử lý thế nào?"),
#     ("Chuyển làn", "Khi chuyển làn, người đi xe máy cần làm gì?"),
#     ("Mũ bảo hiểm", "Người ngồi sau xe máy có phải đội mũ bảo hiểm và cài quai không?"),
#     ("Chở người", "Xe máy được chở hai người trong trường hợp nào?"),
# )


# def _format_citation(source: dict) -> str:
#     article = str(source["article"])
#     if article.startswith("Phụ lục "):
#         if source.get("clause") is not None:
#             return f"Mục {source['clause']}, {article}"
#         return article
#     citation = f"Điều {article}"
#     if source.get("clause") is not None:
#         citation = f"Khoản {source['clause']} {citation}"
#     if source.get("point"):
#         citation = f"Điểm {source['point']}, {citation.lower()}"
#     return citation


# def _format_page(source: dict) -> str:
#     first_page = source["pdf_page"]
#     last_page = source.get("pdf_end_page", first_page)
#     return f"Trang {first_page}" if last_page == first_page else f"Trang {first_page}–{last_page}"


# def _escape_md_cell(text: str) -> str:
#     return " ".join(text.split()).replace("|", "\\|")


# def _summarize_snippet(text: str, max_len: int = 160) -> str:
#     compact = " ".join(text.split())
#     if len(compact) <= max_len:
#         return compact.replace("|", "\\|")
#     clipped = compact[:max_len].rsplit(" ", 1)[0] or compact[:max_len]
#     return f"{clipped}…".replace("|", "\\|")


# def _build_direct_overview(passages: list[dict]) -> str:
#     docs = ", ".join(dict.fromkeys(f"`{entry['document']}`" for entry in passages))
#     lines = [
#         f"Tìm thấy **{len(passages)} đoạn quy định liên quan** trong {docs}:",
#         "",
#         "| Mục trích dẫn | Nội dung tóm tắt | Trang | Tệp PDF |",
#         "| --- | --- | --- | --- |",
#     ]
#     for entry in passages:
#         citation = _escape_md_cell(_format_citation(entry))
#         topic = _escape_md_cell(entry["topic"])
#         snippet = _summarize_snippet(entry["text"])
#         page_label = _format_page(entry)
#         document = _escape_md_cell(entry["document"])
#         lines.append(
#             f"| **{citation}** · *{topic}* | {snippet} | {page_label} | `{document}` |"
#         )
#     lines.extend(["", "*Xem toàn văn từng điều khoản ở mục **Căn cứ pháp lý** bên dưới.*"])
#     return "\n".join(lines)


# def answer_question(question: str, api_key: str) -> dict:
#     try:
#         article_passages = retrieve_whole_article(question)
#         passages = article_passages if article_passages is not None else retrieve(question, limit=6)
#         data_warnings = index_warnings()
#     except RuleDataError as error:
#         return {
#             "question": question,
#             "answer": str(error),
#             "sources": [],
#             "mode": "Lỗi dữ liệu",
#         }
#     if not passages:
#         return {
#             "question": question,
#             "answer": (
#                 "Các PDF trong thư mục dữ liệu chưa có căn cứ phù hợp cho câu hỏi này."
#             ),
#             "sources": [],
#             "mode": "Chưa có căn cứ",
#             "data_warnings": data_warnings,
#         }

#     if article_passages is not None:
#         first = passages[0]
#         last = passages[-1]
#         first_page = first["pdf_page"]
#         last_page = last.get("pdf_end_page", first_page)
#         page_range = f"Trang {first_page}" if first_page == last_page else f"Trang {first_page}–{last_page}"
#         return {
#             "question": question,
#             "answer": (
#                 f"**Điều {first['article']} · {first['topic']}**\n\n"
#                 f"Trích toàn văn **{len(passages)} mục** từ tệp `{first['document']}` ({page_range})."
#             ),
#             "sources": passages,
#             "mode": "Tra cứu toàn điều",
#             "whole_article": True,
#             "data_warnings": data_warnings,
#         }

#     notice = ""
#     if api_key:
#         try:
#             result = generate_answer(question, passages, api_key=api_key)
#             sources_by_id = {entry["id"]: entry for entry in passages}
#             return {
#                 "question": question,
#                 "answer": result["answer"],
#                 "sources": [sources_by_id[source_id] for source_id in result["source_ids"]],
#                 "mode": "Gemini",
#                 "data_warnings": data_warnings,
#             }
#         except GeminiError as error:
#             notice = str(error)

#     return {
#         "question": question,
#         "answer": _build_direct_overview(passages),
#         "sources": passages,
#         "mode": "Tra cứu trực tiếp",
#         "notice": notice,
#         "data_warnings": data_warnings,
#     }


# def render_exchange(exchange: dict) -> None:
#     with st.chat_message("user"):
#         st.text(exchange["question"], wrap=True)
#     with st.chat_message("assistant"):
#         st.caption(exchange["mode"])
#         if exchange.get("notice"):
#             st.warning(exchange["notice"])
#         if exchange.get("data_warnings"):
#             with st.expander("PDF cần kiểm tra"):
#                 for warning in exchange["data_warnings"]:
#                     st.text(warning, wrap=True)
#         st.markdown(exchange["answer"])
#         if exchange["sources"]:
#             st.markdown("**Căn cứ pháp lý**")
#         for index, source in enumerate(exchange["sources"]):
#             citation = _format_citation(source)
#             page_label = _format_page(source)
#             with st.expander(
#                 f"**{citation}** · {page_label} · `{source['document']}` · {source['topic']}",
#                 expanded=bool(exchange.get("whole_article")) or index == 0,
#             ):
#                 st.text(source["text"], wrap=True)
#                 st.caption(f"Mục: {citation} · {page_label} · Tệp: {source['document']}")
#                 if source.get("source_url"):
#                     st.link_button("Đối chiếu văn bản chính thức", source["source_url"])


# def main() -> None:
#     st.set_page_config(page_title="Tra cứu luật giao thông", layout="wide")
#     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
#     api_key = os.environ.get("GEMINI_API_KEY", "").strip()
#     st.session_state.setdefault("exchanges", [])

#     st.html("""
#     <style>
#         .stMainBlockContainer { max-width: 65rem; padding-top: 3.3rem; }
#         .demo-header {
#             background: linear-gradient(120deg, #112a38, #173e43);
#             border-radius: 1rem;
#             color: #fcf9f0;
#             padding: clamp(1.45rem, 4vw, 3rem);
#             margin-bottom: 1.25rem;
#         }
#         .demo-header h1 {
#             color: inherit;
#             font-size: clamp(1.8rem, 4vw, 3.3rem);
#             line-height: 1.08;
#             letter-spacing: -0.035em;
#             padding: 0;
#             margin: .35rem 0 .8rem;
#         }
#         .demo-header p { margin: 0; color: #e2eeea; }
#         .demo-header .course {
#             color: #f5c47d;
#             font-size: .77rem;
#             font-weight: 700;
#             letter-spacing: .10em;
#         }
#         [data-testid="stChatMessage"] { border-radius: .75rem; }
#         [data-testid="stChatMessage"] [data-testid="stText"] p {
#             font-family: inherit;
#         }
#         @media (max-width: 640px) {
#             .stMainBlockContainer { padding-top: 2.5rem; }
#         }
#     </style>
#     <header class="demo-header">
#         <div class="course">DEMO HỌC PHẦN CT999</div>
#         <h1>Tra cứu luật giao thông</h1>
#         <p>Hỏi đáp quy tắc dành cho người đi xe máy tại Việt Nam.</p>
#     </header>
#     """)

#     with st.sidebar:
#         st.subheader("Chế độ trả lời", anchor=False)
#         if api_key:
#             st.write("Gemini · đã cấu hình API key")
#             st.caption(os.environ.get("GEMINI_MODEL", "").strip() or DEFAULT_MODEL)
#         else:
#             st.write("Tra cứu trực tiếp")
#             st.caption("Trích điều khoản trực tiếp từ PDF.")

#         st.divider()
#         st.subheader("Tìm kiếm", anchor=False)
#         search_mode_slot = st.container()

#         st.divider()
#         st.subheader("Nguồn dữ liệu", anchor=False)
#         st.caption("PDF được nạp khi mở ứng dụng. Thay đổi trong data/pdfs được cập nhật ở câu hỏi tiếp theo.")
#         warnings_slot = st.container()
#         st.divider()
#         if st.button("Xóa lịch sử hỏi đáp", width="stretch", disabled=not st.session_state.exchanges):
#             st.session_state.exchanges = []
#             st.rerun()

#     st.markdown("**Thử một câu hỏi**")
#     sample = None
#     for (label, example), column in zip(SAMPLE_QUESTIONS, st.columns(4)):
#         with column:
#             if st.button(label, help=example, width="stretch"):
#                 sample = example

#     for exchange in st.session_state.exchanges:
#         render_exchange(exchange)

#     entered_question = st.chat_input("Nhập câu hỏi về luật giao thông", max_chars=500)
#     question = sample or (entered_question or "").strip()
#     if question:
#         with st.spinner("Đang tìm căn cứ pháp lý…"):
#             exchange = answer_question(question, api_key)
#         st.session_state.exchanges.append(exchange)
#         st.rerun()

#     # Nạp chỉ mục âm thầm sau khi giao diện chính đã hiển thị để không che màn hình lúc mới mở.
#     startup_warnings = index_warnings()
#     with search_mode_slot:
#         if retrieval_mode() == "hybrid":
#             st.caption("Hybrid · TF-IDF + Gemini Embedding")
#         elif api_key:
#             st.caption("TF-IDF · chưa đủ cache embedding (chạy python retrieval.py để tạo cache)")
#         else:
#             st.caption("TF-IDF · thêm GEMINI_API_KEY để bật Hybrid Embedding")
#     if startup_warnings:
#         with warnings_slot:
#             with st.expander("PDF cần kiểm tra"):
#                 for warning in startup_warnings:
#                     st.text(warning, wrap=True)


# if __name__ == "__main__":
#     main()

# import os
# import re
# import time
# from pathlib import Path

# import streamlit as st
# from dotenv import load_dotenv

# from gemini_client import DEFAULT_MODEL, GeminiError, generate_answer, rewrite_query
# from retrieval import RuleDataError, asks_for_appearance, index_warnings, retrieval_mode, retrieve, retrieve_whole_article


# SAMPLE_QUESTIONS = (
#     ("Đèn vàng", "Đèn chuyển vàng khi xe đã qua vạch dừng thì xử lý thế nào?"),
#     ("Chuyển làn", "Khi chuyển làn, người đi xe máy cần làm gì?"),
#     ("Mũ bảo hiểm", "Người ngồi sau xe máy có phải đội mũ bảo hiểm và cài quai không?"),
#     ("Chở người", "Xe máy được chở hai người trong trường hợp nào?"),
# )


# def _format_citation(source: dict) -> str:
#     article = str(source["article"])
#     if article.startswith("Phụ lục "):
#         if source.get("clause") is not None:
#             return f"Mục {source['clause']}, {article}"
#         return article
#     citation = f"Điều {article}"
#     if source.get("clause") is not None:
#         citation = f"Khoản {source['clause']} {citation}"
#     if source.get("point"):
#         citation = f"Điểm {source['point']}, {citation.lower()}"
#     return citation


# def _format_page(source: dict) -> str:
#     first_page = source["pdf_page"]
#     last_page = source.get("pdf_end_page", first_page)
#     return f"Trang {first_page}" if last_page == first_page else f"Trang {first_page}–{last_page}"


# @st.cache_data(show_spinner=False, max_entries=32)
# def _render_pdf_page(pdf_path: str, page_number: int):
#     """Vẽ một trang PDF thành ảnh (cần: pip install pypdfium2). Lỗi thì trả None."""
#     try:
#         import pypdfium2 as pdfium

#         pdf = pdfium.PdfDocument(pdf_path)
#         try:
#             return pdf[page_number - 1].render(scale=1.4).to_pil()
#         finally:
#             pdf.close()
#     except Exception:
#         return None


# def _page_refs(passages: list[dict], limit: int = 3) -> list[dict]:
#     refs, seen = [], set()
#     for entry in passages:
#         key = (entry["pdf_path"], entry["pdf_page"])
#         if key in seen:
#             continue
#         seen.add(key)
#         refs.append({
#             "path": entry["pdf_path"], "page": entry["pdf_page"],
#             "document": entry["document"], "label": _format_citation(entry),
#         })
#         if len(refs) == limit:
#             break
#     return refs


# FOLLOW_UP = re.compile(r"\b(?:đó|nó|vậy|còn|trên|vừa|đề cập|thì sao)\b", re.IGNORECASE)


# def _contextual_query(question: str, history) -> str:
#     """Câu hỏi nối tiếp ("biển đó cấm xe nào?") được ghép với câu hỏi trước để tìm đúng đoạn."""
#     if _is_follow_up(question, history):
#         last = history[-1]
#         previous = (last.get("search_query") or last.get("question", ""))[-240:]
#         return f"{previous} {question}"
#     return question


# def _is_follow_up(question: str, history) -> bool:
#     return bool(history) and len(question.split()) <= 14 and FOLLOW_UP.search(question) is not None


# def _previous_sources(history, limit: int = 3) -> list[dict]:
#     """Các đoạn luật của lượt gần nhất có căn cứ, để câu hỏi nối tiếp vẫn thấy chủ đề cũ."""
#     for exchange in reversed(history):
#         found = exchange.get("sources") or exchange.get("retrieved")
#         if found:
#             return found[:limit]
#     return []


# def _history_for_model(history, turns: int = 3) -> list[dict]:
#     usable = [ex for ex in history if ex.get("mode") not in ("Lỗi dữ liệu", "Chưa có căn cứ")]
#     return [{"question": ex["question"], "answer": ex["answer"]} for ex in usable[-turns:]]


# def _escape_md_cell(text: str) -> str:
#     return " ".join(text.split()).replace("|", "\\|")


# def _summarize_snippet(text: str, max_len: int = 160) -> str:
#     compact = " ".join(text.split())
#     if len(compact) <= max_len:
#         return compact.replace("|", "\\|")
#     clipped = compact[:max_len].rsplit(" ", 1)[0] or compact[:max_len]
#     return f"{clipped}…".replace("|", "\\|")


# def _build_direct_overview(passages: list[dict]) -> str:
#     docs = ", ".join(dict.fromkeys(f"`{entry['document']}`" for entry in passages))
#     lines = [
#         f"Tìm thấy **{len(passages)} đoạn quy định liên quan** trong {docs}:",
#         "",
#         "| Mục trích dẫn | Nội dung tóm tắt | Trang | Tệp PDF |",
#         "| --- | --- | --- | --- |",
#     ]
#     for entry in passages:
#         citation = _escape_md_cell(_format_citation(entry))
#         topic = _escape_md_cell(entry["topic"])
#         snippet = _summarize_snippet(entry["text"])
#         page_label = _format_page(entry)
#         document = _escape_md_cell(entry["document"])
#         lines.append(
#             f"| **{citation}** · *{topic}* | {snippet} | {page_label} | `{document}` |"
#         )
#     lines.extend(["", "*Xem toàn văn từng điều khoản ở mục **Căn cứ pháp lý** bên dưới.*"])
#     return "\n".join(lines)


# def answer_question(question: str, api_key: str, history=()) -> dict:
#     timings: dict[str, float] = {}
#     try:
#         article_passages = retrieve_whole_article(question)
#         follow_up = _is_follow_up(question, history)
#         if api_key and article_passages is None:
#             started = time.perf_counter()
#             rewritten = rewrite_query(
#                 question, api_key, history=_history_for_model(history, turns=2)
#             )
#             timings["viết lại câu hỏi"] = time.perf_counter() - started
#             search_query = (
#                 f"{question} {rewritten}"
#                 if rewritten and rewritten != question
#                 else _contextual_query(question, history)
#             )
#         else:
#             search_query = _contextual_query(question, history)
#         started = time.perf_counter()
#         passages = article_passages if article_passages is not None else retrieve(search_query, limit=10)
#         timings["tìm đoạn luật"] = time.perf_counter() - started
#         if follow_up and article_passages is None:
#             known = {entry["id"] for entry in passages}
#             passages = passages + [e for e in _previous_sources(history) if e["id"] not in known]
#         data_warnings = index_warnings()
#     except RuleDataError as error:
#         return {
#             "question": question,
#             "answer": str(error),
#             "sources": [],
#             "mode": "Lỗi dữ liệu",
#         }
#     if not passages:
#         return {
#             "question": question,
#             "answer": (
#                 "Các PDF trong thư mục dữ liệu chưa có căn cứ phù hợp cho câu hỏi này."
#             ),
#             "sources": [],
#             "mode": "Chưa có căn cứ",
#             "data_warnings": data_warnings,
#         }

#     if article_passages is not None:
#         first = passages[0]
#         last = passages[-1]
#         first_page = first["pdf_page"]
#         last_page = last.get("pdf_end_page", first_page)
#         page_range = f"Trang {first_page}" if first_page == last_page else f"Trang {first_page}–{last_page}"
#         return {
#             "question": question,
#             "answer": (
#                 f"**Điều {first['article']} · {first['topic']}**\n\n"
#                 f"Trích toàn văn **{len(passages)} mục** từ tệp `{first['document']}` ({page_range})."
#             ),
#             "sources": passages,
#             "mode": "Tra cứu toàn điều",
#             "whole_article": True,
#             "data_warnings": data_warnings,
#         }

#     page_refs = _page_refs(passages) if asks_for_appearance(question) else []
#     notice = ""
#     if api_key:
#         try:
#             started = time.perf_counter()
#             result = generate_answer(
#                 question, passages, api_key=api_key, history=_history_for_model(history)
#             )
#             timings["Gemini trả lời"] = time.perf_counter() - started
#             sources_by_id = {entry["id"]: entry for entry in passages}
#             return {
#                 "question": question,
#                 "answer": result["answer"],
#                 "sources": [sources_by_id[source_id] for source_id in result["source_ids"]],
#                 "mode": "Gemini",
#                 "timings": timings,
#                 "page_refs": page_refs,
#                 "follow_up": follow_up,
#                 "search_query": search_query,
#                 "retrieved": passages[:4],
#                 "data_warnings": data_warnings,
#             }
#         except GeminiError as error:
#             notice = str(error)

#     return {
#         "question": question,
#         "answer": _build_direct_overview(passages),
#         "sources": passages,
#         "mode": "Tra cứu trực tiếp",
#         "timings": timings,
#         "page_refs": page_refs,
#         "follow_up": follow_up,
#         "search_query": search_query,
#         "retrieved": passages[:4],
#         "notice": notice,
#         "data_warnings": data_warnings,
#     }


# def render_exchange(exchange: dict) -> None:
#     with st.chat_message("user"):
#         st.text(exchange["question"], wrap=True)
#     with st.chat_message("assistant"):
#         st.caption(exchange["mode"])
#         if exchange.get("timings"):
#             st.caption("⏱ " + " · ".join(f"{name} {seconds:.1f}s" for name, seconds in exchange["timings"].items()))
#         if exchange.get("follow_up"):
#             st.caption("Đã dùng ngữ cảnh các câu hỏi trước")
#         if exchange.get("notice"):
#             st.warning(exchange["notice"])
#         if exchange.get("data_warnings"):
#             with st.expander("PDF cần kiểm tra"):
#                 for warning in exchange["data_warnings"]:
#                     st.text(warning, wrap=True)
#         st.markdown(exchange["answer"])
#         if exchange.get("page_refs"):
#             st.markdown("**Hình trong PDF (trang chứa đoạn liên quan)**")
#             for ref in exchange["page_refs"]:
#                 image = _render_pdf_page(ref["path"], ref["page"])
#                 if image is not None:
#                     st.image(image, caption=f"{ref['label']} · Trang {ref['page']} · {ref['document']}")
#         if exchange["sources"]:
#             st.markdown("**Căn cứ pháp lý**")
#         for index, source in enumerate(exchange["sources"]):
#             citation = _format_citation(source)
#             page_label = _format_page(source)
#             with st.expander(
#                 f"**{citation}** · {page_label} · `{source['document']}` · {source['topic']}",
#                 expanded=bool(exchange.get("whole_article")) or index == 0,
#             ):
#                 st.text(source["text"], wrap=True)
#                 st.caption(f"Mục: {citation} · {page_label} · Tệp: {source['document']}")
#                 if source.get("source_url"):
#                     st.link_button("Đối chiếu văn bản chính thức", source["source_url"])


# def main() -> None:
#     st.set_page_config(page_title="Tra cứu luật giao thông", layout="wide")
#     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
#     api_key = os.environ.get("GEMINI_API_KEY", "").strip()
#     st.session_state.setdefault("exchanges", [])

#     st.html("""
#     <style>
#         .stMainBlockContainer { max-width: 65rem; padding-top: 3.3rem; }
#         .demo-header {
#             background: linear-gradient(120deg, #112a38, #173e43);
#             border-radius: 1rem;
#             color: #fcf9f0;
#             padding: clamp(1.45rem, 4vw, 3rem);
#             margin-bottom: 1.25rem;
#         }
#         .demo-header h1 {
#             color: inherit;
#             font-size: clamp(1.8rem, 4vw, 3.3rem);
#             line-height: 1.08;
#             letter-spacing: -0.035em;
#             padding: 0;
#             margin: .35rem 0 .8rem;
#         }
#         .demo-header p { margin: 0; color: #e2eeea; }
#         .demo-header .course {
#             color: #f5c47d;
#             font-size: .77rem;
#             font-weight: 700;
#             letter-spacing: .10em;
#         }
#         [data-testid="stChatMessage"] { border-radius: .75rem; }
#         [data-testid="stChatMessage"] [data-testid="stText"] p {
#             font-family: inherit;
#         }
#         @media (max-width: 640px) {
#             .stMainBlockContainer { padding-top: 2.5rem; }
#         }
#     </style>
#     <header class="demo-header">
#         <div class="course">DEMO HỌC PHẦN CT999</div>
#         <h1>Tra cứu luật giao thông</h1>
#         <p>Hỏi đáp quy tắc dành cho người đi xe máy tại Việt Nam.</p>
#     </header>
#     """)

#     with st.sidebar:
#         st.subheader("Chế độ trả lời", anchor=False)
#         if api_key:
#             st.write("Gemini · đã cấu hình API key")
#             st.caption(os.environ.get("GEMINI_MODEL", "").strip() or DEFAULT_MODEL)
#         else:
#             st.write("Tra cứu trực tiếp")
#             st.caption("Trích điều khoản trực tiếp từ PDF.")

#         st.divider()
#         st.subheader("Tìm kiếm", anchor=False)
#         search_mode_slot = st.container()

#         st.divider()
#         st.subheader("Nguồn dữ liệu", anchor=False)
#         st.caption("PDF được nạp khi mở ứng dụng. Thay đổi trong data/pdfs được cập nhật ở câu hỏi tiếp theo.")
#         warnings_slot = st.container()
#         st.divider()
#         if st.button("Xóa lịch sử hỏi đáp", width="stretch", disabled=not st.session_state.exchanges):
#             st.session_state.exchanges = []
#             st.rerun()

#     st.markdown("**Thử một câu hỏi**")
#     sample = None
#     for (label, example), column in zip(SAMPLE_QUESTIONS, st.columns(4)):
#         with column:
#             if st.button(label, help=example, width="stretch"):
#                 sample = example

#     for exchange in st.session_state.exchanges:
#         render_exchange(exchange)

#     entered_question = st.chat_input("Nhập câu hỏi về luật giao thông", max_chars=500)
#     question = sample or (entered_question or "").strip()
#     if question:
#         with st.spinner("Đang tìm căn cứ pháp lý…"):
#             exchange = answer_question(question, api_key, st.session_state.exchanges)
#         st.session_state.exchanges.append(exchange)
#         st.rerun()

#     # Nạp chỉ mục âm thầm sau khi giao diện chính đã hiển thị để không che màn hình lúc mới mở.
#     startup_warnings = index_warnings()
#     with search_mode_slot:
#         if retrieval_mode() == "hybrid":
#             st.caption("Hybrid · TF-IDF + Gemini Embedding")
#         elif api_key:
#             st.caption("TF-IDF · chưa đủ cache embedding (chạy python retrieval.py để tạo cache)")
#         else:
#             st.caption("TF-IDF · thêm GEMINI_API_KEY để bật Hybrid Embedding")
#     if startup_warnings:
#         with warnings_slot:
#             with st.expander("PDF cần kiểm tra"):
#                 for warning in startup_warnings:
#                     st.text(warning, wrap=True)


# if __name__ == "__main__":
#     main()

#sang thu 7
# import os
# from pathlib import Path

# import streamlit as st
# from dotenv import load_dotenv

# from gemini_client import DEFAULT_MODEL, GeminiError, generate_answer
# from retrieval import RuleDataError, index_warnings, retrieval_mode, retrieve, retrieve_whole_article


# SAMPLE_QUESTIONS = (
#     ("Đèn vàng", "Đèn chuyển vàng khi xe đã qua vạch dừng thì xử lý thế nào?"),
#     ("Chuyển làn", "Khi chuyển làn, người đi xe máy cần làm gì?"),
#     ("Mũ bảo hiểm", "Người ngồi sau xe máy có phải đội mũ bảo hiểm và cài quai không?"),
#     ("Chở người", "Xe máy được chở hai người trong trường hợp nào?"),
# )


# def _format_citation(source: dict) -> str:
#     article = str(source["article"])
#     if article.startswith("Phụ lục "):
#         if source.get("clause") is not None:
#             return f"Mục {source['clause']}, {article}"
#         return article
#     citation = f"Điều {article}"
#     if source.get("clause") is not None:
#         citation = f"Khoản {source['clause']} {citation}"
#     if source.get("point"):
#         citation = f"Điểm {source['point']}, {citation.lower()}"
#     return citation


# def _format_page(source: dict) -> str:
#     first_page = source["pdf_page"]
#     last_page = source.get("pdf_end_page", first_page)
#     return f"Trang {first_page}" if last_page == first_page else f"Trang {first_page}–{last_page}"


# def _escape_md_cell(text: str) -> str:
#     return " ".join(text.split()).replace("|", "\\|")


# def _summarize_snippet(text: str, max_len: int = 160) -> str:
#     compact = " ".join(text.split())
#     if len(compact) <= max_len:
#         return compact.replace("|", "\\|")
#     clipped = compact[:max_len].rsplit(" ", 1)[0] or compact[:max_len]
#     return f"{clipped}…".replace("|", "\\|")


# def _build_direct_overview(passages: list[dict]) -> str:
#     docs = ", ".join(dict.fromkeys(f"`{entry['document']}`" for entry in passages))
#     lines = [
#         f"Tìm thấy **{len(passages)} đoạn quy định liên quan** trong {docs}:",
#         "",
#         "| Mục trích dẫn | Nội dung tóm tắt | Trang | Tệp PDF |",
#         "| --- | --- | --- | --- |",
#     ]
#     for entry in passages:
#         citation = _escape_md_cell(_format_citation(entry))
#         topic = _escape_md_cell(entry["topic"])
#         snippet = _summarize_snippet(entry["text"])
#         page_label = _format_page(entry)
#         document = _escape_md_cell(entry["document"])
#         lines.append(
#             f"| **{citation}** · *{topic}* | {snippet} | {page_label} | `{document}` |"
#         )
#     lines.extend(["", "*Xem toàn văn từng điều khoản ở mục **Căn cứ pháp lý** bên dưới.*"])
#     return "\n".join(lines)


# def answer_question(question: str, api_key: str) -> dict:
#     try:
#         article_passages = retrieve_whole_article(question)
#         passages = article_passages if article_passages is not None else retrieve(question, limit=6)
#         data_warnings = index_warnings()
#     except RuleDataError as error:
#         return {
#             "question": question,
#             "answer": str(error),
#             "sources": [],
#             "mode": "Lỗi dữ liệu",
#         }
#     if not passages:
#         return {
#             "question": question,
#             "answer": (
#                 "Các PDF trong thư mục dữ liệu chưa có căn cứ phù hợp cho câu hỏi này."
#             ),
#             "sources": [],
#             "mode": "Chưa có căn cứ",
#             "data_warnings": data_warnings,
#         }

#     if article_passages is not None:
#         first = passages[0]
#         last = passages[-1]
#         first_page = first["pdf_page"]
#         last_page = last.get("pdf_end_page", first_page)
#         page_range = f"Trang {first_page}" if first_page == last_page else f"Trang {first_page}–{last_page}"
#         return {
#             "question": question,
#             "answer": (
#                 f"**Điều {first['article']} · {first['topic']}**\n\n"
#                 f"Trích toàn văn **{len(passages)} mục** từ tệp `{first['document']}` ({page_range})."
#             ),
#             "sources": passages,
#             "mode": "Tra cứu toàn điều",
#             "whole_article": True,
#             "data_warnings": data_warnings,
#         }

#     notice = ""
#     if api_key:
#         try:
#             result = generate_answer(question, passages, api_key=api_key)
#             sources_by_id = {entry["id"]: entry for entry in passages}
#             return {
#                 "question": question,
#                 "answer": result["answer"],
#                 "sources": [sources_by_id[source_id] for source_id in result["source_ids"]],
#                 "mode": "Gemini",
#                 "data_warnings": data_warnings,
#             }
#         except GeminiError as error:
#             notice = str(error)

#     return {
#         "question": question,
#         "answer": _build_direct_overview(passages),
#         "sources": passages,
#         "mode": "Tra cứu trực tiếp",
#         "notice": notice,
#         "data_warnings": data_warnings,
#     }


# def render_exchange(exchange: dict) -> None:
#     with st.chat_message("user"):
#         st.text(exchange["question"], wrap=True)
#     with st.chat_message("assistant"):
#         st.caption(exchange["mode"])
#         if exchange.get("notice"):
#             st.warning(exchange["notice"])
#         if exchange.get("data_warnings"):
#             with st.expander("PDF cần kiểm tra"):
#                 for warning in exchange["data_warnings"]:
#                     st.text(warning, wrap=True)
#         st.markdown(exchange["answer"])
#         if exchange["sources"]:
#             st.markdown("**Căn cứ pháp lý**")
#         for index, source in enumerate(exchange["sources"]):
#             citation = _format_citation(source)
#             page_label = _format_page(source)
#             with st.expander(
#                 f"**{citation}** · {page_label} · `{source['document']}` · {source['topic']}",
#                 expanded=bool(exchange.get("whole_article")) or index == 0,
#             ):
#                 st.text(source["text"], wrap=True)
#                 st.caption(f"Mục: {citation} · {page_label} · Tệp: {source['document']}")
#                 if source.get("source_url"):
#                     st.link_button("Đối chiếu văn bản chính thức", source["source_url"])


# def main() -> None:
#     st.set_page_config(page_title="Tra cứu luật giao thông", layout="wide")
#     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
#     api_key = os.environ.get("GEMINI_API_KEY", "").strip()
#     st.session_state.setdefault("exchanges", [])

#     st.html("""
#     <style>
#         .stMainBlockContainer { max-width: 65rem; padding-top: 3.3rem; }
#         .demo-header {
#             background: linear-gradient(120deg, #112a38, #173e43);
#             border-radius: 1rem;
#             color: #fcf9f0;
#             padding: clamp(1.45rem, 4vw, 3rem);
#             margin-bottom: 1.25rem;
#         }
#         .demo-header h1 {
#             color: inherit;
#             font-size: clamp(1.8rem, 4vw, 3.3rem);
#             line-height: 1.08;
#             letter-spacing: -0.035em;
#             padding: 0;
#             margin: .35rem 0 .8rem;
#         }
#         .demo-header p { margin: 0; color: #e2eeea; }
#         .demo-header .course {
#             color: #f5c47d;
#             font-size: .77rem;
#             font-weight: 700;
#             letter-spacing: .10em;
#         }
#         [data-testid="stChatMessage"] { border-radius: .75rem; }
#         [data-testid="stChatMessage"] [data-testid="stText"] p {
#             font-family: inherit;
#         }
#         @media (max-width: 640px) {
#             .stMainBlockContainer { padding-top: 2.5rem; }
#         }
#     </style>
#     <header class="demo-header">
#         <div class="course">DEMO HỌC PHẦN CT999</div>
#         <h1>Tra cứu luật giao thông</h1>
#         <p>Hỏi đáp quy tắc dành cho người đi xe máy tại Việt Nam.</p>
#     </header>
#     """)

#     with st.sidebar:
#         st.subheader("Chế độ trả lời", anchor=False)
#         if api_key:
#             st.write("Gemini · đã cấu hình API key")
#             st.caption(os.environ.get("GEMINI_MODEL", "").strip() or DEFAULT_MODEL)
#         else:
#             st.write("Tra cứu trực tiếp")
#             st.caption("Trích điều khoản trực tiếp từ PDF.")

#         st.divider()
#         st.subheader("Tìm kiếm", anchor=False)
#         search_mode_slot = st.container()

#         st.divider()
#         st.subheader("Nguồn dữ liệu", anchor=False)
#         st.caption("PDF được nạp khi mở ứng dụng. Thay đổi trong data/pdfs được cập nhật ở câu hỏi tiếp theo.")
#         warnings_slot = st.container()
#         st.divider()
#         if st.button("Xóa lịch sử hỏi đáp", width="stretch", disabled=not st.session_state.exchanges):
#             st.session_state.exchanges = []
#             st.rerun()

#     st.markdown("**Thử một câu hỏi**")
#     sample = None
#     for (label, example), column in zip(SAMPLE_QUESTIONS, st.columns(4)):
#         with column:
#             if st.button(label, help=example, width="stretch"):
#                 sample = example

#     for exchange in st.session_state.exchanges:
#         render_exchange(exchange)

#     entered_question = st.chat_input("Nhập câu hỏi về luật giao thông", max_chars=500)
#     question = sample or (entered_question or "").strip()
#     if question:
#         with st.spinner("Đang tìm căn cứ pháp lý…"):
#             exchange = answer_question(question, api_key)
#         st.session_state.exchanges.append(exchange)
#         st.rerun()

#     # Nạp chỉ mục âm thầm sau khi giao diện chính đã hiển thị để không che màn hình lúc mới mở.
#     startup_warnings = index_warnings()
#     with search_mode_slot:
#         if retrieval_mode() == "hybrid":
#             st.caption("Hybrid · TF-IDF + Gemini Embedding")
#         elif api_key:
#             st.caption("TF-IDF · chưa đủ cache embedding (chạy python retrieval.py để tạo cache)")
#         else:
#             st.caption("TF-IDF · thêm GEMINI_API_KEY để bật Hybrid Embedding")
#     if startup_warnings:
#         with warnings_slot:
#             with st.expander("PDF cần kiểm tra"):
#                 for warning in startup_warnings:
#                     st.text(warning, wrap=True)


# if __name__ == "__main__":
#     main()

# import os
# from pathlib import Path

# import streamlit as st
# from dotenv import load_dotenv

# from gemini_client import DEFAULT_MODEL, GeminiError, generate_answer
# from retrieval import RuleDataError, index_warnings, retrieval_mode, retrieve, retrieve_whole_article


# SAMPLE_QUESTIONS = (
#     ("Đèn vàng", "Đèn chuyển vàng khi xe đã qua vạch dừng thì xử lý thế nào?"),
#     ("Chuyển làn", "Khi chuyển làn, người đi xe máy cần làm gì?"),
#     ("Mũ bảo hiểm", "Người ngồi sau xe máy có phải đội mũ bảo hiểm và cài quai không?"),
#     ("Chở người", "Xe máy được chở hai người trong trường hợp nào?"),
# )


# def _format_citation(source: dict) -> str:
#     article = str(source["article"])
#     if article.startswith("Phụ lục "):
#         if source.get("clause") is not None:
#             return f"Mục {source['clause']}, {article}"
#         return article
#     citation = f"Điều {article}"
#     if source.get("clause") is not None:
#         citation = f"Khoản {source['clause']} {citation}"
#     if source.get("point"):
#         citation = f"Điểm {source['point']}, {citation.lower()}"
#     return citation


# def _format_page(source: dict) -> str:
#     first_page = source["pdf_page"]
#     last_page = source.get("pdf_end_page", first_page)
#     return f"Trang {first_page}" if last_page == first_page else f"Trang {first_page}–{last_page}"


# def _escape_md_cell(text: str) -> str:
#     return " ".join(text.split()).replace("|", "\\|")


# def _summarize_snippet(text: str, max_len: int = 160) -> str:
#     compact = " ".join(text.split())
#     if len(compact) <= max_len:
#         return compact.replace("|", "\\|")
#     clipped = compact[:max_len].rsplit(" ", 1)[0] or compact[:max_len]
#     return f"{clipped}…".replace("|", "\\|")


# def _build_direct_overview(passages: list[dict]) -> str:
#     docs = ", ".join(dict.fromkeys(f"`{entry['document']}`" for entry in passages))
#     lines = [
#         f"Tìm thấy **{len(passages)} đoạn quy định liên quan** trong {docs}:",
#         "",
#         "| Mục trích dẫn | Nội dung tóm tắt | Trang | Tệp PDF |",
#         "| --- | --- | --- | --- |",
#     ]
#     for entry in passages:
#         citation = _escape_md_cell(_format_citation(entry))
#         topic = _escape_md_cell(entry["topic"])
#         snippet = _summarize_snippet(entry["text"])
#         page_label = _format_page(entry)
#         document = _escape_md_cell(entry["document"])
#         lines.append(
#             f"| **{citation}** · *{topic}* | {snippet} | {page_label} | `{document}` |"
#         )
#     lines.extend(["", "*Xem toàn văn từng điều khoản ở mục **Căn cứ pháp lý** bên dưới.*"])
#     return "\n".join(lines)


# def answer_question(question: str, api_key: str) -> dict:
#     try:
#         article_passages = retrieve_whole_article(question)
#         passages = article_passages if article_passages is not None else retrieve(question, limit=6)
#         data_warnings = index_warnings()
#     except RuleDataError as error:
#         return {
#             "question": question,
#             "answer": str(error),
#             "sources": [],
#             "mode": "Lỗi dữ liệu",
#         }
#     if not passages:
#         return {
#             "question": question,
#             "answer": (
#                 "Các PDF trong thư mục dữ liệu chưa có căn cứ phù hợp cho câu hỏi này."
#             ),
#             "sources": [],
#             "mode": "Chưa có căn cứ",
#             "data_warnings": data_warnings,
#         }

#     if article_passages is not None:
#         first = passages[0]
#         last = passages[-1]
#         first_page = first["pdf_page"]
#         last_page = last.get("pdf_end_page", first_page)
#         page_range = f"Trang {first_page}" if first_page == last_page else f"Trang {first_page}–{last_page}"
#         return {
#             "question": question,
#             "answer": (
#                 f"**Điều {first['article']} · {first['topic']}**\n\n"
#                 f"Trích toàn văn **{len(passages)} mục** từ tệp `{first['document']}` ({page_range})."
#             ),
#             "sources": passages,
#             "mode": "Tra cứu toàn điều",
#             "whole_article": True,
#             "data_warnings": data_warnings,
#         }

#     notice = ""
#     if api_key:
#         try:
#             result = generate_answer(question, passages, api_key=api_key)
#             sources_by_id = {entry["id"]: entry for entry in passages}
#             return {
#                 "question": question,
#                 "answer": result["answer"],
#                 "sources": [sources_by_id[source_id] for source_id in result["source_ids"]],
#                 "mode": "Gemini",
#                 "data_warnings": data_warnings,
#             }
#         except GeminiError as error:
#             notice = str(error)

#     return {
#         "question": question,
#         "answer": _build_direct_overview(passages),
#         "sources": passages,
#         "mode": "Tra cứu trực tiếp",
#         "notice": notice,
#         "data_warnings": data_warnings,
#     }


# def render_exchange(exchange: dict) -> None:
#     with st.chat_message("user"):
#         st.text(exchange["question"], wrap=True)
#     with st.chat_message("assistant"):
#         st.caption(exchange["mode"])
#         if exchange.get("notice"):
#             st.warning(exchange["notice"])
#         if exchange.get("data_warnings"):
#             with st.expander("PDF cần kiểm tra"):
#                 for warning in exchange["data_warnings"]:
#                     st.text(warning, wrap=True)
#         st.markdown(exchange["answer"])
#         if exchange["sources"]:
#             st.markdown("**Căn cứ pháp lý**")
#         for index, source in enumerate(exchange["sources"]):
#             citation = _format_citation(source)
#             page_label = _format_page(source)
#             with st.expander(
#                 f"**{citation}** · {page_label} · `{source['document']}` · {source['topic']}",
#                 expanded=bool(exchange.get("whole_article")) or index == 0,
#             ):
#                 st.text(source["text"], wrap=True)
#                 st.caption(f"Mục: {citation} · {page_label} · Tệp: {source['document']}")
#                 if source.get("source_url"):
#                     st.link_button("Đối chiếu văn bản chính thức", source["source_url"])


# def main() -> None:
#     st.set_page_config(page_title="Tra cứu luật giao thông", layout="wide")
#     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
#     api_key = os.environ.get("GEMINI_API_KEY", "").strip()
#     st.session_state.setdefault("exchanges", [])

#     st.html("""
#     <style>
#         .stMainBlockContainer { max-width: 65rem; padding-top: 3.3rem; }
#         .demo-header {
#             background: linear-gradient(120deg, #112a38, #173e43);
#             border-radius: 1rem;
#             color: #fcf9f0;
#             padding: clamp(1.45rem, 4vw, 3rem);
#             margin-bottom: 1.25rem;
#         }
#         .demo-header h1 {
#             color: inherit;
#             font-size: clamp(1.8rem, 4vw, 3.3rem);
#             line-height: 1.08;
#             letter-spacing: -0.035em;
#             padding: 0;
#             margin: .35rem 0 .8rem;
#         }
#         .demo-header p { margin: 0; color: #e2eeea; }
#         .demo-header .course {
#             color: #f5c47d;
#             font-size: .77rem;
#             font-weight: 700;
#             letter-spacing: .10em;
#         }
#         [data-testid="stChatMessage"] { border-radius: .75rem; }
#         [data-testid="stChatMessage"] [data-testid="stText"] p {
#             font-family: inherit;
#         }
#         @media (max-width: 640px) {
#             .stMainBlockContainer { padding-top: 2.5rem; }
#         }
#     </style>
#     <header class="demo-header">
#         <div class="course">DEMO HỌC PHẦN CT999</div>
#         <h1>Tra cứu luật giao thông</h1>
#         <p>Hỏi đáp quy tắc dành cho người đi xe máy tại Việt Nam.</p>
#     </header>
#     """)

#     with st.sidebar:
#         st.subheader("Chế độ trả lời", anchor=False)
#         if api_key:
#             st.write("Gemini · đã cấu hình API key")
#             st.caption(os.environ.get("GEMINI_MODEL", "").strip() or DEFAULT_MODEL)
#         else:
#             st.write("Tra cứu trực tiếp")
#             st.caption("Trích điều khoản trực tiếp từ PDF.")

#         st.divider()
#         st.subheader("Tìm kiếm", anchor=False)
#         search_mode_slot = st.container()

#         st.divider()
#         st.subheader("Nguồn dữ liệu", anchor=False)
#         st.caption("PDF được nạp khi mở ứng dụng. Thay đổi trong data/pdfs được cập nhật ở câu hỏi tiếp theo.")
#         warnings_slot = st.container()
#         st.divider()
#         if st.button("Xóa lịch sử hỏi đáp", width="stretch", disabled=not st.session_state.exchanges):
#             st.session_state.exchanges = []
#             st.rerun()

#     st.markdown("**Thử một câu hỏi**")
#     sample = None
#     for (label, example), column in zip(SAMPLE_QUESTIONS, st.columns(4)):
#         with column:
#             if st.button(label, help=example, width="stretch"):
#                 sample = example

#     for exchange in st.session_state.exchanges:
#         render_exchange(exchange)

#     entered_question = st.chat_input("Nhập câu hỏi về luật giao thông", max_chars=500)
#     question = sample or (entered_question or "").strip()
#     if question:
#         with st.spinner("Đang tìm căn cứ pháp lý…"):
#             exchange = answer_question(question, api_key)
#         st.session_state.exchanges.append(exchange)
#         st.rerun()

#     # Nạp chỉ mục âm thầm sau khi giao diện chính đã hiển thị để không che màn hình lúc mới mở.
#     startup_warnings = index_warnings()
#     with search_mode_slot:
#         if retrieval_mode() == "hybrid":
#             st.caption("Hybrid · TF-IDF + Gemini Embedding")
#         elif api_key:
#             st.caption("TF-IDF · chưa đủ cache embedding (chạy python retrieval.py để tạo cache)")
#         else:
#             st.caption("TF-IDF · thêm GEMINI_API_KEY để bật Hybrid Embedding")
#     if startup_warnings:
#         with warnings_slot:
#             with st.expander("PDF cần kiểm tra"):
#                 for warning in startup_warnings:
#                     st.text(warning, wrap=True)


# if __name__ == "__main__":
#     main()

# import hashlib
# import os
# import re
# import time
# from collections import OrderedDict
# from pathlib import Path

# import streamlit as st
# from dotenv import load_dotenv

# from gemini_client import DEFAULT_MODEL, GeminiError, generate_answer, rewrite_query
# from retrieval import RuleDataError, asks_for_appearance, index_warnings, retrieval_mode, retrieve, retrieve_whole_article


# SAMPLE_QUESTIONS = (
#     ("Đèn vàng", "Đèn chuyển vàng khi xe đã qua vạch dừng thì xử lý thế nào?"),
#     ("Chuyển làn", "Khi chuyển làn, người đi xe máy cần làm gì?"),
#     ("Mũ bảo hiểm", "Người ngồi sau xe máy có phải đội mũ bảo hiểm và cài quai không?"),
#     ("Chở người", "Xe máy được chở hai người trong trường hợp nào?"),
# )


# def _format_citation(source: dict) -> str:
#     article = str(source["article"])
#     if article.startswith("Phụ lục "):
#         if source.get("clause") is not None:
#             return f"Mục {source['clause']}, {article}"
#         return article
#     citation = f"Điều {article}"
#     if source.get("clause") is not None:
#         citation = f"Khoản {source['clause']} {citation}"
#     if source.get("point"):
#         citation = f"Điểm {source['point']}, {citation.lower()}"
#     return citation


# def _format_page(source: dict) -> str:
#     first_page = source["pdf_page"]
#     last_page = source.get("pdf_end_page", first_page)
#     return f"Trang {first_page}" if last_page == first_page else f"Trang {first_page}–{last_page}"


# @st.cache_data(show_spinner=False, max_entries=32)
# def _render_pdf_page(pdf_path: str, page_number: int):
#     """Vẽ một trang PDF thành ảnh (cần: pip install pypdfium2). Lỗi thì trả None."""
#     try:
#         import pypdfium2 as pdfium

#         pdf = pdfium.PdfDocument(pdf_path)
#         try:
#             return pdf[page_number - 1].render(scale=1.4).to_pil()
#         finally:
#             pdf.close()
#     except Exception:
#         return None


# def _page_refs(passages: list[dict], limit: int = 3) -> list[dict]:
#     refs, seen = [], set()
#     for entry in passages:
#         key = (entry["pdf_path"], entry["pdf_page"])
#         if key in seen:
#             continue
#         seen.add(key)
#         refs.append({
#             "path": entry["pdf_path"], "page": entry["pdf_page"],
#             "document": entry["document"], "label": _format_citation(entry),
#         })
#         if len(refs) == limit:
#             break
#     return refs


# FOLLOW_UP = re.compile(r"\b(?:đó|nó|vậy|còn|trên|vừa|đề cập|thì sao)\b", re.IGNORECASE)


# def _contextual_query(question: str, history) -> str:
#     """Câu hỏi nối tiếp ("biển đó cấm xe nào?") được ghép với câu hỏi trước để tìm đúng đoạn."""
#     if _is_follow_up(question, history):
#         last = history[-1]
#         previous = (last.get("search_query") or last.get("question", ""))[-240:]
#         return f"{previous} {question}"
#     return question


# def _is_follow_up(question: str, history) -> bool:
#     return bool(history) and len(question.split()) <= 14 and FOLLOW_UP.search(question) is not None


# def _previous_sources(history, limit: int = 3) -> list[dict]:
#     """Các đoạn luật của lượt gần nhất có căn cứ, để câu hỏi nối tiếp vẫn thấy chủ đề cũ."""
#     for exchange in reversed(history):
#         found = exchange.get("sources") or exchange.get("retrieved")
#         if found:
#             return found[:limit]
#     return []


# def _history_for_model(history, turns: int = 3) -> list[dict]:
#     usable = [ex for ex in history if ex.get("mode") not in ("Lỗi dữ liệu", "Chưa có căn cứ")]
#     return [{"question": ex["question"], "answer": ex["answer"]} for ex in usable[-turns:]]


# def _escape_md_cell(text: str) -> str:
#     return " ".join(text.split()).replace("|", "\\|")


# def _summarize_snippet(text: str, max_len: int = 160) -> str:
#     compact = " ".join(text.split())
#     if len(compact) <= max_len:
#         return compact.replace("|", "\\|")
#     clipped = compact[:max_len].rsplit(" ", 1)[0] or compact[:max_len]
#     return f"{clipped}…".replace("|", "\\|")


# def _build_direct_overview(passages: list[dict]) -> str:
#     docs = ", ".join(dict.fromkeys(f"`{entry['document']}`" for entry in passages))
#     lines = [
#         f"Tìm thấy **{len(passages)} đoạn quy định liên quan** trong {docs}:",
#         "",
#         "| Mục trích dẫn | Nội dung tóm tắt | Trang | Tệp PDF |",
#         "| --- | --- | --- | --- |",
#     ]
#     for entry in passages:
#         citation = _escape_md_cell(_format_citation(entry))
#         topic = _escape_md_cell(entry["topic"])
#         snippet = _summarize_snippet(entry["text"])
#         page_label = _format_page(entry)
#         document = _escape_md_cell(entry["document"])
#         lines.append(
#             f"| **{citation}** · *{topic}* | {snippet} | {page_label} | `{document}` |"
#         )
#     lines.extend(["", "*Xem toàn văn từng điều khoản ở mục **Căn cứ pháp lý** bên dưới.*"])
#     return "\n".join(lines)


# _MAX_CACHE_ENTRIES = 64
# _ANSWER_CACHE: OrderedDict[tuple[str, str], dict] = OrderedDict()


# def _cache_key(question: str, api_key: str) -> tuple[str, str]:
#     normalized = " ".join(question.strip().lower().split())
#     key_hash = hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:16] if api_key else ""
#     return (normalized, key_hash)


# def answer_question(question: str, api_key: str, history=()) -> dict:
#     timings: dict[str, float] = {}
#     use_cache = not history
#     key = _cache_key(question, api_key) if use_cache else None
#     if key is not None and key in _ANSWER_CACHE:
#         _ANSWER_CACHE.move_to_end(key)
#         cached = dict(_ANSWER_CACHE[key])
#         cached["timings"] = {"từ cache": 0.0}
#         return cached
#     try:
#         article_passages = retrieve_whole_article(question)
#         follow_up = _is_follow_up(question, history)
#         if article_passages is not None:
#             search_query = question
#             passages = article_passages
#         else:
#             if api_key:
#                 rw_started = time.perf_counter()
#                 rewritten = rewrite_query(
#                     question, api_key, history=_history_for_model(history, turns=2)
#                 )
#                 timings["viết lại câu hỏi"] = time.perf_counter() - rw_started
#                 search_query = (
#                     f"{question} {rewritten}"
#                     if rewritten and rewritten != question
#                     else _contextual_query(question, history)
#                 )
#             else:
#                 search_query = _contextual_query(question, history)
#             started = time.perf_counter()
#             passages = retrieve(search_query, limit=10)
#             timings["tìm đoạn luật"] = time.perf_counter() - started
#             if follow_up:
#                 known = {entry["id"] for entry in passages}
#                 passages = passages + [e for e in _previous_sources(history) if e["id"] not in known]
#         data_warnings = index_warnings()
#     except RuleDataError as error:
#         return {
#             "question": question,
#             "answer": str(error),
#             "sources": [],
#             "mode": "Lỗi dữ liệu",
#         }
#     if not passages:
#         return {
#             "question": question,
#             "answer": (
#                 "Các PDF trong thư mục dữ liệu chưa có căn cứ phù hợp cho câu hỏi này."
#             ),
#             "sources": [],
#             "mode": "Chưa có căn cứ",
#             "data_warnings": data_warnings,
#         }

#     if article_passages is not None:
#         first = passages[0]
#         last = passages[-1]
#         first_page = first["pdf_page"]
#         last_page = last.get("pdf_end_page", first_page)
#         page_range = f"Trang {first_page}" if first_page == last_page else f"Trang {first_page}–{last_page}"
#         return {
#             "question": question,
#             "answer": (
#                 f"**Điều {first['article']} · {first['topic']}**\n\n"
#                 f"Trích toàn văn **{len(passages)} mục** từ tệp `{first['document']}` ({page_range})."
#             ),
#             "sources": passages,
#             "mode": "Tra cứu toàn điều",
#             "whole_article": True,
#             "data_warnings": data_warnings,
#         }

#     page_refs = _page_refs(passages) if asks_for_appearance(question) else []
#     notice = ""
#     if api_key:
#         try:
#             started = time.perf_counter()
#             result = generate_answer(
#                 question, passages, api_key=api_key, history=_history_for_model(history)
#             )
#             timings["Gemini trả lời"] = time.perf_counter() - started
#             sources_by_id = {entry["id"]: entry for entry in passages}
#             response = {
#                 "question": question,
#                 "answer": result["answer"],
#                 "sources": [sources_by_id[source_id] for source_id in result["source_ids"]],
#                 "mode": "Gemini",
#                 "timings": timings,
#                 "page_refs": page_refs,
#                 "follow_up": follow_up,
#                 "search_query": search_query,
#                 "retrieved": passages[:4],
#                 "data_warnings": data_warnings,
#             }
#             if key is not None:
#                 _ANSWER_CACHE[key] = dict(response)
#                 _ANSWER_CACHE.move_to_end(key)
#                 if len(_ANSWER_CACHE) > _MAX_CACHE_ENTRIES:
#                     _ANSWER_CACHE.popitem(last=False)
#             return response
#         except GeminiError as error:
#             notice = str(error)

#     return {
#         "question": question,
#         "answer": _build_direct_overview(passages),
#         "sources": passages,
#         "mode": "Tra cứu trực tiếp",
#         "timings": timings,
#         "page_refs": page_refs,
#         "follow_up": follow_up,
#         "search_query": search_query,
#         "retrieved": passages[:4],
#         "notice": notice,
#         "data_warnings": data_warnings,
#     }


# def render_exchange(exchange: dict) -> None:
#     with st.chat_message("user"):
#         st.text(exchange["question"], wrap=True)
#     with st.chat_message("assistant"):
#         st.caption(exchange["mode"])
#         if exchange.get("timings"):
#             st.caption("⏱ " + " · ".join(f"{name} {seconds:.1f}s" for name, seconds in exchange["timings"].items()))
#         if exchange.get("follow_up"):
#             st.caption("Đã dùng ngữ cảnh các câu hỏi trước")
#         if exchange.get("notice"):
#             st.warning(exchange["notice"])
#         if exchange.get("data_warnings"):
#             with st.expander("PDF cần kiểm tra"):
#                 for warning in exchange["data_warnings"]:
#                     st.text(warning, wrap=True)
#         st.markdown(exchange["answer"])
#         if exchange.get("page_refs"):
#             st.markdown("**Hình trong PDF (trang chứa đoạn liên quan)**")
#             for ref in exchange["page_refs"]:
#                 image = _render_pdf_page(ref["path"], ref["page"])
#                 if image is not None:
#                     st.image(image, caption=f"{ref['label']} · Trang {ref['page']} · {ref['document']}")
#         if exchange["sources"]:
#             st.markdown("**Căn cứ pháp lý**")
#         for index, source in enumerate(exchange["sources"]):
#             citation = _format_citation(source)
#             page_label = _format_page(source)
#             with st.expander(
#                 f"**{citation}** · {page_label} · `{source['document']}` · {source['topic']}",
#                 expanded=bool(exchange.get("whole_article")) or index == 0,
#             ):
#                 st.text(source["text"], wrap=True)
#                 st.caption(f"Mục: {citation} · {page_label} · Tệp: {source['document']}")
#                 if source.get("source_url"):
#                     st.link_button("Đối chiếu văn bản chính thức", source["source_url"])


# def main() -> None:
#     st.set_page_config(page_title="Tra cứu luật giao thông", layout="wide")
#     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
#     api_key = os.environ.get("GEMINI_API_KEY", "").strip()
#     st.session_state.setdefault("exchanges", [])

#     st.html("""
#     <style>
#         .stMainBlockContainer { max-width: 65rem; padding-top: 3.3rem; }
#         .demo-header {
#             background: linear-gradient(120deg, #112a38, #173e43);
#             border-radius: 1rem;
#             color: #fcf9f0;
#             padding: clamp(1.45rem, 4vw, 3rem);
#             margin-bottom: 1.25rem;
#         }
#         .demo-header h1 {
#             color: inherit;
#             font-size: clamp(1.8rem, 4vw, 3.3rem);
#             line-height: 1.08;
#             letter-spacing: -0.035em;
#             padding: 0;
#             margin: .35rem 0 .8rem;
#         }
#         .demo-header p { margin: 0; color: #e2eeea; }
#         .demo-header .course {
#             color: #f5c47d;
#             font-size: .77rem;
#             font-weight: 700;
#             letter-spacing: .10em;
#         }
#         [data-testid="stChatMessage"] { border-radius: .75rem; }
#         [data-testid="stChatMessage"] [data-testid="stText"] p {
#             font-family: inherit;
#         }
#         @media (max-width: 640px) {
#             .stMainBlockContainer { padding-top: 2.5rem; }
#         }
#     </style>
#     <header class="demo-header">
#         <div class="course">DEMO HỌC PHẦN CT999</div>
#         <h1>Tra cứu luật giao thông</h1>
#         <p>Hỏi đáp quy tắc dành cho người đi xe máy tại Việt Nam.</p>
#     </header>
#     """)

#     with st.sidebar:
#         st.subheader("Chế độ trả lời", anchor=False)
#         if api_key:
#             st.write("Gemini · đã cấu hình API key")
#             st.caption(os.environ.get("GEMINI_MODEL", "").strip() or DEFAULT_MODEL)
#         else:
#             st.write("Tra cứu trực tiếp")
#             st.caption("Trích điều khoản trực tiếp từ PDF.")

#         st.divider()
#         st.subheader("Tìm kiếm", anchor=False)
#         search_mode_slot = st.container()

#         st.divider()
#         st.subheader("Nguồn dữ liệu", anchor=False)
#         st.caption("PDF được nạp khi mở ứng dụng. Thay đổi trong data/pdfs được cập nhật ở câu hỏi tiếp theo.")
#         warnings_slot = st.container()
#         st.divider()
#         if st.button("Xóa lịch sử hỏi đáp", width="stretch", disabled=not st.session_state.exchanges):
#             st.session_state.exchanges = []
#             st.rerun()

#     st.markdown("**Thử một câu hỏi**")
#     sample = None
#     for (label, example), column in zip(SAMPLE_QUESTIONS, st.columns(4)):
#         with column:
#             if st.button(label, help=example, width="stretch"):
#                 sample = example

#     for exchange in st.session_state.exchanges:
#         render_exchange(exchange)

#     entered_question = st.chat_input("Nhập câu hỏi về luật giao thông", max_chars=500)
#     question = sample or (entered_question or "").strip()
#     if question:
#         with st.spinner("Đang tìm căn cứ pháp lý…"):
#             exchange = answer_question(question, api_key, st.session_state.exchanges)
#         st.session_state.exchanges.append(exchange)
#         st.rerun()

#     # Nạp chỉ mục âm thầm sau khi giao diện chính đã hiển thị để không che màn hình lúc mới mở.
#     startup_warnings = index_warnings()
#     with search_mode_slot:
#         if retrieval_mode() == "hybrid":
#             st.caption("Hybrid · TF-IDF + Gemini Embedding")
#         elif api_key:
#             st.caption("TF-IDF · chưa đủ cache embedding (chạy python retrieval.py để tạo cache)")
#         else:
#             st.caption("TF-IDF · thêm GEMINI_API_KEY để bật Hybrid Embedding")
#     if startup_warnings:
#         with warnings_slot:
#             with st.expander("PDF cần kiểm tra"):
#                 for warning in startup_warnings:
#                     st.text(warning, wrap=True)


# if __name__ == "__main__":
#     main()

#Chieu thu 7
# import os
# from pathlib import Path

# import streamlit as st
# from dotenv import load_dotenv

# from gemini_client import DEFAULT_MODEL, GeminiError, generate_answer
# from retrieval import RuleDataError, index_warnings, retrieval_mode, retrieve, retrieve_whole_article


# SAMPLE_QUESTIONS = (
#     ("Đèn vàng", "Đèn chuyển vàng khi xe đã qua vạch dừng thì xử lý thế nào?"),
#     ("Chuyển làn", "Khi chuyển làn, người đi xe máy cần làm gì?"),
#     ("Mũ bảo hiểm", "Người ngồi sau xe máy có phải đội mũ bảo hiểm và cài quai không?"),
#     ("Chở người", "Xe máy được chở hai người trong trường hợp nào?"),
# )


# def _format_citation(source: dict) -> str:
#     article = str(source["article"])
#     if article.startswith("Phụ lục "):
#         if source.get("clause") is not None:
#             return f"Mục {source['clause']}, {article}"
#         return article
#     citation = f"Điều {article}"
#     if source.get("clause") is not None:
#         citation = f"Khoản {source['clause']} {citation}"
#     if source.get("point"):
#         citation = f"Điểm {source['point']}, {citation.lower()}"
#     return citation


# def _format_page(source: dict) -> str:
#     first_page = source["pdf_page"]
#     last_page = source.get("pdf_end_page", first_page)
#     return f"Trang {first_page}" if last_page == first_page else f"Trang {first_page}–{last_page}"


# def _escape_md_cell(text: str) -> str:
#     return " ".join(text.split()).replace("|", "\\|")


# def _summarize_snippet(text: str, max_len: int = 160) -> str:
#     compact = " ".join(text.split())
#     if len(compact) <= max_len:
#         return compact.replace("|", "\\|")
#     clipped = compact[:max_len].rsplit(" ", 1)[0] or compact[:max_len]
#     return f"{clipped}…".replace("|", "\\|")


# def _build_direct_overview(passages: list[dict]) -> str:
#     docs = ", ".join(dict.fromkeys(f"`{entry['document']}`" for entry in passages))
#     lines = [
#         f"Tìm thấy **{len(passages)} đoạn quy định liên quan** trong {docs}:",
#         "",
#         "| Mục trích dẫn | Nội dung tóm tắt | Trang | Tệp PDF |",
#         "| --- | --- | --- | --- |",
#     ]
#     for entry in passages:
#         citation = _escape_md_cell(_format_citation(entry))
#         topic = _escape_md_cell(entry["topic"])
#         snippet = _summarize_snippet(entry["text"])
#         page_label = _format_page(entry)
#         document = _escape_md_cell(entry["document"])
#         lines.append(
#             f"| **{citation}** · *{topic}* | {snippet} | {page_label} | `{document}` |"
#         )
#     lines.extend(["", "*Xem toàn văn từng điều khoản ở mục **Căn cứ pháp lý** bên dưới.*"])
#     return "\n".join(lines)


# def answer_question(question: str, api_key: str) -> dict:
#     try:
#         article_passages = retrieve_whole_article(question)
#         passages = article_passages if article_passages is not None else retrieve(question, limit=6)
#         data_warnings = index_warnings()
#     except RuleDataError as error:
#         return {
#             "question": question,
#             "answer": str(error),
#             "sources": [],
#             "mode": "Lỗi dữ liệu",
#         }
#     if not passages:
#         return {
#             "question": question,
#             "answer": (
#                 "Các PDF trong thư mục dữ liệu chưa có căn cứ phù hợp cho câu hỏi này."
#             ),
#             "sources": [],
#             "mode": "Chưa có căn cứ",
#             "data_warnings": data_warnings,
#         }

#     if article_passages is not None:
#         first = passages[0]
#         last = passages[-1]
#         first_page = first["pdf_page"]
#         last_page = last.get("pdf_end_page", first_page)
#         page_range = f"Trang {first_page}" if first_page == last_page else f"Trang {first_page}–{last_page}"
#         return {
#             "question": question,
#             "answer": (
#                 f"**Điều {first['article']} · {first['topic']}**\n\n"
#                 f"Trích toàn văn **{len(passages)} mục** từ tệp `{first['document']}` ({page_range})."
#             ),
#             "sources": passages,
#             "mode": "Tra cứu toàn điều",
#             "whole_article": True,
#             "data_warnings": data_warnings,
#         }

#     notice = ""
#     if api_key:
#         try:
#             result = generate_answer(question, passages, api_key=api_key)
#             sources_by_id = {entry["id"]: entry for entry in passages}
#             return {
#                 "question": question,
#                 "answer": result["answer"],
#                 "sources": [sources_by_id[source_id] for source_id in result["source_ids"]],
#                 "mode": "Gemini",
#                 "data_warnings": data_warnings,
#             }
#         except GeminiError as error:
#             notice = str(error)

#     return {
#         "question": question,
#         "answer": _build_direct_overview(passages),
#         "sources": passages,
#         "mode": "Tra cứu trực tiếp",
#         "notice": notice,
#         "data_warnings": data_warnings,
#     }


# def render_exchange(exchange: dict) -> None:
#     with st.chat_message("user"):
#         st.text(exchange["question"], wrap=True)
#     with st.chat_message("assistant"):
#         st.caption(exchange["mode"])
#         if exchange.get("notice"):
#             st.warning(exchange["notice"])
#         if exchange.get("data_warnings"):
#             with st.expander("PDF cần kiểm tra"):
#                 for warning in exchange["data_warnings"]:
#                     st.text(warning, wrap=True)
#         st.markdown(exchange["answer"])
#         if exchange["sources"]:
#             st.markdown("**Căn cứ pháp lý**")
#         for index, source in enumerate(exchange["sources"]):
#             citation = _format_citation(source)
#             page_label = _format_page(source)
#             with st.expander(
#                 f"**{citation}** · {page_label} · `{source['document']}` · {source['topic']}",
#                 expanded=bool(exchange.get("whole_article")) or index == 0,
#             ):
#                 st.text(source["text"], wrap=True)
#                 st.caption(f"Mục: {citation} · {page_label} · Tệp: {source['document']}")
#                 if source.get("source_url"):
#                     st.link_button("Đối chiếu văn bản chính thức", source["source_url"])


# def main() -> None:
#     st.set_page_config(page_title="Tra cứu luật giao thông", layout="wide")
#     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
#     api_key = os.environ.get("GEMINI_API_KEY", "").strip()
#     st.session_state.setdefault("exchanges", [])

#     st.html("""
#     <style>
#         .stMainBlockContainer { max-width: 65rem; padding-top: 3.3rem; }
#         .demo-header {
#             background: linear-gradient(120deg, #112a38, #173e43);
#             border-radius: 1rem;
#             color: #fcf9f0;
#             padding: clamp(1.45rem, 4vw, 3rem);
#             margin-bottom: 1.25rem;
#         }
#         .demo-header h1 {
#             color: inherit;
#             font-size: clamp(1.8rem, 4vw, 3.3rem);
#             line-height: 1.08;
#             letter-spacing: -0.035em;
#             padding: 0;
#             margin: .35rem 0 .8rem;
#         }
#         .demo-header p { margin: 0; color: #e2eeea; }
#         .demo-header .course {
#             color: #f5c47d;
#             font-size: .77rem;
#             font-weight: 700;
#             letter-spacing: .10em;
#         }
#         [data-testid="stChatMessage"] { border-radius: .75rem; }
#         [data-testid="stChatMessage"] [data-testid="stText"] p {
#             font-family: inherit;
#         }
#         @media (max-width: 640px) {
#             .stMainBlockContainer { padding-top: 2.5rem; }
#         }
#     </style>
#     <header class="demo-header">
#         <div class="course">DEMO HỌC PHẦN CT999</div>
#         <h1>Tra cứu luật giao thông</h1>
#         <p>Hỏi đáp quy tắc dành cho người đi xe máy tại Việt Nam.</p>
#     </header>
#     """)

#     with st.sidebar:
#         st.subheader("Chế độ trả lời", anchor=False)
#         if api_key:
#             st.write("Gemini · đã cấu hình API key")
#             st.caption(os.environ.get("GEMINI_MODEL", "").strip() or DEFAULT_MODEL)
#         else:
#             st.write("Tra cứu trực tiếp")
#             st.caption("Trích điều khoản trực tiếp từ PDF.")

#         st.divider()
#         st.subheader("Tìm kiếm", anchor=False)
#         search_mode_slot = st.container()

#         st.divider()
#         st.subheader("Nguồn dữ liệu", anchor=False)
#         st.caption("PDF được nạp khi mở ứng dụng. Thay đổi trong data/pdfs được cập nhật ở câu hỏi tiếp theo.")
#         warnings_slot = st.container()
#         st.divider()
#         if st.button("Xóa lịch sử hỏi đáp", width="stretch", disabled=not st.session_state.exchanges):
#             st.session_state.exchanges = []
#             st.rerun()

#     st.markdown("**Thử một câu hỏi**")
#     sample = None
#     for (label, example), column in zip(SAMPLE_QUESTIONS, st.columns(4)):
#         with column:
#             if st.button(label, help=example, width="stretch"):
#                 sample = example

#     for exchange in st.session_state.exchanges:
#         render_exchange(exchange)

#     entered_question = st.chat_input("Nhập câu hỏi về luật giao thông", max_chars=500)
#     question = sample or (entered_question or "").strip()
#     if question:
#         with st.spinner("Đang tìm căn cứ pháp lý…"):
#             exchange = answer_question(question, api_key)
#         st.session_state.exchanges.append(exchange)
#         st.rerun()

#     # Nạp chỉ mục âm thầm sau khi giao diện chính đã hiển thị để không che màn hình lúc mới mở.
#     startup_warnings = index_warnings()
#     with search_mode_slot:
#         if retrieval_mode() == "hybrid":
#             st.caption("Hybrid · TF-IDF + Gemini Embedding")
#         elif api_key:
#             st.caption("TF-IDF · chưa đủ cache embedding (chạy python retrieval.py để tạo cache)")
#         else:
#             st.caption("TF-IDF · thêm GEMINI_API_KEY để bật Hybrid Embedding")
#     if startup_warnings:
#         with warnings_slot:
#             with st.expander("PDF cần kiểm tra"):
#                 for warning in startup_warnings:
#                     st.text(warning, wrap=True)


# if __name__ == "__main__":
#     main()

#Toi thu 7
# import hashlib
# import os
# import re
# import time
# from collections import OrderedDict
# from pathlib import Path

# import streamlit as st
# from dotenv import load_dotenv

# from gemini_client import DEFAULT_MODEL, GeminiError, generate_answer, rewrite_query
# from retrieval import RuleDataError, asks_for_appearance, index_warnings, retrieval_mode, retrieve, retrieve_whole_article


# SAMPLE_QUESTIONS = (
#     ("Đèn vàng", "Đèn chuyển vàng khi xe đã qua vạch dừng thì xử lý thế nào?"),
#     ("Chuyển làn", "Khi chuyển làn, người đi xe máy cần làm gì?"),
#     ("Mũ bảo hiểm", "Người ngồi sau xe máy có phải đội mũ bảo hiểm và cài quai không?"),
#     ("Chở người", "Xe máy được chở hai người trong trường hợp nào?"),
# )


# def _format_citation(source: dict) -> str:
#     article = str(source["article"])
#     if article.startswith("Phụ lục "):
#         if source.get("clause") is not None:
#             return f"Mục {source['clause']}, {article}"
#         return article
#     citation = f"Điều {article}"
#     if source.get("clause") is not None:
#         citation = f"Khoản {source['clause']} {citation}"
#     if source.get("point"):
#         citation = f"Điểm {source['point']}, {citation.lower()}"
#     return citation


# def _format_page(source: dict) -> str:
#     first_page = source["pdf_page"]
#     last_page = source.get("pdf_end_page", first_page)
#     return f"Trang {first_page}" if last_page == first_page else f"Trang {first_page}–{last_page}"


# @st.cache_data(show_spinner=False, max_entries=32)
# def _render_pdf_page(pdf_path: str, page_number: int):
#     """Vẽ một trang PDF thành ảnh (cần: pip install pypdfium2). Lỗi thì trả None."""
#     try:
#         import pypdfium2 as pdfium

#         pdf = pdfium.PdfDocument(pdf_path)
#         try:
#             return pdf[page_number - 1].render(scale=1.4).to_pil()
#         finally:
#             pdf.close()
#     except Exception:
#         return None


# def _page_refs(passages: list[dict], limit: int = 3) -> list[dict]:
#     refs, seen = [], set()
#     for entry in passages:
#         key = (entry["pdf_path"], entry["pdf_page"])
#         if key in seen:
#             continue
#         seen.add(key)
#         refs.append({
#             "path": entry["pdf_path"], "page": entry["pdf_page"],
#             "document": entry["document"], "label": _format_citation(entry),
#         })
#         if len(refs) == limit:
#             break
#     return refs


# FOLLOW_UP = re.compile(r"\b(?:đó|nó|vậy|còn|trên|vừa|đề cập|thì sao)\b", re.IGNORECASE)


# def _contextual_query(question: str, history) -> str:
#     """Câu hỏi nối tiếp ("biển đó cấm xe nào?") được ghép với câu hỏi trước để tìm đúng đoạn."""
#     if _is_follow_up(question, history):
#         last = history[-1]
#         previous = (last.get("search_query") or last.get("question", ""))[-240:]
#         return f"{previous} {question}"
#     return question


# def _is_follow_up(question: str, history) -> bool:
#     return bool(history) and len(question.split()) <= 14 and FOLLOW_UP.search(question) is not None


# def _previous_sources(history, limit: int = 3) -> list[dict]:
#     """Các đoạn luật của lượt gần nhất có căn cứ, để câu hỏi nối tiếp vẫn thấy chủ đề cũ."""
#     for exchange in reversed(history):
#         found = exchange.get("sources") or exchange.get("retrieved")
#         if found:
#             return found[:limit]
#     return []


# def _history_for_model(history, turns: int = 3) -> list[dict]:
#     usable = [ex for ex in history if ex.get("mode") not in ("Lỗi dữ liệu", "Chưa có căn cứ")]
#     return [{"question": ex["question"], "answer": ex["answer"]} for ex in usable[-turns:]]


# def _escape_md_cell(text: str) -> str:
#     return " ".join(text.split()).replace("|", "\\|")


# def _summarize_snippet(text: str, max_len: int = 160) -> str:
#     compact = " ".join(text.split())
#     if len(compact) <= max_len:
#         return compact.replace("|", "\\|")
#     clipped = compact[:max_len].rsplit(" ", 1)[0] or compact[:max_len]
#     return f"{clipped}…".replace("|", "\\|")


# def _build_direct_overview(passages: list[dict]) -> str:
#     docs = ", ".join(dict.fromkeys(f"`{entry['document']}`" for entry in passages))
#     lines = [
#         f"Tìm thấy **{len(passages)} đoạn quy định liên quan** trong {docs}:",
#         "",
#         "| Mục trích dẫn | Nội dung tóm tắt | Trang | Tệp PDF |",
#         "| --- | --- | --- | --- |",
#     ]
#     for entry in passages:
#         citation = _escape_md_cell(_format_citation(entry))
#         topic = _escape_md_cell(entry["topic"])
#         snippet = _summarize_snippet(entry["text"])
#         page_label = _format_page(entry)
#         document = _escape_md_cell(entry["document"])
#         lines.append(
#             f"| **{citation}** · *{topic}* | {snippet} | {page_label} | `{document}` |"
#         )
#     lines.extend(["", "*Xem toàn văn từng điều khoản ở mục **Căn cứ pháp lý** bên dưới.*"])
#     return "\n".join(lines)


# _MAX_CACHE_ENTRIES = 64
# _ANSWER_CACHE: OrderedDict[tuple[str, str], dict] = OrderedDict()


# def _cache_key(question: str, api_key: str) -> tuple[str, str]:
#     normalized = " ".join(question.strip().lower().split())
#     key_hash = hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:16] if api_key else ""
#     return (normalized, key_hash)


# def answer_question(question: str, api_key: str, history=()) -> dict:
#     timings: dict[str, float] = {}
#     use_cache = not history
#     key = _cache_key(question, api_key) if use_cache else None
#     if key is not None and key in _ANSWER_CACHE:
#         _ANSWER_CACHE.move_to_end(key)
#         cached = dict(_ANSWER_CACHE[key])
#         cached["timings"] = {"từ cache": 0.0}
#         return cached
#     try:
#         article_passages = retrieve_whole_article(question)
#         follow_up = _is_follow_up(question, history)
#         if article_passages is not None:
#             search_query = question
#             passages = article_passages
#         else:
#             if api_key:
#                 rw_started = time.perf_counter()
#                 rewritten = rewrite_query(
#                     question,
#                     api_key,
#                     history=_history_for_model(history, turns=2) if follow_up else None,
#                 )
#                 timings["viết lại câu hỏi"] = time.perf_counter() - rw_started
#                 search_query = (
#                     f"{question} {rewritten}"
#                     if rewritten and rewritten != question
#                     else _contextual_query(question, history)
#                 )
#             else:
#                 search_query = _contextual_query(question, history)
#             started = time.perf_counter()
#             passages = retrieve(search_query, limit=10)
#             timings["tìm đoạn luật"] = time.perf_counter() - started
#             if follow_up:
#                 known = {entry["id"] for entry in passages}
#                 passages = passages + [e for e in _previous_sources(history) if e["id"] not in known]
#         data_warnings = index_warnings()
#     except RuleDataError as error:
#         return {
#             "question": question,
#             "answer": str(error),
#             "sources": [],
#             "mode": "Lỗi dữ liệu",
#         }
#     if not passages:
#         return {
#             "question": question,
#             "answer": (
#                 "Các PDF trong thư mục dữ liệu chưa có căn cứ phù hợp cho câu hỏi này."
#             ),
#             "sources": [],
#             "mode": "Chưa có căn cứ",
#             "data_warnings": data_warnings,
#         }

#     if article_passages is not None:
#         first = passages[0]
#         last = passages[-1]
#         first_page = first["pdf_page"]
#         last_page = last.get("pdf_end_page", first_page)
#         page_range = f"Trang {first_page}" if first_page == last_page else f"Trang {first_page}–{last_page}"
#         return {
#             "question": question,
#             "answer": (
#                 f"**Điều {first['article']} · {first['topic']}**\n\n"
#                 f"Trích toàn văn **{len(passages)} mục** từ tệp `{first['document']}` ({page_range})."
#             ),
#             "sources": passages,
#             "mode": "Tra cứu toàn điều",
#             "whole_article": True,
#             "data_warnings": data_warnings,
#         }

#     page_refs = _page_refs(passages) if asks_for_appearance(question) else []
#     notice = ""
#     if api_key:
#         try:
#             started = time.perf_counter()
#             result = generate_answer(
#                 question,
#                 passages,
#                 api_key=api_key,
#                 history=_history_for_model(history) if follow_up else None,
#             )
#             timings["Gemini trả lời"] = time.perf_counter() - started
#             sources_by_id = {entry["id"]: entry for entry in passages}
#             response = {
#                 "question": question,
#                 "answer": result["answer"],
#                 "sources": [sources_by_id[source_id] for source_id in result["source_ids"]],
#                 "mode": "Gemini",
#                 "timings": timings,
#                 "page_refs": page_refs,
#                 "follow_up": follow_up,
#                 "search_query": search_query,
#                 "retrieved": passages[:4],
#                 "data_warnings": data_warnings,
#             }
#             if key is not None:
#                 _ANSWER_CACHE[key] = dict(response)
#                 _ANSWER_CACHE.move_to_end(key)
#                 if len(_ANSWER_CACHE) > _MAX_CACHE_ENTRIES:
#                     _ANSWER_CACHE.popitem(last=False)
#             return response
#         except GeminiError as error:
#             notice = str(error)

#     return {
#         "question": question,
#         "answer": _build_direct_overview(passages),
#         "sources": passages,
#         "mode": "Tra cứu trực tiếp",
#         "timings": timings,
#         "page_refs": page_refs,
#         "follow_up": follow_up,
#         "search_query": search_query,
#         "retrieved": passages[:4],
#         "notice": notice,
#         "data_warnings": data_warnings,
#     }


# def _scroll_to_question(anchor_id: str, nonce: int) -> None:
#     """Cuộn trang tới đầu câu hỏi mới nhất (kèm câu trả lời bên dưới)."""
#     st.iframe(
#         f"""
#         <script>
#         (function() {{
#             const doc = window.parent.document;
#             let stopped = false;
#             const timers = [];
#             const stop = () => {{
#                 stopped = true;
#                 while (timers.length) clearTimeout(timers.pop());
#                 doc.removeEventListener("wheel", stop);
#                 doc.removeEventListener("touchstart", stop);
#             }};
#             doc.addEventListener("wheel", stop, {{ passive: true, once: true }});
#             doc.addEventListener("touchstart", stop, {{ passive: true, once: true }});

#             const scrollNow = () => {{
#                 if (stopped) return;
#                 const marker = doc.getElementById({anchor_id!r});
#                 if (!marker) return;
#                 const target = marker.closest('[data-testid="stChatMessage"]') || marker;
#                 const scroller = target.closest('[data-testid="stMain"]') || doc.querySelector("section.main");
#                 if (scroller) {{
#                     const tRect = target.getBoundingClientRect();
#                     const sRect = scroller.getBoundingClientRect();
#                     const top = Math.max(0, scroller.scrollTop + tRect.top - sRect.top - 48);
#                     scroller.scrollTo({{ top, behavior: "smooth" }});
#                 }} else {{
#                     target.scrollIntoView({{ behavior: "smooth", block: "start" }});
#                 }}
#             }};
#             [50, 180, 400, 700].forEach((ms) => timers.push(setTimeout(scrollNow, ms)));
#         }})();
#         </script>
#         <!-- nonce:{nonce} -->
#         """,
#         height=1,
#         alt="scroll-helper",
#     )


# def render_exchange(exchange: dict, index: int | None = None) -> None:
#     with st.chat_message("user"):
#         if index is not None:
#             st.html(f'<span id="q-anchor-{index}" class="q-anchor-marker"></span>')
#         st.text(exchange["question"], wrap=True)
#     with st.chat_message("assistant"):
#         st.caption(exchange["mode"])
#         if exchange.get("timings"):
#             st.caption("⏱ " + " · ".join(f"{name} {seconds:.1f}s" for name, seconds in exchange["timings"].items()))
#         if exchange.get("follow_up"):
#             st.caption("Đã dùng ngữ cảnh các câu hỏi trước")
#         if exchange.get("notice"):
#             st.warning(exchange["notice"])
#         if exchange.get("data_warnings"):
#             with st.expander("PDF cần kiểm tra"):
#                 for warning in exchange["data_warnings"]:
#                     st.text(warning, wrap=True)
#         st.markdown(exchange["answer"])
#         if exchange.get("page_refs"):
#             st.markdown("**Hình trong PDF (trang chứa đoạn liên quan)**")
#             for ref in exchange["page_refs"]:
#                 image = _render_pdf_page(ref["path"], ref["page"])
#                 if image is not None:
#                     st.image(image, caption=f"{ref['label']} · Trang {ref['page']} · {ref['document']}")
#         if exchange["sources"]:
#             st.markdown("**Căn cứ pháp lý**")
#         elif exchange.get("retrieved"):
#             with st.expander("Đoạn luật đã tìm được (chưa đủ căn cứ trực tiếp)"):
#                 for r in exchange["retrieved"]:
#                     st.caption(f"{_format_citation(r)} · {_format_page(r)} · `{r['document']}` · {r['topic']}")
#                     st.text(r["text"][:400], wrap=True)
#         for index, source in enumerate(exchange["sources"]):
#             citation = _format_citation(source)
#             page_label = _format_page(source)
#             with st.expander(
#                 f"**{citation}** · {page_label} · `{source['document']}` · {source['topic']}",
#                 expanded=bool(exchange.get("whole_article")) or index == 0,
#             ):
#                 st.text(source["text"], wrap=True)
#                 st.caption(f"Mục: {citation} · {page_label} · Tệp: {source['document']}")
#                 if source.get("source_url"):
#                     st.link_button("Đối chiếu văn bản chính thức", source["source_url"])


# def main() -> None:
#     st.set_page_config(page_title="Tra cứu luật giao thông", layout="wide")
#     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
#     api_key = os.environ.get("GEMINI_API_KEY", "").strip()
#     st.session_state.setdefault("exchanges", [])
#     st.session_state.setdefault("scroll_to_index", None)
#     st.session_state.setdefault("scroll_nonce", 0)

#     st.html("""
#     <style>
#         .stMainBlockContainer { max-width: 65rem; padding-top: 3.3rem; }
#         .demo-header {
#             background: linear-gradient(120deg, #112a38, #173e43);
#             border-radius: 1rem;
#             color: #fcf9f0;
#             padding: clamp(1.45rem, 4vw, 3rem);
#             margin-bottom: 1.25rem;
#         }
#         .demo-header h1 {
#             color: inherit;
#             font-size: clamp(1.8rem, 4vw, 3.3rem);
#             line-height: 1.08;
#             letter-spacing: -0.035em;
#             padding: 0;
#             margin: .35rem 0 .8rem;
#         }
#         .demo-header p { margin: 0; color: #e2eeea; }
#         .demo-header .course {
#             color: #f5c47d;
#             font-size: .77rem;
#             font-weight: 700;
#             letter-spacing: .10em;
#         }
#         [data-testid="stChatMessage"] { border-radius: .75rem; scroll-margin-top: 3rem; }
#         [data-testid="stElementContainer"]:has(.q-anchor-marker) { display: none; }
#         [data-testid="stElementContainer"]:has(iframe[title="scroll-helper"]) { position: fixed; width: 0; height: 0; overflow: hidden; pointer-events: none; }
#         [data-testid="stChatMessage"] [data-testid="stText"] p {
#             font-family: inherit;
#         }
#         @media (max-width: 640px) {
#             .stMainBlockContainer { padding-top: 2.5rem; }
#         }
#     </style>
#     <header class="demo-header">
#         <div class="course">DEMO HỌC PHẦN CT999</div>
#         <h1>Tra cứu luật giao thông</h1>
#         <p>Hỏi đáp quy tắc dành cho người đi xe máy tại Việt Nam.</p>
#     </header>
#     """)

#     with st.sidebar:
#         st.subheader("Chế độ trả lời", anchor=False)
#         if api_key:
#             st.write("Gemini · đã cấu hình API key")
#             st.caption(os.environ.get("GEMINI_MODEL", "").strip() or DEFAULT_MODEL)
#         else:
#             st.write("Tra cứu trực tiếp")
#             st.caption("Trích điều khoản trực tiếp từ PDF.")

#         st.divider()
#         st.subheader("Tìm kiếm", anchor=False)
#         search_mode_slot = st.container()

#         st.divider()
#         st.subheader("Nguồn dữ liệu", anchor=False)
#         st.caption("PDF được nạp khi mở ứng dụng. Thay đổi trong data/pdfs được cập nhật ở câu hỏi tiếp theo.")
#         warnings_slot = st.container()
#         st.divider()
#         if st.button("Xóa lịch sử hỏi đáp", width="stretch", disabled=not st.session_state.exchanges):
#             st.session_state.exchanges = []
#             st.rerun()

#     st.markdown("**Thử một câu hỏi**")
#     sample = None
#     for (label, example), column in zip(SAMPLE_QUESTIONS, st.columns(4)):
#         with column:
#             if st.button(label, help=example, width="stretch"):
#                 sample = example

#     for idx, exchange in enumerate(st.session_state.exchanges):
#         render_exchange(exchange, idx)

#     entered_question = st.chat_input("Nhập câu hỏi về luật giao thông", max_chars=500)
#     question = sample or (entered_question or "").strip()
#     if question:
#         pending_idx = len(st.session_state.exchanges)
#         st.session_state["scroll_nonce"] += 1
#         with st.chat_message("user"):
#             st.html(f'<span id="q-anchor-{pending_idx}" class="q-anchor-marker"></span>')
#             st.text(question, wrap=True)
#         _scroll_to_question(f"q-anchor-{pending_idx}", st.session_state["scroll_nonce"])
#         with st.chat_message("assistant"):
#             with st.spinner("Đang truy vấn căn cứ pháp lý…"):
#                 exchange = answer_question(question, api_key, st.session_state.exchanges)
#         st.session_state.exchanges.append(exchange)
#         st.session_state["scroll_to_index"] = pending_idx
#         st.session_state["scroll_nonce"] += 1
#         st.rerun()
#     elif st.session_state.get("scroll_to_index") is not None:
#         target_idx = st.session_state.pop("scroll_to_index")
#         _scroll_to_question(f"q-anchor-{target_idx}", st.session_state["scroll_nonce"])

#     # Nạp chỉ mục âm thầm sau khi giao diện chính đã hiển thị để không che màn hình lúc mới mở.
#     startup_warnings = index_warnings()
#     with search_mode_slot:
#         if retrieval_mode() == "hybrid":
#             st.caption("Hybrid · TF-IDF + Gemini Embedding")
#         elif api_key:
#             st.caption("TF-IDF · chưa đủ cache embedding (chạy python retrieval.py để tạo cache)")
#         else:
#             st.caption("TF-IDF · thêm GEMINI_API_KEY để bật Hybrid Embedding")
#     if startup_warnings:
#         with warnings_slot:
#             with st.expander("PDF cần kiểm tra"):
#                 for warning in startup_warnings:
#                     st.text(warning, wrap=True)


# if __name__ == "__main__":
#     main()

import hashlib
import os
import re
import time
from collections import OrderedDict
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from gemini_client import DEFAULT_MODEL, GeminiError, generate_answer, rewrite_query
from retrieval import PDF_DIR, RuleDataError, asks_for_appearance, index_warnings, retrieval_mode, retrieve, retrieve_whole_article


SAMPLE_QUESTIONS = (
    ("Đèn vàng", "Đèn chuyển vàng khi xe đã qua vạch dừng thì xử lý thế nào?"),
    ("Chuyển làn", "Khi chuyển làn, người đi xe máy cần làm gì?"),
    ("Mũ bảo hiểm", "Người ngồi sau xe máy có phải đội mũ bảo hiểm và cài quai không?"),
    ("Chở người", "Xe máy được chở hai người trong trường hợp nào?"),
)

# Danh mục tên chính thức và quan hệ chính/bổ sung của các văn bản pháp lý.
_DOC_CATALOG: tuple[tuple[str, dict], ...] = (
    ("168-2024", {"title": "Nghị định 168/2024/NĐ-CP", "kind": "main", "badge": "Chính", "note": "Xử phạt vi phạm giao thông, trừ điểm GPLX"}),
    ("238-2026", {"title": "Nghị định 238/2026/NĐ-CP", "kind": "amend", "badge": "Bổ sung", "note": "Sửa đổi, bổ sung NĐ 168/2024/NĐ-CP"}),
    ("55-vbhn", {"title": "VBHN 55/VBHN-VPQH", "kind": "main", "badge": "Chính", "note": "Luật Trật tự, an toàn giao thông đường bộ"}),
    ("49-vbhn", {"title": "VBHN 49/VBHN-VPQH", "kind": "main", "badge": "Chính", "note": "Luật Đường bộ"}),
    ("qcvn-41", {"title": "QCVN 41:2024/BGTVT", "kind": "main", "badge": "Chính", "note": "Quy chuẩn báo hiệu, biển báo, vạch kẻ đường"}),
    ("38-bgtvt", {"title": "Thông tư 38/2024/TT-BGTVT", "kind": "main", "badge": "Chính", "note": "Tốc độ và khoảng cách an toàn xe cơ giới"}),
    ("38-2024", {"title": "Thông tư 38/2024/TT-BGTVT", "kind": "main", "badge": "Chính", "note": "Tốc độ và khoảng cách an toàn xe cơ giới"}),
    ("09-2025", {"title": "Thông tư 09/2025/TT-BXD", "kind": "amend", "badge": "Bổ sung", "note": "Sửa đổi, bổ sung Thông tư 38/2024/TT-BGTVT"}),
    ("151-2024", {"title": "Nghị định 151/2024/NĐ-CP", "kind": "amend", "badge": "Hướng dẫn", "note": "Hướng dẫn thi hành Luật TTATGTĐB"}),
    ("73-2024", {"title": "Thông tư 73/2024/TT-BCA", "kind": "main", "badge": "Chính", "note": "Tuần tra, kiểm soát của CSGT"}),
    ("67-2023", {"title": "Nghị định 67/2023/NĐ-CP", "kind": "main", "badge": "Chính", "note": "Bảo hiểm bắt buộc TNDS chủ xe cơ giới"}),
    ("67.2023", {"title": "Nghị định 67/2023/NĐ-CP", "kind": "main", "badge": "Chính", "note": "Bảo hiểm bắt buộc TNDS chủ xe cơ giới"}),
)
_DOC_PRIORITY = ("168-2024", "238-2026", "55-vbhn", "qcvn-41", "38-bgtvt", "09-2025", "151-2024", "73-2024", "49-vbhn", "67")


def _describe_document(filename: str) -> dict:
    key = filename.lower()
    for token, meta in _DOC_CATALOG:
        if token in key:
            return {"filename": filename, **meta}
    clean = Path(filename).stem.replace("-", " ").replace("_", " ").strip()
    return {"filename": filename, "title": clean or filename, "kind": "main", "badge": "Tài liệu", "note": filename}


def _load_data_documents() -> list[dict]:
    if not PDF_DIR.exists():
        return []
    files = sorted(
        (f.name for f in PDF_DIR.iterdir() if f.is_file() and f.suffix.lower() in {".pdf", ".docx"}),
        key=lambda name: (
            next((i for i, tok in enumerate(_DOC_PRIORITY) if tok in name.lower()), len(_DOC_PRIORITY)),
            name.casefold(),
        ),
    )
    return [_describe_document(name) for name in files]


def _render_doc_card(doc: dict, active: bool = False) -> str:
    import html
    cls = "doc-card doc-card-active" if active else "doc-card"
    badge_cls = "doc-badge-amend" if doc["kind"] == "amend" else "doc-badge-main"
    used_html = '<span class="doc-badge-used">Đang dùng</span>' if active else ""
    return (
        f'<div class="{cls}" title="{html.escape(doc["filename"])}">'
        f'<div class="doc-card-title">{html.escape(doc["title"])}</div>'
        f'<div class="doc-card-meta"><span class="doc-badge {badge_cls}">{html.escape(doc["badge"])}</span>{used_html}'
        f'<span>{html.escape(doc["note"])}</span></div>'
        f'</div>'
    )


def _format_citation(source: dict) -> str:
    article = str(source["article"])
    if article.startswith("Phụ lục "):
        if source.get("clause") is not None:
            return f"Mục {source['clause']}, {article}"
        return article
    citation = f"Điều {article}"
    if source.get("clause") is not None:
        citation = f"Khoản {source['clause']} {citation}"
    if source.get("point"):
        citation = f"Điểm {source['point']}, {citation.lower()}"
    return citation


def _format_page(source: dict) -> str:
    first_page = source["pdf_page"]
    last_page = source.get("pdf_end_page", first_page)
    return f"Trang {first_page}" if last_page == first_page else f"Trang {first_page}–{last_page}"


@st.cache_data(show_spinner=False, max_entries=32)
def _render_pdf_page(pdf_path: str, page_number: int):
    """Vẽ một trang PDF thành ảnh (cần: pip install pypdfium2). Lỗi thì trả None."""
    try:
        import pypdfium2 as pdfium

        pdf = pdfium.PdfDocument(pdf_path)
        try:
            return pdf[page_number - 1].render(scale=1.4).to_pil()
        finally:
            pdf.close()
    except Exception:
        return None


def _page_refs(passages: list[dict], limit: int = 3) -> list[dict]:
    refs, seen = [], set()
    for entry in passages:
        key = (entry["pdf_path"], entry["pdf_page"])
        if key in seen:
            continue
        seen.add(key)
        refs.append({
            "path": entry["pdf_path"], "page": entry["pdf_page"],
            "document": entry["document"], "label": _format_citation(entry),
        })
        if len(refs) == limit:
            break
    return refs


FOLLOW_UP = re.compile(r"\b(?:đó|nó|vậy|còn|trên|vừa|đề cập|thì sao)\b", re.IGNORECASE)


def _contextual_query(question: str, history) -> str:
    """Câu hỏi nối tiếp ("biển đó cấm xe nào?") được ghép với câu hỏi trước để tìm đúng đoạn."""
    if _is_follow_up(question, history):
        last = history[-1]
        previous = (last.get("search_query") or last.get("question", ""))[-240:]
        return f"{previous} {question}"
    return question


def _is_follow_up(question: str, history) -> bool:
    return bool(history) and len(question.split()) <= 14 and FOLLOW_UP.search(question) is not None


def _previous_sources(history, limit: int = 3) -> list[dict]:
    """Các đoạn luật của lượt gần nhất có căn cứ, để câu hỏi nối tiếp vẫn thấy chủ đề cũ."""
    for exchange in reversed(history):
        found = exchange.get("sources") or exchange.get("retrieved")
        if found:
            return found[:limit]
    return []


def _history_for_model(history, turns: int = 3) -> list[dict]:
    usable = [ex for ex in history if ex.get("mode") not in ("Lỗi dữ liệu", "Chưa có căn cứ")]
    return [{"question": ex["question"], "answer": ex["answer"]} for ex in usable[-turns:]]


def _escape_md_cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def _summarize_snippet(text: str, max_len: int = 160) -> str:
    compact = " ".join(text.split())
    if len(compact) <= max_len:
        return compact.replace("|", "\\|")
    clipped = compact[:max_len].rsplit(" ", 1)[0] or compact[:max_len]
    return f"{clipped}…".replace("|", "\\|")


def _build_direct_overview(passages: list[dict]) -> str:
    docs = ", ".join(dict.fromkeys(f"`{entry['document']}`" for entry in passages))
    lines = [
        f"Tìm thấy **{len(passages)} đoạn quy định liên quan** trong {docs}:",
        "",
        "| Mục trích dẫn | Nội dung tóm tắt | Trang | Tệp PDF |",
        "| --- | --- | --- | --- |",
    ]
    for entry in passages:
        citation = _escape_md_cell(_format_citation(entry))
        topic = _escape_md_cell(entry["topic"])
        snippet = _summarize_snippet(entry["text"])
        page_label = _format_page(entry)
        document = _escape_md_cell(entry["document"])
        lines.append(
            f"| **{citation}** · *{topic}* | {snippet} | {page_label} | `{document}` |"
        )
    lines.extend(["", "*Xem toàn văn từng điều khoản ở mục **Căn cứ pháp lý** bên dưới.*"])
    return "\n".join(lines)


_MAX_CACHE_ENTRIES = 64
_ANSWER_CACHE: OrderedDict[tuple[str, str], dict] = OrderedDict()


def _cache_key(question: str, api_key: str) -> tuple[str, str]:
    normalized = " ".join(question.strip().lower().split())
    key_hash = hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:16] if api_key else ""
    return (normalized, key_hash)


def answer_question(question: str, api_key: str, history=()) -> dict:
    timings: dict[str, float] = {}
    use_cache = not history
    key = _cache_key(question, api_key) if use_cache else None
    if key is not None and key in _ANSWER_CACHE:
        _ANSWER_CACHE.move_to_end(key)
        cached = dict(_ANSWER_CACHE[key])
        cached["timings"] = {"từ cache": 0.0}
        return cached
    try:
        article_passages = retrieve_whole_article(question)
        follow_up = _is_follow_up(question, history)
        if article_passages is not None:
            search_query = question
            passages = article_passages
        else:
            if api_key:
                rw_started = time.perf_counter()
                rewritten = rewrite_query(
                    question,
                    api_key,
                    history=_history_for_model(history, turns=2) if follow_up else None,
                )
                timings["viết lại câu hỏi"] = time.perf_counter() - rw_started
                search_query = (
                    f"{question} {rewritten}"
                    if rewritten and rewritten != question
                    else _contextual_query(question, history)
                )
            else:
                search_query = _contextual_query(question, history)
            started = time.perf_counter()
            passages = retrieve(search_query, limit=10)
            timings["tìm đoạn luật"] = time.perf_counter() - started
            if follow_up:
                known = {entry["id"] for entry in passages}
                passages = passages + [e for e in _previous_sources(history) if e["id"] not in known]
        data_warnings = index_warnings()
    except RuleDataError as error:
        return {
            "question": question,
            "answer": str(error),
            "sources": [],
            "mode": "Lỗi dữ liệu",
        }
    if not passages:
        return {
            "question": question,
            "answer": (
                "Các PDF trong thư mục dữ liệu chưa có căn cứ phù hợp cho câu hỏi này."
            ),
            "sources": [],
            "mode": "Chưa có căn cứ",
            "data_warnings": data_warnings,
        }

    if article_passages is not None:
        first = passages[0]
        last = passages[-1]
        first_page = first["pdf_page"]
        last_page = last.get("pdf_end_page", first_page)
        page_range = f"Trang {first_page}" if first_page == last_page else f"Trang {first_page}–{last_page}"
        return {
            "question": question,
            "answer": (
                f"**Điều {first['article']} · {first['topic']}**\n\n"
                f"Trích toàn văn **{len(passages)} mục** từ tệp `{first['document']}` ({page_range})."
            ),
            "sources": passages,
            "mode": "Tra cứu toàn điều",
            "whole_article": True,
            "data_warnings": data_warnings,
        }

    page_refs = _page_refs(passages) if asks_for_appearance(question) else []
    notice = ""
    if api_key:
        try:
            started = time.perf_counter()
            result = generate_answer(
                question,
                passages,
                api_key=api_key,
                history=_history_for_model(history) if follow_up else None,
            )
            timings["Gemini trả lời"] = time.perf_counter() - started
            sources_by_id = {entry["id"]: entry for entry in passages}
            response = {
                "question": question,
                "answer": result["answer"],
                "sources": [sources_by_id[source_id] for source_id in result["source_ids"]],
                "mode": "Gemini",
                "timings": timings,
                "page_refs": page_refs,
                "follow_up": follow_up,
                "search_query": search_query,
                "retrieved": passages[:4],
                "data_warnings": data_warnings,
            }
            if key is not None:
                _ANSWER_CACHE[key] = dict(response)
                _ANSWER_CACHE.move_to_end(key)
                if len(_ANSWER_CACHE) > _MAX_CACHE_ENTRIES:
                    _ANSWER_CACHE.popitem(last=False)
            return response
        except GeminiError as error:
            notice = str(error)

    return {
        "question": question,
        "answer": _build_direct_overview(passages),
        "sources": passages,
        "mode": "Tra cứu trực tiếp",
        "timings": timings,
        "page_refs": page_refs,
        "follow_up": follow_up,
        "search_query": search_query,
        "retrieved": passages[:4],
        "notice": notice,
        "data_warnings": data_warnings,
    }


def _scroll_to_question(anchor_id: str, nonce: int) -> None:
    """Cuộn trang tới đầu câu hỏi mới nhất (kèm câu trả lời bên dưới)."""
    st.iframe(
        f"""
        <script>
        (function() {{
            const doc = window.parent.document;
            let stopped = false;
            const timers = [];
            const stop = () => {{
                stopped = true;
                while (timers.length) clearTimeout(timers.pop());
                doc.removeEventListener("wheel", stop);
                doc.removeEventListener("touchstart", stop);
            }};
            doc.addEventListener("wheel", stop, {{ passive: true, once: true }});
            doc.addEventListener("touchstart", stop, {{ passive: true, once: true }});

            const scrollNow = () => {{
                if (stopped) return;
                const marker = doc.getElementById({anchor_id!r});
                if (!marker) return;
                const target = marker.closest('[data-testid="stChatMessage"]') || marker;
                const scroller = target.closest('[data-testid="stMain"]') || doc.querySelector("section.main");
                if (scroller) {{
                    const tRect = target.getBoundingClientRect();
                    const sRect = scroller.getBoundingClientRect();
                    const top = Math.max(0, scroller.scrollTop + tRect.top - sRect.top - 48);
                    scroller.scrollTo({{ top, behavior: "smooth" }});
                }} else {{
                    target.scrollIntoView({{ behavior: "smooth", block: "start" }});
                }}
            }};
            [50, 180, 400, 700].forEach((ms) => timers.push(setTimeout(scrollNow, ms)));
        }})();
        </script>
        <!-- nonce:{nonce} -->
        """,
        height=1,
        alt="scroll-helper",
    )


def render_exchange(exchange: dict, index: int | None = None) -> None:
    with st.chat_message("user"):
        if index is not None:
            st.html(f'<span id="q-anchor-{index}" class="q-anchor-marker"></span>')
        st.text(exchange["question"], wrap=True)
    with st.chat_message("assistant"):
        st.caption(exchange["mode"])
        if exchange.get("timings"):
            st.caption("⏱ " + " · ".join(f"{name} {seconds:.1f}s" for name, seconds in exchange["timings"].items()))
        if exchange.get("follow_up"):
            st.caption("Đã dùng ngữ cảnh các câu hỏi trước")
        if exchange.get("notice"):
            st.warning(exchange["notice"])
        if exchange.get("data_warnings"):
            with st.expander("PDF cần kiểm tra"):
                for warning in exchange["data_warnings"]:
                    st.text(warning, wrap=True)
        st.markdown(exchange["answer"])
        if exchange.get("page_refs"):
            st.markdown("**Hình trong PDF (trang chứa đoạn liên quan)**")
            for ref in exchange["page_refs"]:
                image = _render_pdf_page(ref["path"], ref["page"])
                if image is not None:
                    st.image(image, caption=f"{ref['label']} · Trang {ref['page']} · {ref['document']}")
        if exchange["sources"]:
            used_names = list(dict.fromkeys(s["document"] for s in exchange["sources"]))
            pills = []
            for fname in used_names:
                info = _describe_document(fname)
                b_cls = "doc-badge-amend" if info["kind"] == "amend" else "doc-badge-main"
                pills.append(
                    f'<span class="doc-pill" title="{fname}">'
                    f'<span class="doc-badge {b_cls}">{info["badge"]}</span> {info["title"]}'
                    f'</span>'
                )
            st.html('<div class="doc-pill-row">' + "".join(pills) + '</div>')
            st.markdown("**Căn cứ pháp lý**")
        elif exchange.get("retrieved"):
            with st.expander("Đoạn luật đã tìm được (chưa đủ căn cứ trực tiếp)"):
                for r in exchange["retrieved"]:
                    st.caption(f"{_format_citation(r)} · {_format_page(r)} · `{r['document']}` · {r['topic']}")
                    st.text(r["text"][:400], wrap=True)
        for index, source in enumerate(exchange["sources"]):
            citation = _format_citation(source)
            page_label = _format_page(source)
            with st.expander(
                f"**{citation}** · {page_label} · `{source['document']}` · {source['topic']}",
                expanded=bool(exchange.get("whole_article")) or index == 0,
            ):
                st.text(source["text"], wrap=True)
                st.caption(f"Mục: {citation} · {page_label} · Tệp: {source['document']}")
                if source.get("source_url"):
                    st.link_button("Đối chiếu văn bản chính thức", source["source_url"])


def main() -> None:
    st.set_page_config(page_title="Tra cứu luật giao thông", layout="wide")
    load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    st.session_state.setdefault("exchanges", [])
    st.session_state.setdefault("scroll_to_index", None)
    st.session_state.setdefault("scroll_nonce", 0)

    st.html("""
    <style>
        .stMainBlockContainer { max-width: 65rem; padding-top: 3.3rem; }
        .demo-header {
            background: linear-gradient(120deg, #112a38, #173e43);
            border-radius: 1rem;
            color: #fcf9f0;
            padding: clamp(1.45rem, 4vw, 3rem);
            margin-bottom: 1.25rem;
        }
        .demo-header h1 {
            color: inherit;
            font-size: clamp(1.8rem, 4vw, 3.3rem);
            line-height: 1.08;
            letter-spacing: -0.035em;
            padding: 0;
            margin: .35rem 0 .8rem;
        }
        .demo-header p { margin: 0; color: #e2eeea; }
        .demo-header .course {
            color: #f5c47d;
            font-size: .77rem;
            font-weight: 700;
            letter-spacing: .10em;
        }
        [data-testid="stChatMessage"] { border-radius: .75rem; scroll-margin-top: 3rem; }
        [data-testid="stElementContainer"]:has(.q-anchor-marker) { display: none; }
        [data-testid="stElementContainer"]:has(iframe[title="scroll-helper"]) { position: fixed; width: 0; height: 0; overflow: hidden; pointer-events: none; }
        .doc-card {
            border: 1px solid rgba(148, 163, 184, 0.28);
            border-radius: .65rem;
            padding: .5rem .65rem;
            margin-bottom: .42rem;
            background: rgba(148, 163, 184, 0.06);
        }
        .doc-card-active {
            border-color: #f5c47d;
            background: rgba(245, 196, 125, 0.12);
        }
        .doc-card-title { font-size: .84rem; font-weight: 600; line-height: 1.25; }
        .doc-card-meta {
            display: flex; flex-wrap: wrap; align-items: center; gap: .3rem;
            margin-top: .22rem; font-size: .72rem; opacity: .82; line-height: 1.3;
        }
        .doc-badge {
            display: inline-block; padding: .08rem .36rem; border-radius: 999px;
            font-size: .66rem; font-weight: 700; letter-spacing: .01em;
        }
        .doc-badge-main { background: rgba(23, 62, 67, 0.85); color: #d1fae5; }
        .doc-badge-amend { background: rgba(180, 83, 9, 0.85); color: #fef3c7; }
        .doc-badge-used {
            display: inline-block; padding: .08rem .36rem; border-radius: 999px;
            font-size: .66rem; font-weight: 700; background: #f5c47d; color: #112a38;
        }
        .doc-pill-row { display: flex; flex-wrap: wrap; gap: .35rem; margin: .45rem 0 .25rem; }
        .doc-pill {
            display: inline-flex; align-items: center; gap: .3rem;
            padding: .2rem .55rem; border-radius: 999px;
            border: 1px solid rgba(148, 163, 184, 0.32);
            background: rgba(148, 163, 184, 0.08);
            font-size: .76rem; font-weight: 500;
        }
        [data-testid="stChatMessage"] [data-testid="stText"] p {
            font-family: inherit;
        }
        @media (max-width: 640px) {
            .stMainBlockContainer { padding-top: 2.5rem; }
        }
    </style>
    <header class="demo-header">
        <div class="course">DEMO HỌC PHẦN CT999</div>
        <h1>Tra cứu luật giao thông</h1>
        <p>Hỏi đáp quy tắc dành cho người đi xe máy tại Việt Nam.</p>
    </header>
    """)

    with st.sidebar:
        st.subheader("Chế độ trả lời", anchor=False)
        if api_key:
            st.write("Gemini · đã cấu hình API key")
            st.caption(os.environ.get("GEMINI_MODEL", "").strip() or DEFAULT_MODEL)
        else:
            st.write("Tra cứu trực tiếp")
            st.caption("Trích điều khoản trực tiếp từ PDF.")

        st.divider()
        st.subheader("Tìm kiếm", anchor=False)
        search_mode_slot = st.container()

        st.divider()
        st.subheader("Nguồn dữ liệu", anchor=False)
        st.caption("PDF được nạp khi mở ứng dụng. Thay đổi trong data/pdfs được cập nhật ở câu hỏi tiếp theo.")
        docs_slot = st.container()
        warnings_slot = st.container()
        st.divider()
        if st.button("Xóa lịch sử hỏi đáp", width="stretch", disabled=not st.session_state.exchanges):
            st.session_state.exchanges = []
            st.rerun()

    st.markdown("**Thử một câu hỏi**")
    sample = None
    for (label, example), column in zip(SAMPLE_QUESTIONS, st.columns(4)):
        with column:
            if st.button(label, help=example, width="stretch"):
                sample = example

    for idx, exchange in enumerate(st.session_state.exchanges):
        render_exchange(exchange, idx)

    entered_question = st.chat_input("Nhập câu hỏi về luật giao thông", max_chars=500)
    question = sample or (entered_question or "").strip()
    if question:
        pending_idx = len(st.session_state.exchanges)
        st.session_state["scroll_nonce"] += 1
        with st.chat_message("user"):
            st.html(f'<span id="q-anchor-{pending_idx}" class="q-anchor-marker"></span>')
            st.text(question, wrap=True)
        _scroll_to_question(f"q-anchor-{pending_idx}", st.session_state["scroll_nonce"])
        with st.chat_message("assistant"):
            with st.spinner("Đang truy vấn căn cứ pháp lý…"):
                exchange = answer_question(question, api_key, st.session_state.exchanges)
        st.session_state.exchanges.append(exchange)
        st.session_state["scroll_to_index"] = pending_idx
        st.session_state["scroll_nonce"] += 1
        st.rerun()
    elif st.session_state.get("scroll_to_index") is not None:
        target_idx = st.session_state.pop("scroll_to_index")
        _scroll_to_question(f"q-anchor-{target_idx}", st.session_state["scroll_nonce"])

    active_docs = set()
    if st.session_state.exchanges:
        active_docs = {s["document"] for s in st.session_state.exchanges[-1].get("sources", [])}
    all_docs = _load_data_documents()
    if all_docs:
        # Ưu tiên đưa tài liệu đang được câu mới nhất trích dẫn lên đầu danh sách rút gọn 3 mục.
        ordered_docs = sorted(all_docs, key=lambda d: (d["filename"] not in active_docs,))
        with docs_slot:
            st.html("".join(_render_doc_card(d, d["filename"] in active_docs) for d in ordered_docs[:3]))
            rest = ordered_docs[3:]
            if rest:
                with st.expander(f"Xem thêm ({len(rest)} tài liệu khác)"):
                    st.html("".join(_render_doc_card(d, d["filename"] in active_docs) for d in rest))

    # Nạp chỉ mục âm thầm sau khi giao diện chính đã hiển thị để không che màn hình lúc mới mở.
    startup_warnings = index_warnings()
    with search_mode_slot:
        if retrieval_mode() == "hybrid":
            st.caption("Hybrid · TF-IDF + Gemini Embedding")
        elif api_key:
            st.caption("TF-IDF · chưa đủ cache embedding (chạy python retrieval.py để tạo cache)")
        else:
            st.caption("TF-IDF · thêm GEMINI_API_KEY để bật Hybrid Embedding")
    if startup_warnings:
        with warnings_slot:
            with st.expander("PDF cần kiểm tra"):
                for warning in startup_warnings:
                    st.text(warning, wrap=True)


if __name__ == "__main__":
    main()