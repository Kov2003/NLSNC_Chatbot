"""Đọc điều khoản từ các tài liệu PDF."""

from collections import Counter
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path
import re
from typing import Iterator
import unicodedata

from pypdf import PdfReader
from pypdf.errors import PyPdfError

ARTICLE_START = re.compile(
    r"^Điều[ \t]+(\d+[a-zđ]?)[ \t]*(?:[.:][ \t]*(.*))?$", re.IGNORECASE
)
CLAUSE_START = re.compile(
    r"^(?:Khoản[ \t]+)?(\d+[a-zđ]?)\.(?:\d+)?(?:[ \t]+(.*)|$)", re.IGNORECASE
)
POINT_START = re.compile(r"^[a-zđ]\)[ \t]*", re.IGNORECASE)
SECTION_START = re.compile(
    r"^(?:Chương|Mục|Tiểu mục|Phần)[ \t]+(?:[IVXLCDM]+|\d+)(?:[ \t]*[.:]|$)",
    re.IGNORECASE,
)
FOOTNOTE_START = re.compile(
    r"^\d+[ \t]+(?:Khoản này|Điểm này|Điều này|Cụm từ|Tên của|"
    r"Khoản \d+[a-zđ]?(?: và khoản \d+[a-zđ]?)? Điều \d+[a-zđ]? của Luật số)[ \t]+",
    re.IGNORECASE,
)
PAGE_NUMBER = re.compile(r"(?:Trang[ \t]+)?\d+(?:[ \t]*/[ \t]*\d+)?", re.IGNORECASE)
GAZETTE_HEADER = re.compile(r"^(?:\d+[ \t]+)?CÔNG BÁO[ \t]*(?:/|SỐ)", re.IGNORECASE)
GAZETTE_CONTINUED = re.compile(r"^\(Tiếp theo Công báo số [^)]+\)$", re.IGNORECASE)
GAZETTE_NEXT = re.compile(r"^\(Xem tiếp Công báo số [^)]+\)$", re.IGNORECASE)
CONSOLIDATION_OFFICE = {"VĂN PHÒNG QUỐC HỘI", "VAN PHONG QUOC HQI"}
CERTIFICATION = re.compile(r"(?:Xác thực văn bản hợp nhất|Xac thuc van ban hop nhat)[ •]*", re.IGNORECASE)


class PdfIngestError(RuntimeError):
    """Lỗi đọc hoặc nhận diện điều khoản trong tài liệu PDF."""


@dataclass
class _Article:
    number: int | str
    title: str
    page: int
    lines: list[tuple[int, str]] = field(default_factory=list)


def _number(raw: str) -> int | str:
    return int(raw) if raw.isdecimal() else raw.casefold()


def _page_lines(text: str) -> Iterator[str]:
    lines = [
        normalized
        for line in text.splitlines()
        if (normalized := " ".join(unicodedata.normalize("NFC", line).split()))
    ]
    first = 1 if lines and PAGE_NUMBER.fullmatch(lines[0]) else 0
    last = len(lines) - 1 if lines and PAGE_NUMBER.fullmatch(lines[-1]) else len(lines)
    first = next((index + 1 for index, line in enumerate(lines) if GAZETTE_CONTINUED.fullmatch(line)), first)
    if any(CERTIFICATION.fullmatch(line) for line in lines[first:last]):
        for index in range(last - 1, first - 1, -1):
            if lines[index] in CONSOLIDATION_OFFICE:
                last = index
                break
    for line in lines[first:last]:
        if FOOTNOTE_START.match(line):
            break
        if not (GAZETTE_HEADER.match(line) or GAZETTE_NEXT.fullmatch(line)):
            yield line


def _extract_articles(reader: PdfReader) -> tuple[list[_Article], bool]:
    articles: list[_Article] = []
    current: _Article | None = None
    has_text = False
    for page_number, page in enumerate(reader.pages, 1):
        text = page.extract_text() or ""
        has_text |= bool(text.strip())
        for line in _page_lines(text):
            heading = ARTICLE_START.match(line)
            if heading:
                if current is not None:
                    articles.append(current)
                current = _Article(_number(heading[1]), heading[2] or "", page_number)
            elif current is not None and SECTION_START.match(line):
                articles.append(current)
                current = None
            elif current is not None:
                current.lines.append((page_number, line))
    if current is not None:
        articles.append(current)
    return articles, has_text


def _format_text(lines: list[str]) -> str:
    groups: list[list[str]] = [[]]
    for line in lines:
        if POINT_START.match(line) and groups[-1]:
            groups.append([])
        groups[-1].append(line)
    return "\n\n".join(" ".join(group) for group in groups if group)


def _article_spans(
    article: _Article,
) -> Iterator[tuple[str, int | str | None, int, int, str]]:
    markers = [
        (offset, page, marker)
        for offset, (page, line) in enumerate(article.lines)
        if (marker := CLAUSE_START.match(line)) is not None
    ]
    if not markers:
        if article.lines:
            yield (
                article.title,
                None,
                article.page,
                article.lines[-1][0],
                _format_text([line for _, line in article.lines]),
            )
        return

    # The title can wrap onto a second line before the first numbered clause.
    title = " ".join(
        [article.title, *(line for _, line in article.lines[:markers[0][0]])]
    ).strip()
    ends = [offset for offset, _, _ in markers[1:]] + [len(article.lines)]
    for (offset, page, marker), end in zip(markers, ends):
        lines = [line for _, line in article.lines[offset + 1:end]]
        if marker[2]:
            lines.insert(0, marker[2])
        if lines:
            yield title, _number(marker[1]), page, article.lines[end - 1][0], _format_text(lines)


def parse_pdf(path: Path) -> list[dict]:
    """Đọc PDF có lớp văn bản và giữ toàn bộ các điểm trong mỗi khoản."""
    try:
        reader = PdfReader(path)
        if reader.is_encrypted and not reader.decrypt(""):
            raise PdfIngestError("PDF yêu cầu mật khẩu.")
        articles, has_text = _extract_articles(reader)
    except (OSError, PyPdfError, ValueError, KeyError, TypeError, IndexError, NotImplementedError) as error:
        raise PdfIngestError("Không đọc được tệp PDF.") from error

    if not has_text:
        raise PdfIngestError("PDF không có lớp văn bản. Hãy dùng PDF có thể chọn chữ hoặc chạy OCR.")

    namespace = sha256(path.name.casefold().encode("utf-8")).hexdigest()[:16]
    ids: Counter[str] = Counter()
    passages: list[dict] = []
    for article in articles:
        for topic, clause, first_page, last_page, text in _article_spans(article):
            base_id = f"{namespace}:{article.number}"
            if clause is not None:
                base_id += f"-{clause}"
            ids[base_id] += 1
            passage_id = base_id if ids[base_id] == 1 else f"{base_id}:{ids[base_id]}"
            passages.append(
                {
                    "id": passage_id,
                    "document": path.name,
                    "topic": topic or f"Điều {article.number}",
                    "article": article.number,
                    "clause": clause,
                    "point": None,
                    "pdf_page": first_page,
                    "pdf_end_page": last_page,
                    "pdf_path": str(path.resolve()),
                    "source_url": None,
                    "text": text,
                }
            )

    if not passages:
        raise PdfIngestError("Không tìm thấy điều khoản có nội dung trong PDF.")
    return passages

def retrieve(question: str, limit: int = 4) -> list[dict]:
    """Trả các đoạn phù hợp theo thứ tự ưu tiên, hoặc danh sách rỗng."""
    raise NotImplementedError("Thành viên 2 sẽ triển khai phần tra cứu.")
