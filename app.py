import json
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from gemini_client import DEFAULT_EMBEDDING_MODEL, DEFAULT_MODEL, GeminiError, generate_answer
from retrieval import PDF_DIR, RuleDataError, index_warnings, retrieve, retrieve_whole_article


SAMPLE_QUESTIONS = (
    ("Đèn vàng", "Đèn chuyển vàng khi xe đã qua vạch dừng thì xử lý thế nào?"),
    ("Chuyển làn", "Khi chuyển làn, người đi xe máy cần làm gì?"),
    ("Mũ bảo hiểm", "Người ngồi sau xe máy có phải đội mũ bảo hiểm và cài quai không?"),
    ("Chở người", "Xe máy được chở hai người trong trường hợp nào?"),
)


def answer_question(question: str, api_key: str) -> dict:
    notice = ""
    limit = 10 if api_key else 4
    try:
        article_passages = retrieve_whole_article(question)
        if article_passages is not None:
            passages = article_passages
        else:
            try:
                notices = []
                passages = retrieve(question, limit=limit, api_key=api_key, notices=notices)
                notice = " ".join(notices)
            except GeminiError as error:
                notice = f"Đã dùng TF-IDF do embedding gặp lỗi. {error}"
                passages = retrieve(question, limit=limit)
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
            "notice": notice,
            "data_warnings": data_warnings,
        }

    if article_passages is not None:
        first = passages[0]
        return {
            "question": question,
            "answer": f"Điều {first['article']} · {first['document']}",
            "sources": passages,
            "mode": "Tra cứu toàn điều",
            "whole_article": True,
            "data_warnings": data_warnings,
        }

    if api_key:
        try:
            result = generate_answer(question, passages, api_key=api_key)
            sources_by_id = {entry["id"]: entry for entry in passages}
            return {
                "question": question,
                "answer": result["answer"],
                "sources": [sources_by_id[source_id] for source_id in result["source_ids"]],
                "mode": "Gemini",
                "notice": notice,
                "data_warnings": data_warnings,
            }
        except GeminiError as error:
            notice = " ".join(filter(None, (notice, str(error))))

    return {
        "question": question,
        "answer": "Dưới đây là điều khoản tìm được trong văn bản luật.",
        "sources": passages,
        "mode": "Tra cứu trực tiếp",
        "notice": notice,
        "data_warnings": data_warnings,
    }


def _original_documents() -> dict[str, tuple[Path, str, str]]:
    try:
        pdfs = sorted(PDF_DIR.iterdir(), key=lambda path: path.name.casefold())
    except OSError:
        return {}

    try:
        metadata = json.loads((PDF_DIR.parent / "sources.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        metadata = {}
    if not isinstance(metadata, dict):
        metadata = {}

    documents = {}
    for path in pdfs:
        if path.suffix.casefold() != ".pdf" or path.is_symlink() or not path.is_file():
            continue
        entry = metadata.get(path.name)
        entry = entry if isinstance(entry, dict) else {}
        label = entry.get("label")
        url = entry.get("url")
        label = label if isinstance(label, str) and label.strip() else path.name
        url = url if isinstance(url, str) and url.startswith("https://") else ""
        documents[path.name] = path, label, url
    return documents


def _render_original(document: tuple[Path, str, str], key: str, *, sidebar: bool = False) -> None:
    path, label, url = document
    width = "stretch" if sidebar else "content"
    if url:
        st.link_button(label if sidebar else "Mở văn bản gốc", url, width=width)
    else:
        st.download_button(
            f"Tải {label}" if sidebar else "Tải PDF gốc",
            data=path.read_bytes,
            file_name=path.name,
            mime="application/pdf",
            key=key,
            on_click="ignore",
            width=width,
        )


def render_exchange(
    exchange: dict, documents: dict[str, tuple[Path, str, str]], exchange_index: int,
) -> None:
    with st.chat_message("user"):
        st.text(exchange["question"], wrap=True)
    with st.chat_message("assistant"):
        st.caption(exchange["mode"])
        if exchange.get("notice"):
            st.warning(exchange["notice"])
        if exchange.get("data_warnings"):
            with st.expander("PDF cần kiểm tra"):
                for warning in exchange["data_warnings"]:
                    st.text(warning, wrap=True)
        st.text(exchange["answer"], wrap=True)
        if exchange["sources"]:
            st.markdown("**Căn cứ pháp lý**")
        for index, source in enumerate(exchange["sources"]):
            citation = f"Điều {source['article']}"
            if source["clause"] is not None:
                citation = f"Khoản {source['clause']} {citation}"
            if source["point"]:
                citation = f"Điểm {source['point']}, {citation.lower()}"

            first_page = source["pdf_page"]
            last_page = source.get("pdf_end_page", first_page)
            page_label = str(first_page) if last_page == first_page else f"{first_page}–{last_page}"
            with st.expander(
                f"{citation} · {source['topic']}", expanded=bool(exchange.get("whole_article")) or index == 0,
            ):
                st.text(source["text"], wrap=True)
                st.caption(f"Trang PDF {page_label} · {source['document']}")
                document = documents.get(source["document"])
                if source.get("source_url"):
                    st.link_button("Mở văn bản gốc", source["source_url"])
                elif document:
                    _render_original(document, f"original-{exchange_index}-{index}")


def main() -> None:
    st.set_page_config(page_title="Tra cứu luật giao thông", layout="wide")
    load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    documents = _original_documents()
    startup_warnings = ()
    if "exchanges" not in st.session_state:
        with st.spinner("Đang đọc PDF và lập chỉ mục TF-IDF…"):
            startup_warnings = index_warnings()
        st.session_state.exchanges = []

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
            st.caption(f"Embedding · {DEFAULT_EMBEDDING_MODEL}")
        else:
            st.write("Tra cứu trực tiếp")
            st.caption("Trích điều khoản trực tiếp từ PDF.")

        st.divider()
        st.subheader("Nguồn dữ liệu", anchor=False)
        st.caption("PDF được nạp khi mở ứng dụng. Thay đổi trong data/pdfs được cập nhật ở câu hỏi tiếp theo.")
        for filename, document in documents.items():
            _render_original(document, f"source-{filename}", sidebar=True)
        if startup_warnings:
            with st.expander("PDF cần kiểm tra"):
                for warning in startup_warnings:
                    st.text(warning, wrap=True)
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

    for exchange_index, exchange in enumerate(st.session_state.exchanges):
        render_exchange(exchange, documents, exchange_index)

    entered_question = st.chat_input("Nhập câu hỏi về luật giao thông", max_chars=500)
    question = sample or (entered_question or "").strip()
    if question:
        with st.spinner("Đang tìm căn cứ pháp lý…"):
            exchange = answer_question(question, api_key)
        st.session_state.exchanges.append(exchange)
        st.rerun()


if __name__ == "__main__":
    main()
