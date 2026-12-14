"""Đọc PDF trong data/pdfs và tra cứu điều khoản bằng TF-IDF."""

from collections import Counter
from contextlib import closing
from dataclasses import dataclass, field
from functools import lru_cache
from hashlib import sha256
from math import hypot, log, sqrt
from pathlib import Path
import re
import sqlite3
from stat import S_ISREG
from struct import Struct
from threading import Lock
from typing import Iterator
import unicodedata

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from gemini_client import DEFAULT_EMBEDDING_MODEL, EMBEDDING_DIMENSIONS, GeminiError, embed_texts


PDF_DIR = Path(__file__).resolve().parent / "data" / "pdfs"
EMBEDDING_BATCH_SIZE = 32
EMBEDDING_FORMAT = f"{DEFAULT_EMBEDDING_MODEL}:{EMBEDDING_DIMENSIONS}:clause-v1"
_VECTOR_BYTES = Struct(f"<{EMBEDDING_DIMENSIONS}f")
STOP_WORDS = frozenset(
    "a ay cac can con cua da dang day de dieu duoc em gi ha hoi khi "
    "khong la lai luc minh mot nao neu nhu nhung o oi phai ra roi sao se tai "
    "thi the theo toi trong tu va vay ve vi voi xin".split()
)
CITATION = re.compile(
    r"\b(?:khoan (?P<before>\d+[a-z]?) )?dieu (?P<article>\d+[a-z]?)"
    r"(?: khoan (?P<after>\d+[a-z]?))?\b"
)
WHOLE_ARTICLE_WORDS = frozenset(
    "ban bao biet cac cho co cu cua cung day dinh doc du dung gi giup gom hay het "
    "ke khoan khong la liet luat minh nao nhu noi nguyen quy sao so tat the thong "
    "toan toi tra trich trong tung van ve vi xem xin".split()
)
WHOLE_ARTICLE_REQUEST = re.compile(r"\b(?:toan (?:bo|van)|nguyen van|tat ca cac khoan)\b")
POINT_REFERENCE = re.compile(r"\bdiem [a-z]\b")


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

class RuleDataError(RuntimeError):
    """Không có dữ liệu để tra cứu."""


@dataclass(frozen=True)
class _FileVersion:
    path: Path
    size: int
    modified_ns: int
    changed_ns: int


@dataclass(frozen=True)
class _SearchIndex:
    rules: list[dict]
    warnings: tuple[str, ...]
    idf: dict[str, float]
    vectors: list[dict[str, float]]
    filenames: tuple[str, ...]


_index_lock = Lock()
_embedding_lock = Lock()
_cached_index: tuple[tuple[_FileVersion, ...], _SearchIndex] | None = None


def _file_version(path: Path) -> _FileVersion | None:
    try:
        info = path.stat()
    except FileNotFoundError:
        return None
    if not S_ISREG(info.st_mode):
        return None
    return _FileVersion(path, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _discover_sources() -> tuple[tuple[_FileVersion, ...], list[str]]:
    warnings = []
    try:
        paths = sorted(PDF_DIR.iterdir(), key=lambda path: (path.name.casefold(), path.name))
    except FileNotFoundError:
        return (), warnings
    except OSError:
        return (), ["Không thể quét thư mục data/pdfs."]

    sources = []
    for path in paths:
        if path.suffix.casefold() != ".pdf":
            continue
        try:
            version = _file_version(path)
        except OSError:
            warnings.append(f"{path.name}: không thể truy cập tệp.")
            continue
        if version is not None:
            sources.append(version)
    return tuple(sources), warnings


@lru_cache(maxsize=64)
def _read_pdf(version: _FileVersion) -> list[dict]:
    rules = parse_pdf(version.path)
    if _file_version(version.path) != version:
        raise OSError("Tệp đã thay đổi trong khi đọc. Hãy thử lại.")
    return rules


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.casefold().replace("đ", "d"))
    text = "".join(char for char in text if not unicodedata.combining(char))
    return " ".join(re.findall(r"[a-z0-9]+", text))


def _features(text: str) -> Counter[str]:
    words = [word for word in _normalize(text).split() if word not in STOP_WORDS]
    counts = Counter(words)
    counts.update(f"{left} {right}" for left, right in zip(words, words[1:]))
    return counts


def _vector(counts: Counter[str], idf: dict[str, float]) -> dict[str, float]:
    weights = {
        term: (1 + log(count)) * idf[term]
        for term, count in counts.items()
        if term in idf
    }
    norm = sqrt(sum(weight * weight for weight in weights.values()))
    return {term: weight / norm for term, weight in weights.items()} if norm else {}


def _build_index(rules: list[dict], warnings: list[str]) -> _SearchIndex:
    counts = [_features(rule["topic"] + "\n" + rule["text"]) for rule in rules]
    frequencies = Counter(term for terms in counts for term in terms)
    idf = {
        term: 1 + log((1 + len(rules)) / (1 + frequency))
        for term, frequency in frequencies.items()
    }
    filenames = tuple(sorted({rule["document"] for rule in rules}, key=lambda name: (-len(name), name)))
    return _SearchIndex(rules, tuple(warnings), idf, [_vector(terms, idf) for terms in counts], filenames)


def _index() -> _SearchIndex:
    global _cached_index
    with _index_lock:
        sources, warnings = _discover_sources()
        if not warnings and _cached_index is not None and _cached_index[0] == sources:
            return _cached_index[1]

        rules = []
        for source in sources:
            try:
                rules.extend(_read_pdf(source))
            except PdfIngestError as error:
                warnings.append(f"{source.path.name}: {error}")
            except OSError:
                warnings.append(f"{source.path.name}: không đọc được tệp. Hãy thử lại.")

        index = _build_index(rules, warnings)
        # Retry files that were locked, incomplete or replaced on the next lookup.
        if not warnings:
            _cached_index = (sources, index)
        return index


def _require_index() -> _SearchIndex:
    index = _index()
    if not index.rules:
        message = "Chưa có PDF đọc được. Hãy thêm PDF có lớp văn bản vào data/pdfs."
        raise RuleDataError(" ".join((message, *index.warnings)))
    return index


def load_rules() -> list[dict]:
    """Trả các điều khoản đã đọc trong thư mục PDF."""
    return [rule.copy() for rule in _require_index().rules]


def index_warnings() -> tuple[str, ...]:
    """Nạp chỉ mục và trả thông báo về các tệp chưa đọc được."""
    return _index().warnings


def _source_references(text: str, filenames: tuple[str, ...]) -> tuple[str, set[str]]:
    selected = set()
    for filename in filenames:
        stem = _normalize(Path(filename).stem)
        full_name = re.escape(_normalize(filename))
        pattern = rf"\b{full_name}\b"
        if " " in stem:
            pattern += rf"|\b(?:trong|cua|tep|file|pdf) {re.escape(stem)}\b"
        text, count = re.subn(pattern, " ", text)
        if count:
            selected.add(filename)
    return " ".join(text.split()), selected


def retrieve_whole_article(question: str) -> list[dict] | None:
    """Trả toàn điều nếu xác định được một PDF chứa điều đó."""
    normalized = _normalize(question)
    if not CITATION.search(normalized):
        return None

    index = _require_index()
    normalized, selected = _source_references(normalized, index.filenames)
    citations = list(CITATION.finditer(normalized))
    if len(citations) != 1:
        return None
    citation = citations[0]
    if citation["before"] or citation["after"]:
        return None

    remainder = f"{normalized[:citation.start()]} {normalized[citation.end():]}"
    if re.search(r"\d", remainder) or POINT_REFERENCE.search(remainder):
        return None
    if not WHOLE_ARTICLE_REQUEST.search(remainder) and set(remainder.split()) - WHOLE_ARTICLE_WORDS:
        return None

    matches = [
        rule for rule in index.rules
        if _normalize(str(rule["article"])) == citation["article"]
        and (not selected or rule["document"] in selected)
    ]
    if len({rule["document"] for rule in matches}) > 1:
        return None
    return [rule.copy() for rule in matches]


def _unit_vector(values: list[float]) -> tuple[float, ...]:
    norm = hypot(*values)
    if not 0 < norm < float("inf"):
        raise GeminiError("Gemini trả embedding có độ dài không hợp lệ.")
    return tuple(value / norm for value in values)


def _cached_embeddings(
    rules: list[dict], api_key: str, notices: list[str],
) -> list[tuple[float, ...] | None]:
    # A digest identifies the actual input. Unchanged clauses can reuse their
    # vector even after a PDF is renamed, replaced or moved to another page.
    texts = [f"{rule['topic']}\n{rule['text']}" for rule in rules]
    digests = [sha256(text.encode("utf-8")).hexdigest() for text in texts]
    documents = dict(zip(digests, texts, strict=True))
    keys = list(documents)
    vectors = {}
    path = PDF_DIR.parent / ".embedding-cache.sqlite3"
    try:
        with _embedding_lock, closing(sqlite3.connect(path)) as cache:
            cache.execute("""
                CREATE TABLE IF NOT EXISTS embeddings (
                    format TEXT NOT NULL, digest TEXT NOT NULL, vector BLOB NOT NULL,
                    PRIMARY KEY (format, digest)
                )
            """)
            for offset in range(0, len(keys), 400):
                group = keys[offset:offset + 400]
                placeholders = ",".join("?" for _ in group)
                for key, blob in cache.execute(
                    f"SELECT digest, vector FROM embeddings WHERE format = ? AND digest IN ({placeholders})",
                    (EMBEDDING_FORMAT, *group),
                ):
                    if isinstance(blob, bytes) and len(blob) == _VECTOR_BYTES.size:
                        vectors[key] = _VECTOR_BYTES.unpack(blob)

            missing = [key for key in keys if key not in vectors]
            for offset in range(0, len(missing), EMBEDDING_BATCH_SIZE):
                batch = missing[offset:offset + EMBEDDING_BATCH_SIZE]
                try:
                    raw = embed_texts(
                        [documents[key] for key in batch], api_key, model=DEFAULT_EMBEDDING_MODEL,
                    )
                except GeminiError as error:
                    if not vectors:
                        raise
                    notices.append(f"Embedding đã nạp {len(vectors)}/{len(keys)} đoạn riêng biệt. {error}")
                    break
                entries = {}
                for key, values in zip(batch, raw, strict=True):
                    entries[key] = _unit_vector(values)
                with cache:
                    cache.executemany(
                        "INSERT OR REPLACE INTO embeddings(format, digest, vector) VALUES (?, ?, ?)",
                        ((EMBEDDING_FORMAT, key, _VECTOR_BYTES.pack(*vector)) for key, vector in entries.items()),
                    )
                vectors.update(entries)
    except (OSError, sqlite3.Error):
        raise GeminiError("Không mở hoặc ghi được bộ nhớ đệm embedding trong data.") from None
    return [vectors.get(key) for key in digests]


def _hybrid_results(
    question: str, index: _SearchIndex, lexical: list[dict], selected: set[str],
    limit: int, api_key: str, notices: list[str],
) -> list[dict]:
    raw = embed_texts([question], api_key, model=DEFAULT_EMBEDDING_MODEL, query=True)
    query = _unit_vector(raw[0])
    vectors = _cached_embeddings(index.rules, api_key, notices)
    ranked = []
    for rule, vector in zip(index.rules, vectors, strict=True):
        if vector is not None and (not selected or rule["document"] in selected):
            score = sum(a * b for a, b in zip(query, vector, strict=True))
            ranked.append((score, rule))
    ranked.sort(key=lambda pair: pair[0], reverse=True)

    # Fuse ranks rather than comparing cosine scores from two vector spaces.
    scores = Counter()
    by_id = {}
    for candidates in (lexical, [rule for _, rule in ranked[:limit * 2]]):
        for rank, rule in enumerate(candidates, 1):
            key = rule["id"]
            scores[key] += 1 / (60 + rank)
            by_id[key] = rule
    return [by_id[key].copy() for key, _ in scores.most_common(limit)]


def retrieve(
    question: str, limit: int = 4, *, api_key: str = "", notices: list[str] | None = None,
) -> list[dict]:
    """Tra theo số điều, TF-IDF, hoặc kết hợp TF-IDF với embedding Gemini."""
    if limit <= 0 or not question.strip():
        return []

    index = _require_index()
    normalized, selected = _source_references(_normalize(question), index.filenames)
    citations = [
        (match["article"], match["before"] or match["after"])
        for match in CITATION.finditer(normalized)
    ]
    features = _features(normalized)
    query = _vector(features, index.idf)
    ranked = []
    for rule, vector in zip(index.rules, index.vectors):
        if selected and rule["document"] not in selected:
            continue
        if citations:
            article, clause = _normalize(str(rule["article"])), _normalize(str(rule["clause"]))
            if not any(a == article and (c is None or c == clause) for a, c in citations):
                continue
        elif len(query.keys() & vector.keys()) < min(2, len(features) or 1):
            continue
        score = sum(weight * vector.get(term, 0.0) for term, weight in query.items())
        ranked.append((score, rule))

    ranked.sort(key=lambda pair: pair[0], reverse=True)
    if api_key and not citations:
        lexical = [rule for _, rule in ranked[:limit * 2]]
        return _hybrid_results(
            question.strip(), index, lexical, selected, limit, api_key,
            notices if notices is not None else [],
        )
    return [rule.copy() for _, rule in ranked[:limit]]
