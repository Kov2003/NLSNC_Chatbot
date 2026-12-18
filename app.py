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

import os
import re
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from gemini_client import DEFAULT_MODEL, GeminiError, generate_answer, rewrite_query
from retrieval import RuleDataError, asks_for_appearance, index_warnings, retrieval_mode, retrieve, retrieve_whole_article


SAMPLE_QUESTIONS = (
    ("Đèn vàng", "Đèn chuyển vàng khi xe đã qua vạch dừng thì xử lý thế nào?"),
    ("Chuyển làn", "Khi chuyển làn, người đi xe máy cần làm gì?"),
    ("Mũ bảo hiểm", "Người ngồi sau xe máy có phải đội mũ bảo hiểm và cài quai không?"),
    ("Chở người", "Xe máy được chở hai người trong trường hợp nào?"),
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


def answer_question(question: str, api_key: str, history=()) -> dict:
    try:
        article_passages = retrieve_whole_article(question)
        follow_up = _is_follow_up(question, history)
        if api_key and article_passages is None:
            rewritten = rewrite_query(
                question, api_key, history=_history_for_model(history, turns=2)
            )
            search_query = (
                f"{question} {rewritten}"
                if rewritten and rewritten != question
                else _contextual_query(question, history)
            )
        else:
            search_query = _contextual_query(question, history)
        passages = article_passages if article_passages is not None else retrieve(search_query, limit=10)
        if follow_up and article_passages is None:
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
            result = generate_answer(
                question, passages, api_key=api_key, history=_history_for_model(history)
            )
            sources_by_id = {entry["id"]: entry for entry in passages}
            return {
                "question": question,
                "answer": result["answer"],
                "sources": [sources_by_id[source_id] for source_id in result["source_ids"]],
                "mode": "Gemini",
                "page_refs": page_refs,
                "follow_up": follow_up,
                "search_query": search_query,
                "retrieved": passages[:4],
                "data_warnings": data_warnings,
            }
        except GeminiError as error:
            notice = str(error)

    return {
        "question": question,
        "answer": _build_direct_overview(passages),
        "sources": passages,
        "mode": "Tra cứu trực tiếp",
        "page_refs": page_refs,
        "follow_up": follow_up,
        "search_query": search_query,
        "retrieved": passages[:4],
        "notice": notice,
        "data_warnings": data_warnings,
    }


def render_exchange(exchange: dict) -> None:
    with st.chat_message("user"):
        st.text(exchange["question"], wrap=True)
    with st.chat_message("assistant"):
        st.caption(exchange["mode"])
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
            st.markdown("**Căn cứ pháp lý**")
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
        [data-testid="stChatMessage"] { border-radius: .75rem; }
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

    for exchange in st.session_state.exchanges:
        render_exchange(exchange)

    entered_question = st.chat_input("Nhập câu hỏi về luật giao thông", max_chars=500)
    question = sample or (entered_question or "").strip()
    if question:
        with st.spinner("Đang tìm căn cứ pháp lý…"):
            exchange = answer_question(question, api_key, st.session_state.exchanges)
        st.session_state.exchanges.append(exchange)
        st.rerun()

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

