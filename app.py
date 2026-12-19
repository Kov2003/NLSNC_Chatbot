import html
import json
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from gemini_client import DEFAULT_MODEL, GeminiError, generate_answer
from retrieval import PDF_DIR, RuleDataError, index_warnings, retrieve, retrieve_whole_article


SAMPLE_QUESTIONS = (
    ("Đèn vàng", "Đèn chuyển vàng khi xe đã qua vạch dừng thì xử lý thế nào?"),
    ("Chuyển làn", "Khi chuyển làn, người đi xe máy cần làm gì?"),
    ("Mũ bảo hiểm", "Người ngồi sau xe máy có phải đội mũ bảo hiểm và cài quai không?"),
    ("Chở người", "Xe máy được chở hai người trong trường hợp nào?"),
)

_DOC_CATALOG: dict[str, tuple[str, str, str, int]] = {
    "55-vbhn-vpqh.pdf": (
        "VBHN 55/VBHN-VPQH",
        "Chính",
        "Luật Trật tự, an toàn giao thông đường bộ",
        1,
    ),
    "168-2024-nd-cp.pdf": (
        "Nghị định 168/2024/NĐ-CP",
        "Chính",
        "Xử phạt vi phạm giao thông, trừ điểm GPLX",
        2,
    ),
    "238-2026-nd-cp.pdf": (
        "Nghị định 238/2026/NĐ-CP",
        "Bổ sung",
        "Sửa đổi, bổ sung NĐ 168/2024/NĐ-CP",
        3,
    ),
}

_ROLE_CLASS = {
    "Chính": "doc-role-main",
    "Bổ sung": "doc-role-add",
    "Hướng dẫn": "doc-role-guide",
}


def _describe_document(filename: str, fallback_label: str = "") -> dict:
    key = filename.casefold()
    if key in _DOC_CATALOG:
        title, role, note, priority = _DOC_CATALOG[key]
    else:
        title = fallback_label.strip() if fallback_label and fallback_label.strip() != filename else filename
        role = "Hướng dẫn" if "tt-" in key or "qcvn" in key else "Chính"
        note = filename
        priority = 50
    return {
        "filename": filename,
        "title": title,
        "role": role,
        "note": note,
        "priority": priority,
    }


def _render_doc_card(doc: dict, active: bool = False) -> str:
    role_cls = _ROLE_CLASS.get(doc["role"], "doc-role-guide")
    active_cls = " doc-card-active" if active else ""
    active_badge = '<span class="doc-badge doc-badge-active">Đang dùng</span>' if active else ""
    title = html.escape(doc["title"])
    role = html.escape(doc["role"])
    note = html.escape(doc["note"])
    return (
        f'<div class="doc-card{active_cls}">'
        f'<div class="doc-card-title">{title}</div>'
        f'<div class="doc-card-meta">'
        f'<span class="doc-badge {role_cls}">{role}</span>{active_badge}'
        f"</div>"
        f'<div class="doc-card-note">{note}</div>'
        f"</div>"
    )


def _render_doc_pills(sources: list[dict]) -> str:
    seen: list[str] = []
    for source in sources:
        name = source.get("document", "")
        if name and name not in seen:
            seen.append(name)
    if not seen:
        return ""
    pills = []
    for filename in seen:
        doc = _describe_document(filename)
        role_cls = _ROLE_CLASS.get(doc["role"], "doc-role-guide")
        pills.append(
            f'<span class="doc-pill">'
            f'<span class="doc-badge {role_cls}">{html.escape(doc["role"])}</span>'
            f'<span>{html.escape(doc["title"])}</span>'
            f"</span>"
        )
    return f'<div class="doc-pills">{"".join(pills)}</div>'


def _scroll_to_question(anchor_id: str, nonce: int) -> None:
    """Cuộn khung chính Streamlit tới đầu bong bóng câu hỏi mới nhất, tự hủy khi người dùng cuộn tay."""
    script = f"""
    <script>
    (function() {{
        const targetId = {json.dumps(anchor_id)};
        const _nonce = {nonce};
        const parentDoc = window.parent ? window.parent.document : document;
        const parentWin = window.parent || window;
        const delays = [50, 180, 400, 700];
        let timers = [];
        let cancelled = false;

        function cancelAll() {{
            cancelled = true;
            timers.forEach(clearTimeout);
            timers = [];
        }}

        const mainEl = parentDoc.querySelector('[data-testid="stMain"]') || parentDoc.documentElement;
        mainEl.addEventListener('wheel', cancelAll, {{ once: true, passive: true }});
        mainEl.addEventListener('touchstart', cancelAll, {{ once: true, passive: true }});
        parentWin.addEventListener('wheel', cancelAll, {{ once: true, passive: true }});

        function doScroll() {{
            if (cancelled) return;
            const anchor = parentDoc.getElementById(targetId);
            if (!anchor) return;
            const container = parentDoc.querySelector('[data-testid="stMain"]');
            if (container) {{
                const anchorRect = anchor.getBoundingClientRect();
                const containerRect = container.getBoundingClientRect();
                const top = container.scrollTop + (anchorRect.top - containerRect.top) - 48;
                container.scrollTo({{ top: Math.max(0, top), behavior: 'smooth' }});
            }} else {{
                anchor.scrollIntoView({{ behavior: 'smooth', block: 'start' }});
            }}
        }}

        delays.forEach(ms => timers.push(setTimeout(doScroll, ms)));
    }})();
    </script>
    """
    st.iframe(script, height=1, alt="scroll-helper")


def answer_question(question: str, api_key: str) -> dict:
    notice = ""
    limit = 10 if api_key else 4
    try:
        article_passages = retrieve_whole_article(question)
        passages = article_passages if article_passages is not None else retrieve(question, limit=limit)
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
                "data_warnings": data_warnings,
            }
        except GeminiError as error:
            notice = str(error)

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
        st.link_button("Mở văn bản gốc", url, width=width)
    else:
        st.download_button(
            "Tải PDF gốc",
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
    anchor_id = f"q-anchor-{exchange_index}"
    st.html(f'<div id="{anchor_id}" class="q-anchor"></div>')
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
            pills_html = _render_doc_pills(exchange["sources"])
            if pills_html:
                st.html(pills_html)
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
    st.session_state.setdefault("exchanges", [])
    st.session_state.setdefault("scroll_nonce", 0)

    active_docs: set[str] = set()
    if st.session_state.exchanges:
        last_sources = st.session_state.exchanges[-1].get("sources") or []
        active_docs = {src.get("document", "") for src in last_sources if src.get("document")}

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
            margin: 0;
        }
        [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
            align-items: center;
        }
        [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {
            display: flex;
            align-items: center;
        }
        [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stElementContainer"] {
            margin: 0;
        }
        .st-key-q-anchor, div:has(> .q-anchor) {
            margin: 0 !important;
            padding: 0 !important;
            height: 0 !important;
            min-height: 0 !important;
            line-height: 0 !important;
        }
        .q-anchor {
            height: 0;
            margin: 0;
            padding: 0;
            scroll-margin-top: 3rem;
        }
        iframe[title="scroll-helper"], iframe[alt="scroll-helper"] {
            position: fixed !important;
            width: 0 !important;
            height: 0 !important;
            border: 0 !important;
            overflow: hidden !important;
            pointer-events: none !important;
            opacity: 0 !important;
        }
        .doc-card {
            border: 1px solid rgba(148, 163, 184, 0.25);
            border-radius: 0.65rem;
            padding: 0.55rem 0.68rem;
            margin-bottom: 0.4rem;
            background: rgba(148, 163, 184, 0.06);
        }
        .doc-card-active {
            border-color: rgba(245, 196, 125, 0.8);
            background: rgba(245, 196, 125, 0.11);
        }
        .doc-card-title {
            font-size: 0.85rem;
            font-weight: 600;
            line-height: 1.25;
            margin-bottom: 0.28rem;
        }
        .doc-card-meta {
            display: flex;
            flex-wrap: wrap;
            gap: 0.3rem;
            align-items: center;
            margin-bottom: 0.22rem;
        }
        .doc-card-note {
            font-size: 0.74rem;
            opacity: 0.78;
            line-height: 1.3;
        }
        .doc-badge {
            display: inline-block;
            font-size: 0.66rem;
            font-weight: 700;
            padding: 0.08rem 0.42rem;
            border-radius: 999px;
            letter-spacing: 0.01em;
        }
        .doc-role-main {
            background: rgba(20, 184, 166, 0.18);
            color: #5eead4;
        }
        .doc-role-add {
            background: rgba(245, 158, 11, 0.2);
            color: #fcd34d;
        }
        .doc-role-guide {
            background: rgba(96, 165, 250, 0.18);
            color: #93c5fd;
        }
        .doc-badge-active {
            background: rgba(245, 196, 125, 0.28);
            color: #fef3c7;
        }
        .doc-pills {
            display: flex;
            flex-wrap: wrap;
            gap: 0.35rem;
            margin: 0.35rem 0 0.55rem;
        }
        .doc-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.32rem;
            font-size: 0.74rem;
            padding: 0.18rem 0.5rem;
            border-radius: 999px;
            border: 1px solid rgba(148, 163, 184, 0.28);
            background: rgba(148, 163, 184, 0.08);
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
        st.subheader("Nguồn dữ liệu", anchor=False)
        st.caption("PDF được nạp khi mở ứng dụng. Thay đổi trong data/pdfs được cập nhật ở câu hỏi tiếp theo.")

        doc_entries = []
        for filename, doc_tuple in documents.items():
            meta = _describe_document(filename, doc_tuple[1])
            meta["tuple"] = doc_tuple
            meta["active"] = filename in active_docs
            doc_entries.append(meta)
        doc_entries.sort(key=lambda item: (0 if item["active"] else 1, item["priority"], item["title"].casefold()))

        primary_docs = doc_entries[:3]
        extra_docs = doc_entries[3:]
        for item in primary_docs:
            st.html(_render_doc_card(item, active=item["active"]))
            _render_original(item["tuple"], f"source-{item['filename']}", sidebar=True)
        if extra_docs:
            with st.expander(f"Xem thêm ({len(extra_docs)} tài liệu khác)"):
                for item in extra_docs:
                    st.html(_render_doc_card(item, active=item["active"]))
                    _render_original(item["tuple"], f"source-{item['filename']}", sidebar=True)

        warnings_slot = st.container()
        st.divider()
        if st.button("Xóa lịch sử hỏi đáp", width="stretch", disabled=not st.session_state.exchanges):
            st.session_state.exchanges = []
            st.session_state.pop("scroll_to", None)
            st.rerun()

    st.markdown("**Thử một câu hỏi**")
    sample = None
    for (label, example), column in zip(SAMPLE_QUESTIONS, st.columns(4)):
        with column:
            if st.button(label, help=example, width="stretch"):
                sample = example

    for exchange_index, exchange in enumerate(st.session_state.exchanges):
        render_exchange(exchange, documents, exchange_index)

    scroll_target = st.session_state.pop("scroll_to", None)
    if scroll_target:
        _scroll_to_question(scroll_target, nonce=st.session_state["scroll_nonce"])

    entered_question = st.chat_input("Nhập câu hỏi về luật giao thông", max_chars=500)
    question = sample or (entered_question or "").strip()
    if question:
        pending_id = f"q-anchor-{len(st.session_state.exchanges)}"
        next_nonce = st.session_state["scroll_nonce"] + 1
        st.html(f'<div id="{pending_id}" class="q-anchor"></div>')
        with st.chat_message("user"):
            st.text(question, wrap=True)
        _scroll_to_question(pending_id, nonce=next_nonce)
        with st.chat_message("assistant"):
            with st.spinner("Đang tìm căn cứ pháp lý…"):
                exchange = answer_question(question, api_key)
        st.session_state.exchanges.append(exchange)
        st.session_state["scroll_to"] = pending_id
        st.session_state["scroll_nonce"] = next_nonce
        st.rerun()

    # Nạp chỉ mục âm thầm sau khi giao diện chính đã hiển thị để không che màn hình hay báo TF-IDF lúc mới mở.
    startup_warnings = index_warnings()
    if startup_warnings:
        with warnings_slot:
            with st.expander("PDF cần kiểm tra"):
                for warning in startup_warnings:
                    st.text(warning, wrap=True)


if __name__ == "__main__":
    main()