# # from collections import Counter
# # from dataclasses import dataclass, field
# # from functools import lru_cache
# # from hashlib import sha256
# # from http.client import HTTPException
# # import json
# # from math import log, sqrt
# # from operator import mul
# # import os
# # from pathlib import Path
# # import re
# # from stat import S_ISREG
# # from threading import Lock
# # import time
# # from typing import Iterator
# # import unicodedata
# # from urllib.error import HTTPError
# # from urllib.request import Request, urlopen

# # from pypdf import PdfReader
# # from pypdf.errors import PyPdfError

# # PDF_DIR = Path(__file__).resolve().parent / "data" / "pdfs"
# # EMBEDDING_API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
# # DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
# # EMBEDDING_DIM = 768
# # EMBEDDING_BATCH_SIZE = 100
# # EMBEDDING_TEXT_LIMIT = 6000
# # MIN_EMBEDDING_SCORE = 0.55
# # HYBRID_EMBEDDING_WEIGHT = 0.55
# # STOP_WORDS = frozenset(
# #     "a ay cac can con cua da dang day de dieu duoc em gi ha hoi khi "
# #     "khong la lai luc minh mot nao neu nhu nhung o oi phai ra roi sao se tai "
# #     "thi the theo toi trong tu va vay ve vi voi xin".split()
# # )
# # CITATION = re.compile(
# #     r"\b(?:khoan (?P<before>\d+[a-z]?) )?dieu (?P<article>\d+[a-z]?)"
# #     r"(?: khoan (?P<after>\d+[a-z]?))?\b"
# # )
# # WHOLE_ARTICLE_WORDS = frozenset(
# #     "ban bao biet cac cho co cu cua cung day dinh doc du dung gi giup gom hay het "
# #     "ke khoan khong la liet luat minh nao nhu noi nguyen quy sao so tat the thong "
# #     "toan toi tra trich trong tung van ve vi xem xin".split()
# # )
# # WHOLE_ARTICLE_REQUEST = re.compile(r"\b(?:toan (?:bo|van)|nguyen van|tat ca cac khoan)\b")
# # POINT_REFERENCE = re.compile(r"\bdiem [a-z]\b")
# # PDF_CACHE_VERSION = 2
# # SYNONYM_PHRASES: tuple[tuple[str, tuple[str, ...]], ...] = (
# #     ("dau xe", ("do xe",)),
# #     ("do xe", ("dau xe",)),
# #     ("non bao hiem", ("mu bao hiem",)),
# #     ("mu bao hiem", ("non bao hiem",)),
# #     ("queo trai", ("re trai",)),
# #     ("queo phai", ("re phai",)),
# #     ("re trai", ("queo trai",)),
# #     ("re phai", ("queo phai",)),
# #     ("xe may", ("xe mo to", "xe gan may")),
# #     ("hinh gi", ("hinh dang", "mau sac")),
# # )


# # ARTICLE_START = re.compile(
# #     r"^Điều[ \t]+(\d+[a-zđ]?)[ \t]*(?:[.:][ \t]*(.*))?$", re.IGNORECASE
# # )
# # APPENDIX_START = re.compile(r"^Phụ[ \t]+lục[ \t]+([A-ZĐ])$", re.IGNORECASE)
# # CLAUSE_START = re.compile(
# #     r"^(?:Khoản[ \t]+)?(\d+[a-zđ]?)(?:\.(\d+)\.(?=[ \t]|$)|\.(?:\d+)?(?=[ \t]|$))(?:[ \t]+(.*)|$)",
# #     re.IGNORECASE,
# # )
# # POINT_START = re.compile(r"^[a-zđ]\)[ \t]*", re.IGNORECASE)
# # SECTION_START = re.compile(
# #     r"^(?:Chương|Mục|Tiểu mục|Phần)[ \t]+(?:[IVXLCDM]+|\d+)(?:[ \t]*[.:]|$)",
# #     re.IGNORECASE,
# # )
# # FOOTNOTE_START = re.compile(
# #     r"^\d+[ \t]+(?:Khoản này|Điểm này|Điều này|Cụm từ|Tên của|"
# #     r"Khoản \d+[a-zđ]?(?: và khoản \d+[a-zđ]?)? Điều \d+[a-zđ]? của Luật số)[ \t]+",
# #     re.IGNORECASE,
# # )
# # PAGE_NUMBER = re.compile(r"(?:Trang[ \t]+)?\d+(?:[ \t]*/[ \t]*\d+)?", re.IGNORECASE)
# # GAZETTE_HEADER = re.compile(r"^(?:\d+[ \t]+)?CÔNG BÁO[ \t]*(?:/|SỐ)", re.IGNORECASE)
# # GAZETTE_CONTINUED = re.compile(r"^\(Tiếp theo Công báo số [^)]+\)$", re.IGNORECASE)
# # GAZETTE_NEXT = re.compile(r"^\(Xem tiếp Công báo số [^)]+\)$", re.IGNORECASE)
# # CONSOLIDATION_OFFICE = {"VĂN PHÒNG QUỐC HỘI", "VAN PHONG QUOC HQI"}
# # CERTIFICATION = re.compile(r"(?:Xác thực văn bản hợp nhất|Xac thuc van ban hop nhat)[ •]*", re.IGNORECASE)


# # class PdfIngestError(RuntimeError):
# #     """Lỗi đọc hoặc nhận diện điều khoản trong tài liệu PDF."""


# # @dataclass
# # class _Article:
# #     number: int | str
# #     title: str
# #     page: int
# #     lines: list[tuple[int, str]] = field(default_factory=list)


# # def _number(raw: str) -> int | str:
# #     return int(raw) if raw.isdecimal() else raw.casefold()


# # def _page_lines(text: str) -> Iterator[str]:
# #     lines = [
# #         normalized
# #         for line in text.splitlines()
# #         if (normalized := " ".join(unicodedata.normalize("NFC", line.replace("\x00", " ")).split()))
# #     ]
# #     first = 1 if lines and PAGE_NUMBER.fullmatch(lines[0]) else 0
# #     last = len(lines) - 1 if lines and PAGE_NUMBER.fullmatch(lines[-1]) else len(lines)
# #     first = next((index + 1 for index, line in enumerate(lines) if GAZETTE_CONTINUED.fullmatch(line)), first)
# #     if any(CERTIFICATION.fullmatch(line) for line in lines[first:last]):
# #         for index in range(last - 1, first - 1, -1):
# #             if lines[index] in CONSOLIDATION_OFFICE:
# #                 last = index
# #                 break
# #     for line in lines[first:last]:
# #         if FOOTNOTE_START.match(line):
# #             break
# #         if not (GAZETTE_HEADER.match(line) or GAZETTE_NEXT.fullmatch(line)):
# #             yield line


# # def _extract_articles(reader: PdfReader) -> tuple[list[_Article], bool]:
# #     articles: list[_Article] = []
# #     current: _Article | None = None
# #     has_text = False
# #     for page_number, page in enumerate(reader.pages, 1):
# #         try:
# #             text = page.extract_text() or ""
# #         except PyPdfError:
# #             continue
# #         has_text |= bool(text.strip())
# #         for line in _page_lines(text):
# #             heading = ARTICLE_START.match(line)
# #             appendix = None if heading else APPENDIX_START.match(line)
# #             if heading:
# #                 if current is not None:
# #                     articles.append(current)
# #                 current = _Article(_number(heading[1]), heading[2] or "", page_number)
# #             elif appendix:
# #                 if current is not None:
# #                     articles.append(current)
# #                 current = _Article(f"Phụ lục {appendix[1].upper()}", "", page_number)
# #             elif current is not None and SECTION_START.match(line):
# #                 articles.append(current)
# #                 current = None
# #             elif current is not None:
# #                 current.lines.append((page_number, line))
# #     if current is not None:
# #         articles.append(current)
# #     return articles, has_text


# # def _format_text(lines: list[str]) -> str:
# #     groups: list[list[str]] = [[]]
# #     for line in lines:
# #         if POINT_START.match(line) and groups[-1]:
# #             groups.append([])
# #         groups[-1].append(line)
# #     return "\n\n".join(" ".join(group) for group in groups if group)


# # def _article_spans(
# #     article: _Article,
# # ) -> Iterator[tuple[str, int | str | None, int, int, str]]:
# #     is_appendix = isinstance(article.number, str) and article.number.startswith("Phụ lục ")
# #     if is_appendix:
# #         letter = re.escape(article.number.removeprefix("Phụ lục "))
# #         item_pattern = re.compile(rf"^({letter}(?:\.\d+(?:\.\d+)?|\d+(?:\.\d+)?))\.?[ \t]+(.*)$")
# #         markers = [
# #             (offset, page, marker)
# #             for offset, (page, line) in enumerate(article.lines)
# #             if (marker := item_pattern.match(line)) is not None
# #             and not (marker[2] and marker[2][0].islower())
# #         ]
# #     else:
# #         markers = [
# #             (offset, page, marker)
# #             for offset, (page, line) in enumerate(article.lines)
# #             if (marker := CLAUSE_START.match(line)) is not None
# #         ]
# #     if not markers:
# #         if article.lines:
# #             yield (
# #                 article.title,
# #                 None,
# #                 article.page,
# #                 article.lines[-1][0],
# #                 _format_text([line for _, line in article.lines]),
# #             )
# #         return

# #     # The title can wrap onto a second line before the first numbered clause.
# #     title = " ".join(
# #         [article.title, *(line for _, line in article.lines[:markers[0][0]])]
# #     ).strip()
# #     ends = [offset for offset, _, _ in markers[1:]] + [len(article.lines)]
# #     for (offset, page, marker), end in zip(markers, ends):
# #         lines = [line for _, line in article.lines[offset + 1:end]]
# #         if is_appendix:
# #             if marker[2]:
# #                 lines.insert(0, marker[2])
# #             clause: int | str = marker[1]
# #         else:
# #             if marker[3]:
# #                 lines.insert(0, marker[3])
# #             if marker[2] is not None:
# #                 clause = (
# #                     _number(marker[2])
# #                     if marker[1].casefold() == str(article.number).casefold()
# #                     else f"{marker[1].casefold()}.{marker[2]}"
# #                 )
# #             else:
# #                 clause = _number(marker[1])
# #         if lines:
# #             yield title, clause, page, article.lines[end - 1][0], _format_text(lines)


# # def parse_pdf(path: Path) -> list[dict]:
# #     """Đọc PDF có lớp văn bản và giữ toàn bộ các điểm trong mỗi khoản."""
# #     try:
# #         reader = PdfReader(path)
# #         if reader.is_encrypted and not reader.decrypt(""):
# #             raise PdfIngestError("PDF yêu cầu mật khẩu.")
# #         articles, has_text = _extract_articles(reader)
# #     except (OSError, PyPdfError, ValueError, KeyError, TypeError, IndexError, NotImplementedError) as error:
# #         raise PdfIngestError("Không đọc được tệp PDF.") from error

# #     if not has_text:
# #         raise PdfIngestError("PDF không có lớp văn bản. Hãy dùng PDF có thể chọn chữ hoặc chạy OCR.")

# #     namespace = sha256(path.name.casefold().encode("utf-8")).hexdigest()[:16]
# #     ids: Counter[str] = Counter()
# #     passages: list[dict] = []
# #     for article in articles:
# #         for topic, clause, first_page, last_page, text in _article_spans(article):
# #             base_id = f"{namespace}:{article.number}"
# #             if clause is not None:
# #                 base_id += f"-{clause}"
# #             ids[base_id] += 1
# #             passage_id = base_id if ids[base_id] == 1 else f"{base_id}:{ids[base_id]}"
# #             passages.append(
# #                 {
# #                     "id": passage_id,
# #                     "document": path.name,
# #                     "topic": topic or (
# #                         str(article.number)
# #                         if str(article.number).startswith("Phụ lục ")
# #                         else f"Điều {article.number}"
# #                     ),
# #                     "article": article.number,
# #                     "clause": clause,
# #                     "point": None,
# #                     "pdf_page": first_page,
# #                     "pdf_end_page": last_page,
# #                     "pdf_path": str(path.resolve()),
# #                     "source_url": None,
# #                     "text": text,
# #                 }
# #             )

# #     if not passages:
# #         raise PdfIngestError("Không tìm thấy điều khoản có nội dung trong PDF.")
# #     return passages

# # class RuleDataError(RuntimeError):
# #     """Không có dữ liệu để tra cứu."""


# # class EmbeddingError(RuntimeError):
# #     """Lỗi khi tạo vector embedding từ Gemini API."""


# # class EmbeddingRateLimitError(EmbeddingError):
# #     """Vượt hạn mức tốc độ tạo embedding của Gemini API."""

# #     def __init__(self, message: str, retry_after: float = 62.0) -> None:
# #         super().__init__(message)
# #         self.retry_after = retry_after


# # @dataclass(frozen=True)
# # class _FileVersion:
# #     path: Path
# #     size: int
# #     modified_ns: int
# #     changed_ns: int


# # @dataclass(frozen=True)
# # class _SearchIndex:
# #     rules: list[dict]
# #     warnings: tuple[str, ...]
# #     idf: dict[str, float]
# #     vectors: list[dict[str, float]]
# #     filenames: tuple[str, ...]
# #     embeddings: tuple[tuple[float, ...], ...] | None = None
# #     embedding_model: str | None = None


# # _index_lock = Lock()
# # _cached_index: tuple[tuple[_FileVersion, ...], str, _SearchIndex] | None = None


# # def _file_version(path: Path) -> _FileVersion | None:
# #     try:
# #         info = path.stat()
# #     except FileNotFoundError:
# #         return None
# #     if not S_ISREG(info.st_mode):
# #         return None
# #     return _FileVersion(path, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


# # def _discover_sources() -> tuple[tuple[_FileVersion, ...], list[str]]:
# #     warnings = []
# #     try:
# #         paths = sorted(PDF_DIR.iterdir(), key=lambda path: (path.name.casefold(), path.name))
# #     except FileNotFoundError:
# #         return (), warnings
# #     except OSError:
# #         return (), ["Không thể quét thư mục data/pdfs."]

# #     sources = []
# #     for path in paths:
# #         if path.suffix.casefold() != ".pdf":
# #             continue
# #         try:
# #             version = _file_version(path)
# #         except OSError:
# #             warnings.append(f"{path.name}: không thể truy cập tệp.")
# #             continue
# #         if version is not None:
# #             sources.append(version)
# #     return tuple(sources), warnings


# # @lru_cache(maxsize=64)
# # def _read_pdf(version: _FileVersion) -> list[dict]:
# #     rules = parse_pdf(version.path)
# #     if _file_version(version.path) != version:
# #         raise OSError("Tệp đã thay đổi trong khi đọc. Hãy thử lại.")
# #     return rules


# # def _normalize(text: str) -> str:
# #     text = unicodedata.normalize("NFKD", text.casefold().replace("đ", "d"))
# #     text = "".join(char for char in text if not unicodedata.combining(char))
# #     return " ".join(re.findall(r"[a-z0-9]+", text))


# # def _features(text: str) -> Counter[str]:
# #     normalized = _normalize(text)
# #     words = [word for word in normalized.split() if word not in STOP_WORDS]
# #     counts = Counter(words)
# #     counts.update(f"{left} {right}" for left, right in zip(words, words[1:]))
# #     padded = f" {normalized} "
# #     for phrase, aliases in SYNONYM_PHRASES:
# #         if f" {phrase} " in padded:
# #             for alias in aliases:
# #                 alias_words = [word for word in alias.split() if word not in STOP_WORDS]
# #                 counts.update(alias_words)
# #                 counts.update(f"{left} {right}" for left, right in zip(alias_words, alias_words[1:]))
# #     return counts


# # def _vector(counts: Counter[str], idf: dict[str, float]) -> dict[str, float]:
# #     weights = {
# #         term: (1 + log(count)) * idf[term]
# #         for term, count in counts.items()
# #         if term in idf
# #     }
# #     norm = sqrt(sum(weight * weight for weight in weights.values()))
# #     return {term: weight / norm for term, weight in weights.items()} if norm else {}


# # def _l2_normalize(values: list[float] | tuple[float, ...]) -> tuple[float, ...]:
# #     norm = sqrt(sum(value * value for value in values))
# #     if not norm:
# #         return ()
# #     return tuple(value / norm for value in values)


# # def _dot(left: tuple[float, ...], right: tuple[float, ...]) -> float:
# #     if len(left) != len(right):
# #         return 0.0
# #     return sum(map(mul, left, right))


# # def _embedding_config() -> tuple[str, str] | None:
# #     api_key = os.getenv("GEMINI_API_KEY", "").strip()
# #     if not api_key:
# #         return None
# #     model_id = os.getenv("GEMINI_EMBEDDING_MODEL", "").strip() or DEFAULT_EMBEDDING_MODEL
# #     model_id = model_id.removeprefix("models/")
# #     if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model_id):
# #         return None
# #     return api_key, model_id


# # def _embedding_signature(config: tuple[str, str] | None) -> str:
# #     if config is None:
# #         return ""
# #     api_key, model_id = config
# #     key_hash = sha256(api_key.encode("utf-8")).hexdigest()[:12]
# #     return f"{key_hash}:{model_id}:{EMBEDDING_DIM}"


# # def _embedding_cache_path() -> Path:
# #     return PDF_DIR.parent / ".embedding_cache.json"


# # def _pdf_cache_path() -> Path:
# #     return PDF_DIR.parent / ".pdf_cache.json"


# # def _load_pdf_cache(cache_path: Path) -> dict[str, dict]:
# #     try:
# #         data = json.loads(cache_path.read_text(encoding="utf-8"))
# #     except (OSError, UnicodeError, json.JSONDecodeError):
# #         return {}
# #     if not isinstance(data, dict) or data.get("version") != PDF_CACHE_VERSION or not isinstance(data.get("files"), dict):
# #         return {}
# #     return {
# #         key: entry
# #         for key, entry in data["files"].items()
# #         if isinstance(key, str) and isinstance(entry, dict) and isinstance(entry.get("rules"), list)
# #     }


# # def _save_pdf_cache(cache_path: Path, entries: dict[str, dict]) -> None:
# #     payload = {"version": PDF_CACHE_VERSION, "files": entries}
# #     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
# #     try:
# #         cache_path.parent.mkdir(parents=True, exist_ok=True)
# #         temp_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
# #         temp_path.replace(cache_path)
# #     except OSError:
# #         try:
# #             temp_path.unlink(missing_ok=True)
# #         except OSError:
# #             pass


# # def _passage_embed_text(rule: dict) -> str:
# #     return f"{rule['topic']}\n{rule['text']}"[:EMBEDDING_TEXT_LIMIT]


# # def _text_hash(text: str) -> str:
# #     return sha256(text.encode("utf-8")).hexdigest()


# # def _load_embedding_cache(cache_path: Path, model_id: str) -> dict[str, tuple[float, ...]]:
# #     try:
# #         data = json.loads(cache_path.read_text(encoding="utf-8"))
# #     except (OSError, UnicodeError, json.JSONDecodeError):
# #         return {}
# #     if (
# #         not isinstance(data, dict)
# #         or data.get("version") != 1
# #         or data.get("model") != model_id
# #         or data.get("dim") != EMBEDDING_DIM
# #         or not isinstance(data.get("vectors"), dict)
# #     ):
# #         return {}
# #     cached: dict[str, tuple[float, ...]] = {}
# #     for key, values in data["vectors"].items():
# #         if isinstance(key, str) and isinstance(values, list) and len(values) == EMBEDDING_DIM:
# #             try:
# #                 normalized = _l2_normalize([float(value) for value in values])
# #             except (TypeError, ValueError):
# #                 continue
# #             if normalized:
# #                 cached[key] = normalized
# #     return cached


# # def _save_embedding_cache(
# #     cache_path: Path, model_id: str, vectors: dict[str, tuple[float, ...]]
# # ) -> None:
# #     payload = {
# #         "version": 1,
# #         "model": model_id,
# #         "dim": EMBEDDING_DIM,
# #         "vectors": {
# #             key: [round(value, 6) for value in vector]
# #             for key, vector in vectors.items()
# #         },
# #     }
# #     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
# #     try:
# #         cache_path.parent.mkdir(parents=True, exist_ok=True)
# #         temp_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
# #         temp_path.replace(cache_path)
# #     except OSError:
# #         try:
# #             temp_path.unlink(missing_ok=True)
# #         except OSError:
# #             pass


# # def _batch_embed_texts(
# #     texts: list[str], task_type: str, api_key: str, model_id: str
# # ) -> list[tuple[float, ...]]:
# #     vectors: list[tuple[float, ...]] = []
# #     for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
# #         batch = texts[start:start + EMBEDDING_BATCH_SIZE]
# #         payload = {
# #             "requests": [
# #                 {
# #                     "model": f"models/{model_id}",
# #                     "content": {"parts": [{"text": text[:EMBEDDING_TEXT_LIMIT]}]},
# #                     "taskType": task_type,
# #                     "outputDimensionality": EMBEDDING_DIM,
# #                 }
# #                 for text in batch
# #             ]
# #         }
# #         request = Request(
# #             f"{EMBEDDING_API_ROOT}/{model_id}:batchEmbedContents",
# #             data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
# #             headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
# #             method="POST",
# #         )
# #         try:
# #             with urlopen(request, timeout=30) as response:
# #                 response_data = json.load(response)
# #         except HTTPError as error:
# #             retry_after = 62.0
# #             body_text = ""
# #             if getattr(error, "fp", None) is not None:
# #                 try:
# #                     body_text = error.read().decode("utf-8", "ignore")
# #                 except OSError:
# #                     body_text = ""
# #                 error.close()
# #             if error.code == 429:
# #                 match = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', body_text)
# #                 if match:
# #                     retry_after = max(5.0, float(match.group(1)) + 2.0)
# #                 raise EmbeddingRateLimitError(
# #                     "Đã chạm hạn mức tạo embedding.", retry_after=retry_after
# #                 ) from None
# #             raise EmbeddingError(f"Lỗi HTTP {error.code} khi tạo embedding.") from None
# #         except (HTTPException, OSError, UnicodeError, json.JSONDecodeError):
# #             raise EmbeddingError("Không thể kết nối dịch vụ embedding.") from None

# #         embeddings = response_data.get("embeddings") if isinstance(response_data, dict) else None
# #         if not isinstance(embeddings, list) or len(embeddings) != len(batch):
# #             raise EmbeddingError("Phản hồi embedding không khớp số lượng đoạn.")
# #         for item in embeddings:
# #             values = item.get("values") if isinstance(item, dict) else None
# #             if not isinstance(values, list) or not values:
# #                 raise EmbeddingError("Vector embedding không hợp lệ.")
# #             try:
# #                 normalized = _l2_normalize([float(value) for value in values])
# #             except (TypeError, ValueError):
# #                 raise EmbeddingError("Vector embedding chứa giá trị không hợp lệ.") from None
# #             if not normalized:
# #                 raise EmbeddingError("Vector embedding có độ dài bằng 0.")
# #             vectors.append(normalized)
# #     return vectors


# # def _build_embeddings(
# #     rules: list[dict],
# #     config: tuple[str, str] | None,
# #     wait_on_rate_limit: bool = False,
# # ) -> tuple[tuple[tuple[float, ...], ...] | None, str | None]:
# #     if not rules or config is None:
# #         return None, None
# #     api_key, model_id = config
# #     cache_path = _embedding_cache_path()
# #     cached = _load_embedding_cache(cache_path, model_id)

# #     passage_hashes: list[str] = []
# #     missing_texts: dict[str, str] = {}
# #     for rule in rules:
# #         text = _passage_embed_text(rule)
# #         digest = _text_hash(text)
# #         passage_hashes.append(digest)
# #         if digest not in cached and digest not in missing_texts:
# #             missing_texts[digest] = text

# #     missing_items = list(missing_texts.items())
# #     index = 0
# #     while index < len(missing_items):
# #         batch = missing_items[index:index + EMBEDDING_BATCH_SIZE]
# #         try:
# #             new_vectors = _batch_embed_texts(
# #                 [text for _, text in batch], "RETRIEVAL_DOCUMENT", api_key, model_id
# #             )
# #         except EmbeddingRateLimitError as error:
# #             if not wait_on_rate_limit:
# #                 return None, None
# #             time.sleep(error.retry_after)
# #             continue
# #         except EmbeddingError:
# #             return None, None
# #         for (digest, _), vector in zip(batch, new_vectors):
# #             cached[digest] = vector
# #         _save_embedding_cache(cache_path, model_id, cached)
# #         index += len(batch)

# #     return tuple(cached[digest] for digest in passage_hashes), model_id


# # def _embed_query(text: str, config: tuple[str, str] | None, expected_dim: int) -> tuple[float, ...] | None:
# #     if config is None:
# #         return None
# #     api_key, model_id = config
# #     try:
# #         vectors = _batch_embed_texts([text], "RETRIEVAL_QUERY", api_key, model_id)
# #     except EmbeddingError:
# #         return None
# #     vector = vectors[0]
# #     return vector if len(vector) == expected_dim else None


# # def _build_index(
# #     rules: list[dict], warnings: list[str], embedding_config: tuple[str, str] | None = None
# # ) -> _SearchIndex:
# #     counts = [_features(rule["topic"] + "\n" + rule["text"]) for rule in rules]
# #     frequencies = Counter(term for terms in counts for term in terms)
# #     idf = {
# #         term: 1 + log((1 + len(rules)) / (1 + frequency))
# #         for term, frequency in frequencies.items()
# #     }
# #     filenames = tuple(sorted({rule["document"] for rule in rules}, key=lambda name: (-len(name), name)))
# #     embeddings, embedding_model = _build_embeddings(rules, embedding_config)
# #     return _SearchIndex(
# #         rules,
# #         tuple(warnings),
# #         idf,
# #         [_vector(terms, idf) for terms in counts],
# #         filenames,
# #         embeddings,
# #         embedding_model,
# #     )


# # def _index() -> _SearchIndex:
# #     global _cached_index
# #     with _index_lock:
# #         sources, warnings = _discover_sources()
# #         embedding_config = _embedding_config()
# #         signature = _embedding_signature(embedding_config)
# #         if (
# #             not warnings
# #             and _cached_index is not None
# #             and _cached_index[0] == sources
# #             and _cached_index[1] == signature
# #         ):
# #             return _cached_index[2]

# #         pdf_cache_path = _pdf_cache_path()
# #         pdf_cache = _load_pdf_cache(pdf_cache_path) if sources else {}
# #         updated_pdf_cache: dict[str, dict] = {}
# #         pdf_cache_dirty = False

# #         rules = []
# #         for source in sources:
# #             cache_key = str(source.path.resolve())
# #             cached_entry = pdf_cache.get(cache_key)
# #             if (
# #                 cached_entry is not None
# #                 and cached_entry.get("size") == source.size
# #                 and cached_entry.get("modified_ns") == source.modified_ns
# #                 and cached_entry.get("changed_ns") == source.changed_ns
# #             ):
# #                 cached_rules = cached_entry["rules"]
# #                 rules.extend(cached_rules)
# #                 updated_pdf_cache[cache_key] = cached_entry
# #                 continue
# #             try:
# #                 parsed_rules = _read_pdf(source)
# #                 rules.extend(parsed_rules)
# #                 updated_pdf_cache[cache_key] = {
# #                     "size": source.size,
# #                     "modified_ns": source.modified_ns,
# #                     "changed_ns": source.changed_ns,
# #                     "rules": parsed_rules,
# #                 }
# #                 pdf_cache_dirty = True
# #             except PdfIngestError as error:
# #                 warnings.append(f"{source.path.name}: {error}")
# #             except OSError:
# #                 warnings.append(f"{source.path.name}: không đọc được tệp. Hãy thử lại.")

# #         if sources and (pdf_cache_dirty or set(updated_pdf_cache) != set(pdf_cache)):
# #             _save_pdf_cache(pdf_cache_path, updated_pdf_cache)

# #         index = _build_index(rules, warnings, embedding_config)
# #         # Retry files that were locked, incomplete or replaced on the next lookup.
# #         if not warnings:
# #             _cached_index = (sources, signature, index)
# #         return index


# # def _require_index() -> _SearchIndex:
# #     index = _index()
# #     if not index.rules:
# #         message = "Chưa có PDF đọc được. Hãy thêm PDF có lớp văn bản vào data/pdfs."
# #         raise RuleDataError(" ".join((message, *index.warnings)))
# #     return index


# # def load_rules() -> list[dict]:
# #     """Trả các điều khoản đã đọc trong thư mục PDF."""
# #     return [rule.copy() for rule in _require_index().rules]


# # def index_warnings() -> tuple[str, ...]:
# #     """Nạp chỉ mục và trả thông báo về các tệp chưa đọc được."""
# #     return _index().warnings


# # def retrieval_mode() -> str:
# #     """Trả về chế độ tra cứu hiện tại ('hybrid' hoặc 'tfidf')."""
# #     index = _index()
# #     return "hybrid" if index.embeddings is not None else "tfidf"


# # def _source_references(text: str, filenames: tuple[str, ...]) -> tuple[str, set[str]]:
# #     selected = set()
# #     for filename in filenames:
# #         stem = _normalize(Path(filename).stem)
# #         full_name = re.escape(_normalize(filename))
# #         pattern = rf"\b{full_name}\b"
# #         if " " in stem:
# #             pattern += rf"|\b(?:trong|cua|tep|file|pdf) {re.escape(stem)}\b"
# #         text, count = re.subn(pattern, " ", text)
# #         if count:
# #             selected.add(filename)
# #     return " ".join(text.split()), selected


# # def retrieve_whole_article(question: str) -> list[dict] | None:
# #     """Trả toàn điều nếu xác định được một PDF chứa điều đó."""
# #     normalized = _normalize(question)
# #     if not CITATION.search(normalized):
# #         return None

# #     index = _require_index()
# #     normalized, selected = _source_references(normalized, index.filenames)
# #     citations = list(CITATION.finditer(normalized))
# #     if len(citations) != 1:
# #         return None
# #     citation = citations[0]
# #     if citation["before"] or citation["after"]:
# #         return None

# #     remainder = f"{normalized[:citation.start()]} {normalized[citation.end():]}"
# #     if re.search(r"\d", remainder) or POINT_REFERENCE.search(remainder):
# #         return None
# #     if not WHOLE_ARTICLE_REQUEST.search(remainder) and set(remainder.split()) - WHOLE_ARTICLE_WORDS:
# #         return None

# #     matches = [
# #         rule for rule in index.rules
# #         if _normalize(str(rule["article"])) == citation["article"]
# #         and (not selected or rule["document"] in selected)
# #     ]
# #     if len({rule["document"] for rule in matches}) > 1:
# #         return None
# #     return [rule.copy() for rule in matches]


# # def retrieve(question: str, limit: int = 4) -> list[dict]:
# #     """Xếp hạng các đoạn PDF theo kết hợp TF-IDF và embedding (hybrid)."""
# #     if limit <= 0 or not question.strip():
# #         return []

# #     index = _require_index()
# #     normalized, selected = _source_references(_normalize(question), index.filenames)
# #     citations = [
# #         (match["article"], match["before"] or match["after"])
# #         for match in CITATION.finditer(normalized)
# #     ]
# #     features = _features(normalized)
# #     query_tfidf = _vector(features, index.idf)

# #     query_embedding: tuple[float, ...] | None = None
# #     if index.embeddings:
# #         query_embedding = _embed_query(
# #             question.strip(), _embedding_config(), len(index.embeddings[0])
# #         )

# #     use_hybrid = index.embeddings is not None and query_embedding is not None
# #     candidates: list[tuple[float, float, dict]] = []
# #     for idx, (rule, tfidf_vector) in enumerate(zip(index.rules, index.vectors)):
# #         if selected and rule["document"] not in selected:
# #             continue
# #         if citations:
# #             article, clause = _normalize(str(rule["article"])), _normalize(str(rule["clause"]))
# #             if not any(a == article and (c is None or c == clause) for a, c in citations):
# #                 continue

# #         overlap = len(query_tfidf.keys() & tfidf_vector.keys())
# #         has_lexical_match = overlap >= min(2, len(features) or 1)
# #         tfidf_score = sum(
# #             weight * tfidf_vector.get(term, 0.0) for term, weight in query_tfidf.items()
# #         )
# #         emb_score = max(0.0, _dot(query_embedding, index.embeddings[idx])) if use_hybrid else 0.0

# #         if not citations:
# #             if use_hybrid:
# #                 if not has_lexical_match and emb_score < MIN_EMBEDDING_SCORE:
# #                     continue
# #             elif not has_lexical_match:
# #                 continue

# #         candidates.append((tfidf_score, emb_score, rule))

# #     if not candidates:
# #         return []

# #     if not use_hybrid:
# #         ranked = [(tfidf_score, rule) for tfidf_score, _, rule in candidates]
# #     else:
# #         max_tfidf = max(tfidf_score for tfidf_score, _, _ in candidates)
# #         ranked = [
# #             (
# #                 (1.0 - HYBRID_EMBEDDING_WEIGHT) * (tfidf_score / max_tfidf if max_tfidf > 0 else 0.0)
# #                 + HYBRID_EMBEDDING_WEIGHT * emb_score,
# #                 rule,
# #             )
# #             for tfidf_score, emb_score, rule in candidates
# #         ]

# #     ranked.sort(key=lambda pair: pair[0], reverse=True)
# #     return [rule.copy() for _, rule in ranked[:limit]]


# # def warm_embedding_cache(wait_on_rate_limit: bool = True) -> bool:
# #     """Tạo trước toàn bộ cache embedding (chờ giữa các đợt nếu gặp giới hạn Free Tier)."""
# #     global _cached_index
# #     rules = load_rules()
# #     config = _embedding_config()
# #     embeddings, _ = _build_embeddings(rules, config, wait_on_rate_limit=wait_on_rate_limit)
# #     if embeddings is not None:
# #         with _index_lock:
# #             _cached_index = None
# #         return True
# #     return False


# # if __name__ == "__main__":
# #     from dotenv import load_dotenv

# #     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
# #     print("Đang tạo cache embedding cho toàn bộ PDF (có thể mất vài phút nếu dùng Free Tier)…")
# #     ok = warm_embedding_cache(wait_on_rate_limit=True)
# #     print("Hoàn tất Hybrid Embedding!" if ok else "Chưa tạo được embedding (kiểm tra GEMINI_API_KEY hoặc kết nối).")

# # from collections import Counter
# # from dataclasses import dataclass, field
# # from functools import lru_cache
# # from hashlib import sha256
# # from http.client import HTTPException
# # import json
# # from math import log, sqrt
# # from operator import mul
# # import os
# # from pathlib import Path
# # import re
# # from stat import S_ISREG
# # from threading import Lock
# # import time
# # from typing import Iterator
# # import unicodedata
# # from urllib.error import HTTPError
# # from urllib.request import Request, urlopen

# # from pypdf import PdfReader
# # from pypdf.errors import PyPdfError

# # PDF_DIR = Path(__file__).resolve().parent / "data" / "pdfs"
# # EMBEDDING_API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
# # DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
# # EMBEDDING_DIM = 768
# # EMBEDDING_BATCH_SIZE = 100
# # EMBEDDING_TEXT_LIMIT = 6000
# # MIN_EMBEDDING_SCORE = 0.55
# # HYBRID_EMBEDDING_WEIGHT = 0.55
# # STOP_WORDS = frozenset(
# #     "a ay cac can con cua da dang day de dieu duoc em gi ha hoi khi "
# #     "khong la lai luc minh mot nao neu nhu nhung o oi phai ra roi sao se tai "
# #     "thi the theo toi trong tu va vay ve vi voi xin".split()
# # )
# # CITATION = re.compile(
# #     r"\b(?:khoan (?P<before>\d+[a-z]?) )?dieu (?P<article>\d+[a-z]?)"
# #     r"(?: khoan (?P<after>\d+[a-z]?))?\b"
# # )
# # WHOLE_ARTICLE_WORDS = frozenset(
# #     "ban bao biet cac cho co cu cua cung day dinh doc du dung gi giup gom hay het "
# #     "ke khoan khong la liet luat minh nao nhu noi nguyen quy sao so tat the thong "
# #     "toan toi tra trich trong tung van ve vi xem xin".split()
# # )
# # WHOLE_ARTICLE_REQUEST = re.compile(r"\b(?:toan (?:bo|van)|nguyen van|tat ca cac khoan)\b")
# # POINT_REFERENCE = re.compile(r"\bdiem [a-z]\b")
# # PDF_CACHE_VERSION = 2
# # SYNONYM_PHRASES: tuple[tuple[str, tuple[str, ...]], ...] = (
# #     ("dau xe", ("do xe",)),
# #     ("do xe", ("dau xe",)),
# #     ("non bao hiem", ("mu bao hiem",)),
# #     ("mu bao hiem", ("non bao hiem",)),
# #     ("queo trai", ("re trai",)),
# #     ("queo phai", ("re phai",)),
# #     ("re trai", ("queo trai",)),
# #     ("re phai", ("queo phai",)),
# #     ("xe may", ("xe mo to", "xe gan may")),
# #     ("cam dau xe", ("cam do xe", "p 131", "p 130")),
# #     ("cam do xe", ("p 131", "p 130")),
# # )


# # # Câu hỏi về hình dạng biển/vạch: bỏ cụm này khỏi TF-IDF (chữ "hình", "màu" xuất hiện khắp
# # # phần vạch kẻ đường và kéo sai đoạn); hình thật nằm trong ảnh của PDF nên app sẽ hiện trang PDF.
# # VISUAL_INTENT = re.compile(r"\b(?:hinh gi|hinh dang|hinh ve|mau gi|trong nhu the nao|nhin nhu the nao)\b")
# # ARTICLE_START = re.compile(
# #     r"^Điều[ \t]+(\d+[a-zđ]?)[ \t]*(?:[.:][ \t]*(.*))?$", re.IGNORECASE
# # )
# # APPENDIX_START = re.compile(r"^Phụ[ \t]+lục[ \t]+([A-ZĐ])$", re.IGNORECASE)
# # CLAUSE_START = re.compile(
# #     r"^(?:Khoản[ \t]+)?(\d+[a-zđ]?)(?:\.(\d+)\.(?=[ \t]|$)|\.(?:\d+)?(?=[ \t]|$))(?:[ \t]+(.*)|$)",
# #     re.IGNORECASE,
# # )
# # POINT_START = re.compile(r"^[a-zđ]\)[ \t]*", re.IGNORECASE)
# # SECTION_START = re.compile(
# #     r"^(?:Chương|Mục|Tiểu mục|Phần)[ \t]+(?:[IVXLCDM]+|\d+)(?:[ \t]*[.:]|$)",
# #     re.IGNORECASE,
# # )
# # FOOTNOTE_START = re.compile(
# #     r"^\d+[ \t]+(?:Khoản này|Điểm này|Điều này|Cụm từ|Tên của|"
# #     r"Khoản \d+[a-zđ]?(?: và khoản \d+[a-zđ]?)? Điều \d+[a-zđ]? của Luật số)[ \t]+",
# #     re.IGNORECASE,
# # )
# # PAGE_NUMBER = re.compile(r"(?:Trang[ \t]+)?\d+(?:[ \t]*/[ \t]*\d+)?", re.IGNORECASE)
# # GAZETTE_HEADER = re.compile(r"^(?:\d+[ \t]+)?CÔNG BÁO[ \t]*(?:/|SỐ)", re.IGNORECASE)
# # GAZETTE_CONTINUED = re.compile(r"^\(Tiếp theo Công báo số [^)]+\)$", re.IGNORECASE)
# # GAZETTE_NEXT = re.compile(r"^\(Xem tiếp Công báo số [^)]+\)$", re.IGNORECASE)
# # CONSOLIDATION_OFFICE = {"VĂN PHÒNG QUỐC HỘI", "VAN PHONG QUOC HQI"}
# # CERTIFICATION = re.compile(r"(?:Xác thực văn bản hợp nhất|Xac thuc van ban hop nhat)[ •]*", re.IGNORECASE)


# # class PdfIngestError(RuntimeError):
# #     """Lỗi đọc hoặc nhận diện điều khoản trong tài liệu PDF."""


# # @dataclass
# # class _Article:
# #     number: int | str
# #     title: str
# #     page: int
# #     lines: list[tuple[int, str]] = field(default_factory=list)


# # def _number(raw: str) -> int | str:
# #     return int(raw) if raw.isdecimal() else raw.casefold()


# # def _page_lines(text: str) -> Iterator[str]:
# #     lines = [
# #         normalized
# #         for line in text.splitlines()
# #         if (normalized := " ".join(unicodedata.normalize("NFC", line.replace("\x00", " ")).split()))
# #     ]
# #     first = 1 if lines and PAGE_NUMBER.fullmatch(lines[0]) else 0
# #     last = len(lines) - 1 if lines and PAGE_NUMBER.fullmatch(lines[-1]) else len(lines)
# #     first = next((index + 1 for index, line in enumerate(lines) if GAZETTE_CONTINUED.fullmatch(line)), first)
# #     if any(CERTIFICATION.fullmatch(line) for line in lines[first:last]):
# #         for index in range(last - 1, first - 1, -1):
# #             if lines[index] in CONSOLIDATION_OFFICE:
# #                 last = index
# #                 break
# #     for line in lines[first:last]:
# #         if FOOTNOTE_START.match(line):
# #             break
# #         if not (GAZETTE_HEADER.match(line) or GAZETTE_NEXT.fullmatch(line)):
# #             yield line


# # def _extract_articles(reader: PdfReader) -> tuple[list[_Article], bool]:
# #     articles: list[_Article] = []
# #     current: _Article | None = None
# #     has_text = False
# #     for page_number, page in enumerate(reader.pages, 1):
# #         try:
# #             text = page.extract_text() or ""
# #         except PyPdfError:
# #             continue
# #         has_text |= bool(text.strip())
# #         for line in _page_lines(text):
# #             heading = ARTICLE_START.match(line)
# #             appendix = None if heading else APPENDIX_START.match(line)
# #             if heading:
# #                 if current is not None:
# #                     articles.append(current)
# #                 current = _Article(_number(heading[1]), heading[2] or "", page_number)
# #             elif appendix:
# #                 if current is not None:
# #                     articles.append(current)
# #                 current = _Article(f"Phụ lục {appendix[1].upper()}", "", page_number)
# #             elif current is not None and SECTION_START.match(line):
# #                 articles.append(current)
# #                 current = None
# #             elif current is not None:
# #                 current.lines.append((page_number, line))
# #     if current is not None:
# #         articles.append(current)
# #     return articles, has_text


# # def _format_text(lines: list[str]) -> str:
# #     groups: list[list[str]] = [[]]
# #     for line in lines:
# #         if POINT_START.match(line) and groups[-1]:
# #             groups.append([])
# #         groups[-1].append(line)
# #     return "\n\n".join(" ".join(group) for group in groups if group)


# # def _article_spans(
# #     article: _Article,
# # ) -> Iterator[tuple[str, int | str | None, int, int, str]]:
# #     is_appendix = isinstance(article.number, str) and article.number.startswith("Phụ lục ")
# #     if is_appendix:
# #         letter = re.escape(article.number.removeprefix("Phụ lục "))
# #         item_pattern = re.compile(rf"^({letter}(?:\.\d+(?:\.\d+)?|\d+(?:\.\d+)?))\.?[ \t]+(.*)$")
# #         markers = [
# #             (offset, page, marker)
# #             for offset, (page, line) in enumerate(article.lines)
# #             if (marker := item_pattern.match(line)) is not None
# #             and not (marker[2] and marker[2][0].islower())
# #         ]
# #     else:
# #         markers = [
# #             (offset, page, marker)
# #             for offset, (page, line) in enumerate(article.lines)
# #             if (marker := CLAUSE_START.match(line)) is not None
# #         ]
# #     if not markers:
# #         if article.lines:
# #             yield (
# #                 article.title,
# #                 None,
# #                 article.page,
# #                 article.lines[-1][0],
# #                 _format_text([line for _, line in article.lines]),
# #             )
# #         return

# #     # The title can wrap onto a second line before the first numbered clause.
# #     title = " ".join(
# #         [article.title, *(line for _, line in article.lines[:markers[0][0]])]
# #     ).strip()
# #     ends = [offset for offset, _, _ in markers[1:]] + [len(article.lines)]
# #     for (offset, page, marker), end in zip(markers, ends):
# #         lines = [line for _, line in article.lines[offset + 1:end]]
# #         if is_appendix:
# #             if marker[2]:
# #                 lines.insert(0, marker[2])
# #             clause: int | str = marker[1]
# #         else:
# #             if marker[3]:
# #                 lines.insert(0, marker[3])
# #             if marker[2] is not None:
# #                 clause = (
# #                     _number(marker[2])
# #                     if marker[1].casefold() == str(article.number).casefold()
# #                     else f"{marker[1].casefold()}.{marker[2]}"
# #                 )
# #             else:
# #                 clause = _number(marker[1])
# #         if lines:
# #             yield title, clause, page, article.lines[end - 1][0], _format_text(lines)


# # def parse_pdf(path: Path) -> list[dict]:
# #     """Đọc PDF có lớp văn bản và giữ toàn bộ các điểm trong mỗi khoản."""
# #     try:
# #         reader = PdfReader(path)
# #         if reader.is_encrypted and not reader.decrypt(""):
# #             raise PdfIngestError("PDF yêu cầu mật khẩu.")
# #         articles, has_text = _extract_articles(reader)
# #     except (OSError, PyPdfError, ValueError, KeyError, TypeError, IndexError, NotImplementedError) as error:
# #         raise PdfIngestError("Không đọc được tệp PDF.") from error

# #     if not has_text:
# #         raise PdfIngestError("PDF không có lớp văn bản. Hãy dùng PDF có thể chọn chữ hoặc chạy OCR.")

# #     namespace = sha256(path.name.casefold().encode("utf-8")).hexdigest()[:16]
# #     ids: Counter[str] = Counter()
# #     passages: list[dict] = []
# #     for article in articles:
# #         for topic, clause, first_page, last_page, text in _article_spans(article):
# #             base_id = f"{namespace}:{article.number}"
# #             if clause is not None:
# #                 base_id += f"-{clause}"
# #             ids[base_id] += 1
# #             passage_id = base_id if ids[base_id] == 1 else f"{base_id}:{ids[base_id]}"
# #             passages.append(
# #                 {
# #                     "id": passage_id,
# #                     "document": path.name,
# #                     "topic": topic or (
# #                         str(article.number)
# #                         if str(article.number).startswith("Phụ lục ")
# #                         else f"Điều {article.number}"
# #                     ),
# #                     "article": article.number,
# #                     "clause": clause,
# #                     "point": None,
# #                     "pdf_page": first_page,
# #                     "pdf_end_page": last_page,
# #                     "pdf_path": str(path.resolve()),
# #                     "source_url": None,
# #                     "text": text,
# #                 }
# #             )

# #     if not passages:
# #         raise PdfIngestError("Không tìm thấy điều khoản có nội dung trong PDF.")
# #     return passages

# # class RuleDataError(RuntimeError):
# #     """Không có dữ liệu để tra cứu."""


# # class EmbeddingError(RuntimeError):
# #     """Lỗi khi tạo vector embedding từ Gemini API."""


# # class EmbeddingRateLimitError(EmbeddingError):
# #     """Vượt hạn mức tốc độ tạo embedding của Gemini API."""

# #     def __init__(self, message: str, retry_after: float = 62.0) -> None:
# #         super().__init__(message)
# #         self.retry_after = retry_after


# # @dataclass(frozen=True)
# # class _FileVersion:
# #     path: Path
# #     size: int
# #     modified_ns: int
# #     changed_ns: int


# # @dataclass(frozen=True)
# # class _SearchIndex:
# #     rules: list[dict]
# #     warnings: tuple[str, ...]
# #     idf: dict[str, float]
# #     vectors: list[dict[str, float]]
# #     filenames: tuple[str, ...]
# #     embeddings: tuple[tuple[float, ...], ...] | None = None
# #     embedding_model: str | None = None


# # _index_lock = Lock()
# # _cached_index: tuple[tuple[_FileVersion, ...], str, _SearchIndex] | None = None


# # def _file_version(path: Path) -> _FileVersion | None:
# #     try:
# #         info = path.stat()
# #     except FileNotFoundError:
# #         return None
# #     if not S_ISREG(info.st_mode):
# #         return None
# #     return _FileVersion(path, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


# # def _discover_sources() -> tuple[tuple[_FileVersion, ...], list[str]]:
# #     warnings = []
# #     try:
# #         paths = sorted(PDF_DIR.iterdir(), key=lambda path: (path.name.casefold(), path.name))
# #     except FileNotFoundError:
# #         return (), warnings
# #     except OSError:
# #         return (), ["Không thể quét thư mục data/pdfs."]

# #     sources = []
# #     for path in paths:
# #         if path.suffix.casefold() != ".pdf":
# #             continue
# #         try:
# #             version = _file_version(path)
# #         except OSError:
# #             warnings.append(f"{path.name}: không thể truy cập tệp.")
# #             continue
# #         if version is not None:
# #             sources.append(version)
# #     return tuple(sources), warnings


# # @lru_cache(maxsize=64)
# # def _read_pdf(version: _FileVersion) -> list[dict]:
# #     rules = parse_pdf(version.path)
# #     if _file_version(version.path) != version:
# #         raise OSError("Tệp đã thay đổi trong khi đọc. Hãy thử lại.")
# #     return rules


# # def _normalize(text: str) -> str:
# #     text = unicodedata.normalize("NFKD", text.casefold().replace("đ", "d"))
# #     text = "".join(char for char in text if not unicodedata.combining(char))
# #     return " ".join(re.findall(r"[a-z0-9]+", text))


# # def _features(text: str) -> Counter[str]:
# #     normalized = _normalize(text)
# #     words = [word for word in normalized.split() if word not in STOP_WORDS]
# #     counts = Counter(words)
# #     counts.update(f"{left} {right}" for left, right in zip(words, words[1:]))
# #     padded = f" {normalized} "
# #     for phrase, aliases in SYNONYM_PHRASES:
# #         if f" {phrase} " in padded:
# #             for alias in aliases:
# #                 alias_words = [word for word in alias.split() if word not in STOP_WORDS]
# #                 counts.update(alias_words)
# #                 counts.update(f"{left} {right}" for left, right in zip(alias_words, alias_words[1:]))
# #     return counts


# # def _vector(counts: Counter[str], idf: dict[str, float]) -> dict[str, float]:
# #     weights = {
# #         term: (1 + log(count)) * idf[term]
# #         for term, count in counts.items()
# #         if term in idf
# #     }
# #     norm = sqrt(sum(weight * weight for weight in weights.values()))
# #     return {term: weight / norm for term, weight in weights.items()} if norm else {}


# # def _l2_normalize(values: list[float] | tuple[float, ...]) -> tuple[float, ...]:
# #     norm = sqrt(sum(value * value for value in values))
# #     if not norm:
# #         return ()
# #     return tuple(value / norm for value in values)


# # def _dot(left: tuple[float, ...], right: tuple[float, ...]) -> float:
# #     if len(left) != len(right):
# #         return 0.0
# #     return sum(map(mul, left, right))


# # def _embedding_config() -> tuple[str, str] | None:
# #     api_key = os.getenv("GEMINI_API_KEY", "").strip()
# #     if not api_key:
# #         return None
# #     model_id = os.getenv("GEMINI_EMBEDDING_MODEL", "").strip() or DEFAULT_EMBEDDING_MODEL
# #     model_id = model_id.removeprefix("models/")
# #     if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model_id):
# #         return None
# #     return api_key, model_id


# # def _embedding_signature(config: tuple[str, str] | None) -> str:
# #     if config is None:
# #         return ""
# #     api_key, model_id = config
# #     key_hash = sha256(api_key.encode("utf-8")).hexdigest()[:12]
# #     return f"{key_hash}:{model_id}:{EMBEDDING_DIM}"


# # def _embedding_cache_path() -> Path:
# #     return PDF_DIR.parent / ".embedding_cache.json"


# # def _pdf_cache_path() -> Path:
# #     return PDF_DIR.parent / ".pdf_cache.json"


# # def _load_pdf_cache(cache_path: Path) -> dict[str, dict]:
# #     try:
# #         data = json.loads(cache_path.read_text(encoding="utf-8"))
# #     except (OSError, UnicodeError, json.JSONDecodeError):
# #         return {}
# #     if not isinstance(data, dict) or data.get("version") != PDF_CACHE_VERSION or not isinstance(data.get("files"), dict):
# #         return {}
# #     return {
# #         key: entry
# #         for key, entry in data["files"].items()
# #         if isinstance(key, str) and isinstance(entry, dict) and isinstance(entry.get("rules"), list)
# #     }


# # def _save_pdf_cache(cache_path: Path, entries: dict[str, dict]) -> None:
# #     payload = {"version": PDF_CACHE_VERSION, "files": entries}
# #     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
# #     try:
# #         cache_path.parent.mkdir(parents=True, exist_ok=True)
# #         temp_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
# #         temp_path.replace(cache_path)
# #     except OSError:
# #         try:
# #             temp_path.unlink(missing_ok=True)
# #         except OSError:
# #             pass


# # def _passage_embed_text(rule: dict) -> str:
# #     return f"{rule['topic']}\n{rule['text']}"[:EMBEDDING_TEXT_LIMIT]


# # def _text_hash(text: str) -> str:
# #     return sha256(text.encode("utf-8")).hexdigest()


# # def _load_embedding_cache(cache_path: Path, model_id: str) -> dict[str, tuple[float, ...]]:
# #     try:
# #         data = json.loads(cache_path.read_text(encoding="utf-8"))
# #     except (OSError, UnicodeError, json.JSONDecodeError):
# #         return {}
# #     if (
# #         not isinstance(data, dict)
# #         or data.get("version") != 1
# #         or data.get("model") != model_id
# #         or data.get("dim") != EMBEDDING_DIM
# #         or not isinstance(data.get("vectors"), dict)
# #     ):
# #         return {}
# #     cached: dict[str, tuple[float, ...]] = {}
# #     for key, values in data["vectors"].items():
# #         if isinstance(key, str) and isinstance(values, list) and len(values) == EMBEDDING_DIM:
# #             try:
# #                 normalized = _l2_normalize([float(value) for value in values])
# #             except (TypeError, ValueError):
# #                 continue
# #             if normalized:
# #                 cached[key] = normalized
# #     return cached


# # def _save_embedding_cache(
# #     cache_path: Path, model_id: str, vectors: dict[str, tuple[float, ...]]
# # ) -> None:
# #     payload = {
# #         "version": 1,
# #         "model": model_id,
# #         "dim": EMBEDDING_DIM,
# #         "vectors": {
# #             key: [round(value, 6) for value in vector]
# #             for key, vector in vectors.items()
# #         },
# #     }
# #     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
# #     try:
# #         cache_path.parent.mkdir(parents=True, exist_ok=True)
# #         temp_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
# #         temp_path.replace(cache_path)
# #     except OSError:
# #         try:
# #             temp_path.unlink(missing_ok=True)
# #         except OSError:
# #             pass


# # def _batch_embed_texts(
# #     texts: list[str], task_type: str, api_key: str, model_id: str
# # ) -> list[tuple[float, ...]]:
# #     vectors: list[tuple[float, ...]] = []
# #     for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
# #         batch = texts[start:start + EMBEDDING_BATCH_SIZE]
# #         payload = {
# #             "requests": [
# #                 {
# #                     "model": f"models/{model_id}",
# #                     "content": {"parts": [{"text": text[:EMBEDDING_TEXT_LIMIT]}]},
# #                     "taskType": task_type,
# #                     "outputDimensionality": EMBEDDING_DIM,
# #                 }
# #                 for text in batch
# #             ]
# #         }
# #         request = Request(
# #             f"{EMBEDDING_API_ROOT}/{model_id}:batchEmbedContents",
# #             data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
# #             headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
# #             method="POST",
# #         )
# #         try:
# #             with urlopen(request, timeout=30) as response:
# #                 response_data = json.load(response)
# #         except HTTPError as error:
# #             retry_after = 62.0
# #             body_text = ""
# #             if getattr(error, "fp", None) is not None:
# #                 try:
# #                     body_text = error.read().decode("utf-8", "ignore")
# #                 except OSError:
# #                     body_text = ""
# #                 error.close()
# #             if error.code == 429:
# #                 match = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', body_text)
# #                 if match:
# #                     retry_after = max(5.0, float(match.group(1)) + 2.0)
# #                 raise EmbeddingRateLimitError(
# #                     "Đã chạm hạn mức tạo embedding.", retry_after=retry_after
# #                 ) from None
# #             raise EmbeddingError(f"Lỗi HTTP {error.code} khi tạo embedding.") from None
# #         except (HTTPException, OSError, UnicodeError, json.JSONDecodeError):
# #             raise EmbeddingError("Không thể kết nối dịch vụ embedding.") from None

# #         embeddings = response_data.get("embeddings") if isinstance(response_data, dict) else None
# #         if not isinstance(embeddings, list) or len(embeddings) != len(batch):
# #             raise EmbeddingError("Phản hồi embedding không khớp số lượng đoạn.")
# #         for item in embeddings:
# #             values = item.get("values") if isinstance(item, dict) else None
# #             if not isinstance(values, list) or not values:
# #                 raise EmbeddingError("Vector embedding không hợp lệ.")
# #             try:
# #                 normalized = _l2_normalize([float(value) for value in values])
# #             except (TypeError, ValueError):
# #                 raise EmbeddingError("Vector embedding chứa giá trị không hợp lệ.") from None
# #             if not normalized:
# #                 raise EmbeddingError("Vector embedding có độ dài bằng 0.")
# #             vectors.append(normalized)
# #     return vectors


# # def _build_embeddings(
# #     rules: list[dict],
# #     config: tuple[str, str] | None,
# #     wait_on_rate_limit: bool = False,
# #     verbose: bool = False,
# # ) -> tuple[tuple[tuple[float, ...], ...] | None, str | None]:
# #     if not rules or config is None:
# #         return None, None
# #     api_key, model_id = config
# #     cache_path = _embedding_cache_path()
# #     cached = _load_embedding_cache(cache_path, model_id)

# #     passage_hashes: list[str] = []
# #     missing_texts: dict[str, str] = {}
# #     for rule in rules:
# #         text = _passage_embed_text(rule)
# #         digest = _text_hash(text)
# #         passage_hashes.append(digest)
# #         if digest not in cached and digest not in missing_texts:
# #             missing_texts[digest] = text

# #     missing_items = list(missing_texts.items())
# #     if verbose:
# #         print(f"Cần nhúng {len(missing_items)} đoạn mới (đã có cache {len(cached)} đoạn).")
# #     index = 0
# #     while index < len(missing_items):
# #         batch = missing_items[index:index + EMBEDDING_BATCH_SIZE]
# #         try:
# #             new_vectors = _batch_embed_texts(
# #                 [text for _, text in batch], "RETRIEVAL_DOCUMENT", api_key, model_id
# #             )
# #         except EmbeddingRateLimitError as error:
# #             if not wait_on_rate_limit:
# #                 return None, None
# #             if verbose:
# #                 print(f"Chạm hạn mức API, chờ {error.retry_after:.0f}s rồi chạy tiếp ({index}/{len(missing_items)}).")
# #             time.sleep(error.retry_after)
# #             continue
# #         except EmbeddingError as error:
# #             if verbose:
# #                 print(f"Lỗi gọi embedding: {error}")
# #             return None, None
# #         for (digest, _), vector in zip(batch, new_vectors):
# #             cached[digest] = vector
# #         _save_embedding_cache(cache_path, model_id, cached)
# #         index += len(batch)
# #         if verbose:
# #             print(f"Đã nhúng {index}/{len(missing_items)} đoạn.")

# #     return tuple(cached[digest] for digest in passage_hashes), model_id


# # def _embed_query(text: str, config: tuple[str, str] | None, expected_dim: int) -> tuple[float, ...] | None:
# #     if config is None:
# #         return None
# #     api_key, model_id = config
# #     try:
# #         vectors = _batch_embed_texts([text], "RETRIEVAL_QUERY", api_key, model_id)
# #     except EmbeddingError:
# #         return None
# #     vector = vectors[0]
# #     return vector if len(vector) == expected_dim else None


# # def _build_index(
# #     rules: list[dict], warnings: list[str], embedding_config: tuple[str, str] | None = None
# # ) -> _SearchIndex:
# #     counts = [_features(rule["topic"] + "\n" + rule["text"]) for rule in rules]
# #     frequencies = Counter(term for terms in counts for term in terms)
# #     idf = {
# #         term: 1 + log((1 + len(rules)) / (1 + frequency))
# #         for term, frequency in frequencies.items()
# #     }
# #     filenames = tuple(sorted({rule["document"] for rule in rules}, key=lambda name: (-len(name), name)))
# #     embeddings, embedding_model = _build_embeddings(rules, embedding_config)
# #     return _SearchIndex(
# #         rules,
# #         tuple(warnings),
# #         idf,
# #         [_vector(terms, idf) for terms in counts],
# #         filenames,
# #         embeddings,
# #         embedding_model,
# #     )


# # def _index() -> _SearchIndex:
# #     global _cached_index
# #     with _index_lock:
# #         sources, warnings = _discover_sources()
# #         embedding_config = _embedding_config()
# #         signature = _embedding_signature(embedding_config)
# #         if (
# #             not warnings
# #             and _cached_index is not None
# #             and _cached_index[0] == sources
# #             and _cached_index[1] == signature
# #         ):
# #             return _cached_index[2]

# #         pdf_cache_path = _pdf_cache_path()
# #         pdf_cache = _load_pdf_cache(pdf_cache_path) if sources else {}
# #         updated_pdf_cache: dict[str, dict] = {}
# #         pdf_cache_dirty = False

# #         rules = []
# #         for source in sources:
# #             cache_key = str(source.path.resolve())
# #             cached_entry = pdf_cache.get(cache_key)
# #             if (
# #                 cached_entry is not None
# #                 and cached_entry.get("size") == source.size
# #                 and cached_entry.get("modified_ns") == source.modified_ns
# #                 and cached_entry.get("changed_ns") == source.changed_ns
# #             ):
# #                 cached_rules = cached_entry["rules"]
# #                 rules.extend(cached_rules)
# #                 updated_pdf_cache[cache_key] = cached_entry
# #                 continue
# #             try:
# #                 parsed_rules = _read_pdf(source)
# #                 rules.extend(parsed_rules)
# #                 updated_pdf_cache[cache_key] = {
# #                     "size": source.size,
# #                     "modified_ns": source.modified_ns,
# #                     "changed_ns": source.changed_ns,
# #                     "rules": parsed_rules,
# #                 }
# #                 pdf_cache_dirty = True
# #             except PdfIngestError as error:
# #                 warnings.append(f"{source.path.name}: {error}")
# #             except OSError:
# #                 warnings.append(f"{source.path.name}: không đọc được tệp. Hãy thử lại.")

# #         if sources and (pdf_cache_dirty or set(updated_pdf_cache) != set(pdf_cache)):
# #             _save_pdf_cache(pdf_cache_path, updated_pdf_cache)

# #         index = _build_index(rules, warnings, embedding_config)
# #         # Retry files that were locked, incomplete or replaced on the next lookup.
# #         if not warnings:
# #             _cached_index = (sources, signature, index)
# #         return index


# # def _require_index() -> _SearchIndex:
# #     index = _index()
# #     if not index.rules:
# #         message = "Chưa có PDF đọc được. Hãy thêm PDF có lớp văn bản vào data/pdfs."
# #         raise RuleDataError(" ".join((message, *index.warnings)))
# #     return index


# # def load_rules() -> list[dict]:
# #     """Trả các điều khoản đã đọc trong thư mục PDF."""
# #     return [rule.copy() for rule in _require_index().rules]


# # def index_warnings() -> tuple[str, ...]:
# #     """Nạp chỉ mục và trả thông báo về các tệp chưa đọc được."""
# #     return _index().warnings


# # def retrieval_mode() -> str:
# #     """Trả về chế độ tra cứu hiện tại ('hybrid' hoặc 'tfidf')."""
# #     index = _index()
# #     return "hybrid" if index.embeddings is not None else "tfidf"


# # def _source_references(text: str, filenames: tuple[str, ...]) -> tuple[str, set[str]]:
# #     selected = set()
# #     for filename in filenames:
# #         stem = _normalize(Path(filename).stem)
# #         full_name = re.escape(_normalize(filename))
# #         pattern = rf"\b{full_name}\b"
# #         if " " in stem:
# #             pattern += rf"|\b(?:trong|cua|tep|file|pdf) {re.escape(stem)}\b"
# #         text, count = re.subn(pattern, " ", text)
# #         if count:
# #             selected.add(filename)
# #     return " ".join(text.split()), selected


# # def retrieve_whole_article(question: str) -> list[dict] | None:
# #     """Trả toàn điều nếu xác định được một PDF chứa điều đó."""
# #     normalized = _normalize(question)
# #     if not CITATION.search(normalized):
# #         return None

# #     index = _require_index()
# #     normalized, selected = _source_references(normalized, index.filenames)
# #     citations = list(CITATION.finditer(normalized))
# #     if len(citations) != 1:
# #         return None
# #     citation = citations[0]
# #     if citation["before"] or citation["after"]:
# #         return None

# #     remainder = f"{normalized[:citation.start()]} {normalized[citation.end():]}"
# #     if re.search(r"\d", remainder) or POINT_REFERENCE.search(remainder):
# #         return None
# #     if not WHOLE_ARTICLE_REQUEST.search(remainder) and set(remainder.split()) - WHOLE_ARTICLE_WORDS:
# #         return None

# #     matches = [
# #         rule for rule in index.rules
# #         if _normalize(str(rule["article"])) == citation["article"]
# #         and (not selected or rule["document"] in selected)
# #     ]
# #     if len({rule["document"] for rule in matches}) > 1:
# #         return None
# #     return [rule.copy() for rule in matches]


# # def asks_for_appearance(question: str) -> bool:
# #     """Câu hỏi về hình dạng/màu sắc: nội dung nằm trong ảnh nên cần hiện trang PDF."""
# #     return VISUAL_INTENT.search(_normalize(question)) is not None


# # def retrieve(question: str, limit: int = 4) -> list[dict]:
# #     """Xếp hạng các đoạn PDF theo kết hợp TF-IDF và embedding (hybrid)."""
# #     if limit <= 0 or not question.strip():
# #         return []

# #     index = _require_index()
# #     normalized, selected = _source_references(_normalize(question), index.filenames)
# #     normalized = VISUAL_INTENT.sub(" ", normalized)
# #     citations = [
# #         (match["article"], match["before"] or match["after"])
# #         for match in CITATION.finditer(normalized)
# #     ]
# #     features = _features(normalized)
# #     query_tfidf = _vector(features, index.idf)

# #     query_embedding: tuple[float, ...] | None = None
# #     if index.embeddings:
# #         query_embedding = _embed_query(
# #             question.strip(), _embedding_config(), len(index.embeddings[0])
# #         )

# #     use_hybrid = index.embeddings is not None and query_embedding is not None
# #     candidates: list[tuple[float, float, dict]] = []
# #     for idx, (rule, tfidf_vector) in enumerate(zip(index.rules, index.vectors)):
# #         if selected and rule["document"] not in selected:
# #             continue
# #         if citations:
# #             article, clause = _normalize(str(rule["article"])), _normalize(str(rule["clause"]))
# #             if not any(a == article and (c is None or c == clause) for a, c in citations):
# #                 continue

# #         overlap = len(query_tfidf.keys() & tfidf_vector.keys())
# #         has_lexical_match = overlap >= min(2, len(features) or 1)
# #         tfidf_score = sum(
# #             weight * tfidf_vector.get(term, 0.0) for term, weight in query_tfidf.items()
# #         )
# #         emb_score = max(0.0, _dot(query_embedding, index.embeddings[idx])) if use_hybrid else 0.0

# #         if not citations:
# #             if use_hybrid:
# #                 if not has_lexical_match and emb_score < MIN_EMBEDDING_SCORE:
# #                     continue
# #             elif not has_lexical_match:
# #                 continue

# #         candidates.append((tfidf_score, emb_score, rule))

# #     if not candidates:
# #         return []

# #     if not use_hybrid:
# #         ranked = [(tfidf_score, rule) for tfidf_score, _, rule in candidates]
# #     else:
# #         max_tfidf = max(tfidf_score for tfidf_score, _, _ in candidates)
# #         ranked = [
# #             (
# #                 (1.0 - HYBRID_EMBEDDING_WEIGHT) * (tfidf_score / max_tfidf if max_tfidf > 0 else 0.0)
# #                 + HYBRID_EMBEDDING_WEIGHT * emb_score,
# #                 rule,
# #             )
# #             for tfidf_score, emb_score, rule in candidates
# #         ]

# #     ranked.sort(key=lambda pair: pair[0], reverse=True)
# #     return [rule.copy() for _, rule in ranked[:limit]]


# # def warm_embedding_cache(wait_on_rate_limit: bool = True, verbose: bool = False) -> bool:
# #     """Tạo trước toàn bộ cache embedding (chờ giữa các đợt nếu gặp giới hạn Free Tier)."""
# #     global _cached_index
# #     rules = load_rules()
# #     config = _embedding_config()
# #     if config is None and verbose:
# #         print("Không thấy GEMINI_API_KEY (kiểm tra file .env cạnh retrieval.py) hoặc tên model embedding không hợp lệ.")
# #     embeddings, _ = _build_embeddings(rules, config, wait_on_rate_limit=wait_on_rate_limit, verbose=verbose)
# #     if embeddings is not None:
# #         with _index_lock:
# #             _cached_index = None
# #         return True
# #     return False


# # if __name__ == "__main__":
# #     from dotenv import load_dotenv

# #     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
# #     print("Đang tạo cache embedding cho toàn bộ PDF (có thể mất vài phút nếu dùng Free Tier)…")
# #     ok = warm_embedding_cache(wait_on_rate_limit=True, verbose=True)
# #     print("Hoàn tất Hybrid Embedding!" if ok else "Chưa tạo được embedding (kiểm tra GEMINI_API_KEY hoặc kết nối).")

# #chieu t4
# from collections import Counter
# from dataclasses import dataclass, field
# from functools import lru_cache
# from hashlib import sha256
# from http.client import HTTPException
# import json
# from math import log, sqrt
# from operator import mul
# import os
# from pathlib import Path
# import re
# from stat import S_ISREG
# from threading import Lock
# import time
# from typing import Iterator
# import unicodedata
# from urllib.error import HTTPError
# from urllib.request import Request, urlopen

# from pypdf import PdfReader
# from pypdf.errors import PyPdfError

# PDF_DIR = Path(__file__).resolve().parent / "data" / "pdfs"
# EMBEDDING_API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
# DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
# EMBEDDING_DIM = 768
# EMBEDDING_BATCH_SIZE = 100
# EMBEDDING_TEXT_LIMIT = 6000
# MIN_EMBEDDING_SCORE = 0.55
# HYBRID_EMBEDDING_WEIGHT = 0.55
# STOP_WORDS = frozenset(
#     "a ay cac can con cua da dang day de dieu duoc em gi ha hoi khi "
#     "khong la lai luc minh mot nao neu nhu nhung o oi phai ra roi sao se tai "
#     "thi the theo toi trong tu va vay ve vi voi xin".split()
# )
# CITATION = re.compile(
#     r"\b(?:khoan (?P<before>\d+[a-z]?) )?dieu (?P<article>\d+[a-z]?)"
#     r"(?: khoan (?P<after>\d+[a-z]?))?\b"
# )
# WHOLE_ARTICLE_WORDS = frozenset(
#     "ban bao biet cac cho co cu cua cung day dinh doc du dung gi giup gom hay het "
#     "ke khoan khong la liet luat minh nao nhu noi nguyen quy sao so tat the thong "
#     "toan toi tra trich trong tung van ve vi xem xin".split()
# )
# WHOLE_ARTICLE_REQUEST = re.compile(r"\b(?:toan (?:bo|van)|nguyen van|tat ca cac khoan)\b")
# POINT_REFERENCE = re.compile(r"\bdiem [a-z]\b")
# PDF_CACHE_VERSION = 2
# SYNONYM_PHRASES: tuple[tuple[str, tuple[str, ...]], ...] = (
#     ("dau xe", ("do xe",)),
#     ("do xe", ("dau xe",)),
#     ("non bao hiem", ("mu bao hiem",)),
#     ("mu bao hiem", ("non bao hiem",)),
#     ("queo trai", ("re trai",)),
#     ("queo phai", ("re phai",)),
#     ("re trai", ("queo trai",)),
#     ("re phai", ("queo phai",)),
#     ("xe may", ("xe mo to", "xe gan may")),
#     ("cam dau xe", ("cam do xe", "p 131", "p 130")),
#     ("cam do xe", ("p 131", "p 130")),
#     ("truoc bien", ("hieu luc", "vi tri dat bien")),
#     ("sau bien", ("hieu luc", "vi tri dat bien")),
#     ("bien dung dau xe", ("cam dung xe va do xe", "p 130", "p 131")),
# )


# # Câu hỏi về hình dạng biển/vạch: bỏ cụm này khỏi TF-IDF (chữ "hình", "màu" xuất hiện khắp
# # phần vạch kẻ đường và kéo sai đoạn); hình thật nằm trong ảnh của PDF nên app sẽ hiện trang PDF.
# # Câu hỏi về biển/vạch/đèn: bảo đảm có đoạn từ QCVN (báo hiệu đường bộ) trong kết quả,
# # vì các điều "dừng xe, đỗ xe" của Luật có nhiều từ trùng và dễ chiếm hết chỗ.
# SIGN_TOPIC = re.compile(r"\b(?:bien|vach|bao hieu|den tin hieu)\b")
# SIGN_DOC_MARKER = "qcvn"
# VISUAL_INTENT = re.compile(r"\b(?:hinh gi|hinh dang|hinh ve|mau gi|trong nhu the nao|nhin nhu the nao)\b")
# ARTICLE_START = re.compile(
#     r"^Điều[ \t]+(\d+[a-zđ]?)[ \t]*(?:[.:][ \t]*(.*))?$", re.IGNORECASE
# )
# APPENDIX_START = re.compile(r"^Phụ[ \t]+lục[ \t]+([A-ZĐ])$", re.IGNORECASE)
# CLAUSE_START = re.compile(
#     r"^(?:Khoản[ \t]+)?(\d+[a-zđ]?)(?:\.(\d+)\.(?=[ \t]|$)|\.(?:\d+)?(?=[ \t]|$))(?:[ \t]+(.*)|$)",
#     re.IGNORECASE,
# )
# POINT_START = re.compile(r"^[a-zđ]\)[ \t]*", re.IGNORECASE)
# SECTION_START = re.compile(
#     r"^(?:Chương|Mục|Tiểu mục|Phần)[ \t]+(?:[IVXLCDM]+|\d+)(?:[ \t]*[.:]|$)",
#     re.IGNORECASE,
# )
# FOOTNOTE_START = re.compile(
#     r"^\d+[ \t]+(?:Khoản này|Điểm này|Điều này|Cụm từ|Tên của|"
#     r"Khoản \d+[a-zđ]?(?: và khoản \d+[a-zđ]?)? Điều \d+[a-zđ]? của Luật số)[ \t]+",
#     re.IGNORECASE,
# )
# PAGE_NUMBER = re.compile(r"(?:Trang[ \t]+)?\d+(?:[ \t]*/[ \t]*\d+)?", re.IGNORECASE)
# GAZETTE_HEADER = re.compile(r"^(?:\d+[ \t]+)?CÔNG BÁO[ \t]*(?:/|SỐ)", re.IGNORECASE)
# GAZETTE_CONTINUED = re.compile(r"^\(Tiếp theo Công báo số [^)]+\)$", re.IGNORECASE)
# GAZETTE_NEXT = re.compile(r"^\(Xem tiếp Công báo số [^)]+\)$", re.IGNORECASE)
# CONSOLIDATION_OFFICE = {"VĂN PHÒNG QUỐC HỘI", "VAN PHONG QUOC HQI"}
# CERTIFICATION = re.compile(r"(?:Xác thực văn bản hợp nhất|Xac thuc van ban hop nhat)[ •]*", re.IGNORECASE)


# class PdfIngestError(RuntimeError):
#     """Lỗi đọc hoặc nhận diện điều khoản trong tài liệu PDF."""


# @dataclass
# class _Article:
#     number: int | str
#     title: str
#     page: int
#     lines: list[tuple[int, str]] = field(default_factory=list)


# def _number(raw: str) -> int | str:
#     return int(raw) if raw.isdecimal() else raw.casefold()


# def _page_lines(text: str) -> Iterator[str]:
#     lines = [
#         normalized
#         for line in text.splitlines()
#         if (normalized := " ".join(unicodedata.normalize("NFC", line.replace("\x00", " ")).split()))
#     ]
#     first = 1 if lines and PAGE_NUMBER.fullmatch(lines[0]) else 0
#     last = len(lines) - 1 if lines and PAGE_NUMBER.fullmatch(lines[-1]) else len(lines)
#     first = next((index + 1 for index, line in enumerate(lines) if GAZETTE_CONTINUED.fullmatch(line)), first)
#     if any(CERTIFICATION.fullmatch(line) for line in lines[first:last]):
#         for index in range(last - 1, first - 1, -1):
#             if lines[index] in CONSOLIDATION_OFFICE:
#                 last = index
#                 break
#     for line in lines[first:last]:
#         if FOOTNOTE_START.match(line):
#             break
#         if not (GAZETTE_HEADER.match(line) or GAZETTE_NEXT.fullmatch(line)):
#             yield line


# def _extract_articles(reader: PdfReader) -> tuple[list[_Article], bool]:
#     articles: list[_Article] = []
#     current: _Article | None = None
#     has_text = False
#     for page_number, page in enumerate(reader.pages, 1):
#         try:
#             text = page.extract_text() or ""
#         except PyPdfError:
#             continue
#         has_text |= bool(text.strip())
#         for line in _page_lines(text):
#             heading = ARTICLE_START.match(line)
#             appendix = None if heading else APPENDIX_START.match(line)
#             if heading:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(_number(heading[1]), heading[2] or "", page_number)
#             elif appendix:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(f"Phụ lục {appendix[1].upper()}", "", page_number)
#             elif current is not None and SECTION_START.match(line):
#                 articles.append(current)
#                 current = None
#             elif current is not None:
#                 current.lines.append((page_number, line))
#     if current is not None:
#         articles.append(current)
#     return articles, has_text


# def _format_text(lines: list[str]) -> str:
#     groups: list[list[str]] = [[]]
#     for line in lines:
#         if POINT_START.match(line) and groups[-1]:
#             groups.append([])
#         groups[-1].append(line)
#     return "\n\n".join(" ".join(group) for group in groups if group)


# def _article_spans(
#     article: _Article,
# ) -> Iterator[tuple[str, int | str | None, int, int, str]]:
#     is_appendix = isinstance(article.number, str) and article.number.startswith("Phụ lục ")
#     if is_appendix:
#         letter = re.escape(article.number.removeprefix("Phụ lục "))
#         item_pattern = re.compile(rf"^({letter}(?:\.\d+(?:\.\d+)?|\d+(?:\.\d+)?))\.?[ \t]+(.*)$")
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := item_pattern.match(line)) is not None
#             and not (marker[2] and marker[2][0].islower())
#         ]
#     else:
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := CLAUSE_START.match(line)) is not None
#         ]
#     if not markers:
#         if article.lines:
#             yield (
#                 article.title,
#                 None,
#                 article.page,
#                 article.lines[-1][0],
#                 _format_text([line for _, line in article.lines]),
#             )
#         return

#     # The title can wrap onto a second line before the first numbered clause.
#     title = " ".join(
#         [article.title, *(line for _, line in article.lines[:markers[0][0]])]
#     ).strip()
#     ends = [offset for offset, _, _ in markers[1:]] + [len(article.lines)]
#     for (offset, page, marker), end in zip(markers, ends):
#         lines = [line for _, line in article.lines[offset + 1:end]]
#         if is_appendix:
#             if marker[2]:
#                 lines.insert(0, marker[2])
#             clause: int | str = marker[1]
#         else:
#             if marker[3]:
#                 lines.insert(0, marker[3])
#             if marker[2] is not None:
#                 clause = (
#                     _number(marker[2])
#                     if marker[1].casefold() == str(article.number).casefold()
#                     else f"{marker[1].casefold()}.{marker[2]}"
#                 )
#             else:
#                 clause = _number(marker[1])
#         if lines:
#             yield title, clause, page, article.lines[end - 1][0], _format_text(lines)


# def parse_pdf(path: Path) -> list[dict]:
#     """Đọc PDF có lớp văn bản và giữ toàn bộ các điểm trong mỗi khoản."""
#     try:
#         reader = PdfReader(path)
#         if reader.is_encrypted and not reader.decrypt(""):
#             raise PdfIngestError("PDF yêu cầu mật khẩu.")
#         articles, has_text = _extract_articles(reader)
#     except (OSError, PyPdfError, ValueError, KeyError, TypeError, IndexError, NotImplementedError) as error:
#         raise PdfIngestError("Không đọc được tệp PDF.") from error

#     if not has_text:
#         raise PdfIngestError("PDF không có lớp văn bản. Hãy dùng PDF có thể chọn chữ hoặc chạy OCR.")

#     namespace = sha256(path.name.casefold().encode("utf-8")).hexdigest()[:16]
#     ids: Counter[str] = Counter()
#     passages: list[dict] = []
#     for article in articles:
#         for topic, clause, first_page, last_page, text in _article_spans(article):
#             base_id = f"{namespace}:{article.number}"
#             if clause is not None:
#                 base_id += f"-{clause}"
#             ids[base_id] += 1
#             passage_id = base_id if ids[base_id] == 1 else f"{base_id}:{ids[base_id]}"
#             passages.append(
#                 {
#                     "id": passage_id,
#                     "document": path.name,
#                     "topic": topic or (
#                         str(article.number)
#                         if str(article.number).startswith("Phụ lục ")
#                         else f"Điều {article.number}"
#                     ),
#                     "article": article.number,
#                     "clause": clause,
#                     "point": None,
#                     "pdf_page": first_page,
#                     "pdf_end_page": last_page,
#                     "pdf_path": str(path.resolve()),
#                     "source_url": None,
#                     "text": text,
#                 }
#             )

#     if not passages:
#         raise PdfIngestError("Không tìm thấy điều khoản có nội dung trong PDF.")
#     return passages

# class RuleDataError(RuntimeError):
#     """Không có dữ liệu để tra cứu."""


# class EmbeddingError(RuntimeError):
#     """Lỗi khi tạo vector embedding từ Gemini API."""


# class EmbeddingRateLimitError(EmbeddingError):
#     """Vượt hạn mức tốc độ tạo embedding của Gemini API."""

#     def __init__(self, message: str, retry_after: float = 62.0) -> None:
#         super().__init__(message)
#         self.retry_after = retry_after


# @dataclass(frozen=True)
# class _FileVersion:
#     path: Path
#     size: int
#     modified_ns: int
#     changed_ns: int


# @dataclass(frozen=True)
# class _SearchIndex:
#     rules: list[dict]
#     warnings: tuple[str, ...]
#     idf: dict[str, float]
#     vectors: list[dict[str, float]]
#     filenames: tuple[str, ...]
#     embeddings: tuple[tuple[float, ...], ...] | None = None
#     embedding_model: str | None = None


# _index_lock = Lock()
# _cached_index: tuple[tuple[_FileVersion, ...], str, _SearchIndex] | None = None


# def _file_version(path: Path) -> _FileVersion | None:
#     try:
#         info = path.stat()
#     except FileNotFoundError:
#         return None
#     if not S_ISREG(info.st_mode):
#         return None
#     return _FileVersion(path, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


# def _discover_sources() -> tuple[tuple[_FileVersion, ...], list[str]]:
#     warnings = []
#     try:
#         paths = sorted(PDF_DIR.iterdir(), key=lambda path: (path.name.casefold(), path.name))
#     except FileNotFoundError:
#         return (), warnings
#     except OSError:
#         return (), ["Không thể quét thư mục data/pdfs."]

#     sources = []
#     for path in paths:
#         if path.suffix.casefold() != ".pdf":
#             continue
#         try:
#             version = _file_version(path)
#         except OSError:
#             warnings.append(f"{path.name}: không thể truy cập tệp.")
#             continue
#         if version is not None:
#             sources.append(version)
#     return tuple(sources), warnings


# @lru_cache(maxsize=64)
# def _read_pdf(version: _FileVersion) -> list[dict]:
#     rules = parse_pdf(version.path)
#     if _file_version(version.path) != version:
#         raise OSError("Tệp đã thay đổi trong khi đọc. Hãy thử lại.")
#     return rules


# def _normalize(text: str) -> str:
#     text = unicodedata.normalize("NFKD", text.casefold().replace("đ", "d"))
#     text = "".join(char for char in text if not unicodedata.combining(char))
#     return " ".join(re.findall(r"[a-z0-9]+", text))


# def _features(text: str) -> Counter[str]:
#     normalized = _normalize(text)
#     words = [word for word in normalized.split() if word not in STOP_WORDS]
#     counts = Counter(words)
#     counts.update(f"{left} {right}" for left, right in zip(words, words[1:]))
#     padded = f" {normalized} "
#     for phrase, aliases in SYNONYM_PHRASES:
#         if f" {phrase} " in padded:
#             for alias in aliases:
#                 alias_words = [word for word in alias.split() if word not in STOP_WORDS]
#                 counts.update(alias_words)
#                 counts.update(f"{left} {right}" for left, right in zip(alias_words, alias_words[1:]))
#     return counts


# def _vector(counts: Counter[str], idf: dict[str, float]) -> dict[str, float]:
#     weights = {
#         term: (1 + log(count)) * idf[term]
#         for term, count in counts.items()
#         if term in idf
#     }
#     norm = sqrt(sum(weight * weight for weight in weights.values()))
#     return {term: weight / norm for term, weight in weights.items()} if norm else {}


# def _l2_normalize(values: list[float] | tuple[float, ...]) -> tuple[float, ...]:
#     norm = sqrt(sum(value * value for value in values))
#     if not norm:
#         return ()
#     return tuple(value / norm for value in values)


# def _dot(left: tuple[float, ...], right: tuple[float, ...]) -> float:
#     if len(left) != len(right):
#         return 0.0
#     return sum(map(mul, left, right))


# def _embedding_config() -> tuple[str, str] | None:
#     api_key = os.getenv("GEMINI_API_KEY", "").strip()
#     if not api_key:
#         return None
#     model_id = os.getenv("GEMINI_EMBEDDING_MODEL", "").strip() or DEFAULT_EMBEDDING_MODEL
#     model_id = model_id.removeprefix("models/")
#     if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model_id):
#         return None
#     return api_key, model_id


# def _embedding_signature(config: tuple[str, str] | None) -> str:
#     if config is None:
#         return ""
#     api_key, model_id = config
#     key_hash = sha256(api_key.encode("utf-8")).hexdigest()[:12]
#     return f"{key_hash}:{model_id}:{EMBEDDING_DIM}"


# def _embedding_cache_path() -> Path:
#     return PDF_DIR.parent / ".embedding_cache.json"


# def _pdf_cache_path() -> Path:
#     return PDF_DIR.parent / ".pdf_cache.json"


# def _load_pdf_cache(cache_path: Path) -> dict[str, dict]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if not isinstance(data, dict) or data.get("version") != PDF_CACHE_VERSION or not isinstance(data.get("files"), dict):
#         return {}
#     return {
#         key: entry
#         for key, entry in data["files"].items()
#         if isinstance(key, str) and isinstance(entry, dict) and isinstance(entry.get("rules"), list)
#     }


# def _save_pdf_cache(cache_path: Path, entries: dict[str, dict]) -> None:
#     payload = {"version": PDF_CACHE_VERSION, "files": entries}
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _passage_embed_text(rule: dict) -> str:
#     return f"{rule['topic']}\n{rule['text']}"[:EMBEDDING_TEXT_LIMIT]


# def _text_hash(text: str) -> str:
#     return sha256(text.encode("utf-8")).hexdigest()


# def _load_embedding_cache(cache_path: Path, model_id: str) -> dict[str, tuple[float, ...]]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if (
#         not isinstance(data, dict)
#         or data.get("version") != 1
#         or data.get("model") != model_id
#         or data.get("dim") != EMBEDDING_DIM
#         or not isinstance(data.get("vectors"), dict)
#     ):
#         return {}
#     cached: dict[str, tuple[float, ...]] = {}
#     for key, values in data["vectors"].items():
#         if isinstance(key, str) and isinstance(values, list) and len(values) == EMBEDDING_DIM:
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 continue
#             if normalized:
#                 cached[key] = normalized
#     return cached


# def _save_embedding_cache(
#     cache_path: Path, model_id: str, vectors: dict[str, tuple[float, ...]]
# ) -> None:
#     payload = {
#         "version": 1,
#         "model": model_id,
#         "dim": EMBEDDING_DIM,
#         "vectors": {
#             key: [round(value, 6) for value in vector]
#             for key, vector in vectors.items()
#         },
#     }
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _batch_embed_texts(
#     texts: list[str], task_type: str, api_key: str, model_id: str
# ) -> list[tuple[float, ...]]:
#     vectors: list[tuple[float, ...]] = []
#     for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
#         batch = texts[start:start + EMBEDDING_BATCH_SIZE]
#         payload = {
#             "requests": [
#                 {
#                     "model": f"models/{model_id}",
#                     "content": {"parts": [{"text": text[:EMBEDDING_TEXT_LIMIT]}]},
#                     "taskType": task_type,
#                     "outputDimensionality": EMBEDDING_DIM,
#                 }
#                 for text in batch
#             ]
#         }
#         request = Request(
#             f"{EMBEDDING_API_ROOT}/{model_id}:batchEmbedContents",
#             data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
#             headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
#             method="POST",
#         )
#         try:
#             with urlopen(request, timeout=30) as response:
#                 response_data = json.load(response)
#         except HTTPError as error:
#             retry_after = 62.0
#             body_text = ""
#             if getattr(error, "fp", None) is not None:
#                 try:
#                     body_text = error.read().decode("utf-8", "ignore")
#                 except OSError:
#                     body_text = ""
#                 error.close()
#             if error.code == 429:
#                 match = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', body_text)
#                 if match:
#                     retry_after = max(5.0, float(match.group(1)) + 2.0)
#                 raise EmbeddingRateLimitError(
#                     "Đã chạm hạn mức tạo embedding.", retry_after=retry_after
#                 ) from None
#             raise EmbeddingError(f"Lỗi HTTP {error.code} khi tạo embedding.") from None
#         except (HTTPException, OSError, UnicodeError, json.JSONDecodeError):
#             raise EmbeddingError("Không thể kết nối dịch vụ embedding.") from None

#         embeddings = response_data.get("embeddings") if isinstance(response_data, dict) else None
#         if not isinstance(embeddings, list) or len(embeddings) != len(batch):
#             raise EmbeddingError("Phản hồi embedding không khớp số lượng đoạn.")
#         for item in embeddings:
#             values = item.get("values") if isinstance(item, dict) else None
#             if not isinstance(values, list) or not values:
#                 raise EmbeddingError("Vector embedding không hợp lệ.")
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 raise EmbeddingError("Vector embedding chứa giá trị không hợp lệ.") from None
#             if not normalized:
#                 raise EmbeddingError("Vector embedding có độ dài bằng 0.")
#             vectors.append(normalized)
#     return vectors


# def _build_embeddings(
#     rules: list[dict],
#     config: tuple[str, str] | None,
#     wait_on_rate_limit: bool = False,
#     verbose: bool = False,
# ) -> tuple[tuple[tuple[float, ...], ...] | None, str | None]:
#     if not rules or config is None:
#         return None, None
#     api_key, model_id = config
#     cache_path = _embedding_cache_path()
#     cached = _load_embedding_cache(cache_path, model_id)

#     passage_hashes: list[str] = []
#     missing_texts: dict[str, str] = {}
#     for rule in rules:
#         text = _passage_embed_text(rule)
#         digest = _text_hash(text)
#         passage_hashes.append(digest)
#         if digest not in cached and digest not in missing_texts:
#             missing_texts[digest] = text

#     missing_items = list(missing_texts.items())
#     if verbose:
#         print(f"Cần nhúng {len(missing_items)} đoạn mới (đã có cache {len(cached)} đoạn).")
#     index = 0
#     while index < len(missing_items):
#         batch = missing_items[index:index + EMBEDDING_BATCH_SIZE]
#         try:
#             new_vectors = _batch_embed_texts(
#                 [text for _, text in batch], "RETRIEVAL_DOCUMENT", api_key, model_id
#             )
#         except EmbeddingRateLimitError as error:
#             if not wait_on_rate_limit:
#                 return None, None
#             if verbose:
#                 print(f"Chạm hạn mức API, chờ {error.retry_after:.0f}s rồi chạy tiếp ({index}/{len(missing_items)}).")
#             time.sleep(error.retry_after)
#             continue
#         except EmbeddingError as error:
#             if verbose:
#                 print(f"Lỗi gọi embedding: {error}")
#             return None, None
#         for (digest, _), vector in zip(batch, new_vectors):
#             cached[digest] = vector
#         _save_embedding_cache(cache_path, model_id, cached)
#         index += len(batch)
#         if verbose:
#             print(f"Đã nhúng {index}/{len(missing_items)} đoạn.")

#     return tuple(cached[digest] for digest in passage_hashes), model_id


# def _embed_query(text: str, config: tuple[str, str] | None, expected_dim: int) -> tuple[float, ...] | None:
#     if config is None:
#         return None
#     api_key, model_id = config
#     try:
#         vectors = _batch_embed_texts([text], "RETRIEVAL_QUERY", api_key, model_id)
#     except EmbeddingError:
#         return None
#     vector = vectors[0]
#     return vector if len(vector) == expected_dim else None


# def _build_index(
#     rules: list[dict], warnings: list[str], embedding_config: tuple[str, str] | None = None
# ) -> _SearchIndex:
#     counts = [_features(rule["topic"] + "\n" + rule["text"]) for rule in rules]
#     frequencies = Counter(term for terms in counts for term in terms)
#     idf = {
#         term: 1 + log((1 + len(rules)) / (1 + frequency))
#         for term, frequency in frequencies.items()
#     }
#     filenames = tuple(sorted({rule["document"] for rule in rules}, key=lambda name: (-len(name), name)))
#     embeddings, embedding_model = _build_embeddings(rules, embedding_config)
#     return _SearchIndex(
#         rules,
#         tuple(warnings),
#         idf,
#         [_vector(terms, idf) for terms in counts],
#         filenames,
#         embeddings,
#         embedding_model,
#     )


# def _index() -> _SearchIndex:
#     global _cached_index
#     with _index_lock:
#         sources, warnings = _discover_sources()
#         embedding_config = _embedding_config()
#         signature = _embedding_signature(embedding_config)
#         if (
#             not warnings
#             and _cached_index is not None
#             and _cached_index[0] == sources
#             and _cached_index[1] == signature
#         ):
#             return _cached_index[2]

#         pdf_cache_path = _pdf_cache_path()
#         pdf_cache = _load_pdf_cache(pdf_cache_path) if sources else {}
#         updated_pdf_cache: dict[str, dict] = {}
#         pdf_cache_dirty = False

#         rules = []
#         for source in sources:
#             cache_key = str(source.path.resolve())
#             cached_entry = pdf_cache.get(cache_key)
#             if (
#                 cached_entry is not None
#                 and cached_entry.get("size") == source.size
#                 and cached_entry.get("modified_ns") == source.modified_ns
#                 and cached_entry.get("changed_ns") == source.changed_ns
#             ):
#                 cached_rules = cached_entry["rules"]
#                 rules.extend(cached_rules)
#                 updated_pdf_cache[cache_key] = cached_entry
#                 continue
#             try:
#                 parsed_rules = _read_pdf(source)
#                 rules.extend(parsed_rules)
#                 updated_pdf_cache[cache_key] = {
#                     "size": source.size,
#                     "modified_ns": source.modified_ns,
#                     "changed_ns": source.changed_ns,
#                     "rules": parsed_rules,
#                 }
#                 pdf_cache_dirty = True
#             except PdfIngestError as error:
#                 warnings.append(f"{source.path.name}: {error}")
#             except OSError:
#                 warnings.append(f"{source.path.name}: không đọc được tệp. Hãy thử lại.")

#         if sources and (pdf_cache_dirty or set(updated_pdf_cache) != set(pdf_cache)):
#             _save_pdf_cache(pdf_cache_path, updated_pdf_cache)

#         index = _build_index(rules, warnings, embedding_config)
#         # Retry files that were locked, incomplete or replaced on the next lookup.
#         if not warnings:
#             _cached_index = (sources, signature, index)
#         return index


# def _require_index() -> _SearchIndex:
#     index = _index()
#     if not index.rules:
#         message = "Chưa có PDF đọc được. Hãy thêm PDF có lớp văn bản vào data/pdfs."
#         raise RuleDataError(" ".join((message, *index.warnings)))
#     return index


# def load_rules() -> list[dict]:
#     """Trả các điều khoản đã đọc trong thư mục PDF."""
#     return [rule.copy() for rule in _require_index().rules]


# def index_warnings() -> tuple[str, ...]:
#     """Nạp chỉ mục và trả thông báo về các tệp chưa đọc được."""
#     return _index().warnings


# def retrieval_mode() -> str:
#     """Trả về chế độ tra cứu hiện tại ('hybrid' hoặc 'tfidf')."""
#     index = _index()
#     return "hybrid" if index.embeddings is not None else "tfidf"


# def _source_references(text: str, filenames: tuple[str, ...]) -> tuple[str, set[str]]:
#     selected = set()
#     for filename in filenames:
#         stem = _normalize(Path(filename).stem)
#         full_name = re.escape(_normalize(filename))
#         pattern = rf"\b{full_name}\b"
#         if " " in stem:
#             pattern += rf"|\b(?:trong|cua|tep|file|pdf) {re.escape(stem)}\b"
#         text, count = re.subn(pattern, " ", text)
#         if count:
#             selected.add(filename)
#     return " ".join(text.split()), selected


# def retrieve_whole_article(question: str) -> list[dict] | None:
#     """Trả toàn điều nếu xác định được một PDF chứa điều đó."""
#     normalized = _normalize(question)
#     if not CITATION.search(normalized):
#         return None

#     index = _require_index()
#     normalized, selected = _source_references(normalized, index.filenames)
#     citations = list(CITATION.finditer(normalized))
#     if len(citations) != 1:
#         return None
#     citation = citations[0]
#     if citation["before"] or citation["after"]:
#         return None

#     remainder = f"{normalized[:citation.start()]} {normalized[citation.end():]}"
#     if re.search(r"\d", remainder) or POINT_REFERENCE.search(remainder):
#         return None
#     if not WHOLE_ARTICLE_REQUEST.search(remainder) and set(remainder.split()) - WHOLE_ARTICLE_WORDS:
#         return None

#     matches = [
#         rule for rule in index.rules
#         if _normalize(str(rule["article"])) == citation["article"]
#         and (not selected or rule["document"] in selected)
#     ]
#     if len({rule["document"] for rule in matches}) > 1:
#         return None
#     return [rule.copy() for rule in matches]


# def asks_for_appearance(question: str) -> bool:
#     """Câu hỏi về hình dạng/màu sắc: nội dung nằm trong ảnh nên cần hiện trang PDF."""
#     return VISUAL_INTENT.search(_normalize(question)) is not None


# def retrieve(question: str, limit: int = 4) -> list[dict]:
#     """Xếp hạng các đoạn PDF theo kết hợp TF-IDF và embedding (hybrid)."""
#     if limit <= 0 or not question.strip():
#         return []

#     index = _require_index()
#     normalized, selected = _source_references(_normalize(question), index.filenames)
#     normalized = VISUAL_INTENT.sub(" ", normalized)
#     citations = [
#         (match["article"], match["before"] or match["after"])
#         for match in CITATION.finditer(normalized)
#     ]
#     features = _features(normalized)
#     query_tfidf = _vector(features, index.idf)

#     query_embedding: tuple[float, ...] | None = None
#     if index.embeddings:
#         query_embedding = _embed_query(
#             question.strip(), _embedding_config(), len(index.embeddings[0])
#         )

#     use_hybrid = index.embeddings is not None and query_embedding is not None
#     candidates: list[tuple[float, float, dict]] = []
#     for idx, (rule, tfidf_vector) in enumerate(zip(index.rules, index.vectors)):
#         if selected and rule["document"] not in selected:
#             continue
#         if citations:
#             article, clause = _normalize(str(rule["article"])), _normalize(str(rule["clause"]))
#             if not any(a == article and (c is None or c == clause) for a, c in citations):
#                 continue

#         overlap = len(query_tfidf.keys() & tfidf_vector.keys())
#         has_lexical_match = overlap >= min(2, len(features) or 1)
#         tfidf_score = sum(
#             weight * tfidf_vector.get(term, 0.0) for term, weight in query_tfidf.items()
#         )
#         emb_score = max(0.0, _dot(query_embedding, index.embeddings[idx])) if use_hybrid else 0.0

#         if not citations:
#             if use_hybrid:
#                 if not has_lexical_match and emb_score < MIN_EMBEDDING_SCORE:
#                     continue
#             elif not has_lexical_match:
#                 continue

#         candidates.append((tfidf_score, emb_score, rule))

#     if not candidates:
#         return []

#     if not use_hybrid:
#         ranked = [(tfidf_score, rule) for tfidf_score, _, rule in candidates]
#     else:
#         max_tfidf = max(tfidf_score for tfidf_score, _, _ in candidates)
#         ranked = [
#             (
#                 (1.0 - HYBRID_EMBEDDING_WEIGHT) * (tfidf_score / max_tfidf if max_tfidf > 0 else 0.0)
#                 + HYBRID_EMBEDDING_WEIGHT * emb_score,
#                 rule,
#             )
#             for tfidf_score, emb_score, rule in candidates
#         ]

#     ranked.sort(key=lambda pair: pair[0], reverse=True)
#     top = ranked[:limit]
#     if SIGN_TOPIC.search(normalized) and limit >= 3:
#         is_sign = lambda pair: SIGN_DOC_MARKER in pair[1]["document"].lower()
#         sign_ranked = [pair for pair in ranked if is_sign(pair)]
#         missing = min(2, len(sign_ranked)) - sum(1 for pair in top if is_sign(pair))
#         if missing > 0:
#             extras = [pair for pair in sign_ranked if pair not in top][:missing]
#             drop = [pair for pair in reversed(top) if not is_sign(pair)][: len(extras)]
#             top = [pair for pair in top if pair not in drop] + extras
#     return [rule.copy() for _, rule in top]


# def warm_embedding_cache(wait_on_rate_limit: bool = True, verbose: bool = False) -> bool:
#     """Tạo trước toàn bộ cache embedding (chờ giữa các đợt nếu gặp giới hạn Free Tier)."""
#     global _cached_index
#     rules = load_rules()
#     config = _embedding_config()
#     if config is None and verbose:
#         print("Không thấy GEMINI_API_KEY (kiểm tra file .env cạnh retrieval.py) hoặc tên model embedding không hợp lệ.")
#     embeddings, _ = _build_embeddings(rules, config, wait_on_rate_limit=wait_on_rate_limit, verbose=verbose)
#     if embeddings is not None:
#         with _index_lock:
#             _cached_index = None
#         return True
#     return False


# if __name__ == "__main__":
#     from dotenv import load_dotenv

#     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
#     print("Đang tạo cache embedding cho toàn bộ PDF (có thể mất vài phút nếu dùng Free Tier)…")
#     ok = warm_embedding_cache(wait_on_rate_limit=True, verbose=True)
#     print("Hoàn tất Hybrid Embedding!" if ok else "Chưa tạo được embedding (kiểm tra GEMINI_API_KEY hoặc kết nối).")

# from collections import Counter
# from dataclasses import dataclass, field
# from functools import lru_cache
# from hashlib import sha256
# from http.client import HTTPException
# import json
# from math import log, sqrt
# from operator import mul
# import os
# from pathlib import Path
# import re
# from stat import S_ISREG
# from threading import Lock
# import time
# from typing import Iterator
# import unicodedata
# from urllib.error import HTTPError
# from urllib.request import Request, urlopen

# from pypdf import PdfReader
# from pypdf.errors import PyPdfError

# PDF_DIR = Path(__file__).resolve().parent / "data" / "pdfs"
# EMBEDDING_API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
# DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
# EMBEDDING_DIM = 768
# EMBEDDING_BATCH_SIZE = 100
# EMBEDDING_TEXT_LIMIT = 6000
# MIN_EMBEDDING_SCORE = 0.55
# HYBRID_EMBEDDING_WEIGHT = 0.55
# STOP_WORDS = frozenset(
#     "a ay cac can con cua da dang day de dieu duoc em gi ha hoi khi "
#     "khong la lai luc minh mot nao neu nhu nhung o oi phai ra roi sao se tai "
#     "thi the theo toi trong tu va vay ve vi voi xin".split()
# )
# CITATION = re.compile(
#     r"\b(?:khoan (?P<before>\d+[a-z]?) )?dieu (?P<article>\d+[a-z]?)"
#     r"(?: khoan (?P<after>\d+[a-z]?))?\b"
# )
# WHOLE_ARTICLE_WORDS = frozenset(
#     "ban bao biet cac cho co cu cua cung day dinh doc du dung gi giup gom hay het "
#     "ke khoan khong la liet luat minh nao nhu noi nguyen quy sao so tat the thong "
#     "toan toi tra trich trong tung van ve vi xem xin".split()
# )
# WHOLE_ARTICLE_REQUEST = re.compile(r"\b(?:toan (?:bo|van)|nguyen van|tat ca cac khoan)\b")
# POINT_REFERENCE = re.compile(r"\bdiem [a-z]\b")
# PDF_CACHE_VERSION = 2
# SYNONYM_PHRASES: tuple[tuple[str, tuple[str, ...]], ...] = (
#     ("dau xe", ("do xe",)),
#     ("do xe", ("dau xe",)),
#     ("non bao hiem", ("mu bao hiem",)),
#     ("mu bao hiem", ("non bao hiem",)),
#     ("queo trai", ("re trai",)),
#     ("queo phai", ("re phai",)),
#     ("re trai", ("queo trai",)),
#     ("re phai", ("queo phai",)),
#     ("xe may", ("xe mo to", "xe gan may")),
#     ("hinh gi", ("hinh dang", "mau sac")),
# )


# ARTICLE_START = re.compile(
#     r"^Điều[ \t]+(\d+[a-zđ]?)[ \t]*(?:[.:][ \t]*(.*))?$", re.IGNORECASE
# )
# APPENDIX_START = re.compile(r"^Phụ[ \t]+lục[ \t]+([A-ZĐ])$", re.IGNORECASE)
# CLAUSE_START = re.compile(
#     r"^(?:Khoản[ \t]+)?(\d+[a-zđ]?)(?:\.(\d+)\.(?=[ \t]|$)|\.(?:\d+)?(?=[ \t]|$))(?:[ \t]+(.*)|$)",
#     re.IGNORECASE,
# )
# POINT_START = re.compile(r"^[a-zđ]\)[ \t]*", re.IGNORECASE)
# SECTION_START = re.compile(
#     r"^(?:Chương|Mục|Tiểu mục|Phần)[ \t]+(?:[IVXLCDM]+|\d+)(?:[ \t]*[.:]|$)",
#     re.IGNORECASE,
# )
# FOOTNOTE_START = re.compile(
#     r"^\d+[ \t]+(?:Khoản này|Điểm này|Điều này|Cụm từ|Tên của|"
#     r"Khoản \d+[a-zđ]?(?: và khoản \d+[a-zđ]?)? Điều \d+[a-zđ]? của Luật số)[ \t]+",
#     re.IGNORECASE,
# )
# PAGE_NUMBER = re.compile(r"(?:Trang[ \t]+)?\d+(?:[ \t]*/[ \t]*\d+)?", re.IGNORECASE)
# GAZETTE_HEADER = re.compile(r"^(?:\d+[ \t]+)?CÔNG BÁO[ \t]*(?:/|SỐ)", re.IGNORECASE)
# GAZETTE_CONTINUED = re.compile(r"^\(Tiếp theo Công báo số [^)]+\)$", re.IGNORECASE)
# GAZETTE_NEXT = re.compile(r"^\(Xem tiếp Công báo số [^)]+\)$", re.IGNORECASE)
# CONSOLIDATION_OFFICE = {"VĂN PHÒNG QUỐC HỘI", "VAN PHONG QUOC HQI"}
# CERTIFICATION = re.compile(r"(?:Xác thực văn bản hợp nhất|Xac thuc van ban hop nhat)[ •]*", re.IGNORECASE)


# class PdfIngestError(RuntimeError):
#     """Lỗi đọc hoặc nhận diện điều khoản trong tài liệu PDF."""


# @dataclass
# class _Article:
#     number: int | str
#     title: str
#     page: int
#     lines: list[tuple[int, str]] = field(default_factory=list)


# def _number(raw: str) -> int | str:
#     return int(raw) if raw.isdecimal() else raw.casefold()


# def _page_lines(text: str) -> Iterator[str]:
#     lines = [
#         normalized
#         for line in text.splitlines()
#         if (normalized := " ".join(unicodedata.normalize("NFC", line.replace("\x00", " ")).split()))
#     ]
#     first = 1 if lines and PAGE_NUMBER.fullmatch(lines[0]) else 0
#     last = len(lines) - 1 if lines and PAGE_NUMBER.fullmatch(lines[-1]) else len(lines)
#     first = next((index + 1 for index, line in enumerate(lines) if GAZETTE_CONTINUED.fullmatch(line)), first)
#     if any(CERTIFICATION.fullmatch(line) for line in lines[first:last]):
#         for index in range(last - 1, first - 1, -1):
#             if lines[index] in CONSOLIDATION_OFFICE:
#                 last = index
#                 break
#     for line in lines[first:last]:
#         if FOOTNOTE_START.match(line):
#             break
#         if not (GAZETTE_HEADER.match(line) or GAZETTE_NEXT.fullmatch(line)):
#             yield line


# def _extract_articles(reader: PdfReader) -> tuple[list[_Article], bool]:
#     articles: list[_Article] = []
#     current: _Article | None = None
#     has_text = False
#     for page_number, page in enumerate(reader.pages, 1):
#         try:
#             text = page.extract_text() or ""
#         except PyPdfError:
#             continue
#         has_text |= bool(text.strip())
#         for line in _page_lines(text):
#             heading = ARTICLE_START.match(line)
#             appendix = None if heading else APPENDIX_START.match(line)
#             if heading:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(_number(heading[1]), heading[2] or "", page_number)
#             elif appendix:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(f"Phụ lục {appendix[1].upper()}", "", page_number)
#             elif current is not None and SECTION_START.match(line):
#                 articles.append(current)
#                 current = None
#             elif current is not None:
#                 current.lines.append((page_number, line))
#     if current is not None:
#         articles.append(current)
#     return articles, has_text


# def _format_text(lines: list[str]) -> str:
#     groups: list[list[str]] = [[]]
#     for line in lines:
#         if POINT_START.match(line) and groups[-1]:
#             groups.append([])
#         groups[-1].append(line)
#     return "\n\n".join(" ".join(group) for group in groups if group)


# def _article_spans(
#     article: _Article,
# ) -> Iterator[tuple[str, int | str | None, int, int, str]]:
#     is_appendix = isinstance(article.number, str) and article.number.startswith("Phụ lục ")
#     if is_appendix:
#         letter = re.escape(article.number.removeprefix("Phụ lục "))
#         item_pattern = re.compile(rf"^({letter}(?:\.\d+(?:\.\d+)?|\d+(?:\.\d+)?))\.?[ \t]+(.*)$")
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := item_pattern.match(line)) is not None
#             and not (marker[2] and marker[2][0].islower())
#         ]
#     else:
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := CLAUSE_START.match(line)) is not None
#         ]
#     if not markers:
#         if article.lines:
#             yield (
#                 article.title,
#                 None,
#                 article.page,
#                 article.lines[-1][0],
#                 _format_text([line for _, line in article.lines]),
#             )
#         return

#     # The title can wrap onto a second line before the first numbered clause.
#     title = " ".join(
#         [article.title, *(line for _, line in article.lines[:markers[0][0]])]
#     ).strip()
#     ends = [offset for offset, _, _ in markers[1:]] + [len(article.lines)]
#     for (offset, page, marker), end in zip(markers, ends):
#         lines = [line for _, line in article.lines[offset + 1:end]]
#         if is_appendix:
#             if marker[2]:
#                 lines.insert(0, marker[2])
#             clause: int | str = marker[1]
#         else:
#             if marker[3]:
#                 lines.insert(0, marker[3])
#             if marker[2] is not None:
#                 clause = (
#                     _number(marker[2])
#                     if marker[1].casefold() == str(article.number).casefold()
#                     else f"{marker[1].casefold()}.{marker[2]}"
#                 )
#             else:
#                 clause = _number(marker[1])
#         if lines:
#             yield title, clause, page, article.lines[end - 1][0], _format_text(lines)


# def parse_pdf(path: Path) -> list[dict]:
#     """Đọc PDF có lớp văn bản và giữ toàn bộ các điểm trong mỗi khoản."""
#     try:
#         reader = PdfReader(path)
#         if reader.is_encrypted and not reader.decrypt(""):
#             raise PdfIngestError("PDF yêu cầu mật khẩu.")
#         articles, has_text = _extract_articles(reader)
#     except (OSError, PyPdfError, ValueError, KeyError, TypeError, IndexError, NotImplementedError) as error:
#         raise PdfIngestError("Không đọc được tệp PDF.") from error

#     if not has_text:
#         raise PdfIngestError("PDF không có lớp văn bản. Hãy dùng PDF có thể chọn chữ hoặc chạy OCR.")

#     namespace = sha256(path.name.casefold().encode("utf-8")).hexdigest()[:16]
#     ids: Counter[str] = Counter()
#     passages: list[dict] = []
#     for article in articles:
#         for topic, clause, first_page, last_page, text in _article_spans(article):
#             base_id = f"{namespace}:{article.number}"
#             if clause is not None:
#                 base_id += f"-{clause}"
#             ids[base_id] += 1
#             passage_id = base_id if ids[base_id] == 1 else f"{base_id}:{ids[base_id]}"
#             passages.append(
#                 {
#                     "id": passage_id,
#                     "document": path.name,
#                     "topic": topic or (
#                         str(article.number)
#                         if str(article.number).startswith("Phụ lục ")
#                         else f"Điều {article.number}"
#                     ),
#                     "article": article.number,
#                     "clause": clause,
#                     "point": None,
#                     "pdf_page": first_page,
#                     "pdf_end_page": last_page,
#                     "pdf_path": str(path.resolve()),
#                     "source_url": None,
#                     "text": text,
#                 }
#             )

#     if not passages:
#         raise PdfIngestError("Không tìm thấy điều khoản có nội dung trong PDF.")
#     return passages

# class RuleDataError(RuntimeError):
#     """Không có dữ liệu để tra cứu."""


# class EmbeddingError(RuntimeError):
#     """Lỗi khi tạo vector embedding từ Gemini API."""


# class EmbeddingRateLimitError(EmbeddingError):
#     """Vượt hạn mức tốc độ tạo embedding của Gemini API."""

#     def __init__(self, message: str, retry_after: float = 62.0) -> None:
#         super().__init__(message)
#         self.retry_after = retry_after


# @dataclass(frozen=True)
# class _FileVersion:
#     path: Path
#     size: int
#     modified_ns: int
#     changed_ns: int


# @dataclass(frozen=True)
# class _SearchIndex:
#     rules: list[dict]
#     warnings: tuple[str, ...]
#     idf: dict[str, float]
#     vectors: list[dict[str, float]]
#     filenames: tuple[str, ...]
#     embeddings: tuple[tuple[float, ...], ...] | None = None
#     embedding_model: str | None = None


# _index_lock = Lock()
# _cached_index: tuple[tuple[_FileVersion, ...], str, _SearchIndex] | None = None


# def _file_version(path: Path) -> _FileVersion | None:
#     try:
#         info = path.stat()
#     except FileNotFoundError:
#         return None
#     if not S_ISREG(info.st_mode):
#         return None
#     return _FileVersion(path, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


# def _discover_sources() -> tuple[tuple[_FileVersion, ...], list[str]]:
#     warnings = []
#     try:
#         paths = sorted(PDF_DIR.iterdir(), key=lambda path: (path.name.casefold(), path.name))
#     except FileNotFoundError:
#         return (), warnings
#     except OSError:
#         return (), ["Không thể quét thư mục data/pdfs."]

#     sources = []
#     for path in paths:
#         if path.suffix.casefold() != ".pdf":
#             continue
#         try:
#             version = _file_version(path)
#         except OSError:
#             warnings.append(f"{path.name}: không thể truy cập tệp.")
#             continue
#         if version is not None:
#             sources.append(version)
#     return tuple(sources), warnings


# @lru_cache(maxsize=64)
# def _read_pdf(version: _FileVersion) -> list[dict]:
#     rules = parse_pdf(version.path)
#     if _file_version(version.path) != version:
#         raise OSError("Tệp đã thay đổi trong khi đọc. Hãy thử lại.")
#     return rules


# def _normalize(text: str) -> str:
#     text = unicodedata.normalize("NFKD", text.casefold().replace("đ", "d"))
#     text = "".join(char for char in text if not unicodedata.combining(char))
#     return " ".join(re.findall(r"[a-z0-9]+", text))


# def _features(text: str) -> Counter[str]:
#     normalized = _normalize(text)
#     words = [word for word in normalized.split() if word not in STOP_WORDS]
#     counts = Counter(words)
#     counts.update(f"{left} {right}" for left, right in zip(words, words[1:]))
#     padded = f" {normalized} "
#     for phrase, aliases in SYNONYM_PHRASES:
#         if f" {phrase} " in padded:
#             for alias in aliases:
#                 alias_words = [word for word in alias.split() if word not in STOP_WORDS]
#                 counts.update(alias_words)
#                 counts.update(f"{left} {right}" for left, right in zip(alias_words, alias_words[1:]))
#     return counts


# def _vector(counts: Counter[str], idf: dict[str, float]) -> dict[str, float]:
#     weights = {
#         term: (1 + log(count)) * idf[term]
#         for term, count in counts.items()
#         if term in idf
#     }
#     norm = sqrt(sum(weight * weight for weight in weights.values()))
#     return {term: weight / norm for term, weight in weights.items()} if norm else {}


# def _l2_normalize(values: list[float] | tuple[float, ...]) -> tuple[float, ...]:
#     norm = sqrt(sum(value * value for value in values))
#     if not norm:
#         return ()
#     return tuple(value / norm for value in values)


# def _dot(left: tuple[float, ...], right: tuple[float, ...]) -> float:
#     if len(left) != len(right):
#         return 0.0
#     return sum(map(mul, left, right))


# def _embedding_config() -> tuple[str, str] | None:
#     api_key = os.getenv("GEMINI_API_KEY", "").strip()
#     if not api_key:
#         return None
#     model_id = os.getenv("GEMINI_EMBEDDING_MODEL", "").strip() or DEFAULT_EMBEDDING_MODEL
#     model_id = model_id.removeprefix("models/")
#     if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model_id):
#         return None
#     return api_key, model_id


# def _embedding_signature(config: tuple[str, str] | None) -> str:
#     if config is None:
#         return ""
#     api_key, model_id = config
#     key_hash = sha256(api_key.encode("utf-8")).hexdigest()[:12]
#     return f"{key_hash}:{model_id}:{EMBEDDING_DIM}"


# def _embedding_cache_path() -> Path:
#     return PDF_DIR.parent / ".embedding_cache.json"


# def _pdf_cache_path() -> Path:
#     return PDF_DIR.parent / ".pdf_cache.json"


# def _load_pdf_cache(cache_path: Path) -> dict[str, dict]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if not isinstance(data, dict) or data.get("version") != PDF_CACHE_VERSION or not isinstance(data.get("files"), dict):
#         return {}
#     return {
#         key: entry
#         for key, entry in data["files"].items()
#         if isinstance(key, str) and isinstance(entry, dict) and isinstance(entry.get("rules"), list)
#     }


# def _save_pdf_cache(cache_path: Path, entries: dict[str, dict]) -> None:
#     payload = {"version": PDF_CACHE_VERSION, "files": entries}
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _passage_embed_text(rule: dict) -> str:
#     return f"{rule['topic']}\n{rule['text']}"[:EMBEDDING_TEXT_LIMIT]


# def _text_hash(text: str) -> str:
#     return sha256(text.encode("utf-8")).hexdigest()


# def _load_embedding_cache(cache_path: Path, model_id: str) -> dict[str, tuple[float, ...]]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if (
#         not isinstance(data, dict)
#         or data.get("version") != 1
#         or data.get("model") != model_id
#         or data.get("dim") != EMBEDDING_DIM
#         or not isinstance(data.get("vectors"), dict)
#     ):
#         return {}
#     cached: dict[str, tuple[float, ...]] = {}
#     for key, values in data["vectors"].items():
#         if isinstance(key, str) and isinstance(values, list) and len(values) == EMBEDDING_DIM:
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 continue
#             if normalized:
#                 cached[key] = normalized
#     return cached


# def _save_embedding_cache(
#     cache_path: Path, model_id: str, vectors: dict[str, tuple[float, ...]]
# ) -> None:
#     payload = {
#         "version": 1,
#         "model": model_id,
#         "dim": EMBEDDING_DIM,
#         "vectors": {
#             key: [round(value, 6) for value in vector]
#             for key, vector in vectors.items()
#         },
#     }
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _batch_embed_texts(
#     texts: list[str], task_type: str, api_key: str, model_id: str
# ) -> list[tuple[float, ...]]:
#     vectors: list[tuple[float, ...]] = []
#     for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
#         batch = texts[start:start + EMBEDDING_BATCH_SIZE]
#         payload = {
#             "requests": [
#                 {
#                     "model": f"models/{model_id}",
#                     "content": {"parts": [{"text": text[:EMBEDDING_TEXT_LIMIT]}]},
#                     "taskType": task_type,
#                     "outputDimensionality": EMBEDDING_DIM,
#                 }
#                 for text in batch
#             ]
#         }
#         request = Request(
#             f"{EMBEDDING_API_ROOT}/{model_id}:batchEmbedContents",
#             data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
#             headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
#             method="POST",
#         )
#         try:
#             with urlopen(request, timeout=30) as response:
#                 response_data = json.load(response)
#         except HTTPError as error:
#             retry_after = 62.0
#             body_text = ""
#             if getattr(error, "fp", None) is not None:
#                 try:
#                     body_text = error.read().decode("utf-8", "ignore")
#                 except OSError:
#                     body_text = ""
#                 error.close()
#             if error.code == 429:
#                 match = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', body_text)
#                 if match:
#                     retry_after = max(5.0, float(match.group(1)) + 2.0)
#                 raise EmbeddingRateLimitError(
#                     "Đã chạm hạn mức tạo embedding.", retry_after=retry_after
#                 ) from None
#             raise EmbeddingError(f"Lỗi HTTP {error.code} khi tạo embedding.") from None
#         except (HTTPException, OSError, UnicodeError, json.JSONDecodeError):
#             raise EmbeddingError("Không thể kết nối dịch vụ embedding.") from None

#         embeddings = response_data.get("embeddings") if isinstance(response_data, dict) else None
#         if not isinstance(embeddings, list) or len(embeddings) != len(batch):
#             raise EmbeddingError("Phản hồi embedding không khớp số lượng đoạn.")
#         for item in embeddings:
#             values = item.get("values") if isinstance(item, dict) else None
#             if not isinstance(values, list) or not values:
#                 raise EmbeddingError("Vector embedding không hợp lệ.")
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 raise EmbeddingError("Vector embedding chứa giá trị không hợp lệ.") from None
#             if not normalized:
#                 raise EmbeddingError("Vector embedding có độ dài bằng 0.")
#             vectors.append(normalized)
#     return vectors


# def _build_embeddings(
#     rules: list[dict],
#     config: tuple[str, str] | None,
#     wait_on_rate_limit: bool = False,
# ) -> tuple[tuple[tuple[float, ...], ...] | None, str | None]:
#     if not rules or config is None:
#         return None, None
#     api_key, model_id = config
#     cache_path = _embedding_cache_path()
#     cached = _load_embedding_cache(cache_path, model_id)

#     passage_hashes: list[str] = []
#     missing_texts: dict[str, str] = {}
#     for rule in rules:
#         text = _passage_embed_text(rule)
#         digest = _text_hash(text)
#         passage_hashes.append(digest)
#         if digest not in cached and digest not in missing_texts:
#             missing_texts[digest] = text

#     missing_items = list(missing_texts.items())
#     index = 0
#     while index < len(missing_items):
#         batch = missing_items[index:index + EMBEDDING_BATCH_SIZE]
#         try:
#             new_vectors = _batch_embed_texts(
#                 [text for _, text in batch], "RETRIEVAL_DOCUMENT", api_key, model_id
#             )
#         except EmbeddingRateLimitError as error:
#             if not wait_on_rate_limit:
#                 return None, None
#             time.sleep(error.retry_after)
#             continue
#         except EmbeddingError:
#             return None, None
#         for (digest, _), vector in zip(batch, new_vectors):
#             cached[digest] = vector
#         _save_embedding_cache(cache_path, model_id, cached)
#         index += len(batch)

#     return tuple(cached[digest] for digest in passage_hashes), model_id


# def _embed_query(text: str, config: tuple[str, str] | None, expected_dim: int) -> tuple[float, ...] | None:
#     if config is None:
#         return None
#     api_key, model_id = config
#     try:
#         vectors = _batch_embed_texts([text], "RETRIEVAL_QUERY", api_key, model_id)
#     except EmbeddingError:
#         return None
#     vector = vectors[0]
#     return vector if len(vector) == expected_dim else None


# def _build_index(
#     rules: list[dict], warnings: list[str], embedding_config: tuple[str, str] | None = None
# ) -> _SearchIndex:
#     counts = [_features(rule["topic"] + "\n" + rule["text"]) for rule in rules]
#     frequencies = Counter(term for terms in counts for term in terms)
#     idf = {
#         term: 1 + log((1 + len(rules)) / (1 + frequency))
#         for term, frequency in frequencies.items()
#     }
#     filenames = tuple(sorted({rule["document"] for rule in rules}, key=lambda name: (-len(name), name)))
#     embeddings, embedding_model = _build_embeddings(rules, embedding_config)
#     return _SearchIndex(
#         rules,
#         tuple(warnings),
#         idf,
#         [_vector(terms, idf) for terms in counts],
#         filenames,
#         embeddings,
#         embedding_model,
#     )


# def _index() -> _SearchIndex:
#     global _cached_index
#     with _index_lock:
#         sources, warnings = _discover_sources()
#         embedding_config = _embedding_config()
#         signature = _embedding_signature(embedding_config)
#         if (
#             not warnings
#             and _cached_index is not None
#             and _cached_index[0] == sources
#             and _cached_index[1] == signature
#         ):
#             return _cached_index[2]

#         pdf_cache_path = _pdf_cache_path()
#         pdf_cache = _load_pdf_cache(pdf_cache_path) if sources else {}
#         updated_pdf_cache: dict[str, dict] = {}
#         pdf_cache_dirty = False

#         rules = []
#         for source in sources:
#             cache_key = str(source.path.resolve())
#             cached_entry = pdf_cache.get(cache_key)
#             if (
#                 cached_entry is not None
#                 and cached_entry.get("size") == source.size
#                 and cached_entry.get("modified_ns") == source.modified_ns
#                 and cached_entry.get("changed_ns") == source.changed_ns
#             ):
#                 cached_rules = cached_entry["rules"]
#                 rules.extend(cached_rules)
#                 updated_pdf_cache[cache_key] = cached_entry
#                 continue
#             try:
#                 parsed_rules = _read_pdf(source)
#                 rules.extend(parsed_rules)
#                 updated_pdf_cache[cache_key] = {
#                     "size": source.size,
#                     "modified_ns": source.modified_ns,
#                     "changed_ns": source.changed_ns,
#                     "rules": parsed_rules,
#                 }
#                 pdf_cache_dirty = True
#             except PdfIngestError as error:
#                 warnings.append(f"{source.path.name}: {error}")
#             except OSError:
#                 warnings.append(f"{source.path.name}: không đọc được tệp. Hãy thử lại.")

#         if sources and (pdf_cache_dirty or set(updated_pdf_cache) != set(pdf_cache)):
#             _save_pdf_cache(pdf_cache_path, updated_pdf_cache)

#         index = _build_index(rules, warnings, embedding_config)
#         # Retry files that were locked, incomplete or replaced on the next lookup.
#         if not warnings:
#             _cached_index = (sources, signature, index)
#         return index


# def _require_index() -> _SearchIndex:
#     index = _index()
#     if not index.rules:
#         message = "Chưa có PDF đọc được. Hãy thêm PDF có lớp văn bản vào data/pdfs."
#         raise RuleDataError(" ".join((message, *index.warnings)))
#     return index


# def load_rules() -> list[dict]:
#     """Trả các điều khoản đã đọc trong thư mục PDF."""
#     return [rule.copy() for rule in _require_index().rules]


# def index_warnings() -> tuple[str, ...]:
#     """Nạp chỉ mục và trả thông báo về các tệp chưa đọc được."""
#     return _index().warnings


# def retrieval_mode() -> str:
#     """Trả về chế độ tra cứu hiện tại ('hybrid' hoặc 'tfidf')."""
#     index = _index()
#     return "hybrid" if index.embeddings is not None else "tfidf"


# def _source_references(text: str, filenames: tuple[str, ...]) -> tuple[str, set[str]]:
#     selected = set()
#     for filename in filenames:
#         stem = _normalize(Path(filename).stem)
#         full_name = re.escape(_normalize(filename))
#         pattern = rf"\b{full_name}\b"
#         if " " in stem:
#             pattern += rf"|\b(?:trong|cua|tep|file|pdf) {re.escape(stem)}\b"
#         text, count = re.subn(pattern, " ", text)
#         if count:
#             selected.add(filename)
#     return " ".join(text.split()), selected


# def retrieve_whole_article(question: str) -> list[dict] | None:
#     """Trả toàn điều nếu xác định được một PDF chứa điều đó."""
#     normalized = _normalize(question)
#     if not CITATION.search(normalized):
#         return None

#     index = _require_index()
#     normalized, selected = _source_references(normalized, index.filenames)
#     citations = list(CITATION.finditer(normalized))
#     if len(citations) != 1:
#         return None
#     citation = citations[0]
#     if citation["before"] or citation["after"]:
#         return None

#     remainder = f"{normalized[:citation.start()]} {normalized[citation.end():]}"
#     if re.search(r"\d", remainder) or POINT_REFERENCE.search(remainder):
#         return None
#     if not WHOLE_ARTICLE_REQUEST.search(remainder) and set(remainder.split()) - WHOLE_ARTICLE_WORDS:
#         return None

#     matches = [
#         rule for rule in index.rules
#         if _normalize(str(rule["article"])) == citation["article"]
#         and (not selected or rule["document"] in selected)
#     ]
#     if len({rule["document"] for rule in matches}) > 1:
#         return None
#     return [rule.copy() for rule in matches]


# def retrieve(question: str, limit: int = 4) -> list[dict]:
#     """Xếp hạng các đoạn PDF theo kết hợp TF-IDF và embedding (hybrid)."""
#     if limit <= 0 or not question.strip():
#         return []

#     index = _require_index()
#     normalized, selected = _source_references(_normalize(question), index.filenames)
#     citations = [
#         (match["article"], match["before"] or match["after"])
#         for match in CITATION.finditer(normalized)
#     ]
#     features = _features(normalized)
#     query_tfidf = _vector(features, index.idf)

#     query_embedding: tuple[float, ...] | None = None
#     if index.embeddings:
#         query_embedding = _embed_query(
#             question.strip(), _embedding_config(), len(index.embeddings[0])
#         )

#     use_hybrid = index.embeddings is not None and query_embedding is not None
#     candidates: list[tuple[float, float, dict]] = []
#     for idx, (rule, tfidf_vector) in enumerate(zip(index.rules, index.vectors)):
#         if selected and rule["document"] not in selected:
#             continue
#         if citations:
#             article, clause = _normalize(str(rule["article"])), _normalize(str(rule["clause"]))
#             if not any(a == article and (c is None or c == clause) for a, c in citations):
#                 continue

#         overlap = len(query_tfidf.keys() & tfidf_vector.keys())
#         has_lexical_match = overlap >= min(2, len(features) or 1)
#         tfidf_score = sum(
#             weight * tfidf_vector.get(term, 0.0) for term, weight in query_tfidf.items()
#         )
#         emb_score = max(0.0, _dot(query_embedding, index.embeddings[idx])) if use_hybrid else 0.0

#         if not citations:
#             if use_hybrid:
#                 if not has_lexical_match and emb_score < MIN_EMBEDDING_SCORE:
#                     continue
#             elif not has_lexical_match:
#                 continue

#         candidates.append((tfidf_score, emb_score, rule))

#     if not candidates:
#         return []

#     if not use_hybrid:
#         ranked = [(tfidf_score, rule) for tfidf_score, _, rule in candidates]
#     else:
#         max_tfidf = max(tfidf_score for tfidf_score, _, _ in candidates)
#         ranked = [
#             (
#                 (1.0 - HYBRID_EMBEDDING_WEIGHT) * (tfidf_score / max_tfidf if max_tfidf > 0 else 0.0)
#                 + HYBRID_EMBEDDING_WEIGHT * emb_score,
#                 rule,
#             )
#             for tfidf_score, emb_score, rule in candidates
#         ]

#     ranked.sort(key=lambda pair: pair[0], reverse=True)
#     return [rule.copy() for _, rule in ranked[:limit]]


# def warm_embedding_cache(wait_on_rate_limit: bool = True) -> bool:
#     """Tạo trước toàn bộ cache embedding (chờ giữa các đợt nếu gặp giới hạn Free Tier)."""
#     global _cached_index
#     rules = load_rules()
#     config = _embedding_config()
#     embeddings, _ = _build_embeddings(rules, config, wait_on_rate_limit=wait_on_rate_limit)
#     if embeddings is not None:
#         with _index_lock:
#             _cached_index = None
#         return True
#     return False


# if __name__ == "__main__":
#     from dotenv import load_dotenv

#     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
#     print("Đang tạo cache embedding cho toàn bộ PDF (có thể mất vài phút nếu dùng Free Tier)…")
#     ok = warm_embedding_cache(wait_on_rate_limit=True)
#     print("Hoàn tất Hybrid Embedding!" if ok else "Chưa tạo được embedding (kiểm tra GEMINI_API_KEY hoặc kết nối).")

# from collections import Counter
# from dataclasses import dataclass, field
# from functools import lru_cache
# from hashlib import sha256
# from http.client import HTTPException
# import json
# from math import log, sqrt
# from operator import mul
# import os
# from pathlib import Path
# import re
# from stat import S_ISREG
# from threading import Lock
# import time
# from typing import Iterator
# import unicodedata
# from urllib.error import HTTPError
# from urllib.request import Request, urlopen

# from pypdf import PdfReader
# from pypdf.errors import PyPdfError

# PDF_DIR = Path(__file__).resolve().parent / "data" / "pdfs"
# EMBEDDING_API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
# DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
# EMBEDDING_DIM = 768
# EMBEDDING_BATCH_SIZE = 100
# EMBEDDING_TEXT_LIMIT = 6000
# MIN_EMBEDDING_SCORE = 0.55
# HYBRID_EMBEDDING_WEIGHT = 0.55
# STOP_WORDS = frozenset(
#     "a ay cac can con cua da dang day de dieu duoc em gi ha hoi khi "
#     "khong la lai luc minh mot nao neu nhu nhung o oi phai ra roi sao se tai "
#     "thi the theo toi trong tu va vay ve vi voi xin".split()
# )
# CITATION = re.compile(
#     r"\b(?:khoan (?P<before>\d+[a-z]?) )?dieu (?P<article>\d+[a-z]?)"
#     r"(?: khoan (?P<after>\d+[a-z]?))?\b"
# )
# WHOLE_ARTICLE_WORDS = frozenset(
#     "ban bao biet cac cho co cu cua cung day dinh doc du dung gi giup gom hay het "
#     "ke khoan khong la liet luat minh nao nhu noi nguyen quy sao so tat the thong "
#     "toan toi tra trich trong tung van ve vi xem xin".split()
# )
# WHOLE_ARTICLE_REQUEST = re.compile(r"\b(?:toan (?:bo|van)|nguyen van|tat ca cac khoan)\b")
# POINT_REFERENCE = re.compile(r"\bdiem [a-z]\b")
# PDF_CACHE_VERSION = 2
# SYNONYM_PHRASES: tuple[tuple[str, tuple[str, ...]], ...] = (
#     ("dau xe", ("do xe",)),
#     ("do xe", ("dau xe",)),
#     ("non bao hiem", ("mu bao hiem",)),
#     ("mu bao hiem", ("non bao hiem",)),
#     ("queo trai", ("re trai",)),
#     ("queo phai", ("re phai",)),
#     ("re trai", ("queo trai",)),
#     ("re phai", ("queo phai",)),
#     ("xe may", ("xe mo to", "xe gan may")),
#     ("cam dau xe", ("cam do xe", "p 131", "p 130")),
#     ("cam do xe", ("p 131", "p 130")),
# )


# # Câu hỏi về hình dạng biển/vạch: bỏ cụm này khỏi TF-IDF (chữ "hình", "màu" xuất hiện khắp
# # phần vạch kẻ đường và kéo sai đoạn); hình thật nằm trong ảnh của PDF nên app sẽ hiện trang PDF.
# VISUAL_INTENT = re.compile(r"\b(?:hinh gi|hinh dang|hinh ve|mau gi|trong nhu the nao|nhin nhu the nao)\b")
# ARTICLE_START = re.compile(
#     r"^Điều[ \t]+(\d+[a-zđ]?)[ \t]*(?:[.:][ \t]*(.*))?$", re.IGNORECASE
# )
# APPENDIX_START = re.compile(r"^Phụ[ \t]+lục[ \t]+([A-ZĐ])$", re.IGNORECASE)
# CLAUSE_START = re.compile(
#     r"^(?:Khoản[ \t]+)?(\d+[a-zđ]?)(?:\.(\d+)\.(?=[ \t]|$)|\.(?:\d+)?(?=[ \t]|$))(?:[ \t]+(.*)|$)",
#     re.IGNORECASE,
# )
# POINT_START = re.compile(r"^[a-zđ]\)[ \t]*", re.IGNORECASE)
# SECTION_START = re.compile(
#     r"^(?:Chương|Mục|Tiểu mục|Phần)[ \t]+(?:[IVXLCDM]+|\d+)(?:[ \t]*[.:]|$)",
#     re.IGNORECASE,
# )
# FOOTNOTE_START = re.compile(
#     r"^\d+[ \t]+(?:Khoản này|Điểm này|Điều này|Cụm từ|Tên của|"
#     r"Khoản \d+[a-zđ]?(?: và khoản \d+[a-zđ]?)? Điều \d+[a-zđ]? của Luật số)[ \t]+",
#     re.IGNORECASE,
# )
# PAGE_NUMBER = re.compile(r"(?:Trang[ \t]+)?\d+(?:[ \t]*/[ \t]*\d+)?", re.IGNORECASE)
# GAZETTE_HEADER = re.compile(r"^(?:\d+[ \t]+)?CÔNG BÁO[ \t]*(?:/|SỐ)", re.IGNORECASE)
# GAZETTE_CONTINUED = re.compile(r"^\(Tiếp theo Công báo số [^)]+\)$", re.IGNORECASE)
# GAZETTE_NEXT = re.compile(r"^\(Xem tiếp Công báo số [^)]+\)$", re.IGNORECASE)
# CONSOLIDATION_OFFICE = {"VĂN PHÒNG QUỐC HỘI", "VAN PHONG QUOC HQI"}
# CERTIFICATION = re.compile(r"(?:Xác thực văn bản hợp nhất|Xac thuc van ban hop nhat)[ •]*", re.IGNORECASE)


# class PdfIngestError(RuntimeError):
#     """Lỗi đọc hoặc nhận diện điều khoản trong tài liệu PDF."""


# @dataclass
# class _Article:
#     number: int | str
#     title: str
#     page: int
#     lines: list[tuple[int, str]] = field(default_factory=list)


# def _number(raw: str) -> int | str:
#     return int(raw) if raw.isdecimal() else raw.casefold()


# def _page_lines(text: str) -> Iterator[str]:
#     lines = [
#         normalized
#         for line in text.splitlines()
#         if (normalized := " ".join(unicodedata.normalize("NFC", line.replace("\x00", " ")).split()))
#     ]
#     first = 1 if lines and PAGE_NUMBER.fullmatch(lines[0]) else 0
#     last = len(lines) - 1 if lines and PAGE_NUMBER.fullmatch(lines[-1]) else len(lines)
#     first = next((index + 1 for index, line in enumerate(lines) if GAZETTE_CONTINUED.fullmatch(line)), first)
#     if any(CERTIFICATION.fullmatch(line) for line in lines[first:last]):
#         for index in range(last - 1, first - 1, -1):
#             if lines[index] in CONSOLIDATION_OFFICE:
#                 last = index
#                 break
#     for line in lines[first:last]:
#         if FOOTNOTE_START.match(line):
#             break
#         if not (GAZETTE_HEADER.match(line) or GAZETTE_NEXT.fullmatch(line)):
#             yield line


# def _extract_articles(reader: PdfReader) -> tuple[list[_Article], bool]:
#     articles: list[_Article] = []
#     current: _Article | None = None
#     has_text = False
#     for page_number, page in enumerate(reader.pages, 1):
#         try:
#             text = page.extract_text() or ""
#         except PyPdfError:
#             continue
#         has_text |= bool(text.strip())
#         for line in _page_lines(text):
#             heading = ARTICLE_START.match(line)
#             appendix = None if heading else APPENDIX_START.match(line)
#             if heading:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(_number(heading[1]), heading[2] or "", page_number)
#             elif appendix:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(f"Phụ lục {appendix[1].upper()}", "", page_number)
#             elif current is not None and SECTION_START.match(line):
#                 articles.append(current)
#                 current = None
#             elif current is not None:
#                 current.lines.append((page_number, line))
#     if current is not None:
#         articles.append(current)
#     return articles, has_text


# def _format_text(lines: list[str]) -> str:
#     groups: list[list[str]] = [[]]
#     for line in lines:
#         if POINT_START.match(line) and groups[-1]:
#             groups.append([])
#         groups[-1].append(line)
#     return "\n\n".join(" ".join(group) for group in groups if group)


# def _article_spans(
#     article: _Article,
# ) -> Iterator[tuple[str, int | str | None, int, int, str]]:
#     is_appendix = isinstance(article.number, str) and article.number.startswith("Phụ lục ")
#     if is_appendix:
#         letter = re.escape(article.number.removeprefix("Phụ lục "))
#         item_pattern = re.compile(rf"^({letter}(?:\.\d+(?:\.\d+)?|\d+(?:\.\d+)?))\.?[ \t]+(.*)$")
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := item_pattern.match(line)) is not None
#             and not (marker[2] and marker[2][0].islower())
#         ]
#     else:
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := CLAUSE_START.match(line)) is not None
#         ]
#     if not markers:
#         if article.lines:
#             yield (
#                 article.title,
#                 None,
#                 article.page,
#                 article.lines[-1][0],
#                 _format_text([line for _, line in article.lines]),
#             )
#         return

#     # The title can wrap onto a second line before the first numbered clause.
#     title = " ".join(
#         [article.title, *(line for _, line in article.lines[:markers[0][0]])]
#     ).strip()
#     ends = [offset for offset, _, _ in markers[1:]] + [len(article.lines)]
#     for (offset, page, marker), end in zip(markers, ends):
#         lines = [line for _, line in article.lines[offset + 1:end]]
#         if is_appendix:
#             if marker[2]:
#                 lines.insert(0, marker[2])
#             clause: int | str = marker[1]
#         else:
#             if marker[3]:
#                 lines.insert(0, marker[3])
#             if marker[2] is not None:
#                 clause = (
#                     _number(marker[2])
#                     if marker[1].casefold() == str(article.number).casefold()
#                     else f"{marker[1].casefold()}.{marker[2]}"
#                 )
#             else:
#                 clause = _number(marker[1])
#         if lines:
#             yield title, clause, page, article.lines[end - 1][0], _format_text(lines)


# def parse_pdf(path: Path) -> list[dict]:
#     """Đọc PDF có lớp văn bản và giữ toàn bộ các điểm trong mỗi khoản."""
#     try:
#         reader = PdfReader(path)
#         if reader.is_encrypted and not reader.decrypt(""):
#             raise PdfIngestError("PDF yêu cầu mật khẩu.")
#         articles, has_text = _extract_articles(reader)
#     except (OSError, PyPdfError, ValueError, KeyError, TypeError, IndexError, NotImplementedError) as error:
#         raise PdfIngestError("Không đọc được tệp PDF.") from error

#     if not has_text:
#         raise PdfIngestError("PDF không có lớp văn bản. Hãy dùng PDF có thể chọn chữ hoặc chạy OCR.")

#     namespace = sha256(path.name.casefold().encode("utf-8")).hexdigest()[:16]
#     ids: Counter[str] = Counter()
#     passages: list[dict] = []
#     for article in articles:
#         for topic, clause, first_page, last_page, text in _article_spans(article):
#             base_id = f"{namespace}:{article.number}"
#             if clause is not None:
#                 base_id += f"-{clause}"
#             ids[base_id] += 1
#             passage_id = base_id if ids[base_id] == 1 else f"{base_id}:{ids[base_id]}"
#             passages.append(
#                 {
#                     "id": passage_id,
#                     "document": path.name,
#                     "topic": topic or (
#                         str(article.number)
#                         if str(article.number).startswith("Phụ lục ")
#                         else f"Điều {article.number}"
#                     ),
#                     "article": article.number,
#                     "clause": clause,
#                     "point": None,
#                     "pdf_page": first_page,
#                     "pdf_end_page": last_page,
#                     "pdf_path": str(path.resolve()),
#                     "source_url": None,
#                     "text": text,
#                 }
#             )

#     if not passages:
#         raise PdfIngestError("Không tìm thấy điều khoản có nội dung trong PDF.")
#     return passages

# class RuleDataError(RuntimeError):
#     """Không có dữ liệu để tra cứu."""


# class EmbeddingError(RuntimeError):
#     """Lỗi khi tạo vector embedding từ Gemini API."""


# class EmbeddingRateLimitError(EmbeddingError):
#     """Vượt hạn mức tốc độ tạo embedding của Gemini API."""

#     def __init__(self, message: str, retry_after: float = 62.0) -> None:
#         super().__init__(message)
#         self.retry_after = retry_after


# @dataclass(frozen=True)
# class _FileVersion:
#     path: Path
#     size: int
#     modified_ns: int
#     changed_ns: int


# @dataclass(frozen=True)
# class _SearchIndex:
#     rules: list[dict]
#     warnings: tuple[str, ...]
#     idf: dict[str, float]
#     vectors: list[dict[str, float]]
#     filenames: tuple[str, ...]
#     embeddings: tuple[tuple[float, ...], ...] | None = None
#     embedding_model: str | None = None


# _index_lock = Lock()
# _cached_index: tuple[tuple[_FileVersion, ...], str, _SearchIndex] | None = None


# def _file_version(path: Path) -> _FileVersion | None:
#     try:
#         info = path.stat()
#     except FileNotFoundError:
#         return None
#     if not S_ISREG(info.st_mode):
#         return None
#     return _FileVersion(path, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


# def _discover_sources() -> tuple[tuple[_FileVersion, ...], list[str]]:
#     warnings = []
#     try:
#         paths = sorted(PDF_DIR.iterdir(), key=lambda path: (path.name.casefold(), path.name))
#     except FileNotFoundError:
#         return (), warnings
#     except OSError:
#         return (), ["Không thể quét thư mục data/pdfs."]

#     sources = []
#     for path in paths:
#         if path.suffix.casefold() != ".pdf":
#             continue
#         try:
#             version = _file_version(path)
#         except OSError:
#             warnings.append(f"{path.name}: không thể truy cập tệp.")
#             continue
#         if version is not None:
#             sources.append(version)
#     return tuple(sources), warnings


# @lru_cache(maxsize=64)
# def _read_pdf(version: _FileVersion) -> list[dict]:
#     rules = parse_pdf(version.path)
#     if _file_version(version.path) != version:
#         raise OSError("Tệp đã thay đổi trong khi đọc. Hãy thử lại.")
#     return rules


# def _normalize(text: str) -> str:
#     text = unicodedata.normalize("NFKD", text.casefold().replace("đ", "d"))
#     text = "".join(char for char in text if not unicodedata.combining(char))
#     return " ".join(re.findall(r"[a-z0-9]+", text))


# def _features(text: str) -> Counter[str]:
#     normalized = _normalize(text)
#     words = [word for word in normalized.split() if word not in STOP_WORDS]
#     counts = Counter(words)
#     counts.update(f"{left} {right}" for left, right in zip(words, words[1:]))
#     padded = f" {normalized} "
#     for phrase, aliases in SYNONYM_PHRASES:
#         if f" {phrase} " in padded:
#             for alias in aliases:
#                 alias_words = [word for word in alias.split() if word not in STOP_WORDS]
#                 counts.update(alias_words)
#                 counts.update(f"{left} {right}" for left, right in zip(alias_words, alias_words[1:]))
#     return counts


# def _vector(counts: Counter[str], idf: dict[str, float]) -> dict[str, float]:
#     weights = {
#         term: (1 + log(count)) * idf[term]
#         for term, count in counts.items()
#         if term in idf
#     }
#     norm = sqrt(sum(weight * weight for weight in weights.values()))
#     return {term: weight / norm for term, weight in weights.items()} if norm else {}


# def _l2_normalize(values: list[float] | tuple[float, ...]) -> tuple[float, ...]:
#     norm = sqrt(sum(value * value for value in values))
#     if not norm:
#         return ()
#     return tuple(value / norm for value in values)


# def _dot(left: tuple[float, ...], right: tuple[float, ...]) -> float:
#     if len(left) != len(right):
#         return 0.0
#     return sum(map(mul, left, right))


# def _embedding_config() -> tuple[str, str] | None:
#     api_key = os.getenv("GEMINI_API_KEY", "").strip()
#     if not api_key:
#         return None
#     model_id = os.getenv("GEMINI_EMBEDDING_MODEL", "").strip() or DEFAULT_EMBEDDING_MODEL
#     model_id = model_id.removeprefix("models/")
#     if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model_id):
#         return None
#     return api_key, model_id


# def _embedding_signature(config: tuple[str, str] | None) -> str:
#     if config is None:
#         return ""
#     api_key, model_id = config
#     key_hash = sha256(api_key.encode("utf-8")).hexdigest()[:12]
#     return f"{key_hash}:{model_id}:{EMBEDDING_DIM}"


# def _embedding_cache_path() -> Path:
#     return PDF_DIR.parent / ".embedding_cache.json"


# def _pdf_cache_path() -> Path:
#     return PDF_DIR.parent / ".pdf_cache.json"


# def _load_pdf_cache(cache_path: Path) -> dict[str, dict]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if not isinstance(data, dict) or data.get("version") != PDF_CACHE_VERSION or not isinstance(data.get("files"), dict):
#         return {}
#     return {
#         key: entry
#         for key, entry in data["files"].items()
#         if isinstance(key, str) and isinstance(entry, dict) and isinstance(entry.get("rules"), list)
#     }


# def _save_pdf_cache(cache_path: Path, entries: dict[str, dict]) -> None:
#     payload = {"version": PDF_CACHE_VERSION, "files": entries}
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _passage_embed_text(rule: dict) -> str:
#     return f"{rule['topic']}\n{rule['text']}"[:EMBEDDING_TEXT_LIMIT]


# def _text_hash(text: str) -> str:
#     return sha256(text.encode("utf-8")).hexdigest()


# def _load_embedding_cache(cache_path: Path, model_id: str) -> dict[str, tuple[float, ...]]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if (
#         not isinstance(data, dict)
#         or data.get("version") != 1
#         or data.get("model") != model_id
#         or data.get("dim") != EMBEDDING_DIM
#         or not isinstance(data.get("vectors"), dict)
#     ):
#         return {}
#     cached: dict[str, tuple[float, ...]] = {}
#     for key, values in data["vectors"].items():
#         if isinstance(key, str) and isinstance(values, list) and len(values) == EMBEDDING_DIM:
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 continue
#             if normalized:
#                 cached[key] = normalized
#     return cached


# def _save_embedding_cache(
#     cache_path: Path, model_id: str, vectors: dict[str, tuple[float, ...]]
# ) -> None:
#     payload = {
#         "version": 1,
#         "model": model_id,
#         "dim": EMBEDDING_DIM,
#         "vectors": {
#             key: [round(value, 6) for value in vector]
#             for key, vector in vectors.items()
#         },
#     }
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _batch_embed_texts(
#     texts: list[str], task_type: str, api_key: str, model_id: str
# ) -> list[tuple[float, ...]]:
#     vectors: list[tuple[float, ...]] = []
#     for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
#         batch = texts[start:start + EMBEDDING_BATCH_SIZE]
#         payload = {
#             "requests": [
#                 {
#                     "model": f"models/{model_id}",
#                     "content": {"parts": [{"text": text[:EMBEDDING_TEXT_LIMIT]}]},
#                     "taskType": task_type,
#                     "outputDimensionality": EMBEDDING_DIM,
#                 }
#                 for text in batch
#             ]
#         }
#         request = Request(
#             f"{EMBEDDING_API_ROOT}/{model_id}:batchEmbedContents",
#             data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
#             headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
#             method="POST",
#         )
#         try:
#             with urlopen(request, timeout=30) as response:
#                 response_data = json.load(response)
#         except HTTPError as error:
#             retry_after = 62.0
#             body_text = ""
#             if getattr(error, "fp", None) is not None:
#                 try:
#                     body_text = error.read().decode("utf-8", "ignore")
#                 except OSError:
#                     body_text = ""
#                 error.close()
#             if error.code == 429:
#                 match = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', body_text)
#                 if match:
#                     retry_after = max(5.0, float(match.group(1)) + 2.0)
#                 raise EmbeddingRateLimitError(
#                     "Đã chạm hạn mức tạo embedding.", retry_after=retry_after
#                 ) from None
#             raise EmbeddingError(f"Lỗi HTTP {error.code} khi tạo embedding.") from None
#         except (HTTPException, OSError, UnicodeError, json.JSONDecodeError):
#             raise EmbeddingError("Không thể kết nối dịch vụ embedding.") from None

#         embeddings = response_data.get("embeddings") if isinstance(response_data, dict) else None
#         if not isinstance(embeddings, list) or len(embeddings) != len(batch):
#             raise EmbeddingError("Phản hồi embedding không khớp số lượng đoạn.")
#         for item in embeddings:
#             values = item.get("values") if isinstance(item, dict) else None
#             if not isinstance(values, list) or not values:
#                 raise EmbeddingError("Vector embedding không hợp lệ.")
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 raise EmbeddingError("Vector embedding chứa giá trị không hợp lệ.") from None
#             if not normalized:
#                 raise EmbeddingError("Vector embedding có độ dài bằng 0.")
#             vectors.append(normalized)
#     return vectors


# def _build_embeddings(
#     rules: list[dict],
#     config: tuple[str, str] | None,
#     wait_on_rate_limit: bool = False,
#     verbose: bool = False,
# ) -> tuple[tuple[tuple[float, ...], ...] | None, str | None]:
#     if not rules or config is None:
#         return None, None
#     api_key, model_id = config
#     cache_path = _embedding_cache_path()
#     cached = _load_embedding_cache(cache_path, model_id)

#     passage_hashes: list[str] = []
#     missing_texts: dict[str, str] = {}
#     for rule in rules:
#         text = _passage_embed_text(rule)
#         digest = _text_hash(text)
#         passage_hashes.append(digest)
#         if digest not in cached and digest not in missing_texts:
#             missing_texts[digest] = text

#     missing_items = list(missing_texts.items())
#     if verbose:
#         print(f"Cần nhúng {len(missing_items)} đoạn mới (đã có cache {len(cached)} đoạn).")
#     index = 0
#     while index < len(missing_items):
#         batch = missing_items[index:index + EMBEDDING_BATCH_SIZE]
#         try:
#             new_vectors = _batch_embed_texts(
#                 [text for _, text in batch], "RETRIEVAL_DOCUMENT", api_key, model_id
#             )
#         except EmbeddingRateLimitError as error:
#             if not wait_on_rate_limit:
#                 return None, None
#             if verbose:
#                 print(f"Chạm hạn mức API, chờ {error.retry_after:.0f}s rồi chạy tiếp ({index}/{len(missing_items)}).")
#             time.sleep(error.retry_after)
#             continue
#         except EmbeddingError as error:
#             if verbose:
#                 print(f"Lỗi gọi embedding: {error}")
#             return None, None
#         for (digest, _), vector in zip(batch, new_vectors):
#             cached[digest] = vector
#         _save_embedding_cache(cache_path, model_id, cached)
#         index += len(batch)
#         if verbose:
#             print(f"Đã nhúng {index}/{len(missing_items)} đoạn.")

#     return tuple(cached[digest] for digest in passage_hashes), model_id


# def _embed_query(text: str, config: tuple[str, str] | None, expected_dim: int) -> tuple[float, ...] | None:
#     if config is None:
#         return None
#     api_key, model_id = config
#     try:
#         vectors = _batch_embed_texts([text], "RETRIEVAL_QUERY", api_key, model_id)
#     except EmbeddingError:
#         return None
#     vector = vectors[0]
#     return vector if len(vector) == expected_dim else None


# def _build_index(
#     rules: list[dict], warnings: list[str], embedding_config: tuple[str, str] | None = None
# ) -> _SearchIndex:
#     counts = [_features(rule["topic"] + "\n" + rule["text"]) for rule in rules]
#     frequencies = Counter(term for terms in counts for term in terms)
#     idf = {
#         term: 1 + log((1 + len(rules)) / (1 + frequency))
#         for term, frequency in frequencies.items()
#     }
#     filenames = tuple(sorted({rule["document"] for rule in rules}, key=lambda name: (-len(name), name)))
#     embeddings, embedding_model = _build_embeddings(rules, embedding_config)
#     return _SearchIndex(
#         rules,
#         tuple(warnings),
#         idf,
#         [_vector(terms, idf) for terms in counts],
#         filenames,
#         embeddings,
#         embedding_model,
#     )


# def _index() -> _SearchIndex:
#     global _cached_index
#     with _index_lock:
#         sources, warnings = _discover_sources()
#         embedding_config = _embedding_config()
#         signature = _embedding_signature(embedding_config)
#         if (
#             not warnings
#             and _cached_index is not None
#             and _cached_index[0] == sources
#             and _cached_index[1] == signature
#         ):
#             return _cached_index[2]

#         pdf_cache_path = _pdf_cache_path()
#         pdf_cache = _load_pdf_cache(pdf_cache_path) if sources else {}
#         updated_pdf_cache: dict[str, dict] = {}
#         pdf_cache_dirty = False

#         rules = []
#         for source in sources:
#             cache_key = str(source.path.resolve())
#             cached_entry = pdf_cache.get(cache_key)
#             if (
#                 cached_entry is not None
#                 and cached_entry.get("size") == source.size
#                 and cached_entry.get("modified_ns") == source.modified_ns
#                 and cached_entry.get("changed_ns") == source.changed_ns
#             ):
#                 cached_rules = cached_entry["rules"]
#                 rules.extend(cached_rules)
#                 updated_pdf_cache[cache_key] = cached_entry
#                 continue
#             try:
#                 parsed_rules = _read_pdf(source)
#                 rules.extend(parsed_rules)
#                 updated_pdf_cache[cache_key] = {
#                     "size": source.size,
#                     "modified_ns": source.modified_ns,
#                     "changed_ns": source.changed_ns,
#                     "rules": parsed_rules,
#                 }
#                 pdf_cache_dirty = True
#             except PdfIngestError as error:
#                 warnings.append(f"{source.path.name}: {error}")
#             except OSError:
#                 warnings.append(f"{source.path.name}: không đọc được tệp. Hãy thử lại.")

#         if sources and (pdf_cache_dirty or set(updated_pdf_cache) != set(pdf_cache)):
#             _save_pdf_cache(pdf_cache_path, updated_pdf_cache)

#         index = _build_index(rules, warnings, embedding_config)
#         # Retry files that were locked, incomplete or replaced on the next lookup.
#         if not warnings:
#             _cached_index = (sources, signature, index)
#         return index


# def _require_index() -> _SearchIndex:
#     index = _index()
#     if not index.rules:
#         message = "Chưa có PDF đọc được. Hãy thêm PDF có lớp văn bản vào data/pdfs."
#         raise RuleDataError(" ".join((message, *index.warnings)))
#     return index


# def load_rules() -> list[dict]:
#     """Trả các điều khoản đã đọc trong thư mục PDF."""
#     return [rule.copy() for rule in _require_index().rules]


# def index_warnings() -> tuple[str, ...]:
#     """Nạp chỉ mục và trả thông báo về các tệp chưa đọc được."""
#     return _index().warnings


# def retrieval_mode() -> str:
#     """Trả về chế độ tra cứu hiện tại ('hybrid' hoặc 'tfidf')."""
#     index = _index()
#     return "hybrid" if index.embeddings is not None else "tfidf"


# def _source_references(text: str, filenames: tuple[str, ...]) -> tuple[str, set[str]]:
#     selected = set()
#     for filename in filenames:
#         stem = _normalize(Path(filename).stem)
#         full_name = re.escape(_normalize(filename))
#         pattern = rf"\b{full_name}\b"
#         if " " in stem:
#             pattern += rf"|\b(?:trong|cua|tep|file|pdf) {re.escape(stem)}\b"
#         text, count = re.subn(pattern, " ", text)
#         if count:
#             selected.add(filename)
#     return " ".join(text.split()), selected


# def retrieve_whole_article(question: str) -> list[dict] | None:
#     """Trả toàn điều nếu xác định được một PDF chứa điều đó."""
#     normalized = _normalize(question)
#     if not CITATION.search(normalized):
#         return None

#     index = _require_index()
#     normalized, selected = _source_references(normalized, index.filenames)
#     citations = list(CITATION.finditer(normalized))
#     if len(citations) != 1:
#         return None
#     citation = citations[0]
#     if citation["before"] or citation["after"]:
#         return None

#     remainder = f"{normalized[:citation.start()]} {normalized[citation.end():]}"
#     if re.search(r"\d", remainder) or POINT_REFERENCE.search(remainder):
#         return None
#     if not WHOLE_ARTICLE_REQUEST.search(remainder) and set(remainder.split()) - WHOLE_ARTICLE_WORDS:
#         return None

#     matches = [
#         rule for rule in index.rules
#         if _normalize(str(rule["article"])) == citation["article"]
#         and (not selected or rule["document"] in selected)
#     ]
#     if len({rule["document"] for rule in matches}) > 1:
#         return None
#     return [rule.copy() for rule in matches]


# def asks_for_appearance(question: str) -> bool:
#     """Câu hỏi về hình dạng/màu sắc: nội dung nằm trong ảnh nên cần hiện trang PDF."""
#     return VISUAL_INTENT.search(_normalize(question)) is not None


# def retrieve(question: str, limit: int = 4) -> list[dict]:
#     """Xếp hạng các đoạn PDF theo kết hợp TF-IDF và embedding (hybrid)."""
#     if limit <= 0 or not question.strip():
#         return []

#     index = _require_index()
#     normalized, selected = _source_references(_normalize(question), index.filenames)
#     normalized = VISUAL_INTENT.sub(" ", normalized)
#     citations = [
#         (match["article"], match["before"] or match["after"])
#         for match in CITATION.finditer(normalized)
#     ]
#     features = _features(normalized)
#     query_tfidf = _vector(features, index.idf)

#     query_embedding: tuple[float, ...] | None = None
#     if index.embeddings:
#         query_embedding = _embed_query(
#             question.strip(), _embedding_config(), len(index.embeddings[0])
#         )

#     use_hybrid = index.embeddings is not None and query_embedding is not None
#     candidates: list[tuple[float, float, dict]] = []
#     for idx, (rule, tfidf_vector) in enumerate(zip(index.rules, index.vectors)):
#         if selected and rule["document"] not in selected:
#             continue
#         if citations:
#             article, clause = _normalize(str(rule["article"])), _normalize(str(rule["clause"]))
#             if not any(a == article and (c is None or c == clause) for a, c in citations):
#                 continue

#         overlap = len(query_tfidf.keys() & tfidf_vector.keys())
#         has_lexical_match = overlap >= min(2, len(features) or 1)
#         tfidf_score = sum(
#             weight * tfidf_vector.get(term, 0.0) for term, weight in query_tfidf.items()
#         )
#         emb_score = max(0.0, _dot(query_embedding, index.embeddings[idx])) if use_hybrid else 0.0

#         if not citations:
#             if use_hybrid:
#                 if not has_lexical_match and emb_score < MIN_EMBEDDING_SCORE:
#                     continue
#             elif not has_lexical_match:
#                 continue

#         candidates.append((tfidf_score, emb_score, rule))

#     if not candidates:
#         return []

#     if not use_hybrid:
#         ranked = [(tfidf_score, rule) for tfidf_score, _, rule in candidates]
#     else:
#         max_tfidf = max(tfidf_score for tfidf_score, _, _ in candidates)
#         ranked = [
#             (
#                 (1.0 - HYBRID_EMBEDDING_WEIGHT) * (tfidf_score / max_tfidf if max_tfidf > 0 else 0.0)
#                 + HYBRID_EMBEDDING_WEIGHT * emb_score,
#                 rule,
#             )
#             for tfidf_score, emb_score, rule in candidates
#         ]

#     ranked.sort(key=lambda pair: pair[0], reverse=True)
#     return [rule.copy() for _, rule in ranked[:limit]]


# def warm_embedding_cache(wait_on_rate_limit: bool = True, verbose: bool = False) -> bool:
#     """Tạo trước toàn bộ cache embedding (chờ giữa các đợt nếu gặp giới hạn Free Tier)."""
#     global _cached_index
#     rules = load_rules()
#     config = _embedding_config()
#     if config is None and verbose:
#         print("Không thấy GEMINI_API_KEY (kiểm tra file .env cạnh retrieval.py) hoặc tên model embedding không hợp lệ.")
#     embeddings, _ = _build_embeddings(rules, config, wait_on_rate_limit=wait_on_rate_limit, verbose=verbose)
#     if embeddings is not None:
#         with _index_lock:
#             _cached_index = None
#         return True
#     return False


# if __name__ == "__main__":
#     from dotenv import load_dotenv

#     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
#     print("Đang tạo cache embedding cho toàn bộ PDF (có thể mất vài phút nếu dùng Free Tier)…")
#     ok = warm_embedding_cache(wait_on_rate_limit=True, verbose=True)
#     print("Hoàn tất Hybrid Embedding!" if ok else "Chưa tạo được embedding (kiểm tra GEMINI_API_KEY hoặc kết nối).")

#chieu t4
# from collections import Counter
# from dataclasses import dataclass, field
# from functools import lru_cache
# from hashlib import sha256
# from http.client import HTTPException
# import json
# from math import log, sqrt
# from operator import mul
# import os
# from pathlib import Path
# import re
# from stat import S_ISREG
# from threading import Lock
# import time
# from typing import Iterator
# import unicodedata
# from urllib.error import HTTPError
# from urllib.request import Request, urlopen

# from pypdf import PdfReader
# from pypdf.errors import PyPdfError

# PDF_DIR = Path(__file__).resolve().parent / "data" / "pdfs"
# EMBEDDING_API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
# DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
# EMBEDDING_DIM = 768
# EMBEDDING_BATCH_SIZE = 100
# EMBEDDING_TEXT_LIMIT = 6000
# MIN_EMBEDDING_SCORE = 0.55
# HYBRID_EMBEDDING_WEIGHT = 0.55
# STOP_WORDS = frozenset(
#     "a ay cac can con cua da dang day de dieu duoc em gi ha hoi khi "
#     "khong la lai luc minh mot nao neu nhu nhung o oi phai ra roi sao se tai "
#     "thi the theo toi trong tu va vay ve vi voi xin".split()
# )
# CITATION = re.compile(
#     r"\b(?:khoan (?P<before>\d+[a-z]?) )?dieu (?P<article>\d+[a-z]?)"
#     r"(?: khoan (?P<after>\d+[a-z]?))?\b"
# )
# WHOLE_ARTICLE_WORDS = frozenset(
#     "ban bao biet cac cho co cu cua cung day dinh doc du dung gi giup gom hay het "
#     "ke khoan khong la liet luat minh nao nhu noi nguyen quy sao so tat the thong "
#     "toan toi tra trich trong tung van ve vi xem xin".split()
# )
# WHOLE_ARTICLE_REQUEST = re.compile(r"\b(?:toan (?:bo|van)|nguyen van|tat ca cac khoan)\b")
# POINT_REFERENCE = re.compile(r"\bdiem [a-z]\b")
# PDF_CACHE_VERSION = 2
# SYNONYM_PHRASES: tuple[tuple[str, tuple[str, ...]], ...] = (
#     ("dau xe", ("do xe",)),
#     ("do xe", ("dau xe",)),
#     ("non bao hiem", ("mu bao hiem",)),
#     ("mu bao hiem", ("non bao hiem",)),
#     ("queo trai", ("re trai",)),
#     ("queo phai", ("re phai",)),
#     ("re trai", ("queo trai",)),
#     ("re phai", ("queo phai",)),
#     ("xe may", ("xe mo to", "xe gan may")),
#     ("cam dau xe", ("cam do xe", "p 131", "p 130")),
#     ("cam do xe", ("p 131", "p 130")),
#     ("truoc bien", ("hieu luc", "vi tri dat bien")),
#     ("sau bien", ("hieu luc", "vi tri dat bien")),
#     ("bien dung dau xe", ("cam dung xe va do xe", "p 130", "p 131")),
# )


# # Câu hỏi về hình dạng biển/vạch: bỏ cụm này khỏi TF-IDF (chữ "hình", "màu" xuất hiện khắp
# # phần vạch kẻ đường và kéo sai đoạn); hình thật nằm trong ảnh của PDF nên app sẽ hiện trang PDF.
# # Câu hỏi về biển/vạch/đèn: bảo đảm có đoạn từ QCVN (báo hiệu đường bộ) trong kết quả,
# # vì các điều "dừng xe, đỗ xe" của Luật có nhiều từ trùng và dễ chiếm hết chỗ.
# SIGN_TOPIC = re.compile(r"\b(?:bien|vach|bao hieu|den tin hieu)\b")
# SIGN_DOC_MARKER = "qcvn"
# VISUAL_INTENT = re.compile(r"\b(?:hinh gi|hinh dang|hinh ve|mau gi|trong nhu the nao|nhin nhu the nao)\b")
# ARTICLE_START = re.compile(
#     r"^Điều[ \t]+(\d+[a-zđ]?)[ \t]*(?:[.:][ \t]*(.*))?$", re.IGNORECASE
# )
# APPENDIX_START = re.compile(r"^Phụ[ \t]+lục[ \t]+([A-ZĐ])$", re.IGNORECASE)
# CLAUSE_START = re.compile(
#     r"^(?:Khoản[ \t]+)?(\d+[a-zđ]?)(?:\.(\d+)\.(?=[ \t]|$)|\.(?:\d+)?(?=[ \t]|$))(?:[ \t]+(.*)|$)",
#     re.IGNORECASE,
# )
# POINT_START = re.compile(r"^[a-zđ]\)[ \t]*", re.IGNORECASE)
# SECTION_START = re.compile(
#     r"^(?:Chương|Mục|Tiểu mục|Phần)[ \t]+(?:[IVXLCDM]+|\d+)(?:[ \t]*[.:]|$)",
#     re.IGNORECASE,
# )
# FOOTNOTE_START = re.compile(
#     r"^\d+[ \t]+(?:Khoản này|Điểm này|Điều này|Cụm từ|Tên của|"
#     r"Khoản \d+[a-zđ]?(?: và khoản \d+[a-zđ]?)? Điều \d+[a-zđ]? của Luật số)[ \t]+",
#     re.IGNORECASE,
# )
# PAGE_NUMBER = re.compile(r"(?:Trang[ \t]+)?\d+(?:[ \t]*/[ \t]*\d+)?", re.IGNORECASE)
# GAZETTE_HEADER = re.compile(r"^(?:\d+[ \t]+)?CÔNG BÁO[ \t]*(?:/|SỐ)", re.IGNORECASE)
# GAZETTE_CONTINUED = re.compile(r"^\(Tiếp theo Công báo số [^)]+\)$", re.IGNORECASE)
# GAZETTE_NEXT = re.compile(r"^\(Xem tiếp Công báo số [^)]+\)$", re.IGNORECASE)
# CONSOLIDATION_OFFICE = {"VĂN PHÒNG QUỐC HỘI", "VAN PHONG QUOC HQI"}
# CERTIFICATION = re.compile(r"(?:Xác thực văn bản hợp nhất|Xac thuc van ban hop nhat)[ •]*", re.IGNORECASE)


# class PdfIngestError(RuntimeError):
#     """Lỗi đọc hoặc nhận diện điều khoản trong tài liệu PDF."""


# @dataclass
# class _Article:
#     number: int | str
#     title: str
#     page: int
#     lines: list[tuple[int, str]] = field(default_factory=list)


# def _number(raw: str) -> int | str:
#     return int(raw) if raw.isdecimal() else raw.casefold()


# def _page_lines(text: str) -> Iterator[str]:
#     lines = [
#         normalized
#         for line in text.splitlines()
#         if (normalized := " ".join(unicodedata.normalize("NFC", line.replace("\x00", " ")).split()))
#     ]
#     first = 1 if lines and PAGE_NUMBER.fullmatch(lines[0]) else 0
#     last = len(lines) - 1 if lines and PAGE_NUMBER.fullmatch(lines[-1]) else len(lines)
#     first = next((index + 1 for index, line in enumerate(lines) if GAZETTE_CONTINUED.fullmatch(line)), first)
#     if any(CERTIFICATION.fullmatch(line) for line in lines[first:last]):
#         for index in range(last - 1, first - 1, -1):
#             if lines[index] in CONSOLIDATION_OFFICE:
#                 last = index
#                 break
#     for line in lines[first:last]:
#         if FOOTNOTE_START.match(line):
#             break
#         if not (GAZETTE_HEADER.match(line) or GAZETTE_NEXT.fullmatch(line)):
#             yield line


# def _extract_articles(reader: PdfReader) -> tuple[list[_Article], bool]:
#     articles: list[_Article] = []
#     current: _Article | None = None
#     has_text = False
#     for page_number, page in enumerate(reader.pages, 1):
#         try:
#             text = page.extract_text() or ""
#         except PyPdfError:
#             continue
#         has_text |= bool(text.strip())
#         for line in _page_lines(text):
#             heading = ARTICLE_START.match(line)
#             appendix = None if heading else APPENDIX_START.match(line)
#             if heading:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(_number(heading[1]), heading[2] or "", page_number)
#             elif appendix:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(f"Phụ lục {appendix[1].upper()}", "", page_number)
#             elif current is not None and SECTION_START.match(line):
#                 articles.append(current)
#                 current = None
#             elif current is not None:
#                 current.lines.append((page_number, line))
#     if current is not None:
#         articles.append(current)
#     return articles, has_text


# def _format_text(lines: list[str]) -> str:
#     groups: list[list[str]] = [[]]
#     for line in lines:
#         if POINT_START.match(line) and groups[-1]:
#             groups.append([])
#         groups[-1].append(line)
#     return "\n\n".join(" ".join(group) for group in groups if group)


# def _article_spans(
#     article: _Article,
# ) -> Iterator[tuple[str, int | str | None, int, int, str]]:
#     is_appendix = isinstance(article.number, str) and article.number.startswith("Phụ lục ")
#     if is_appendix:
#         letter = re.escape(article.number.removeprefix("Phụ lục "))
#         item_pattern = re.compile(rf"^({letter}(?:\.\d+(?:\.\d+)?|\d+(?:\.\d+)?))\.?[ \t]+(.*)$")
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := item_pattern.match(line)) is not None
#             and not (marker[2] and marker[2][0].islower())
#         ]
#     else:
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := CLAUSE_START.match(line)) is not None
#         ]
#     if not markers:
#         if article.lines:
#             yield (
#                 article.title,
#                 None,
#                 article.page,
#                 article.lines[-1][0],
#                 _format_text([line for _, line in article.lines]),
#             )
#         return

#     # The title can wrap onto a second line before the first numbered clause.
#     title = " ".join(
#         [article.title, *(line for _, line in article.lines[:markers[0][0]])]
#     ).strip()
#     ends = [offset for offset, _, _ in markers[1:]] + [len(article.lines)]
#     for (offset, page, marker), end in zip(markers, ends):
#         lines = [line for _, line in article.lines[offset + 1:end]]
#         if is_appendix:
#             if marker[2]:
#                 lines.insert(0, marker[2])
#             clause: int | str = marker[1]
#         else:
#             if marker[3]:
#                 lines.insert(0, marker[3])
#             if marker[2] is not None:
#                 clause = (
#                     _number(marker[2])
#                     if marker[1].casefold() == str(article.number).casefold()
#                     else f"{marker[1].casefold()}.{marker[2]}"
#                 )
#             else:
#                 clause = _number(marker[1])
#         if lines:
#             yield title, clause, page, article.lines[end - 1][0], _format_text(lines)


# def parse_pdf(path: Path) -> list[dict]:
#     """Đọc PDF có lớp văn bản và giữ toàn bộ các điểm trong mỗi khoản."""
#     try:
#         reader = PdfReader(path)
#         if reader.is_encrypted and not reader.decrypt(""):
#             raise PdfIngestError("PDF yêu cầu mật khẩu.")
#         articles, has_text = _extract_articles(reader)
#     except (OSError, PyPdfError, ValueError, KeyError, TypeError, IndexError, NotImplementedError) as error:
#         raise PdfIngestError("Không đọc được tệp PDF.") from error

#     if not has_text:
#         raise PdfIngestError("PDF không có lớp văn bản. Hãy dùng PDF có thể chọn chữ hoặc chạy OCR.")

#     namespace = sha256(path.name.casefold().encode("utf-8")).hexdigest()[:16]
#     ids: Counter[str] = Counter()
#     passages: list[dict] = []
#     for article in articles:
#         for topic, clause, first_page, last_page, text in _article_spans(article):
#             base_id = f"{namespace}:{article.number}"
#             if clause is not None:
#                 base_id += f"-{clause}"
#             ids[base_id] += 1
#             passage_id = base_id if ids[base_id] == 1 else f"{base_id}:{ids[base_id]}"
#             passages.append(
#                 {
#                     "id": passage_id,
#                     "document": path.name,
#                     "topic": topic or (
#                         str(article.number)
#                         if str(article.number).startswith("Phụ lục ")
#                         else f"Điều {article.number}"
#                     ),
#                     "article": article.number,
#                     "clause": clause,
#                     "point": None,
#                     "pdf_page": first_page,
#                     "pdf_end_page": last_page,
#                     "pdf_path": str(path.resolve()),
#                     "source_url": None,
#                     "text": text,
#                 }
#             )

#     if not passages:
#         raise PdfIngestError("Không tìm thấy điều khoản có nội dung trong PDF.")
#     return passages

# class RuleDataError(RuntimeError):
#     """Không có dữ liệu để tra cứu."""


# class EmbeddingError(RuntimeError):
#     """Lỗi khi tạo vector embedding từ Gemini API."""


# class EmbeddingRateLimitError(EmbeddingError):
#     """Vượt hạn mức tốc độ tạo embedding của Gemini API."""

#     def __init__(self, message: str, retry_after: float = 62.0) -> None:
#         super().__init__(message)
#         self.retry_after = retry_after


# @dataclass(frozen=True)
# class _FileVersion:
#     path: Path
#     size: int
#     modified_ns: int
#     changed_ns: int


# @dataclass(frozen=True)
# class _SearchIndex:
#     rules: list[dict]
#     warnings: tuple[str, ...]
#     idf: dict[str, float]
#     vectors: list[dict[str, float]]
#     filenames: tuple[str, ...]
#     embeddings: tuple[tuple[float, ...], ...] | None = None
#     embedding_model: str | None = None


# _index_lock = Lock()
# _cached_index: tuple[tuple[_FileVersion, ...], str, _SearchIndex] | None = None


# def _file_version(path: Path) -> _FileVersion | None:
#     try:
#         info = path.stat()
#     except FileNotFoundError:
#         return None
#     if not S_ISREG(info.st_mode):
#         return None
#     return _FileVersion(path, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


# def _discover_sources() -> tuple[tuple[_FileVersion, ...], list[str]]:
#     warnings = []
#     try:
#         paths = sorted(PDF_DIR.iterdir(), key=lambda path: (path.name.casefold(), path.name))
#     except FileNotFoundError:
#         return (), warnings
#     except OSError:
#         return (), ["Không thể quét thư mục data/pdfs."]

#     sources = []
#     for path in paths:
#         if path.suffix.casefold() != ".pdf":
#             continue
#         try:
#             version = _file_version(path)
#         except OSError:
#             warnings.append(f"{path.name}: không thể truy cập tệp.")
#             continue
#         if version is not None:
#             sources.append(version)
#     return tuple(sources), warnings


# @lru_cache(maxsize=64)
# def _read_pdf(version: _FileVersion) -> list[dict]:
#     rules = parse_pdf(version.path)
#     if _file_version(version.path) != version:
#         raise OSError("Tệp đã thay đổi trong khi đọc. Hãy thử lại.")
#     return rules


# def _normalize(text: str) -> str:
#     text = unicodedata.normalize("NFKD", text.casefold().replace("đ", "d"))
#     text = "".join(char for char in text if not unicodedata.combining(char))
#     return " ".join(re.findall(r"[a-z0-9]+", text))


# def _features(text: str) -> Counter[str]:
#     normalized = _normalize(text)
#     words = [word for word in normalized.split() if word not in STOP_WORDS]
#     counts = Counter(words)
#     counts.update(f"{left} {right}" for left, right in zip(words, words[1:]))
#     padded = f" {normalized} "
#     for phrase, aliases in SYNONYM_PHRASES:
#         if f" {phrase} " in padded:
#             for alias in aliases:
#                 alias_words = [word for word in alias.split() if word not in STOP_WORDS]
#                 counts.update(alias_words)
#                 counts.update(f"{left} {right}" for left, right in zip(alias_words, alias_words[1:]))
#     return counts


# def _vector(counts: Counter[str], idf: dict[str, float]) -> dict[str, float]:
#     weights = {
#         term: (1 + log(count)) * idf[term]
#         for term, count in counts.items()
#         if term in idf
#     }
#     norm = sqrt(sum(weight * weight for weight in weights.values()))
#     return {term: weight / norm for term, weight in weights.items()} if norm else {}


# def _l2_normalize(values: list[float] | tuple[float, ...]) -> tuple[float, ...]:
#     norm = sqrt(sum(value * value for value in values))
#     if not norm:
#         return ()
#     return tuple(value / norm for value in values)


# def _dot(left: tuple[float, ...], right: tuple[float, ...]) -> float:
#     if len(left) != len(right):
#         return 0.0
#     return sum(map(mul, left, right))


# def _embedding_config() -> tuple[str, str] | None:
#     api_key = os.getenv("GEMINI_API_KEY", "").strip()
#     if not api_key:
#         return None
#     model_id = os.getenv("GEMINI_EMBEDDING_MODEL", "").strip() or DEFAULT_EMBEDDING_MODEL
#     model_id = model_id.removeprefix("models/")
#     if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model_id):
#         return None
#     return api_key, model_id


# def _embedding_signature(config: tuple[str, str] | None) -> str:
#     if config is None:
#         return ""
#     api_key, model_id = config
#     key_hash = sha256(api_key.encode("utf-8")).hexdigest()[:12]
#     return f"{key_hash}:{model_id}:{EMBEDDING_DIM}"


# def _embedding_cache_path() -> Path:
#     return PDF_DIR.parent / ".embedding_cache.json"


# def _pdf_cache_path() -> Path:
#     return PDF_DIR.parent / ".pdf_cache.json"


# def _load_pdf_cache(cache_path: Path) -> dict[str, dict]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if not isinstance(data, dict) or data.get("version") != PDF_CACHE_VERSION or not isinstance(data.get("files"), dict):
#         return {}
#     return {
#         key: entry
#         for key, entry in data["files"].items()
#         if isinstance(key, str) and isinstance(entry, dict) and isinstance(entry.get("rules"), list)
#     }


# def _save_pdf_cache(cache_path: Path, entries: dict[str, dict]) -> None:
#     payload = {"version": PDF_CACHE_VERSION, "files": entries}
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _passage_embed_text(rule: dict) -> str:
#     return f"{rule['topic']}\n{rule['text']}"[:EMBEDDING_TEXT_LIMIT]


# def _text_hash(text: str) -> str:
#     return sha256(text.encode("utf-8")).hexdigest()


# def _load_embedding_cache(cache_path: Path, model_id: str) -> dict[str, tuple[float, ...]]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if (
#         not isinstance(data, dict)
#         or data.get("version") != 1
#         or data.get("model") != model_id
#         or data.get("dim") != EMBEDDING_DIM
#         or not isinstance(data.get("vectors"), dict)
#     ):
#         return {}
#     cached: dict[str, tuple[float, ...]] = {}
#     for key, values in data["vectors"].items():
#         if isinstance(key, str) and isinstance(values, list) and len(values) == EMBEDDING_DIM:
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 continue
#             if normalized:
#                 cached[key] = normalized
#     return cached


# def _save_embedding_cache(
#     cache_path: Path, model_id: str, vectors: dict[str, tuple[float, ...]]
# ) -> None:
#     payload = {
#         "version": 1,
#         "model": model_id,
#         "dim": EMBEDDING_DIM,
#         "vectors": {
#             key: [round(value, 6) for value in vector]
#             for key, vector in vectors.items()
#         },
#     }
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _batch_embed_texts(
#     texts: list[str], task_type: str, api_key: str, model_id: str
# ) -> list[tuple[float, ...]]:
#     vectors: list[tuple[float, ...]] = []
#     for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
#         batch = texts[start:start + EMBEDDING_BATCH_SIZE]
#         payload = {
#             "requests": [
#                 {
#                     "model": f"models/{model_id}",
#                     "content": {"parts": [{"text": text[:EMBEDDING_TEXT_LIMIT]}]},
#                     "taskType": task_type,
#                     "outputDimensionality": EMBEDDING_DIM,
#                 }
#                 for text in batch
#             ]
#         }
#         request = Request(
#             f"{EMBEDDING_API_ROOT}/{model_id}:batchEmbedContents",
#             data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
#             headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
#             method="POST",
#         )
#         try:
#             with urlopen(request, timeout=30) as response:
#                 response_data = json.load(response)
#         except HTTPError as error:
#             retry_after = 62.0
#             body_text = ""
#             if getattr(error, "fp", None) is not None:
#                 try:
#                     body_text = error.read().decode("utf-8", "ignore")
#                 except OSError:
#                     body_text = ""
#                 error.close()
#             if error.code == 429:
#                 match = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', body_text)
#                 if match:
#                     retry_after = max(5.0, float(match.group(1)) + 2.0)
#                 raise EmbeddingRateLimitError(
#                     "Đã chạm hạn mức tạo embedding.", retry_after=retry_after
#                 ) from None
#             raise EmbeddingError(f"Lỗi HTTP {error.code} khi tạo embedding.") from None
#         except (HTTPException, OSError, UnicodeError, json.JSONDecodeError):
#             raise EmbeddingError("Không thể kết nối dịch vụ embedding.") from None

#         embeddings = response_data.get("embeddings") if isinstance(response_data, dict) else None
#         if not isinstance(embeddings, list) or len(embeddings) != len(batch):
#             raise EmbeddingError("Phản hồi embedding không khớp số lượng đoạn.")
#         for item in embeddings:
#             values = item.get("values") if isinstance(item, dict) else None
#             if not isinstance(values, list) or not values:
#                 raise EmbeddingError("Vector embedding không hợp lệ.")
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 raise EmbeddingError("Vector embedding chứa giá trị không hợp lệ.") from None
#             if not normalized:
#                 raise EmbeddingError("Vector embedding có độ dài bằng 0.")
#             vectors.append(normalized)
#     return vectors


# def _build_embeddings(
#     rules: list[dict],
#     config: tuple[str, str] | None,
#     wait_on_rate_limit: bool = False,
#     verbose: bool = False,
# ) -> tuple[tuple[tuple[float, ...], ...] | None, str | None]:
#     if not rules or config is None:
#         return None, None
#     api_key, model_id = config
#     cache_path = _embedding_cache_path()
#     cached = _load_embedding_cache(cache_path, model_id)

#     passage_hashes: list[str] = []
#     missing_texts: dict[str, str] = {}
#     for rule in rules:
#         text = _passage_embed_text(rule)
#         digest = _text_hash(text)
#         passage_hashes.append(digest)
#         if digest not in cached and digest not in missing_texts:
#             missing_texts[digest] = text

#     missing_items = list(missing_texts.items())
#     if verbose:
#         print(f"Cần nhúng {len(missing_items)} đoạn mới (đã có cache {len(cached)} đoạn).")
#     index = 0
#     while index < len(missing_items):
#         batch = missing_items[index:index + EMBEDDING_BATCH_SIZE]
#         try:
#             new_vectors = _batch_embed_texts(
#                 [text for _, text in batch], "RETRIEVAL_DOCUMENT", api_key, model_id
#             )
#         except EmbeddingRateLimitError as error:
#             if not wait_on_rate_limit:
#                 return None, None
#             if verbose:
#                 print(f"Chạm hạn mức API, chờ {error.retry_after:.0f}s rồi chạy tiếp ({index}/{len(missing_items)}).")
#             time.sleep(error.retry_after)
#             continue
#         except EmbeddingError as error:
#             if verbose:
#                 print(f"Lỗi gọi embedding: {error}")
#             return None, None
#         for (digest, _), vector in zip(batch, new_vectors):
#             cached[digest] = vector
#         _save_embedding_cache(cache_path, model_id, cached)
#         index += len(batch)
#         if verbose:
#             print(f"Đã nhúng {index}/{len(missing_items)} đoạn.")

#     return tuple(cached[digest] for digest in passage_hashes), model_id


# def _embed_query(text: str, config: tuple[str, str] | None, expected_dim: int) -> tuple[float, ...] | None:
#     if config is None:
#         return None
#     api_key, model_id = config
#     try:
#         vectors = _batch_embed_texts([text], "RETRIEVAL_QUERY", api_key, model_id)
#     except EmbeddingError:
#         return None
#     vector = vectors[0]
#     return vector if len(vector) == expected_dim else None


# def _build_index(
#     rules: list[dict], warnings: list[str], embedding_config: tuple[str, str] | None = None
# ) -> _SearchIndex:
#     counts = [_features(rule["topic"] + "\n" + rule["text"]) for rule in rules]
#     frequencies = Counter(term for terms in counts for term in terms)
#     idf = {
#         term: 1 + log((1 + len(rules)) / (1 + frequency))
#         for term, frequency in frequencies.items()
#     }
#     filenames = tuple(sorted({rule["document"] for rule in rules}, key=lambda name: (-len(name), name)))
#     embeddings, embedding_model = _build_embeddings(rules, embedding_config)
#     return _SearchIndex(
#         rules,
#         tuple(warnings),
#         idf,
#         [_vector(terms, idf) for terms in counts],
#         filenames,
#         embeddings,
#         embedding_model,
#     )


# def _index() -> _SearchIndex:
#     global _cached_index
#     with _index_lock:
#         sources, warnings = _discover_sources()
#         embedding_config = _embedding_config()
#         signature = _embedding_signature(embedding_config)
#         if (
#             not warnings
#             and _cached_index is not None
#             and _cached_index[0] == sources
#             and _cached_index[1] == signature
#         ):
#             return _cached_index[2]

#         pdf_cache_path = _pdf_cache_path()
#         pdf_cache = _load_pdf_cache(pdf_cache_path) if sources else {}
#         updated_pdf_cache: dict[str, dict] = {}
#         pdf_cache_dirty = False

#         rules = []
#         for source in sources:
#             cache_key = str(source.path.resolve())
#             cached_entry = pdf_cache.get(cache_key)
#             if (
#                 cached_entry is not None
#                 and cached_entry.get("size") == source.size
#                 and cached_entry.get("modified_ns") == source.modified_ns
#                 and cached_entry.get("changed_ns") == source.changed_ns
#             ):
#                 cached_rules = cached_entry["rules"]
#                 rules.extend(cached_rules)
#                 updated_pdf_cache[cache_key] = cached_entry
#                 continue
#             try:
#                 parsed_rules = _read_pdf(source)
#                 rules.extend(parsed_rules)
#                 updated_pdf_cache[cache_key] = {
#                     "size": source.size,
#                     "modified_ns": source.modified_ns,
#                     "changed_ns": source.changed_ns,
#                     "rules": parsed_rules,
#                 }
#                 pdf_cache_dirty = True
#             except PdfIngestError as error:
#                 warnings.append(f"{source.path.name}: {error}")
#             except OSError:
#                 warnings.append(f"{source.path.name}: không đọc được tệp. Hãy thử lại.")

#         if sources and (pdf_cache_dirty or set(updated_pdf_cache) != set(pdf_cache)):
#             _save_pdf_cache(pdf_cache_path, updated_pdf_cache)

#         index = _build_index(rules, warnings, embedding_config)
#         # Retry files that were locked, incomplete or replaced on the next lookup.
#         if not warnings:
#             _cached_index = (sources, signature, index)
#         return index


# def _require_index() -> _SearchIndex:
#     index = _index()
#     if not index.rules:
#         message = "Chưa có PDF đọc được. Hãy thêm PDF có lớp văn bản vào data/pdfs."
#         raise RuleDataError(" ".join((message, *index.warnings)))
#     return index


# def load_rules() -> list[dict]:
#     """Trả các điều khoản đã đọc trong thư mục PDF."""
#     return [rule.copy() for rule in _require_index().rules]


# def index_warnings() -> tuple[str, ...]:
#     """Nạp chỉ mục và trả thông báo về các tệp chưa đọc được."""
#     return _index().warnings


# def retrieval_mode() -> str:
#     """Trả về chế độ tra cứu hiện tại ('hybrid' hoặc 'tfidf')."""
#     index = _index()
#     return "hybrid" if index.embeddings is not None else "tfidf"


# _DOC_PREFIX_PATTERN = (
#     r"(?:(?:trong|cua|theo|tai|tu|o)\s+)?"
#     r"(?:tep|file|pdf|van ban(?: so)?|bo luat|luat|nghi dinh(?: so)?|thong tu(?: so)?|quyet dinh(?: so)?|quy chuan(?: so)?|so)"
# )


# def _source_references(text: str, filenames: tuple[str, ...]) -> tuple[str, set[str]]:
#     selected = set()
#     for filename in filenames:
#         stem = _normalize(Path(filename).stem)
#         full_name = re.escape(_normalize(filename))
#         pattern = rf"\b{full_name}\b"
#         if " " in stem:
#             pattern += rf"|\b(?:{_DOC_PREFIX_PATTERN}|trong|cua)\s+{re.escape(stem)}\b"
#             pattern += rf"|\b{re.escape(stem)}\b"
#         text, count = re.subn(pattern, " ", text)
#         if count:
#             selected.add(filename)
#     return " ".join(text.split()), selected


# def retrieve_whole_article(question: str) -> list[dict] | None:
#     """Trả toàn điều nếu xác định được một PDF chứa điều đó."""
#     normalized = _normalize(question)
#     if not CITATION.search(normalized):
#         return None

#     index = _require_index()
#     normalized, selected = _source_references(normalized, index.filenames)
#     citations = list(CITATION.finditer(normalized))
#     if len(citations) != 1:
#         return None
#     citation = citations[0]
#     if citation["before"] or citation["after"]:
#         return None

#     remainder = f"{normalized[:citation.start()]} {normalized[citation.end():]}"
#     if re.search(r"\d", remainder) or POINT_REFERENCE.search(remainder):
#         return None
#     if not WHOLE_ARTICLE_REQUEST.search(remainder) and set(remainder.split()) - WHOLE_ARTICLE_WORDS:
#         return None

#     matches = [
#         rule for rule in index.rules
#         if _normalize(str(rule["article"])) == citation["article"]
#         and (not selected or rule["document"] in selected)
#     ]
#     if len({rule["document"] for rule in matches}) > 1:
#         return None
#     return [rule.copy() for rule in matches]


# def asks_for_appearance(question: str) -> bool:
#     """Câu hỏi về hình dạng/màu sắc: nội dung nằm trong ảnh nên cần hiện trang PDF."""
#     return VISUAL_INTENT.search(_normalize(question)) is not None


# def retrieve(question: str, limit: int = 4) -> list[dict]:
#     """Xếp hạng các đoạn PDF theo kết hợp TF-IDF và embedding (hybrid)."""
#     if limit <= 0 or not question.strip():
#         return []

#     index = _require_index()
#     normalized, selected = _source_references(_normalize(question), index.filenames)
#     normalized = VISUAL_INTENT.sub(" ", normalized)
#     citations = [
#         (match["article"], match["before"] or match["after"])
#         for match in CITATION.finditer(normalized)
#     ]
#     features = _features(normalized)
#     query_tfidf = _vector(features, index.idf)

#     query_embedding: tuple[float, ...] | None = None
#     if index.embeddings:
#         query_embedding = _embed_query(
#             question.strip(), _embedding_config(), len(index.embeddings[0])
#         )

#     use_hybrid = index.embeddings is not None and query_embedding is not None
#     candidates: list[tuple[float, float, dict]] = []
#     for idx, (rule, tfidf_vector) in enumerate(zip(index.rules, index.vectors)):
#         if selected and rule["document"] not in selected:
#             continue
#         if citations:
#             article, clause = _normalize(str(rule["article"])), _normalize(str(rule["clause"]))
#             if not any(a == article and (c is None or c == clause) for a, c in citations):
#                 continue

#         overlap = len(query_tfidf.keys() & tfidf_vector.keys())
#         has_lexical_match = overlap >= min(2, len(features) or 1)
#         tfidf_score = sum(
#             weight * tfidf_vector.get(term, 0.0) for term, weight in query_tfidf.items()
#         )
#         emb_score = max(0.0, _dot(query_embedding, index.embeddings[idx])) if use_hybrid else 0.0

#         if not citations:
#             if use_hybrid:
#                 if not has_lexical_match and emb_score < MIN_EMBEDDING_SCORE:
#                     continue
#             elif not has_lexical_match:
#                 continue

#         candidates.append((tfidf_score, emb_score, rule))

#     if not candidates:
#         return []

#     if not use_hybrid:
#         ranked = [(tfidf_score, rule) for tfidf_score, _, rule in candidates]
#     else:
#         max_tfidf = max(tfidf_score for tfidf_score, _, _ in candidates)
#         ranked = [
#             (
#                 (1.0 - HYBRID_EMBEDDING_WEIGHT) * (tfidf_score / max_tfidf if max_tfidf > 0 else 0.0)
#                 + HYBRID_EMBEDDING_WEIGHT * emb_score,
#                 rule,
#             )
#             for tfidf_score, emb_score, rule in candidates
#         ]

#     ranked.sort(key=lambda pair: pair[0], reverse=True)
#     top = ranked[:limit]
#     if SIGN_TOPIC.search(normalized) and limit >= 3:
#         is_sign = lambda pair: SIGN_DOC_MARKER in pair[1]["document"].lower()
#         sign_ranked = [pair for pair in ranked if is_sign(pair)]
#         missing = min(2, len(sign_ranked)) - sum(1 for pair in top if is_sign(pair))
#         if missing > 0:
#             extras = [pair for pair in sign_ranked if pair not in top][:missing]
#             drop = [pair for pair in reversed(top) if not is_sign(pair)][: len(extras)]
#             top = [pair for pair in top if pair not in drop] + extras
#     return [rule.copy() for _, rule in top]


# def warm_embedding_cache(wait_on_rate_limit: bool = True, verbose: bool = False) -> bool:
#     """Tạo trước toàn bộ cache embedding (chờ giữa các đợt nếu gặp giới hạn Free Tier)."""
#     global _cached_index
#     rules = load_rules()
#     config = _embedding_config()
#     if config is None and verbose:
#         print("Không thấy GEMINI_API_KEY (kiểm tra file .env cạnh retrieval.py) hoặc tên model embedding không hợp lệ.")
#     embeddings, _ = _build_embeddings(rules, config, wait_on_rate_limit=wait_on_rate_limit, verbose=verbose)
#     if embeddings is not None:
#         with _index_lock:
#             _cached_index = None
#         return True
#     return False


# if __name__ == "__main__":
#     from dotenv import load_dotenv

#     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
#     print("Đang tạo cache embedding cho toàn bộ PDF (có thể mất vài phút nếu dùng Free Tier)…")
#     ok = warm_embedding_cache(wait_on_rate_limit=True, verbose=True)
#     print("Hoàn tất Hybrid Embedding!" if ok else "Chưa tạo được embedding (kiểm tra GEMINI_API_KEY hoặc kết nối).")

#sang thu 7
# from collections import Counter
# from dataclasses import dataclass, field
# from functools import lru_cache
# from hashlib import sha256
# from http.client import HTTPException
# import json
# from math import log, sqrt
# from operator import mul
# import os
# from pathlib import Path
# import re
# from stat import S_ISREG
# from threading import Lock
# import time
# from typing import Iterator
# import unicodedata
# from urllib.error import HTTPError
# from urllib.request import Request, urlopen

# from pypdf import PdfReader
# from pypdf.errors import PyPdfError

# PDF_DIR = Path(__file__).resolve().parent / "data" / "pdfs"
# EMBEDDING_API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
# DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
# EMBEDDING_DIM = 768
# EMBEDDING_BATCH_SIZE = 100
# EMBEDDING_TEXT_LIMIT = 6000
# MIN_EMBEDDING_SCORE = 0.55
# HYBRID_EMBEDDING_WEIGHT = 0.55
# STOP_WORDS = frozenset(
#     "a ay cac can con cua da dang day de dieu duoc em gi ha hoi khi "
#     "khong la lai luc minh mot nao neu nhu nhung o oi phai ra roi sao se tai "
#     "thi the theo toi trong tu va vay ve vi voi xin".split()
# )
# CITATION = re.compile(
#     r"\b(?:khoan (?P<before>\d+[a-z]?) )?dieu (?P<article>\d+[a-z]?)"
#     r"(?: khoan (?P<after>\d+[a-z]?))?\b"
# )
# WHOLE_ARTICLE_WORDS = frozenset(
#     "ban bao biet cac cho co cu cua cung day dinh doc du dung gi giup gom hay het "
#     "ke khoan khong la liet luat minh nao nhu noi nguyen quy sao so tat the thong "
#     "toan toi tra trich trong tung van ve vi xem xin".split()
# )
# WHOLE_ARTICLE_REQUEST = re.compile(r"\b(?:toan (?:bo|van)|nguyen van|tat ca cac khoan)\b")
# POINT_REFERENCE = re.compile(r"\bdiem [a-z]\b")
# PDF_CACHE_VERSION = 2
# SYNONYM_PHRASES: tuple[tuple[str, tuple[str, ...]], ...] = (
#     ("dau xe", ("do xe",)),
#     ("do xe", ("dau xe",)),
#     ("non bao hiem", ("mu bao hiem",)),
#     ("mu bao hiem", ("non bao hiem",)),
#     ("queo trai", ("re trai",)),
#     ("queo phai", ("re phai",)),
#     ("re trai", ("queo trai",)),
#     ("re phai", ("queo phai",)),
#     ("xe may", ("xe mo to", "xe gan may")),
#     ("hinh gi", ("hinh dang", "mau sac")),
# )


# ARTICLE_START = re.compile(
#     r"^Điều[ \t]+(\d+[a-zđ]?)[ \t]*(?:[.:][ \t]*(.*))?$", re.IGNORECASE
# )
# APPENDIX_START = re.compile(r"^Phụ[ \t]+lục[ \t]+([A-ZĐ])$", re.IGNORECASE)
# CLAUSE_START = re.compile(
#     r"^(?:Khoản[ \t]+)?(\d+[a-zđ]?)(?:\.(\d+)\.(?=[ \t]|$)|\.(?:\d+)?(?=[ \t]|$))(?:[ \t]+(.*)|$)",
#     re.IGNORECASE,
# )
# POINT_START = re.compile(r"^[a-zđ]\)[ \t]*", re.IGNORECASE)
# SECTION_START = re.compile(
#     r"^(?:Chương|Mục|Tiểu mục|Phần)[ \t]+(?:[IVXLCDM]+|\d+)(?:[ \t]*[.:]|$)",
#     re.IGNORECASE,
# )
# FOOTNOTE_START = re.compile(
#     r"^\d+[ \t]+(?:Khoản này|Điểm này|Điều này|Cụm từ|Tên của|"
#     r"Khoản \d+[a-zđ]?(?: và khoản \d+[a-zđ]?)? Điều \d+[a-zđ]? của Luật số)[ \t]+",
#     re.IGNORECASE,
# )
# PAGE_NUMBER = re.compile(r"(?:Trang[ \t]+)?\d+(?:[ \t]*/[ \t]*\d+)?", re.IGNORECASE)
# GAZETTE_HEADER = re.compile(r"^(?:\d+[ \t]+)?CÔNG BÁO[ \t]*(?:/|SỐ)", re.IGNORECASE)
# GAZETTE_CONTINUED = re.compile(r"^\(Tiếp theo Công báo số [^)]+\)$", re.IGNORECASE)
# GAZETTE_NEXT = re.compile(r"^\(Xem tiếp Công báo số [^)]+\)$", re.IGNORECASE)
# CONSOLIDATION_OFFICE = {"VĂN PHÒNG QUỐC HỘI", "VAN PHONG QUOC HQI"}
# CERTIFICATION = re.compile(r"(?:Xác thực văn bản hợp nhất|Xac thuc van ban hop nhat)[ •]*", re.IGNORECASE)


# class PdfIngestError(RuntimeError):
#     """Lỗi đọc hoặc nhận diện điều khoản trong tài liệu PDF."""


# @dataclass
# class _Article:
#     number: int | str
#     title: str
#     page: int
#     lines: list[tuple[int, str]] = field(default_factory=list)


# def _number(raw: str) -> int | str:
#     return int(raw) if raw.isdecimal() else raw.casefold()


# def _page_lines(text: str) -> Iterator[str]:
#     lines = [
#         normalized
#         for line in text.splitlines()
#         if (normalized := " ".join(unicodedata.normalize("NFC", line.replace("\x00", " ")).split()))
#     ]
#     first = 1 if lines and PAGE_NUMBER.fullmatch(lines[0]) else 0
#     last = len(lines) - 1 if lines and PAGE_NUMBER.fullmatch(lines[-1]) else len(lines)
#     first = next((index + 1 for index, line in enumerate(lines) if GAZETTE_CONTINUED.fullmatch(line)), first)
#     if any(CERTIFICATION.fullmatch(line) for line in lines[first:last]):
#         for index in range(last - 1, first - 1, -1):
#             if lines[index] in CONSOLIDATION_OFFICE:
#                 last = index
#                 break
#     for line in lines[first:last]:
#         if FOOTNOTE_START.match(line):
#             break
#         if not (GAZETTE_HEADER.match(line) or GAZETTE_NEXT.fullmatch(line)):
#             yield line


# def _extract_articles(reader: PdfReader) -> tuple[list[_Article], bool]:
#     articles: list[_Article] = []
#     current: _Article | None = None
#     has_text = False
#     for page_number, page in enumerate(reader.pages, 1):
#         try:
#             text = page.extract_text() or ""
#         except PyPdfError:
#             continue
#         has_text |= bool(text.strip())
#         for line in _page_lines(text):
#             heading = ARTICLE_START.match(line)
#             appendix = None if heading else APPENDIX_START.match(line)
#             if heading:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(_number(heading[1]), heading[2] or "", page_number)
#             elif appendix:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(f"Phụ lục {appendix[1].upper()}", "", page_number)
#             elif current is not None and SECTION_START.match(line):
#                 articles.append(current)
#                 current = None
#             elif current is not None:
#                 current.lines.append((page_number, line))
#     if current is not None:
#         articles.append(current)
#     return articles, has_text


# def _format_text(lines: list[str]) -> str:
#     groups: list[list[str]] = [[]]
#     for line in lines:
#         if POINT_START.match(line) and groups[-1]:
#             groups.append([])
#         groups[-1].append(line)
#     return "\n\n".join(" ".join(group) for group in groups if group)


# def _article_spans(
#     article: _Article,
# ) -> Iterator[tuple[str, int | str | None, int, int, str]]:
#     is_appendix = isinstance(article.number, str) and article.number.startswith("Phụ lục ")
#     if is_appendix:
#         letter = re.escape(article.number.removeprefix("Phụ lục "))
#         item_pattern = re.compile(rf"^({letter}(?:\.\d+(?:\.\d+)?|\d+(?:\.\d+)?))\.?[ \t]+(.*)$")
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := item_pattern.match(line)) is not None
#             and not (marker[2] and marker[2][0].islower())
#         ]
#     else:
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := CLAUSE_START.match(line)) is not None
#         ]
#     if not markers:
#         if article.lines:
#             yield (
#                 article.title,
#                 None,
#                 article.page,
#                 article.lines[-1][0],
#                 _format_text([line for _, line in article.lines]),
#             )
#         return

#     # The title can wrap onto a second line before the first numbered clause.
#     title = " ".join(
#         [article.title, *(line for _, line in article.lines[:markers[0][0]])]
#     ).strip()
#     ends = [offset for offset, _, _ in markers[1:]] + [len(article.lines)]
#     for (offset, page, marker), end in zip(markers, ends):
#         lines = [line for _, line in article.lines[offset + 1:end]]
#         if is_appendix:
#             if marker[2]:
#                 lines.insert(0, marker[2])
#             clause: int | str = marker[1]
#         else:
#             if marker[3]:
#                 lines.insert(0, marker[3])
#             if marker[2] is not None:
#                 clause = (
#                     _number(marker[2])
#                     if marker[1].casefold() == str(article.number).casefold()
#                     else f"{marker[1].casefold()}.{marker[2]}"
#                 )
#             else:
#                 clause = _number(marker[1])
#         if lines:
#             yield title, clause, page, article.lines[end - 1][0], _format_text(lines)


# def parse_pdf(path: Path) -> list[dict]:
#     """Đọc PDF có lớp văn bản và giữ toàn bộ các điểm trong mỗi khoản."""
#     try:
#         reader = PdfReader(path)
#         if reader.is_encrypted and not reader.decrypt(""):
#             raise PdfIngestError("PDF yêu cầu mật khẩu.")
#         articles, has_text = _extract_articles(reader)
#     except (OSError, PyPdfError, ValueError, KeyError, TypeError, IndexError, NotImplementedError) as error:
#         raise PdfIngestError("Không đọc được tệp PDF.") from error

#     if not has_text:
#         raise PdfIngestError("PDF không có lớp văn bản. Hãy dùng PDF có thể chọn chữ hoặc chạy OCR.")

#     namespace = sha256(path.name.casefold().encode("utf-8")).hexdigest()[:16]
#     ids: Counter[str] = Counter()
#     passages: list[dict] = []
#     for article in articles:
#         for topic, clause, first_page, last_page, text in _article_spans(article):
#             base_id = f"{namespace}:{article.number}"
#             if clause is not None:
#                 base_id += f"-{clause}"
#             ids[base_id] += 1
#             passage_id = base_id if ids[base_id] == 1 else f"{base_id}:{ids[base_id]}"
#             passages.append(
#                 {
#                     "id": passage_id,
#                     "document": path.name,
#                     "topic": topic or (
#                         str(article.number)
#                         if str(article.number).startswith("Phụ lục ")
#                         else f"Điều {article.number}"
#                     ),
#                     "article": article.number,
#                     "clause": clause,
#                     "point": None,
#                     "pdf_page": first_page,
#                     "pdf_end_page": last_page,
#                     "pdf_path": str(path.resolve()),
#                     "source_url": None,
#                     "text": text,
#                 }
#             )

#     if not passages:
#         raise PdfIngestError("Không tìm thấy điều khoản có nội dung trong PDF.")
#     return passages

# class RuleDataError(RuntimeError):
#     """Không có dữ liệu để tra cứu."""


# class EmbeddingError(RuntimeError):
#     """Lỗi khi tạo vector embedding từ Gemini API."""


# class EmbeddingRateLimitError(EmbeddingError):
#     """Vượt hạn mức tốc độ tạo embedding của Gemini API."""

#     def __init__(self, message: str, retry_after: float = 62.0) -> None:
#         super().__init__(message)
#         self.retry_after = retry_after


# @dataclass(frozen=True)
# class _FileVersion:
#     path: Path
#     size: int
#     modified_ns: int
#     changed_ns: int


# @dataclass(frozen=True)
# class _SearchIndex:
#     rules: list[dict]
#     warnings: tuple[str, ...]
#     idf: dict[str, float]
#     vectors: list[dict[str, float]]
#     filenames: tuple[str, ...]
#     embeddings: tuple[tuple[float, ...], ...] | None = None
#     embedding_model: str | None = None


# _index_lock = Lock()
# _cached_index: tuple[tuple[_FileVersion, ...], str, _SearchIndex] | None = None


# def _file_version(path: Path) -> _FileVersion | None:
#     try:
#         info = path.stat()
#     except FileNotFoundError:
#         return None
#     if not S_ISREG(info.st_mode):
#         return None
#     return _FileVersion(path, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


# def _discover_sources() -> tuple[tuple[_FileVersion, ...], list[str]]:
#     warnings = []
#     try:
#         paths = sorted(PDF_DIR.iterdir(), key=lambda path: (path.name.casefold(), path.name))
#     except FileNotFoundError:
#         return (), warnings
#     except OSError:
#         return (), ["Không thể quét thư mục data/pdfs."]

#     sources = []
#     for path in paths:
#         if path.suffix.casefold() != ".pdf":
#             continue
#         try:
#             version = _file_version(path)
#         except OSError:
#             warnings.append(f"{path.name}: không thể truy cập tệp.")
#             continue
#         if version is not None:
#             sources.append(version)
#     return tuple(sources), warnings


# @lru_cache(maxsize=64)
# def _read_pdf(version: _FileVersion) -> list[dict]:
#     rules = parse_pdf(version.path)
#     if _file_version(version.path) != version:
#         raise OSError("Tệp đã thay đổi trong khi đọc. Hãy thử lại.")
#     return rules


# def _normalize(text: str) -> str:
#     text = unicodedata.normalize("NFKD", text.casefold().replace("đ", "d"))
#     text = "".join(char for char in text if not unicodedata.combining(char))
#     return " ".join(re.findall(r"[a-z0-9]+", text))


# def _features(text: str) -> Counter[str]:
#     normalized = _normalize(text)
#     words = [word for word in normalized.split() if word not in STOP_WORDS]
#     counts = Counter(words)
#     counts.update(f"{left} {right}" for left, right in zip(words, words[1:]))
#     padded = f" {normalized} "
#     for phrase, aliases in SYNONYM_PHRASES:
#         if f" {phrase} " in padded:
#             for alias in aliases:
#                 alias_words = [word for word in alias.split() if word not in STOP_WORDS]
#                 counts.update(alias_words)
#                 counts.update(f"{left} {right}" for left, right in zip(alias_words, alias_words[1:]))
#     return counts


# def _vector(counts: Counter[str], idf: dict[str, float]) -> dict[str, float]:
#     weights = {
#         term: (1 + log(count)) * idf[term]
#         for term, count in counts.items()
#         if term in idf
#     }
#     norm = sqrt(sum(weight * weight for weight in weights.values()))
#     return {term: weight / norm for term, weight in weights.items()} if norm else {}


# def _l2_normalize(values: list[float] | tuple[float, ...]) -> tuple[float, ...]:
#     norm = sqrt(sum(value * value for value in values))
#     if not norm:
#         return ()
#     return tuple(value / norm for value in values)


# def _dot(left: tuple[float, ...], right: tuple[float, ...]) -> float:
#     if len(left) != len(right):
#         return 0.0
#     return sum(map(mul, left, right))


# def _embedding_config() -> tuple[str, str] | None:
#     api_key = os.getenv("GEMINI_API_KEY", "").strip()
#     if not api_key:
#         return None
#     model_id = os.getenv("GEMINI_EMBEDDING_MODEL", "").strip() or DEFAULT_EMBEDDING_MODEL
#     model_id = model_id.removeprefix("models/")
#     if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model_id):
#         return None
#     return api_key, model_id


# def _embedding_signature(config: tuple[str, str] | None) -> str:
#     if config is None:
#         return ""
#     api_key, model_id = config
#     key_hash = sha256(api_key.encode("utf-8")).hexdigest()[:12]
#     return f"{key_hash}:{model_id}:{EMBEDDING_DIM}"


# def _embedding_cache_path() -> Path:
#     return PDF_DIR.parent / ".embedding_cache.json"


# def _pdf_cache_path() -> Path:
#     return PDF_DIR.parent / ".pdf_cache.json"


# def _load_pdf_cache(cache_path: Path) -> dict[str, dict]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if not isinstance(data, dict) or data.get("version") != PDF_CACHE_VERSION or not isinstance(data.get("files"), dict):
#         return {}
#     return {
#         key: entry
#         for key, entry in data["files"].items()
#         if isinstance(key, str) and isinstance(entry, dict) and isinstance(entry.get("rules"), list)
#     }


# def _save_pdf_cache(cache_path: Path, entries: dict[str, dict]) -> None:
#     payload = {"version": PDF_CACHE_VERSION, "files": entries}
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _passage_embed_text(rule: dict) -> str:
#     return f"{rule['topic']}\n{rule['text']}"[:EMBEDDING_TEXT_LIMIT]


# def _text_hash(text: str) -> str:
#     return sha256(text.encode("utf-8")).hexdigest()


# def _load_embedding_cache(cache_path: Path, model_id: str) -> dict[str, tuple[float, ...]]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if (
#         not isinstance(data, dict)
#         or data.get("version") != 1
#         or data.get("model") != model_id
#         or data.get("dim") != EMBEDDING_DIM
#         or not isinstance(data.get("vectors"), dict)
#     ):
#         return {}
#     cached: dict[str, tuple[float, ...]] = {}
#     for key, values in data["vectors"].items():
#         if isinstance(key, str) and isinstance(values, list) and len(values) == EMBEDDING_DIM:
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 continue
#             if normalized:
#                 cached[key] = normalized
#     return cached


# def _save_embedding_cache(
#     cache_path: Path, model_id: str, vectors: dict[str, tuple[float, ...]]
# ) -> None:
#     payload = {
#         "version": 1,
#         "model": model_id,
#         "dim": EMBEDDING_DIM,
#         "vectors": {
#             key: [round(value, 6) for value in vector]
#             for key, vector in vectors.items()
#         },
#     }
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _batch_embed_texts(
#     texts: list[str], task_type: str, api_key: str, model_id: str
# ) -> list[tuple[float, ...]]:
#     vectors: list[tuple[float, ...]] = []
#     for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
#         batch = texts[start:start + EMBEDDING_BATCH_SIZE]
#         payload = {
#             "requests": [
#                 {
#                     "model": f"models/{model_id}",
#                     "content": {"parts": [{"text": text[:EMBEDDING_TEXT_LIMIT]}]},
#                     "taskType": task_type,
#                     "outputDimensionality": EMBEDDING_DIM,
#                 }
#                 for text in batch
#             ]
#         }
#         request = Request(
#             f"{EMBEDDING_API_ROOT}/{model_id}:batchEmbedContents",
#             data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
#             headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
#             method="POST",
#         )
#         try:
#             with urlopen(request, timeout=30) as response:
#                 response_data = json.load(response)
#         except HTTPError as error:
#             retry_after = 62.0
#             body_text = ""
#             if getattr(error, "fp", None) is not None:
#                 try:
#                     body_text = error.read().decode("utf-8", "ignore")
#                 except OSError:
#                     body_text = ""
#                 error.close()
#             if error.code == 429:
#                 match = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', body_text)
#                 if match:
#                     retry_after = max(5.0, float(match.group(1)) + 2.0)
#                 raise EmbeddingRateLimitError(
#                     "Đã chạm hạn mức tạo embedding.", retry_after=retry_after
#                 ) from None
#             raise EmbeddingError(f"Lỗi HTTP {error.code} khi tạo embedding.") from None
#         except (HTTPException, OSError, UnicodeError, json.JSONDecodeError):
#             raise EmbeddingError("Không thể kết nối dịch vụ embedding.") from None

#         embeddings = response_data.get("embeddings") if isinstance(response_data, dict) else None
#         if not isinstance(embeddings, list) or len(embeddings) != len(batch):
#             raise EmbeddingError("Phản hồi embedding không khớp số lượng đoạn.")
#         for item in embeddings:
#             values = item.get("values") if isinstance(item, dict) else None
#             if not isinstance(values, list) or not values:
#                 raise EmbeddingError("Vector embedding không hợp lệ.")
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 raise EmbeddingError("Vector embedding chứa giá trị không hợp lệ.") from None
#             if not normalized:
#                 raise EmbeddingError("Vector embedding có độ dài bằng 0.")
#             vectors.append(normalized)
#     return vectors


# def _build_embeddings(
#     rules: list[dict],
#     config: tuple[str, str] | None,
#     wait_on_rate_limit: bool = False,
# ) -> tuple[tuple[tuple[float, ...], ...] | None, str | None]:
#     if not rules or config is None:
#         return None, None
#     api_key, model_id = config
#     cache_path = _embedding_cache_path()
#     cached = _load_embedding_cache(cache_path, model_id)

#     passage_hashes: list[str] = []
#     missing_texts: dict[str, str] = {}
#     for rule in rules:
#         text = _passage_embed_text(rule)
#         digest = _text_hash(text)
#         passage_hashes.append(digest)
#         if digest not in cached and digest not in missing_texts:
#             missing_texts[digest] = text

#     missing_items = list(missing_texts.items())
#     index = 0
#     while index < len(missing_items):
#         batch = missing_items[index:index + EMBEDDING_BATCH_SIZE]
#         try:
#             new_vectors = _batch_embed_texts(
#                 [text for _, text in batch], "RETRIEVAL_DOCUMENT", api_key, model_id
#             )
#         except EmbeddingRateLimitError as error:
#             if not wait_on_rate_limit:
#                 return None, None
#             time.sleep(error.retry_after)
#             continue
#         except EmbeddingError:
#             return None, None
#         for (digest, _), vector in zip(batch, new_vectors):
#             cached[digest] = vector
#         _save_embedding_cache(cache_path, model_id, cached)
#         index += len(batch)

#     return tuple(cached[digest] for digest in passage_hashes), model_id


# def _embed_query(text: str, config: tuple[str, str] | None, expected_dim: int) -> tuple[float, ...] | None:
#     if config is None:
#         return None
#     api_key, model_id = config
#     try:
#         vectors = _batch_embed_texts([text], "RETRIEVAL_QUERY", api_key, model_id)
#     except EmbeddingError:
#         return None
#     vector = vectors[0]
#     return vector if len(vector) == expected_dim else None


# def _build_index(
#     rules: list[dict], warnings: list[str], embedding_config: tuple[str, str] | None = None
# ) -> _SearchIndex:
#     counts = [_features(rule["topic"] + "\n" + rule["text"]) for rule in rules]
#     frequencies = Counter(term for terms in counts for term in terms)
#     idf = {
#         term: 1 + log((1 + len(rules)) / (1 + frequency))
#         for term, frequency in frequencies.items()
#     }
#     filenames = tuple(sorted({rule["document"] for rule in rules}, key=lambda name: (-len(name), name)))
#     embeddings, embedding_model = _build_embeddings(rules, embedding_config)
#     return _SearchIndex(
#         rules,
#         tuple(warnings),
#         idf,
#         [_vector(terms, idf) for terms in counts],
#         filenames,
#         embeddings,
#         embedding_model,
#     )


# def _index() -> _SearchIndex:
#     global _cached_index
#     with _index_lock:
#         sources, warnings = _discover_sources()
#         embedding_config = _embedding_config()
#         signature = _embedding_signature(embedding_config)
#         if (
#             not warnings
#             and _cached_index is not None
#             and _cached_index[0] == sources
#             and _cached_index[1] == signature
#         ):
#             return _cached_index[2]

#         pdf_cache_path = _pdf_cache_path()
#         pdf_cache = _load_pdf_cache(pdf_cache_path) if sources else {}
#         updated_pdf_cache: dict[str, dict] = {}
#         pdf_cache_dirty = False

#         rules = []
#         for source in sources:
#             cache_key = str(source.path.resolve())
#             cached_entry = pdf_cache.get(cache_key)
#             if (
#                 cached_entry is not None
#                 and cached_entry.get("size") == source.size
#                 and cached_entry.get("modified_ns") == source.modified_ns
#                 and cached_entry.get("changed_ns") == source.changed_ns
#             ):
#                 cached_rules = cached_entry["rules"]
#                 rules.extend(cached_rules)
#                 updated_pdf_cache[cache_key] = cached_entry
#                 continue
#             try:
#                 parsed_rules = _read_pdf(source)
#                 rules.extend(parsed_rules)
#                 updated_pdf_cache[cache_key] = {
#                     "size": source.size,
#                     "modified_ns": source.modified_ns,
#                     "changed_ns": source.changed_ns,
#                     "rules": parsed_rules,
#                 }
#                 pdf_cache_dirty = True
#             except PdfIngestError as error:
#                 warnings.append(f"{source.path.name}: {error}")
#             except OSError:
#                 warnings.append(f"{source.path.name}: không đọc được tệp. Hãy thử lại.")

#         if sources and (pdf_cache_dirty or set(updated_pdf_cache) != set(pdf_cache)):
#             _save_pdf_cache(pdf_cache_path, updated_pdf_cache)

#         index = _build_index(rules, warnings, embedding_config)
#         # Retry files that were locked, incomplete or replaced on the next lookup.
#         if not warnings:
#             _cached_index = (sources, signature, index)
#         return index


# def _require_index() -> _SearchIndex:
#     index = _index()
#     if not index.rules:
#         message = "Chưa có PDF đọc được. Hãy thêm PDF có lớp văn bản vào data/pdfs."
#         raise RuleDataError(" ".join((message, *index.warnings)))
#     return index


# def load_rules() -> list[dict]:
#     """Trả các điều khoản đã đọc trong thư mục PDF."""
#     return [rule.copy() for rule in _require_index().rules]


# def index_warnings() -> tuple[str, ...]:
#     """Nạp chỉ mục và trả thông báo về các tệp chưa đọc được."""
#     return _index().warnings


# def retrieval_mode() -> str:
#     """Trả về chế độ tra cứu hiện tại ('hybrid' hoặc 'tfidf')."""
#     index = _index()
#     return "hybrid" if index.embeddings is not None else "tfidf"


# def _source_references(text: str, filenames: tuple[str, ...]) -> tuple[str, set[str]]:
#     selected = set()
#     for filename in filenames:
#         stem = _normalize(Path(filename).stem)
#         full_name = re.escape(_normalize(filename))
#         pattern = rf"\b{full_name}\b"
#         if " " in stem:
#             pattern += rf"|\b(?:trong|cua|tep|file|pdf) {re.escape(stem)}\b"
#         text, count = re.subn(pattern, " ", text)
#         if count:
#             selected.add(filename)
#     return " ".join(text.split()), selected


# def retrieve_whole_article(question: str) -> list[dict] | None:
#     """Trả toàn điều nếu xác định được một PDF chứa điều đó."""
#     normalized = _normalize(question)
#     if not CITATION.search(normalized):
#         return None

#     index = _require_index()
#     normalized, selected = _source_references(normalized, index.filenames)
#     citations = list(CITATION.finditer(normalized))
#     if len(citations) != 1:
#         return None
#     citation = citations[0]
#     if citation["before"] or citation["after"]:
#         return None

#     remainder = f"{normalized[:citation.start()]} {normalized[citation.end():]}"
#     if re.search(r"\d", remainder) or POINT_REFERENCE.search(remainder):
#         return None
#     if not WHOLE_ARTICLE_REQUEST.search(remainder) and set(remainder.split()) - WHOLE_ARTICLE_WORDS:
#         return None

#     matches = [
#         rule for rule in index.rules
#         if _normalize(str(rule["article"])) == citation["article"]
#         and (not selected or rule["document"] in selected)
#     ]
#     if len({rule["document"] for rule in matches}) > 1:
#         return None
#     return [rule.copy() for rule in matches]


# def retrieve(question: str, limit: int = 4) -> list[dict]:
#     """Xếp hạng các đoạn PDF theo kết hợp TF-IDF và embedding (hybrid)."""
#     if limit <= 0 or not question.strip():
#         return []

#     index = _require_index()
#     normalized, selected = _source_references(_normalize(question), index.filenames)
#     citations = [
#         (match["article"], match["before"] or match["after"])
#         for match in CITATION.finditer(normalized)
#     ]
#     features = _features(normalized)
#     query_tfidf = _vector(features, index.idf)

#     query_embedding: tuple[float, ...] | None = None
#     if index.embeddings:
#         query_embedding = _embed_query(
#             question.strip(), _embedding_config(), len(index.embeddings[0])
#         )

#     use_hybrid = index.embeddings is not None and query_embedding is not None
#     candidates: list[tuple[float, float, dict]] = []
#     for idx, (rule, tfidf_vector) in enumerate(zip(index.rules, index.vectors)):
#         if selected and rule["document"] not in selected:
#             continue
#         if citations:
#             article, clause = _normalize(str(rule["article"])), _normalize(str(rule["clause"]))
#             if not any(a == article and (c is None or c == clause) for a, c in citations):
#                 continue

#         overlap = len(query_tfidf.keys() & tfidf_vector.keys())
#         has_lexical_match = overlap >= min(2, len(features) or 1)
#         tfidf_score = sum(
#             weight * tfidf_vector.get(term, 0.0) for term, weight in query_tfidf.items()
#         )
#         emb_score = max(0.0, _dot(query_embedding, index.embeddings[idx])) if use_hybrid else 0.0

#         if not citations:
#             if use_hybrid:
#                 if not has_lexical_match and emb_score < MIN_EMBEDDING_SCORE:
#                     continue
#             elif not has_lexical_match:
#                 continue

#         candidates.append((tfidf_score, emb_score, rule))

#     if not candidates:
#         return []

#     if not use_hybrid:
#         ranked = [(tfidf_score, rule) for tfidf_score, _, rule in candidates]
#     else:
#         max_tfidf = max(tfidf_score for tfidf_score, _, _ in candidates)
#         ranked = [
#             (
#                 (1.0 - HYBRID_EMBEDDING_WEIGHT) * (tfidf_score / max_tfidf if max_tfidf > 0 else 0.0)
#                 + HYBRID_EMBEDDING_WEIGHT * emb_score,
#                 rule,
#             )
#             for tfidf_score, emb_score, rule in candidates
#         ]

#     ranked.sort(key=lambda pair: pair[0], reverse=True)
#     return [rule.copy() for _, rule in ranked[:limit]]


# def warm_embedding_cache(wait_on_rate_limit: bool = True) -> bool:
#     """Tạo trước toàn bộ cache embedding (chờ giữa các đợt nếu gặp giới hạn Free Tier)."""
#     global _cached_index
#     rules = load_rules()
#     config = _embedding_config()
#     embeddings, _ = _build_embeddings(rules, config, wait_on_rate_limit=wait_on_rate_limit)
#     if embeddings is not None:
#         with _index_lock:
#             _cached_index = None
#         return True
#     return False


# if __name__ == "__main__":
#     from dotenv import load_dotenv

#     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
#     print("Đang tạo cache embedding cho toàn bộ PDF (có thể mất vài phút nếu dùng Free Tier)…")
#     ok = warm_embedding_cache(wait_on_rate_limit=True)
#     print("Hoàn tất Hybrid Embedding!" if ok else "Chưa tạo được embedding (kiểm tra GEMINI_API_KEY hoặc kết nối).")

# from collections import Counter
# from dataclasses import dataclass, field
# from functools import lru_cache
# from hashlib import sha256
# from http.client import HTTPException
# import json
# from math import log, sqrt
# from operator import mul
# import os
# from pathlib import Path
# import re
# from stat import S_ISREG
# from threading import Lock
# import time
# from typing import Iterator
# import unicodedata
# from urllib.error import HTTPError
# from urllib.request import Request, urlopen

# from pypdf import PdfReader
# from pypdf.errors import PyPdfError

# PDF_DIR = Path(__file__).resolve().parent / "data" / "pdfs"
# EMBEDDING_API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
# DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
# EMBEDDING_DIM = 768
# EMBEDDING_BATCH_SIZE = 100
# EMBEDDING_TEXT_LIMIT = 6000
# MIN_EMBEDDING_SCORE = 0.55
# HYBRID_EMBEDDING_WEIGHT = 0.55
# STOP_WORDS = frozenset(
#     "a ay cac can con cua da dang day de dieu duoc em gi ha hoi khi "
#     "khong la lai luc minh mot nao neu nhu nhung o oi phai ra roi sao se tai "
#     "thi the theo toi trong tu va vay ve vi voi xin".split()
# )
# CITATION = re.compile(
#     r"\b(?:khoan (?P<before>\d+[a-z]?) )?dieu (?P<article>\d+[a-z]?)"
#     r"(?: khoan (?P<after>\d+[a-z]?))?\b"
# )
# WHOLE_ARTICLE_WORDS = frozenset(
#     "ban bao biet cac cho co cu cua cung day dinh doc du dung gi giup gom hay het "
#     "ke khoan khong la liet luat minh nao nhu noi nguyen quy sao so tat the thong "
#     "toan toi tra trich trong tung van ve vi xem xin".split()
# )
# WHOLE_ARTICLE_REQUEST = re.compile(r"\b(?:toan (?:bo|van)|nguyen van|tat ca cac khoan)\b")
# POINT_REFERENCE = re.compile(r"\bdiem [a-z]\b")
# PDF_CACHE_VERSION = 2
# SYNONYM_PHRASES: tuple[tuple[str, tuple[str, ...]], ...] = (
#     ("dau xe", ("do xe",)),
#     ("do xe", ("dau xe",)),
#     ("non bao hiem", ("mu bao hiem",)),
#     ("mu bao hiem", ("non bao hiem",)),
#     ("queo trai", ("re trai",)),
#     ("queo phai", ("re phai",)),
#     ("re trai", ("queo trai",)),
#     ("re phai", ("queo phai",)),
#     ("xe may", ("xe mo to", "xe gan may")),
#     ("cam dau xe", ("cam do xe", "p 131", "p 130")),
#     ("cam do xe", ("p 131", "p 130")),
# )


# # Câu hỏi về hình dạng biển/vạch: bỏ cụm này khỏi TF-IDF (chữ "hình", "màu" xuất hiện khắp
# # phần vạch kẻ đường và kéo sai đoạn); hình thật nằm trong ảnh của PDF nên app sẽ hiện trang PDF.
# VISUAL_INTENT = re.compile(r"\b(?:hinh gi|hinh dang|hinh ve|mau gi|trong nhu the nao|nhin nhu the nao)\b")
# ARTICLE_START = re.compile(
#     r"^Điều[ \t]+(\d+[a-zđ]?)[ \t]*(?:[.:][ \t]*(.*))?$", re.IGNORECASE
# )
# APPENDIX_START = re.compile(r"^Phụ[ \t]+lục[ \t]+([A-ZĐ])$", re.IGNORECASE)
# CLAUSE_START = re.compile(
#     r"^(?:Khoản[ \t]+)?(\d+[a-zđ]?)(?:\.(\d+)\.(?=[ \t]|$)|\.(?:\d+)?(?=[ \t]|$))(?:[ \t]+(.*)|$)",
#     re.IGNORECASE,
# )
# POINT_START = re.compile(r"^[a-zđ]\)[ \t]*", re.IGNORECASE)
# SECTION_START = re.compile(
#     r"^(?:Chương|Mục|Tiểu mục|Phần)[ \t]+(?:[IVXLCDM]+|\d+)(?:[ \t]*[.:]|$)",
#     re.IGNORECASE,
# )
# FOOTNOTE_START = re.compile(
#     r"^\d+[ \t]+(?:Khoản này|Điểm này|Điều này|Cụm từ|Tên của|"
#     r"Khoản \d+[a-zđ]?(?: và khoản \d+[a-zđ]?)? Điều \d+[a-zđ]? của Luật số)[ \t]+",
#     re.IGNORECASE,
# )
# PAGE_NUMBER = re.compile(r"(?:Trang[ \t]+)?\d+(?:[ \t]*/[ \t]*\d+)?", re.IGNORECASE)
# GAZETTE_HEADER = re.compile(r"^(?:\d+[ \t]+)?CÔNG BÁO[ \t]*(?:/|SỐ)", re.IGNORECASE)
# GAZETTE_CONTINUED = re.compile(r"^\(Tiếp theo Công báo số [^)]+\)$", re.IGNORECASE)
# GAZETTE_NEXT = re.compile(r"^\(Xem tiếp Công báo số [^)]+\)$", re.IGNORECASE)
# CONSOLIDATION_OFFICE = {"VĂN PHÒNG QUỐC HỘI", "VAN PHONG QUOC HQI"}
# CERTIFICATION = re.compile(r"(?:Xác thực văn bản hợp nhất|Xac thuc van ban hop nhat)[ •]*", re.IGNORECASE)


# class PdfIngestError(RuntimeError):
#     """Lỗi đọc hoặc nhận diện điều khoản trong tài liệu PDF."""


# @dataclass
# class _Article:
#     number: int | str
#     title: str
#     page: int
#     lines: list[tuple[int, str]] = field(default_factory=list)


# def _number(raw: str) -> int | str:
#     return int(raw) if raw.isdecimal() else raw.casefold()


# def _page_lines(text: str) -> Iterator[str]:
#     lines = [
#         normalized
#         for line in text.splitlines()
#         if (normalized := " ".join(unicodedata.normalize("NFC", line.replace("\x00", " ")).split()))
#     ]
#     first = 1 if lines and PAGE_NUMBER.fullmatch(lines[0]) else 0
#     last = len(lines) - 1 if lines and PAGE_NUMBER.fullmatch(lines[-1]) else len(lines)
#     first = next((index + 1 for index, line in enumerate(lines) if GAZETTE_CONTINUED.fullmatch(line)), first)
#     if any(CERTIFICATION.fullmatch(line) for line in lines[first:last]):
#         for index in range(last - 1, first - 1, -1):
#             if lines[index] in CONSOLIDATION_OFFICE:
#                 last = index
#                 break
#     for line in lines[first:last]:
#         if FOOTNOTE_START.match(line):
#             break
#         if not (GAZETTE_HEADER.match(line) or GAZETTE_NEXT.fullmatch(line)):
#             yield line


# def _extract_articles(reader: PdfReader) -> tuple[list[_Article], bool]:
#     articles: list[_Article] = []
#     current: _Article | None = None
#     has_text = False
#     for page_number, page in enumerate(reader.pages, 1):
#         try:
#             text = page.extract_text() or ""
#         except PyPdfError:
#             continue
#         has_text |= bool(text.strip())
#         for line in _page_lines(text):
#             heading = ARTICLE_START.match(line)
#             appendix = None if heading else APPENDIX_START.match(line)
#             if heading:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(_number(heading[1]), heading[2] or "", page_number)
#             elif appendix:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(f"Phụ lục {appendix[1].upper()}", "", page_number)
#             elif current is not None and SECTION_START.match(line):
#                 articles.append(current)
#                 current = None
#             elif current is not None:
#                 current.lines.append((page_number, line))
#     if current is not None:
#         articles.append(current)
#     return articles, has_text


# def _format_text(lines: list[str]) -> str:
#     groups: list[list[str]] = [[]]
#     for line in lines:
#         if POINT_START.match(line) and groups[-1]:
#             groups.append([])
#         groups[-1].append(line)
#     return "\n\n".join(" ".join(group) for group in groups if group)


# def _article_spans(
#     article: _Article,
# ) -> Iterator[tuple[str, int | str | None, int, int, str]]:
#     is_appendix = isinstance(article.number, str) and article.number.startswith("Phụ lục ")
#     if is_appendix:
#         letter = re.escape(article.number.removeprefix("Phụ lục "))
#         item_pattern = re.compile(rf"^({letter}(?:\.\d+(?:\.\d+)?|\d+(?:\.\d+)?))\.?[ \t]+(.*)$")
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := item_pattern.match(line)) is not None
#             and not (marker[2] and marker[2][0].islower())
#         ]
#     else:
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := CLAUSE_START.match(line)) is not None
#         ]
#     if not markers:
#         if article.lines:
#             yield (
#                 article.title,
#                 None,
#                 article.page,
#                 article.lines[-1][0],
#                 _format_text([line for _, line in article.lines]),
#             )
#         return

#     # The title can wrap onto a second line before the first numbered clause.
#     title = " ".join(
#         [article.title, *(line for _, line in article.lines[:markers[0][0]])]
#     ).strip()
#     ends = [offset for offset, _, _ in markers[1:]] + [len(article.lines)]
#     for (offset, page, marker), end in zip(markers, ends):
#         lines = [line for _, line in article.lines[offset + 1:end]]
#         if is_appendix:
#             if marker[2]:
#                 lines.insert(0, marker[2])
#             clause: int | str = marker[1]
#         else:
#             if marker[3]:
#                 lines.insert(0, marker[3])
#             if marker[2] is not None:
#                 clause = (
#                     _number(marker[2])
#                     if marker[1].casefold() == str(article.number).casefold()
#                     else f"{marker[1].casefold()}.{marker[2]}"
#                 )
#             else:
#                 clause = _number(marker[1])
#         if lines:
#             yield title, clause, page, article.lines[end - 1][0], _format_text(lines)


# def parse_pdf(path: Path) -> list[dict]:
#     """Đọc PDF có lớp văn bản và giữ toàn bộ các điểm trong mỗi khoản."""
#     try:
#         reader = PdfReader(path)
#         if reader.is_encrypted and not reader.decrypt(""):
#             raise PdfIngestError("PDF yêu cầu mật khẩu.")
#         articles, has_text = _extract_articles(reader)
#     except (OSError, PyPdfError, ValueError, KeyError, TypeError, IndexError, NotImplementedError) as error:
#         raise PdfIngestError("Không đọc được tệp PDF.") from error

#     if not has_text:
#         raise PdfIngestError("PDF không có lớp văn bản. Hãy dùng PDF có thể chọn chữ hoặc chạy OCR.")

#     namespace = sha256(path.name.casefold().encode("utf-8")).hexdigest()[:16]
#     ids: Counter[str] = Counter()
#     passages: list[dict] = []
#     for article in articles:
#         for topic, clause, first_page, last_page, text in _article_spans(article):
#             base_id = f"{namespace}:{article.number}"
#             if clause is not None:
#                 base_id += f"-{clause}"
#             ids[base_id] += 1
#             passage_id = base_id if ids[base_id] == 1 else f"{base_id}:{ids[base_id]}"
#             passages.append(
#                 {
#                     "id": passage_id,
#                     "document": path.name,
#                     "topic": topic or (
#                         str(article.number)
#                         if str(article.number).startswith("Phụ lục ")
#                         else f"Điều {article.number}"
#                     ),
#                     "article": article.number,
#                     "clause": clause,
#                     "point": None,
#                     "pdf_page": first_page,
#                     "pdf_end_page": last_page,
#                     "pdf_path": str(path.resolve()),
#                     "source_url": None,
#                     "text": text,
#                 }
#             )

#     if not passages:
#         raise PdfIngestError("Không tìm thấy điều khoản có nội dung trong PDF.")
#     return passages

# class RuleDataError(RuntimeError):
#     """Không có dữ liệu để tra cứu."""


# class EmbeddingError(RuntimeError):
#     """Lỗi khi tạo vector embedding từ Gemini API."""


# class EmbeddingRateLimitError(EmbeddingError):
#     """Vượt hạn mức tốc độ tạo embedding của Gemini API."""

#     def __init__(self, message: str, retry_after: float = 62.0) -> None:
#         super().__init__(message)
#         self.retry_after = retry_after


# @dataclass(frozen=True)
# class _FileVersion:
#     path: Path
#     size: int
#     modified_ns: int
#     changed_ns: int


# @dataclass(frozen=True)
# class _SearchIndex:
#     rules: list[dict]
#     warnings: tuple[str, ...]
#     idf: dict[str, float]
#     vectors: list[dict[str, float]]
#     filenames: tuple[str, ...]
#     embeddings: tuple[tuple[float, ...], ...] | None = None
#     embedding_model: str | None = None


# _index_lock = Lock()
# _cached_index: tuple[tuple[_FileVersion, ...], str, _SearchIndex] | None = None


# def _file_version(path: Path) -> _FileVersion | None:
#     try:
#         info = path.stat()
#     except FileNotFoundError:
#         return None
#     if not S_ISREG(info.st_mode):
#         return None
#     return _FileVersion(path, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


# def _discover_sources() -> tuple[tuple[_FileVersion, ...], list[str]]:
#     warnings = []
#     try:
#         paths = sorted(PDF_DIR.iterdir(), key=lambda path: (path.name.casefold(), path.name))
#     except FileNotFoundError:
#         return (), warnings
#     except OSError:
#         return (), ["Không thể quét thư mục data/pdfs."]

#     sources = []
#     for path in paths:
#         if path.suffix.casefold() != ".pdf":
#             continue
#         try:
#             version = _file_version(path)
#         except OSError:
#             warnings.append(f"{path.name}: không thể truy cập tệp.")
#             continue
#         if version is not None:
#             sources.append(version)
#     return tuple(sources), warnings


# @lru_cache(maxsize=64)
# def _read_pdf(version: _FileVersion) -> list[dict]:
#     rules = parse_pdf(version.path)
#     if _file_version(version.path) != version:
#         raise OSError("Tệp đã thay đổi trong khi đọc. Hãy thử lại.")
#     return rules


# def _normalize(text: str) -> str:
#     text = unicodedata.normalize("NFKD", text.casefold().replace("đ", "d"))
#     text = "".join(char for char in text if not unicodedata.combining(char))
#     return " ".join(re.findall(r"[a-z0-9]+", text))


# def _features(text: str) -> Counter[str]:
#     normalized = _normalize(text)
#     words = [word for word in normalized.split() if word not in STOP_WORDS]
#     counts = Counter(words)
#     counts.update(f"{left} {right}" for left, right in zip(words, words[1:]))
#     padded = f" {normalized} "
#     for phrase, aliases in SYNONYM_PHRASES:
#         if f" {phrase} " in padded:
#             for alias in aliases:
#                 alias_words = [word for word in alias.split() if word not in STOP_WORDS]
#                 counts.update(alias_words)
#                 counts.update(f"{left} {right}" for left, right in zip(alias_words, alias_words[1:]))
#     return counts


# def _vector(counts: Counter[str], idf: dict[str, float]) -> dict[str, float]:
#     weights = {
#         term: (1 + log(count)) * idf[term]
#         for term, count in counts.items()
#         if term in idf
#     }
#     norm = sqrt(sum(weight * weight for weight in weights.values()))
#     return {term: weight / norm for term, weight in weights.items()} if norm else {}


# def _l2_normalize(values: list[float] | tuple[float, ...]) -> tuple[float, ...]:
#     norm = sqrt(sum(value * value for value in values))
#     if not norm:
#         return ()
#     return tuple(value / norm for value in values)


# def _dot(left: tuple[float, ...], right: tuple[float, ...]) -> float:
#     if len(left) != len(right):
#         return 0.0
#     return sum(map(mul, left, right))


# def _embedding_config() -> tuple[str, str] | None:
#     api_key = os.getenv("GEMINI_API_KEY", "").strip()
#     if not api_key:
#         return None
#     model_id = os.getenv("GEMINI_EMBEDDING_MODEL", "").strip() or DEFAULT_EMBEDDING_MODEL
#     model_id = model_id.removeprefix("models/")
#     if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model_id):
#         return None
#     return api_key, model_id


# def _embedding_signature(config: tuple[str, str] | None) -> str:
#     if config is None:
#         return ""
#     api_key, model_id = config
#     key_hash = sha256(api_key.encode("utf-8")).hexdigest()[:12]
#     return f"{key_hash}:{model_id}:{EMBEDDING_DIM}"


# def _embedding_cache_path() -> Path:
#     return PDF_DIR.parent / ".embedding_cache.json"


# def _pdf_cache_path() -> Path:
#     return PDF_DIR.parent / ".pdf_cache.json"


# def _load_pdf_cache(cache_path: Path) -> dict[str, dict]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if not isinstance(data, dict) or data.get("version") != PDF_CACHE_VERSION or not isinstance(data.get("files"), dict):
#         return {}
#     return {
#         key: entry
#         for key, entry in data["files"].items()
#         if isinstance(key, str) and isinstance(entry, dict) and isinstance(entry.get("rules"), list)
#     }


# def _save_pdf_cache(cache_path: Path, entries: dict[str, dict]) -> None:
#     payload = {"version": PDF_CACHE_VERSION, "files": entries}
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _passage_embed_text(rule: dict) -> str:
#     return f"{rule['topic']}\n{rule['text']}"[:EMBEDDING_TEXT_LIMIT]


# def _text_hash(text: str) -> str:
#     return sha256(text.encode("utf-8")).hexdigest()


# def _load_embedding_cache(cache_path: Path, model_id: str) -> dict[str, tuple[float, ...]]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if (
#         not isinstance(data, dict)
#         or data.get("version") != 1
#         or data.get("model") != model_id
#         or data.get("dim") != EMBEDDING_DIM
#         or not isinstance(data.get("vectors"), dict)
#     ):
#         return {}
#     cached: dict[str, tuple[float, ...]] = {}
#     for key, values in data["vectors"].items():
#         if isinstance(key, str) and isinstance(values, list) and len(values) == EMBEDDING_DIM:
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 continue
#             if normalized:
#                 cached[key] = normalized
#     return cached


# def _save_embedding_cache(
#     cache_path: Path, model_id: str, vectors: dict[str, tuple[float, ...]]
# ) -> None:
#     payload = {
#         "version": 1,
#         "model": model_id,
#         "dim": EMBEDDING_DIM,
#         "vectors": {
#             key: [round(value, 6) for value in vector]
#             for key, vector in vectors.items()
#         },
#     }
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _batch_embed_texts(
#     texts: list[str], task_type: str, api_key: str, model_id: str
# ) -> list[tuple[float, ...]]:
#     vectors: list[tuple[float, ...]] = []
#     for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
#         batch = texts[start:start + EMBEDDING_BATCH_SIZE]
#         payload = {
#             "requests": [
#                 {
#                     "model": f"models/{model_id}",
#                     "content": {"parts": [{"text": text[:EMBEDDING_TEXT_LIMIT]}]},
#                     "taskType": task_type,
#                     "outputDimensionality": EMBEDDING_DIM,
#                 }
#                 for text in batch
#             ]
#         }
#         request = Request(
#             f"{EMBEDDING_API_ROOT}/{model_id}:batchEmbedContents",
#             data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
#             headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
#             method="POST",
#         )
#         try:
#             with urlopen(request, timeout=30) as response:
#                 response_data = json.load(response)
#         except HTTPError as error:
#             retry_after = 62.0
#             body_text = ""
#             if getattr(error, "fp", None) is not None:
#                 try:
#                     body_text = error.read().decode("utf-8", "ignore")
#                 except OSError:
#                     body_text = ""
#                 error.close()
#             if error.code == 429:
#                 match = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', body_text)
#                 if match:
#                     retry_after = max(5.0, float(match.group(1)) + 2.0)
#                 raise EmbeddingRateLimitError(
#                     "Đã chạm hạn mức tạo embedding.", retry_after=retry_after
#                 ) from None
#             raise EmbeddingError(f"Lỗi HTTP {error.code} khi tạo embedding.") from None
#         except (HTTPException, OSError, UnicodeError, json.JSONDecodeError):
#             raise EmbeddingError("Không thể kết nối dịch vụ embedding.") from None

#         embeddings = response_data.get("embeddings") if isinstance(response_data, dict) else None
#         if not isinstance(embeddings, list) or len(embeddings) != len(batch):
#             raise EmbeddingError("Phản hồi embedding không khớp số lượng đoạn.")
#         for item in embeddings:
#             values = item.get("values") if isinstance(item, dict) else None
#             if not isinstance(values, list) or not values:
#                 raise EmbeddingError("Vector embedding không hợp lệ.")
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 raise EmbeddingError("Vector embedding chứa giá trị không hợp lệ.") from None
#             if not normalized:
#                 raise EmbeddingError("Vector embedding có độ dài bằng 0.")
#             vectors.append(normalized)
#     return vectors


# def _build_embeddings(
#     rules: list[dict],
#     config: tuple[str, str] | None,
#     wait_on_rate_limit: bool = False,
#     verbose: bool = False,
# ) -> tuple[tuple[tuple[float, ...], ...] | None, str | None]:
#     if not rules or config is None:
#         return None, None
#     api_key, model_id = config
#     cache_path = _embedding_cache_path()
#     cached = _load_embedding_cache(cache_path, model_id)

#     passage_hashes: list[str] = []
#     missing_texts: dict[str, str] = {}
#     for rule in rules:
#         text = _passage_embed_text(rule)
#         digest = _text_hash(text)
#         passage_hashes.append(digest)
#         if digest not in cached and digest not in missing_texts:
#             missing_texts[digest] = text

#     missing_items = list(missing_texts.items())
#     if verbose:
#         print(f"Cần nhúng {len(missing_items)} đoạn mới (đã có cache {len(cached)} đoạn).")
#     index = 0
#     while index < len(missing_items):
#         batch = missing_items[index:index + EMBEDDING_BATCH_SIZE]
#         try:
#             new_vectors = _batch_embed_texts(
#                 [text for _, text in batch], "RETRIEVAL_DOCUMENT", api_key, model_id
#             )
#         except EmbeddingRateLimitError as error:
#             if not wait_on_rate_limit:
#                 return None, None
#             if verbose:
#                 print(f"Chạm hạn mức API, chờ {error.retry_after:.0f}s rồi chạy tiếp ({index}/{len(missing_items)}).")
#             time.sleep(error.retry_after)
#             continue
#         except EmbeddingError as error:
#             if verbose:
#                 print(f"Lỗi gọi embedding: {error}")
#             return None, None
#         for (digest, _), vector in zip(batch, new_vectors):
#             cached[digest] = vector
#         _save_embedding_cache(cache_path, model_id, cached)
#         index += len(batch)
#         if verbose:
#             print(f"Đã nhúng {index}/{len(missing_items)} đoạn.")

#     return tuple(cached[digest] for digest in passage_hashes), model_id


# def _embed_query(text: str, config: tuple[str, str] | None, expected_dim: int) -> tuple[float, ...] | None:
#     if config is None:
#         return None
#     api_key, model_id = config
#     try:
#         vectors = _batch_embed_texts([text], "RETRIEVAL_QUERY", api_key, model_id)
#     except EmbeddingError:
#         return None
#     vector = vectors[0]
#     return vector if len(vector) == expected_dim else None


# def _build_index(
#     rules: list[dict], warnings: list[str], embedding_config: tuple[str, str] | None = None
# ) -> _SearchIndex:
#     counts = [_features(rule["topic"] + "\n" + rule["text"]) for rule in rules]
#     frequencies = Counter(term for terms in counts for term in terms)
#     idf = {
#         term: 1 + log((1 + len(rules)) / (1 + frequency))
#         for term, frequency in frequencies.items()
#     }
#     filenames = tuple(sorted({rule["document"] for rule in rules}, key=lambda name: (-len(name), name)))
#     embeddings, embedding_model = _build_embeddings(rules, embedding_config)
#     return _SearchIndex(
#         rules,
#         tuple(warnings),
#         idf,
#         [_vector(terms, idf) for terms in counts],
#         filenames,
#         embeddings,
#         embedding_model,
#     )


# def _index() -> _SearchIndex:
#     global _cached_index
#     with _index_lock:
#         sources, warnings = _discover_sources()
#         embedding_config = _embedding_config()
#         signature = _embedding_signature(embedding_config)
#         if (
#             not warnings
#             and _cached_index is not None
#             and _cached_index[0] == sources
#             and _cached_index[1] == signature
#         ):
#             return _cached_index[2]

#         pdf_cache_path = _pdf_cache_path()
#         pdf_cache = _load_pdf_cache(pdf_cache_path) if sources else {}
#         updated_pdf_cache: dict[str, dict] = {}
#         pdf_cache_dirty = False

#         rules = []
#         for source in sources:
#             cache_key = str(source.path.resolve())
#             cached_entry = pdf_cache.get(cache_key)
#             if (
#                 cached_entry is not None
#                 and cached_entry.get("size") == source.size
#                 and cached_entry.get("modified_ns") == source.modified_ns
#                 and cached_entry.get("changed_ns") == source.changed_ns
#             ):
#                 cached_rules = cached_entry["rules"]
#                 rules.extend(cached_rules)
#                 updated_pdf_cache[cache_key] = cached_entry
#                 continue
#             try:
#                 parsed_rules = _read_pdf(source)
#                 rules.extend(parsed_rules)
#                 updated_pdf_cache[cache_key] = {
#                     "size": source.size,
#                     "modified_ns": source.modified_ns,
#                     "changed_ns": source.changed_ns,
#                     "rules": parsed_rules,
#                 }
#                 pdf_cache_dirty = True
#             except PdfIngestError as error:
#                 warnings.append(f"{source.path.name}: {error}")
#             except OSError:
#                 warnings.append(f"{source.path.name}: không đọc được tệp. Hãy thử lại.")

#         if sources and (pdf_cache_dirty or set(updated_pdf_cache) != set(pdf_cache)):
#             _save_pdf_cache(pdf_cache_path, updated_pdf_cache)

#         index = _build_index(rules, warnings, embedding_config)
#         # Retry files that were locked, incomplete or replaced on the next lookup.
#         if not warnings:
#             _cached_index = (sources, signature, index)
#         return index


# def _require_index() -> _SearchIndex:
#     index = _index()
#     if not index.rules:
#         message = "Chưa có PDF đọc được. Hãy thêm PDF có lớp văn bản vào data/pdfs."
#         raise RuleDataError(" ".join((message, *index.warnings)))
#     return index


# def load_rules() -> list[dict]:
#     """Trả các điều khoản đã đọc trong thư mục PDF."""
#     return [rule.copy() for rule in _require_index().rules]


# def index_warnings() -> tuple[str, ...]:
#     """Nạp chỉ mục và trả thông báo về các tệp chưa đọc được."""
#     return _index().warnings


# def retrieval_mode() -> str:
#     """Trả về chế độ tra cứu hiện tại ('hybrid' hoặc 'tfidf')."""
#     index = _index()
#     return "hybrid" if index.embeddings is not None else "tfidf"


# def _source_references(text: str, filenames: tuple[str, ...]) -> tuple[str, set[str]]:
#     selected = set()
#     for filename in filenames:
#         stem = _normalize(Path(filename).stem)
#         full_name = re.escape(_normalize(filename))
#         pattern = rf"\b{full_name}\b"
#         if " " in stem:
#             pattern += rf"|\b(?:trong|cua|tep|file|pdf) {re.escape(stem)}\b"
#         text, count = re.subn(pattern, " ", text)
#         if count:
#             selected.add(filename)
#     return " ".join(text.split()), selected


# def retrieve_whole_article(question: str) -> list[dict] | None:
#     """Trả toàn điều nếu xác định được một PDF chứa điều đó."""
#     normalized = _normalize(question)
#     if not CITATION.search(normalized):
#         return None

#     index = _require_index()
#     normalized, selected = _source_references(normalized, index.filenames)
#     citations = list(CITATION.finditer(normalized))
#     if len(citations) != 1:
#         return None
#     citation = citations[0]
#     if citation["before"] or citation["after"]:
#         return None

#     remainder = f"{normalized[:citation.start()]} {normalized[citation.end():]}"
#     if re.search(r"\d", remainder) or POINT_REFERENCE.search(remainder):
#         return None
#     if not WHOLE_ARTICLE_REQUEST.search(remainder) and set(remainder.split()) - WHOLE_ARTICLE_WORDS:
#         return None

#     matches = [
#         rule for rule in index.rules
#         if _normalize(str(rule["article"])) == citation["article"]
#         and (not selected or rule["document"] in selected)
#     ]
#     if len({rule["document"] for rule in matches}) > 1:
#         return None
#     return [rule.copy() for rule in matches]


# def asks_for_appearance(question: str) -> bool:
#     """Câu hỏi về hình dạng/màu sắc: nội dung nằm trong ảnh nên cần hiện trang PDF."""
#     return VISUAL_INTENT.search(_normalize(question)) is not None


# def retrieve(question: str, limit: int = 4) -> list[dict]:
#     """Xếp hạng các đoạn PDF theo kết hợp TF-IDF và embedding (hybrid)."""
#     if limit <= 0 or not question.strip():
#         return []

#     index = _require_index()
#     normalized, selected = _source_references(_normalize(question), index.filenames)
#     normalized = VISUAL_INTENT.sub(" ", normalized)
#     citations = [
#         (match["article"], match["before"] or match["after"])
#         for match in CITATION.finditer(normalized)
#     ]
#     features = _features(normalized)
#     query_tfidf = _vector(features, index.idf)

#     query_embedding: tuple[float, ...] | None = None
#     if index.embeddings:
#         query_embedding = _embed_query(
#             question.strip(), _embedding_config(), len(index.embeddings[0])
#         )

#     use_hybrid = index.embeddings is not None and query_embedding is not None
#     candidates: list[tuple[float, float, dict]] = []
#     for idx, (rule, tfidf_vector) in enumerate(zip(index.rules, index.vectors)):
#         if selected and rule["document"] not in selected:
#             continue
#         if citations:
#             article, clause = _normalize(str(rule["article"])), _normalize(str(rule["clause"]))
#             if not any(a == article and (c is None or c == clause) for a, c in citations):
#                 continue

#         overlap = len(query_tfidf.keys() & tfidf_vector.keys())
#         has_lexical_match = overlap >= min(2, len(features) or 1)
#         tfidf_score = sum(
#             weight * tfidf_vector.get(term, 0.0) for term, weight in query_tfidf.items()
#         )
#         emb_score = max(0.0, _dot(query_embedding, index.embeddings[idx])) if use_hybrid else 0.0

#         if not citations:
#             if use_hybrid:
#                 if not has_lexical_match and emb_score < MIN_EMBEDDING_SCORE:
#                     continue
#             elif not has_lexical_match:
#                 continue

#         candidates.append((tfidf_score, emb_score, rule))

#     if not candidates:
#         return []

#     if not use_hybrid:
#         ranked = [(tfidf_score, rule) for tfidf_score, _, rule in candidates]
#     else:
#         max_tfidf = max(tfidf_score for tfidf_score, _, _ in candidates)
#         ranked = [
#             (
#                 (1.0 - HYBRID_EMBEDDING_WEIGHT) * (tfidf_score / max_tfidf if max_tfidf > 0 else 0.0)
#                 + HYBRID_EMBEDDING_WEIGHT * emb_score,
#                 rule,
#             )
#             for tfidf_score, emb_score, rule in candidates
#         ]

#     ranked.sort(key=lambda pair: pair[0], reverse=True)
#     return [rule.copy() for _, rule in ranked[:limit]]


# def warm_embedding_cache(wait_on_rate_limit: bool = True, verbose: bool = False) -> bool:
#     """Tạo trước toàn bộ cache embedding (chờ giữa các đợt nếu gặp giới hạn Free Tier)."""
#     global _cached_index
#     rules = load_rules()
#     config = _embedding_config()
#     if config is None and verbose:
#         print("Không thấy GEMINI_API_KEY (kiểm tra file .env cạnh retrieval.py) hoặc tên model embedding không hợp lệ.")
#     embeddings, _ = _build_embeddings(rules, config, wait_on_rate_limit=wait_on_rate_limit, verbose=verbose)
#     if embeddings is not None:
#         with _index_lock:
#             _cached_index = None
#         return True
#     return False


# if __name__ == "__main__":
#     from dotenv import load_dotenv

#     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
#     print("Đang tạo cache embedding cho toàn bộ PDF (có thể mất vài phút nếu dùng Free Tier)…")
#     ok = warm_embedding_cache(wait_on_rate_limit=True, verbose=True)
#     print("Hoàn tất Hybrid Embedding!" if ok else "Chưa tạo được embedding (kiểm tra GEMINI_API_KEY hoặc kết nối).")

#chieu t4
# from collections import Counter
# from dataclasses import dataclass, field
# from functools import lru_cache
# from hashlib import sha256
# from http.client import HTTPException
# import json
# from math import log, sqrt
# from operator import mul
# import os
# from pathlib import Path
# import re
# from stat import S_ISREG
# from threading import Lock
# import time
# from typing import Iterator
# import unicodedata
# from urllib.error import HTTPError
# from urllib.request import Request, urlopen

# from pypdf import PdfReader
# from pypdf.errors import PyPdfError

# PDF_DIR = Path(__file__).resolve().parent / "data" / "pdfs"
# EMBEDDING_API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
# DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
# EMBEDDING_DIM = 768
# EMBEDDING_BATCH_SIZE = 100
# EMBEDDING_TEXT_LIMIT = 6000
# MIN_EMBEDDING_SCORE = 0.55
# HYBRID_EMBEDDING_WEIGHT = 0.55
# STOP_WORDS = frozenset(
#     "a ay cac can con cua da dang day de dieu duoc em gi ha hoi khi "
#     "khong la lai luc minh mot nao neu nhu nhung o oi phai ra roi sao se tai "
#     "thi the theo toi trong tu va vay ve vi voi xin".split()
# )
# CITATION = re.compile(
#     r"\b(?:khoan (?P<before>\d+[a-z]?) )?dieu (?P<article>\d+[a-z]?)"
#     r"(?: khoan (?P<after>\d+[a-z]?))?\b"
# )
# WHOLE_ARTICLE_WORDS = frozenset(
#     "ban bao biet cac cho co cu cua cung day dinh doc du dung gi giup gom hay het "
#     "ke khoan khong la liet luat minh nao nhu noi nguyen quy sao so tat the thong "
#     "toan toi tra trich trong tung van ve vi xem xin".split()
# )
# WHOLE_ARTICLE_REQUEST = re.compile(r"\b(?:toan (?:bo|van)|nguyen van|tat ca cac khoan)\b")
# POINT_REFERENCE = re.compile(r"\bdiem [a-z]\b")
# PDF_CACHE_VERSION = 2
# SYNONYM_PHRASES: tuple[tuple[str, tuple[str, ...]], ...] = (
#     ("dau xe", ("do xe",)),
#     ("do xe", ("dau xe",)),
#     ("non bao hiem", ("mu bao hiem",)),
#     ("mu bao hiem", ("non bao hiem",)),
#     ("queo trai", ("re trai",)),
#     ("queo phai", ("re phai",)),
#     ("re trai", ("queo trai",)),
#     ("re phai", ("queo phai",)),
#     ("xe may", ("xe mo to", "xe gan may")),
#     ("cam dau xe", ("cam do xe", "p 131", "p 130")),
#     ("cam do xe", ("p 131", "p 130")),
#     ("truoc bien", ("hieu luc", "vi tri dat bien")),
#     ("sau bien", ("hieu luc", "vi tri dat bien")),
#     ("bien dung dau xe", ("cam dung xe va do xe", "p 130", "p 131")),
#     ("vuot den do", ("khong chap hanh hieu lenh cua den tin hieu giao thong", "tin hieu mau do", "den tin hieu giao thong")),
#     ("den do", ("tin hieu mau do", "den tin hieu giao thong", "cam di")),
#     ("den vang", ("tin hieu mau vang", "den tin hieu giao thong")),
#     ("den xanh", ("tin hieu mau xanh", "den tin hieu giao thong")),
#     ("chay qua toc do", ("vuot qua toc do", "toc do toi da", "qua toc do quy dinh")),
#     ("nguoc chieu", ("di nguoc chieu", "cam di nguoc chieu")),
#     ("uong ruou bia", ("nong do con", "trong mau hoac hoi tho co nong do con")),
#     ("khong doi mu", ("khong doi mu bao hiem", "doi mu bao hiem")),
# )


# # Câu hỏi về hình dạng biển/vạch: bỏ cụm này khỏi TF-IDF (chữ "hình", "màu" xuất hiện khắp
# # phần vạch kẻ đường và kéo sai đoạn); hình thật nằm trong ảnh của PDF nên app sẽ hiện trang PDF.
# # Câu hỏi về biển/vạch/đèn: bảo đảm có đoạn từ QCVN (báo hiệu đường bộ) trong kết quả,
# # vì các điều "dừng xe, đỗ xe" của Luật có nhiều từ trùng và dễ chiếm hết chỗ.
# SIGN_TOPIC = re.compile(r"\b(?:bien|vach|bao hieu|den tin hieu|den do|den vang|den xanh)\b")
# SIGN_DOC_MARKER = "qcvn"
# VISUAL_INTENT = re.compile(r"\b(?:hinh gi|hinh dang|hinh ve|mau gi|trong nhu the nao|nhin nhu the nao)\b")
# ARTICLE_START = re.compile(
#     r"^Điều[ \t]+(\d+[a-zđ]?)[ \t]*(?:[.:][ \t]*(.*))?$", re.IGNORECASE
# )
# APPENDIX_START = re.compile(r"^Phụ[ \t]+lục[ \t]+([A-ZĐ])$", re.IGNORECASE)
# CLAUSE_START = re.compile(
#     r"^(?:Khoản[ \t]+)?(\d+[a-zđ]?)(?:\.(\d+)\.(?=[ \t]|$)|\.(?:\d+)?(?=[ \t]|$))(?:[ \t]+(.*)|$)",
#     re.IGNORECASE,
# )
# POINT_START = re.compile(r"^[a-zđ]\)[ \t]*", re.IGNORECASE)
# SECTION_START = re.compile(
#     r"^(?:Chương|Mục|Tiểu mục|Phần)[ \t]+(?:[IVXLCDM]+|\d+)(?:[ \t]*[.:]|$)",
#     re.IGNORECASE,
# )
# FOOTNOTE_START = re.compile(
#     r"^\d+[ \t]+(?:Khoản này|Điểm này|Điều này|Cụm từ|Tên của|"
#     r"Khoản \d+[a-zđ]?(?: và khoản \d+[a-zđ]?)? Điều \d+[a-zđ]? của Luật số)[ \t]+",
#     re.IGNORECASE,
# )
# PAGE_NUMBER = re.compile(r"(?:Trang[ \t]+)?\d+(?:[ \t]*/[ \t]*\d+)?", re.IGNORECASE)
# GAZETTE_HEADER = re.compile(r"^(?:\d+[ \t]+)?CÔNG BÁO[ \t]*(?:/|SỐ)", re.IGNORECASE)
# GAZETTE_CONTINUED = re.compile(r"^\(Tiếp theo Công báo số [^)]+\)$", re.IGNORECASE)
# GAZETTE_NEXT = re.compile(r"^\(Xem tiếp Công báo số [^)]+\)$", re.IGNORECASE)
# CONSOLIDATION_OFFICE = {"VĂN PHÒNG QUỐC HỘI", "VAN PHONG QUOC HQI"}
# CERTIFICATION = re.compile(r"(?:Xác thực văn bản hợp nhất|Xac thuc van ban hop nhat)[ •]*", re.IGNORECASE)


# class PdfIngestError(RuntimeError):
#     """Lỗi đọc hoặc nhận diện điều khoản trong tài liệu PDF."""


# @dataclass
# class _Article:
#     number: int | str
#     title: str
#     page: int
#     lines: list[tuple[int, str]] = field(default_factory=list)


# def _number(raw: str) -> int | str:
#     return int(raw) if raw.isdecimal() else raw.casefold()


# def _page_lines(text: str) -> Iterator[str]:
#     lines = [
#         normalized
#         for line in text.splitlines()
#         if (normalized := " ".join(unicodedata.normalize("NFC", line.replace("\x00", " ")).split()))
#     ]
#     first = 1 if lines and PAGE_NUMBER.fullmatch(lines[0]) else 0
#     last = len(lines) - 1 if lines and PAGE_NUMBER.fullmatch(lines[-1]) else len(lines)
#     first = next((index + 1 for index, line in enumerate(lines) if GAZETTE_CONTINUED.fullmatch(line)), first)
#     if any(CERTIFICATION.fullmatch(line) for line in lines[first:last]):
#         for index in range(last - 1, first - 1, -1):
#             if lines[index] in CONSOLIDATION_OFFICE:
#                 last = index
#                 break
#     for line in lines[first:last]:
#         if FOOTNOTE_START.match(line):
#             break
#         if not (GAZETTE_HEADER.match(line) or GAZETTE_NEXT.fullmatch(line)):
#             yield line


# def _extract_articles(reader: PdfReader) -> tuple[list[_Article], bool]:
#     articles: list[_Article] = []
#     current: _Article | None = None
#     has_text = False
#     for page_number, page in enumerate(reader.pages, 1):
#         try:
#             text = page.extract_text() or ""
#         except PyPdfError:
#             continue
#         has_text |= bool(text.strip())
#         for line in _page_lines(text):
#             heading = ARTICLE_START.match(line)
#             appendix = None if heading else APPENDIX_START.match(line)
#             if heading:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(_number(heading[1]), heading[2] or "", page_number)
#             elif appendix:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(f"Phụ lục {appendix[1].upper()}", "", page_number)
#             elif current is not None and SECTION_START.match(line):
#                 articles.append(current)
#                 current = None
#             elif current is not None:
#                 current.lines.append((page_number, line))
#     if current is not None:
#         articles.append(current)
#     return articles, has_text


# def _format_text(lines: list[str]) -> str:
#     groups: list[list[str]] = [[]]
#     for line in lines:
#         if POINT_START.match(line) and groups[-1]:
#             groups.append([])
#         groups[-1].append(line)
#     return "\n\n".join(" ".join(group) for group in groups if group)


# def _article_spans(
#     article: _Article,
# ) -> Iterator[tuple[str, int | str | None, int, int, str]]:
#     is_appendix = isinstance(article.number, str) and article.number.startswith("Phụ lục ")
#     if is_appendix:
#         letter = re.escape(article.number.removeprefix("Phụ lục "))
#         item_pattern = re.compile(rf"^({letter}(?:\.\d+(?:\.\d+)?|\d+(?:\.\d+)?))\.?[ \t]+(.*)$")
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := item_pattern.match(line)) is not None
#             and not (marker[2] and marker[2][0].islower())
#         ]
#     else:
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := CLAUSE_START.match(line)) is not None
#         ]
#     if not markers:
#         if article.lines:
#             yield (
#                 article.title,
#                 None,
#                 article.page,
#                 article.lines[-1][0],
#                 _format_text([line for _, line in article.lines]),
#             )
#         return

#     # The title can wrap onto a second line before the first numbered clause.
#     title = " ".join(
#         [article.title, *(line for _, line in article.lines[:markers[0][0]])]
#     ).strip()
#     ends = [offset for offset, _, _ in markers[1:]] + [len(article.lines)]
#     for (offset, page, marker), end in zip(markers, ends):
#         lines = [line for _, line in article.lines[offset + 1:end]]
#         if is_appendix:
#             if marker[2]:
#                 lines.insert(0, marker[2])
#             clause: int | str = marker[1]
#         else:
#             if marker[3]:
#                 lines.insert(0, marker[3])
#             if marker[2] is not None:
#                 clause = (
#                     _number(marker[2])
#                     if marker[1].casefold() == str(article.number).casefold()
#                     else f"{marker[1].casefold()}.{marker[2]}"
#                 )
#             else:
#                 clause = _number(marker[1])
#         if lines:
#             yield title, clause, page, article.lines[end - 1][0], _format_text(lines)


# def parse_pdf(path: Path) -> list[dict]:
#     """Đọc PDF có lớp văn bản và giữ toàn bộ các điểm trong mỗi khoản."""
#     try:
#         reader = PdfReader(path)
#         if reader.is_encrypted and not reader.decrypt(""):
#             raise PdfIngestError("PDF yêu cầu mật khẩu.")
#         articles, has_text = _extract_articles(reader)
#     except (OSError, PyPdfError, ValueError, KeyError, TypeError, IndexError, NotImplementedError) as error:
#         raise PdfIngestError("Không đọc được tệp PDF.") from error

#     if not has_text:
#         raise PdfIngestError("PDF không có lớp văn bản. Hãy dùng PDF có thể chọn chữ hoặc chạy OCR.")

#     namespace = sha256(path.name.casefold().encode("utf-8")).hexdigest()[:16]
#     ids: Counter[str] = Counter()
#     passages: list[dict] = []
#     for article in articles:
#         for topic, clause, first_page, last_page, text in _article_spans(article):
#             base_id = f"{namespace}:{article.number}"
#             if clause is not None:
#                 base_id += f"-{clause}"
#             ids[base_id] += 1
#             passage_id = base_id if ids[base_id] == 1 else f"{base_id}:{ids[base_id]}"
#             passages.append(
#                 {
#                     "id": passage_id,
#                     "document": path.name,
#                     "topic": topic or (
#                         str(article.number)
#                         if str(article.number).startswith("Phụ lục ")
#                         else f"Điều {article.number}"
#                     ),
#                     "article": article.number,
#                     "clause": clause,
#                     "point": None,
#                     "pdf_page": first_page,
#                     "pdf_end_page": last_page,
#                     "pdf_path": str(path.resolve()),
#                     "source_url": None,
#                     "text": text,
#                 }
#             )

#     if not passages:
#         raise PdfIngestError("Không tìm thấy điều khoản có nội dung trong PDF.")
#     return passages

# class RuleDataError(RuntimeError):
#     """Không có dữ liệu để tra cứu."""


# class EmbeddingError(RuntimeError):
#     """Lỗi khi tạo vector embedding từ Gemini API."""


# class EmbeddingRateLimitError(EmbeddingError):
#     """Vượt hạn mức tốc độ tạo embedding của Gemini API."""

#     def __init__(self, message: str, retry_after: float = 62.0) -> None:
#         super().__init__(message)
#         self.retry_after = retry_after


# @dataclass(frozen=True)
# class _FileVersion:
#     path: Path
#     size: int
#     modified_ns: int
#     changed_ns: int


# @dataclass(frozen=True)
# class _SearchIndex:
#     rules: list[dict]
#     warnings: tuple[str, ...]
#     idf: dict[str, float]
#     vectors: list[dict[str, float]]
#     filenames: tuple[str, ...]
#     embeddings: tuple[tuple[float, ...], ...] | None = None
#     embedding_model: str | None = None


# _index_lock = Lock()
# _cached_index: tuple[tuple[_FileVersion, ...], str, _SearchIndex] | None = None


# def _file_version(path: Path) -> _FileVersion | None:
#     try:
#         info = path.stat()
#     except FileNotFoundError:
#         return None
#     if not S_ISREG(info.st_mode):
#         return None
#     return _FileVersion(path, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


# def _discover_sources() -> tuple[tuple[_FileVersion, ...], list[str]]:
#     warnings = []
#     try:
#         paths = sorted(PDF_DIR.iterdir(), key=lambda path: (path.name.casefold(), path.name))
#     except FileNotFoundError:
#         return (), warnings
#     except OSError:
#         return (), ["Không thể quét thư mục data/pdfs."]

#     sources = []
#     for path in paths:
#         if path.suffix.casefold() != ".pdf":
#             continue
#         try:
#             version = _file_version(path)
#         except OSError:
#             warnings.append(f"{path.name}: không thể truy cập tệp.")
#             continue
#         if version is not None:
#             sources.append(version)
#     return tuple(sources), warnings


# @lru_cache(maxsize=64)
# def _read_pdf(version: _FileVersion) -> list[dict]:
#     rules = parse_pdf(version.path)
#     if _file_version(version.path) != version:
#         raise OSError("Tệp đã thay đổi trong khi đọc. Hãy thử lại.")
#     return rules


# def _normalize(text: str) -> str:
#     text = unicodedata.normalize("NFKD", text.casefold().replace("đ", "d"))
#     text = "".join(char for char in text if not unicodedata.combining(char))
#     return " ".join(re.findall(r"[a-z0-9]+", text))


# def _features(text: str) -> Counter[str]:
#     normalized = _normalize(text)
#     words = [word for word in normalized.split() if word not in STOP_WORDS]
#     counts = Counter(words)
#     counts.update(f"{left} {right}" for left, right in zip(words, words[1:]))
#     padded = f" {normalized} "
#     for phrase, aliases in SYNONYM_PHRASES:
#         if f" {phrase} " in padded:
#             for alias in aliases:
#                 alias_words = [word for word in alias.split() if word not in STOP_WORDS]
#                 counts.update(alias_words)
#                 counts.update(f"{left} {right}" for left, right in zip(alias_words, alias_words[1:]))
#     return counts


# def _vector(counts: Counter[str], idf: dict[str, float]) -> dict[str, float]:
#     weights = {
#         term: (1 + log(count)) * idf[term]
#         for term, count in counts.items()
#         if term in idf
#     }
#     norm = sqrt(sum(weight * weight for weight in weights.values()))
#     return {term: weight / norm for term, weight in weights.items()} if norm else {}


# def _l2_normalize(values: list[float] | tuple[float, ...]) -> tuple[float, ...]:
#     norm = sqrt(sum(value * value for value in values))
#     if not norm:
#         return ()
#     return tuple(value / norm for value in values)


# def _dot(left: tuple[float, ...], right: tuple[float, ...]) -> float:
#     if len(left) != len(right):
#         return 0.0
#     return sum(map(mul, left, right))


# def _embedding_config() -> tuple[str, str] | None:
#     api_key = os.getenv("GEMINI_API_KEY", "").strip()
#     if not api_key:
#         return None
#     model_id = os.getenv("GEMINI_EMBEDDING_MODEL", "").strip() or DEFAULT_EMBEDDING_MODEL
#     model_id = model_id.removeprefix("models/")
#     if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model_id):
#         return None
#     return api_key, model_id


# def _embedding_signature(config: tuple[str, str] | None) -> str:
#     if config is None:
#         return ""
#     api_key, model_id = config
#     key_hash = sha256(api_key.encode("utf-8")).hexdigest()[:12]
#     return f"{key_hash}:{model_id}:{EMBEDDING_DIM}"


# def _embedding_cache_path() -> Path:
#     return PDF_DIR.parent / ".embedding_cache.json"


# def _pdf_cache_path() -> Path:
#     return PDF_DIR.parent / ".pdf_cache.json"


# def _load_pdf_cache(cache_path: Path) -> dict[str, dict]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if not isinstance(data, dict) or data.get("version") != PDF_CACHE_VERSION or not isinstance(data.get("files"), dict):
#         return {}
#     return {
#         key: entry
#         for key, entry in data["files"].items()
#         if isinstance(key, str) and isinstance(entry, dict) and isinstance(entry.get("rules"), list)
#     }


# def _save_pdf_cache(cache_path: Path, entries: dict[str, dict]) -> None:
#     payload = {"version": PDF_CACHE_VERSION, "files": entries}
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _passage_embed_text(rule: dict) -> str:
#     return f"{rule['topic']}\n{rule['text']}"[:EMBEDDING_TEXT_LIMIT]


# def _text_hash(text: str) -> str:
#     return sha256(text.encode("utf-8")).hexdigest()


# def _load_embedding_cache(cache_path: Path, model_id: str) -> dict[str, tuple[float, ...]]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if (
#         not isinstance(data, dict)
#         or data.get("version") != 1
#         or data.get("model") != model_id
#         or data.get("dim") != EMBEDDING_DIM
#         or not isinstance(data.get("vectors"), dict)
#     ):
#         return {}
#     cached: dict[str, tuple[float, ...]] = {}
#     for key, values in data["vectors"].items():
#         if isinstance(key, str) and isinstance(values, list) and len(values) == EMBEDDING_DIM:
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 continue
#             if normalized:
#                 cached[key] = normalized
#     return cached


# def _save_embedding_cache(
#     cache_path: Path, model_id: str, vectors: dict[str, tuple[float, ...]]
# ) -> None:
#     payload = {
#         "version": 1,
#         "model": model_id,
#         "dim": EMBEDDING_DIM,
#         "vectors": {
#             key: [round(value, 6) for value in vector]
#             for key, vector in vectors.items()
#         },
#     }
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _batch_embed_texts(
#     texts: list[str], task_type: str, api_key: str, model_id: str
# ) -> list[tuple[float, ...]]:
#     vectors: list[tuple[float, ...]] = []
#     for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
#         batch = texts[start:start + EMBEDDING_BATCH_SIZE]
#         payload = {
#             "requests": [
#                 {
#                     "model": f"models/{model_id}",
#                     "content": {"parts": [{"text": text[:EMBEDDING_TEXT_LIMIT]}]},
#                     "taskType": task_type,
#                     "outputDimensionality": EMBEDDING_DIM,
#                 }
#                 for text in batch
#             ]
#         }
#         request = Request(
#             f"{EMBEDDING_API_ROOT}/{model_id}:batchEmbedContents",
#             data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
#             headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
#             method="POST",
#         )
#         try:
#             with urlopen(request, timeout=30) as response:
#                 response_data = json.load(response)
#         except HTTPError as error:
#             retry_after = 62.0
#             body_text = ""
#             if getattr(error, "fp", None) is not None:
#                 try:
#                     body_text = error.read().decode("utf-8", "ignore")
#                 except OSError:
#                     body_text = ""
#                 error.close()
#             if error.code == 429:
#                 match = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', body_text)
#                 if match:
#                     retry_after = max(5.0, float(match.group(1)) + 2.0)
#                 raise EmbeddingRateLimitError(
#                     "Đã chạm hạn mức tạo embedding.", retry_after=retry_after
#                 ) from None
#             raise EmbeddingError(f"Lỗi HTTP {error.code} khi tạo embedding.") from None
#         except (HTTPException, OSError, UnicodeError, json.JSONDecodeError):
#             raise EmbeddingError("Không thể kết nối dịch vụ embedding.") from None

#         embeddings = response_data.get("embeddings") if isinstance(response_data, dict) else None
#         if not isinstance(embeddings, list) or len(embeddings) != len(batch):
#             raise EmbeddingError("Phản hồi embedding không khớp số lượng đoạn.")
#         for item in embeddings:
#             values = item.get("values") if isinstance(item, dict) else None
#             if not isinstance(values, list) or not values:
#                 raise EmbeddingError("Vector embedding không hợp lệ.")
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 raise EmbeddingError("Vector embedding chứa giá trị không hợp lệ.") from None
#             if not normalized:
#                 raise EmbeddingError("Vector embedding có độ dài bằng 0.")
#             vectors.append(normalized)
#     return vectors


# def _build_embeddings(
#     rules: list[dict],
#     config: tuple[str, str] | None,
#     wait_on_rate_limit: bool = False,
#     verbose: bool = False,
# ) -> tuple[tuple[tuple[float, ...], ...] | None, str | None]:
#     if not rules or config is None:
#         return None, None
#     api_key, model_id = config
#     cache_path = _embedding_cache_path()
#     cached = _load_embedding_cache(cache_path, model_id)

#     passage_hashes: list[str] = []
#     missing_texts: dict[str, str] = {}
#     for rule in rules:
#         text = _passage_embed_text(rule)
#         digest = _text_hash(text)
#         passage_hashes.append(digest)
#         if digest not in cached and digest not in missing_texts:
#             missing_texts[digest] = text

#     missing_items = list(missing_texts.items())
#     if verbose:
#         print(f"Cần nhúng {len(missing_items)} đoạn mới (đã có cache {len(cached)} đoạn).")
#     index = 0
#     while index < len(missing_items):
#         batch = missing_items[index:index + EMBEDDING_BATCH_SIZE]
#         try:
#             new_vectors = _batch_embed_texts(
#                 [text for _, text in batch], "RETRIEVAL_DOCUMENT", api_key, model_id
#             )
#         except EmbeddingRateLimitError as error:
#             if not wait_on_rate_limit:
#                 return None, None
#             if verbose:
#                 print(f"Chạm hạn mức API, chờ {error.retry_after:.0f}s rồi chạy tiếp ({index}/{len(missing_items)}).")
#             time.sleep(error.retry_after)
#             continue
#         except EmbeddingError as error:
#             if verbose:
#                 print(f"Lỗi gọi embedding: {error}")
#             return None, None
#         for (digest, _), vector in zip(batch, new_vectors):
#             cached[digest] = vector
#         _save_embedding_cache(cache_path, model_id, cached)
#         index += len(batch)
#         if verbose:
#             print(f"Đã nhúng {index}/{len(missing_items)} đoạn.")

#     return tuple(cached[digest] for digest in passage_hashes), model_id


# def _embed_query(text: str, config: tuple[str, str] | None, expected_dim: int) -> tuple[float, ...] | None:
#     if config is None:
#         return None
#     api_key, model_id = config
#     try:
#         vectors = _batch_embed_texts([text], "RETRIEVAL_QUERY", api_key, model_id)
#     except EmbeddingError:
#         return None
#     vector = vectors[0]
#     return vector if len(vector) == expected_dim else None


# def _build_index(
#     rules: list[dict], warnings: list[str], embedding_config: tuple[str, str] | None = None
# ) -> _SearchIndex:
#     counts = [_features(rule["topic"] + "\n" + rule["text"]) for rule in rules]
#     frequencies = Counter(term for terms in counts for term in terms)
#     idf = {
#         term: 1 + log((1 + len(rules)) / (1 + frequency))
#         for term, frequency in frequencies.items()
#     }
#     filenames = tuple(sorted({rule["document"] for rule in rules}, key=lambda name: (-len(name), name)))
#     embeddings, embedding_model = _build_embeddings(rules, embedding_config)
#     return _SearchIndex(
#         rules,
#         tuple(warnings),
#         idf,
#         [_vector(terms, idf) for terms in counts],
#         filenames,
#         embeddings,
#         embedding_model,
#     )


# def _index() -> _SearchIndex:
#     global _cached_index
#     with _index_lock:
#         sources, warnings = _discover_sources()
#         embedding_config = _embedding_config()
#         signature = _embedding_signature(embedding_config)
#         if (
#             not warnings
#             and _cached_index is not None
#             and _cached_index[0] == sources
#             and _cached_index[1] == signature
#         ):
#             return _cached_index[2]

#         pdf_cache_path = _pdf_cache_path()
#         pdf_cache = _load_pdf_cache(pdf_cache_path) if sources else {}
#         updated_pdf_cache: dict[str, dict] = {}
#         pdf_cache_dirty = False

#         rules = []
#         for source in sources:
#             cache_key = str(source.path.resolve())
#             cached_entry = pdf_cache.get(cache_key)
#             if (
#                 cached_entry is not None
#                 and cached_entry.get("size") == source.size
#                 and cached_entry.get("modified_ns") == source.modified_ns
#                 and cached_entry.get("changed_ns") == source.changed_ns
#             ):
#                 cached_rules = cached_entry["rules"]
#                 rules.extend(cached_rules)
#                 updated_pdf_cache[cache_key] = cached_entry
#                 continue
#             try:
#                 parsed_rules = _read_pdf(source)
#                 rules.extend(parsed_rules)
#                 updated_pdf_cache[cache_key] = {
#                     "size": source.size,
#                     "modified_ns": source.modified_ns,
#                     "changed_ns": source.changed_ns,
#                     "rules": parsed_rules,
#                 }
#                 pdf_cache_dirty = True
#             except PdfIngestError as error:
#                 warnings.append(f"{source.path.name}: {error}")
#             except OSError:
#                 warnings.append(f"{source.path.name}: không đọc được tệp. Hãy thử lại.")

#         if sources and (pdf_cache_dirty or set(updated_pdf_cache) != set(pdf_cache)):
#             _save_pdf_cache(pdf_cache_path, updated_pdf_cache)

#         index = _build_index(rules, warnings, embedding_config)
#         # Retry files that were locked, incomplete or replaced on the next lookup.
#         if not warnings:
#             _cached_index = (sources, signature, index)
#         return index


# def _require_index() -> _SearchIndex:
#     index = _index()
#     if not index.rules:
#         message = "Chưa có PDF đọc được. Hãy thêm PDF có lớp văn bản vào data/pdfs."
#         raise RuleDataError(" ".join((message, *index.warnings)))
#     return index


# def load_rules() -> list[dict]:
#     """Trả các điều khoản đã đọc trong thư mục PDF."""
#     return [rule.copy() for rule in _require_index().rules]


# def index_warnings() -> tuple[str, ...]:
#     """Nạp chỉ mục và trả thông báo về các tệp chưa đọc được."""
#     return _index().warnings


# def retrieval_mode() -> str:
#     """Trả về chế độ tra cứu hiện tại ('hybrid' hoặc 'tfidf')."""
#     index = _index()
#     return "hybrid" if index.embeddings is not None else "tfidf"


# _DOC_PREFIX_PATTERN = (
#     r"(?:(?:trong|cua|theo|tai|tu|o)\s+)?"
#     r"(?:tep|file|pdf|van ban(?: so)?|bo luat|luat|nghi dinh(?: so)?|thong tu(?: so)?|quyet dinh(?: so)?|quy chuan(?: so)?|so)"
# )


# def _source_references(text: str, filenames: tuple[str, ...]) -> tuple[str, set[str]]:
#     selected = set()
#     for filename in filenames:
#         stem = _normalize(Path(filename).stem)
#         full_name = re.escape(_normalize(filename))
#         pattern = rf"\b{full_name}\b"
#         if " " in stem:
#             pattern += rf"|\b(?:{_DOC_PREFIX_PATTERN}|trong|cua)\s+{re.escape(stem)}\b"
#             pattern += rf"|\b{re.escape(stem)}\b"
#         text, count = re.subn(pattern, " ", text)
#         if count:
#             selected.add(filename)
#     return " ".join(text.split()), selected


# def retrieve_whole_article(question: str) -> list[dict] | None:
#     """Trả toàn điều nếu xác định được một PDF chứa điều đó."""
#     normalized = _normalize(question)
#     if not CITATION.search(normalized):
#         return None

#     index = _require_index()
#     normalized, selected = _source_references(normalized, index.filenames)
#     citations = list(CITATION.finditer(normalized))
#     if len(citations) != 1:
#         return None
#     citation = citations[0]
#     if citation["before"] or citation["after"]:
#         return None

#     remainder = f"{normalized[:citation.start()]} {normalized[citation.end():]}"
#     if re.search(r"\d", remainder) or POINT_REFERENCE.search(remainder):
#         return None
#     if not WHOLE_ARTICLE_REQUEST.search(remainder) and set(remainder.split()) - WHOLE_ARTICLE_WORDS:
#         return None

#     matches = [
#         rule for rule in index.rules
#         if _normalize(str(rule["article"])) == citation["article"]
#         and (not selected or rule["document"] in selected)
#     ]
#     if len({rule["document"] for rule in matches}) > 1:
#         return None
#     return [rule.copy() for rule in matches]


# def asks_for_appearance(question: str) -> bool:
#     """Câu hỏi về hình dạng/màu sắc: nội dung nằm trong ảnh nên cần hiện trang PDF."""
#     return VISUAL_INTENT.search(_normalize(question)) is not None


# def retrieve(question: str, limit: int = 4) -> list[dict]:
#     """Xếp hạng các đoạn PDF theo kết hợp TF-IDF và embedding (hybrid)."""
#     if limit <= 0 or not question.strip():
#         return []

#     index = _require_index()
#     normalized, selected = _source_references(_normalize(question), index.filenames)
#     normalized = VISUAL_INTENT.sub(" ", normalized)
#     citations = [
#         (match["article"], match["before"] or match["after"])
#         for match in CITATION.finditer(normalized)
#     ]
#     features = _features(normalized)
#     query_tfidf = _vector(features, index.idf)

#     query_embedding: tuple[float, ...] | None = None
#     if index.embeddings:
#         query_embedding = _embed_query(
#             question.strip(), _embedding_config(), len(index.embeddings[0])
#         )

#     use_hybrid = index.embeddings is not None and query_embedding is not None
#     candidates: list[tuple[float, float, dict]] = []
#     for idx, (rule, tfidf_vector) in enumerate(zip(index.rules, index.vectors)):
#         if selected and rule["document"] not in selected:
#             continue
#         if citations:
#             article, clause = _normalize(str(rule["article"])), _normalize(str(rule["clause"]))
#             if not any(a == article and (c is None or c == clause) for a, c in citations):
#                 continue

#         overlap = len(query_tfidf.keys() & tfidf_vector.keys())
#         has_lexical_match = overlap >= min(2, len(features) or 1)
#         tfidf_score = sum(
#             weight * tfidf_vector.get(term, 0.0) for term, weight in query_tfidf.items()
#         )
#         emb_score = max(0.0, _dot(query_embedding, index.embeddings[idx])) if use_hybrid else 0.0

#         if not citations:
#             if use_hybrid:
#                 if not has_lexical_match and emb_score < MIN_EMBEDDING_SCORE:
#                     continue
#             elif not has_lexical_match:
#                 continue

#         candidates.append((tfidf_score, emb_score, rule))

#     if not candidates:
#         return []

#     if not use_hybrid:
#         ranked = [(tfidf_score, rule) for tfidf_score, _, rule in candidates]
#     else:
#         max_tfidf = max(tfidf_score for tfidf_score, _, _ in candidates)
#         ranked = [
#             (
#                 (1.0 - HYBRID_EMBEDDING_WEIGHT) * (tfidf_score / max_tfidf if max_tfidf > 0 else 0.0)
#                 + HYBRID_EMBEDDING_WEIGHT * emb_score,
#                 rule,
#             )
#             for tfidf_score, emb_score, rule in candidates
#         ]

#     ranked.sort(key=lambda pair: pair[0], reverse=True)
#     top = ranked[:limit]
#     if SIGN_TOPIC.search(normalized) and limit >= 3:
#         is_sign = lambda pair: SIGN_DOC_MARKER in pair[1]["document"].lower()
#         sign_ranked = [pair for pair in ranked if is_sign(pair)]
#         missing = min(2, len(sign_ranked)) - sum(1 for pair in top if is_sign(pair))
#         if missing > 0:
#             extras = [pair for pair in sign_ranked if pair not in top][:missing]
#             drop = [pair for pair in reversed(top) if not is_sign(pair)][: len(extras)]
#             top = [pair for pair in top if pair not in drop] + extras
#     return [rule.copy() for _, rule in top]


# def warm_embedding_cache(wait_on_rate_limit: bool = True, verbose: bool = False) -> bool:
#     """Tạo trước toàn bộ cache embedding (chờ giữa các đợt nếu gặp giới hạn Free Tier)."""
#     global _cached_index
#     rules = load_rules()
#     config = _embedding_config()
#     if config is None and verbose:
#         print("Không thấy GEMINI_API_KEY (kiểm tra file .env cạnh retrieval.py) hoặc tên model embedding không hợp lệ.")
#     embeddings, _ = _build_embeddings(rules, config, wait_on_rate_limit=wait_on_rate_limit, verbose=verbose)
#     if embeddings is not None:
#         with _index_lock:
#             _cached_index = None
#         return True
#     return False


# if __name__ == "__main__":
#     from dotenv import load_dotenv

#     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
#     print("Đang tạo cache embedding cho toàn bộ PDF (có thể mất vài phút nếu dùng Free Tier)…")
#     ok = warm_embedding_cache(wait_on_rate_limit=True, verbose=True)
#     print("Hoàn tất Hybrid Embedding!" if ok else "Chưa tạo được embedding (kiểm tra GEMINI_API_KEY hoặc kết nối).")

#Chieu thu 7
#CHieu thu 7 lan 1
# from collections import Counter
# from dataclasses import dataclass, field
# from functools import lru_cache
# from hashlib import sha256
# from http.client import HTTPException
# import json
# from math import log, sqrt
# from operator import mul
# import os
# from pathlib import Path
# import re
# from stat import S_ISREG
# from threading import Lock
# import time
# from typing import Iterator
# import unicodedata
# from urllib.error import HTTPError
# from urllib.request import Request, urlopen

# from pypdf import PdfReader
# from pypdf.errors import PyPdfError

# PDF_DIR = Path(__file__).resolve().parent / "data" / "pdfs"
# EMBEDDING_API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
# DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
# EMBEDDING_DIM = 768
# EMBEDDING_BATCH_SIZE = 100
# EMBEDDING_TEXT_LIMIT = 6000
# MIN_EMBEDDING_SCORE = 0.55
# HYBRID_EMBEDDING_WEIGHT = 0.55
# STOP_WORDS = frozenset(
#     "a ay cac can con cua da dang day de dieu duoc em gi ha hoi khi "
#     "khong la lai luc minh mot nao neu nhu nhung o oi phai ra roi sao se tai "
#     "thi the theo toi trong tu va vay ve vi voi xin".split()
# )
# CITATION = re.compile(
#     r"\b(?:khoan (?P<before>\d+[a-z]?) )?dieu (?P<article>\d+[a-z]?)"
#     r"(?: khoan (?P<after>\d+[a-z]?))?\b"
# )
# WHOLE_ARTICLE_WORDS = frozenset(
#     "ban bao biet cac cho co cu cua cung day dinh doc du dung gi giup gom hay het "
#     "ke khoan khong la liet luat minh nao nhu noi nguyen quy sao so tat the thong "
#     "toan toi tra trich trong tung van ve vi xem xin".split()
# )
# WHOLE_ARTICLE_REQUEST = re.compile(r"\b(?:toan (?:bo|van)|nguyen van|tat ca cac khoan)\b")
# POINT_REFERENCE = re.compile(r"\bdiem [a-z]\b")
# PDF_CACHE_VERSION = 2
# SYNONYM_PHRASES: tuple[tuple[str, tuple[str, ...]], ...] = (
#     ("dau xe", ("do xe",)),
#     ("do xe", ("dau xe",)),
#     ("non bao hiem", ("mu bao hiem",)),
#     ("mu bao hiem", ("non bao hiem",)),
#     ("queo trai", ("re trai",)),
#     ("queo phai", ("re phai",)),
#     ("re trai", ("queo trai",)),
#     ("re phai", ("queo phai",)),
#     ("xe may", ("xe mo to", "xe gan may")),
#     ("cam dau xe", ("cam do xe", "p 131", "p 130")),
#     ("cam do xe", ("p 131", "p 130")),
#     ("truoc bien", ("hieu luc", "vi tri dat bien")),
#     ("sau bien", ("hieu luc", "vi tri dat bien")),
#     ("bien dung dau xe", ("cam dung xe va do xe", "p 130", "p 131")),
#     ("vuot den do", ("khong chap hanh hieu lenh cua den tin hieu giao thong", "tin hieu mau do", "den tin hieu giao thong")),
#     ("den do", ("tin hieu mau do", "den tin hieu giao thong", "cam di")),
#     ("den vang", ("tin hieu mau vang", "den tin hieu giao thong")),
#     ("den xanh", ("tin hieu mau xanh", "den tin hieu giao thong")),
#     ("chay qua toc do", ("vuot qua toc do", "toc do toi da", "qua toc do quy dinh")),
#     ("nguoc chieu", ("di nguoc chieu", "cam di nguoc chieu")),
#     ("uong ruou bia", ("nong do con", "trong mau hoac hoi tho co nong do con")),
#     ("khong doi mu", ("khong doi mu bao hiem", "doi mu bao hiem")),
# )


# # Câu hỏi về hình dạng biển/vạch: bỏ cụm này khỏi TF-IDF (chữ "hình", "màu" xuất hiện khắp
# # phần vạch kẻ đường và kéo sai đoạn); hình thật nằm trong ảnh của PDF nên app sẽ hiện trang PDF.
# # Câu hỏi về biển/vạch/đèn: bảo đảm có đoạn từ QCVN (báo hiệu đường bộ) trong kết quả,
# # vì các điều "dừng xe, đỗ xe" của Luật có nhiều từ trùng và dễ chiếm hết chỗ.
# SIGN_TOPIC = re.compile(r"\b(?:bien|vach|bao hieu|den tin hieu|den do|den vang|den xanh)\b")
# SIGN_DOC_MARKER = "qcvn"
# VISUAL_INTENT = re.compile(r"\b(?:hinh gi|hinh dang|hinh ve|mau gi|trong nhu the nao|nhin nhu the nao)\b")
# ARTICLE_START = re.compile(
#     r"^Điều[ \t]+(\d+[a-zđ]?)[ \t]*(?:[.:][ \t]*(.*))?$", re.IGNORECASE
# )
# APPENDIX_START = re.compile(r"^Phụ[ \t]+lục[ \t]+([A-ZĐ])$", re.IGNORECASE)
# CLAUSE_START = re.compile(
#     r"^(?:Khoản[ \t]+)?(\d+[a-zđ]?)(?:\.(\d+)\.(?=[ \t]|$)|\.(?:\d+)?(?=[ \t]|$))(?:[ \t]+(.*)|$)",
#     re.IGNORECASE,
# )
# POINT_START = re.compile(r"^[a-zđ]\)[ \t]*", re.IGNORECASE)
# SECTION_START = re.compile(
#     r"^(?:Chương|Mục|Tiểu mục|Phần)[ \t]+(?:[IVXLCDM]+|\d+)(?:[ \t]*[.:]|$)",
#     re.IGNORECASE,
# )
# FOOTNOTE_START = re.compile(
#     r"^\d+[ \t]+(?:Khoản này|Điểm này|Điều này|Cụm từ|Tên của|"
#     r"Khoản \d+[a-zđ]?(?: và khoản \d+[a-zđ]?)? Điều \d+[a-zđ]? của Luật số)[ \t]+",
#     re.IGNORECASE,
# )
# PAGE_NUMBER = re.compile(r"(?:Trang[ \t]+)?\d+(?:[ \t]*/[ \t]*\d+)?", re.IGNORECASE)
# GAZETTE_HEADER = re.compile(r"^(?:\d+[ \t]+)?CÔNG BÁO[ \t]*(?:/|SỐ)", re.IGNORECASE)
# GAZETTE_CONTINUED = re.compile(r"^\(Tiếp theo Công báo số [^)]+\)$", re.IGNORECASE)
# GAZETTE_NEXT = re.compile(r"^\(Xem tiếp Công báo số [^)]+\)$", re.IGNORECASE)
# CONSOLIDATION_OFFICE = {"VĂN PHÒNG QUỐC HỘI", "VAN PHONG QUOC HQI"}
# CERTIFICATION = re.compile(r"(?:Xác thực văn bản hợp nhất|Xac thuc van ban hop nhat)[ •]*", re.IGNORECASE)


# class PdfIngestError(RuntimeError):
#     """Lỗi đọc hoặc nhận diện điều khoản trong tài liệu PDF."""


# @dataclass
# class _Article:
#     number: int | str
#     title: str
#     page: int
#     lines: list[tuple[int, str]] = field(default_factory=list)


# def _number(raw: str) -> int | str:
#     return int(raw) if raw.isdecimal() else raw.casefold()


# def _page_lines(text: str) -> Iterator[str]:
#     lines = [
#         normalized
#         for line in text.splitlines()
#         if (normalized := " ".join(unicodedata.normalize("NFC", line.replace("\x00", " ")).split()))
#     ]
#     first = 1 if lines and PAGE_NUMBER.fullmatch(lines[0]) else 0
#     last = len(lines) - 1 if lines and PAGE_NUMBER.fullmatch(lines[-1]) else len(lines)
#     first = next((index + 1 for index, line in enumerate(lines) if GAZETTE_CONTINUED.fullmatch(line)), first)
#     if any(CERTIFICATION.fullmatch(line) for line in lines[first:last]):
#         for index in range(last - 1, first - 1, -1):
#             if lines[index] in CONSOLIDATION_OFFICE:
#                 last = index
#                 break
#     for line in lines[first:last]:
#         if FOOTNOTE_START.match(line):
#             break
#         if not (GAZETTE_HEADER.match(line) or GAZETTE_NEXT.fullmatch(line)):
#             yield line


# def _extract_articles(reader: PdfReader) -> tuple[list[_Article], bool]:
#     articles: list[_Article] = []
#     current: _Article | None = None
#     has_text = False
#     for page_number, page in enumerate(reader.pages, 1):
#         try:
#             text = page.extract_text() or ""
#         except PyPdfError:
#             continue
#         has_text |= bool(text.strip())
#         for line in _page_lines(text):
#             heading = ARTICLE_START.match(line)
#             appendix = None if heading else APPENDIX_START.match(line)
#             if heading:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(_number(heading[1]), heading[2] or "", page_number)
#             elif appendix:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(f"Phụ lục {appendix[1].upper()}", "", page_number)
#             elif current is not None and SECTION_START.match(line):
#                 articles.append(current)
#                 current = None
#             elif current is not None:
#                 current.lines.append((page_number, line))
#     if current is not None:
#         articles.append(current)
#     return articles, has_text


# def _format_text(lines: list[str]) -> str:
#     groups: list[list[str]] = [[]]
#     for line in lines:
#         if POINT_START.match(line) and groups[-1]:
#             groups.append([])
#         groups[-1].append(line)
#     return "\n\n".join(" ".join(group) for group in groups if group)


# def _article_spans(
#     article: _Article,
# ) -> Iterator[tuple[str, int | str | None, int, int, str]]:
#     is_appendix = isinstance(article.number, str) and article.number.startswith("Phụ lục ")
#     if is_appendix:
#         letter = re.escape(article.number.removeprefix("Phụ lục "))
#         item_pattern = re.compile(rf"^({letter}(?:\.\d+(?:\.\d+)?|\d+(?:\.\d+)?))\.?[ \t]+(.*)$")
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := item_pattern.match(line)) is not None
#             and not (marker[2] and marker[2][0].islower())
#         ]
#     else:
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := CLAUSE_START.match(line)) is not None
#         ]
#     if not markers:
#         if article.lines:
#             yield (
#                 article.title,
#                 None,
#                 article.page,
#                 article.lines[-1][0],
#                 _format_text([line for _, line in article.lines]),
#             )
#         return

#     # The title can wrap onto a second line before the first numbered clause.
#     title = " ".join(
#         [article.title, *(line for _, line in article.lines[:markers[0][0]])]
#     ).strip()
#     ends = [offset for offset, _, _ in markers[1:]] + [len(article.lines)]
#     for (offset, page, marker), end in zip(markers, ends):
#         lines = [line for _, line in article.lines[offset + 1:end]]
#         if is_appendix:
#             if marker[2]:
#                 lines.insert(0, marker[2])
#             clause: int | str = marker[1]
#         else:
#             if marker[3]:
#                 lines.insert(0, marker[3])
#             if marker[2] is not None:
#                 clause = (
#                     _number(marker[2])
#                     if marker[1].casefold() == str(article.number).casefold()
#                     else f"{marker[1].casefold()}.{marker[2]}"
#                 )
#             else:
#                 clause = _number(marker[1])
#         if lines:
#             yield title, clause, page, article.lines[end - 1][0], _format_text(lines)


# def parse_pdf(path: Path) -> list[dict]:
#     """Đọc PDF có lớp văn bản và giữ toàn bộ các điểm trong mỗi khoản."""
#     try:
#         reader = PdfReader(path)
#         if reader.is_encrypted and not reader.decrypt(""):
#             raise PdfIngestError("PDF yêu cầu mật khẩu.")
#         articles, has_text = _extract_articles(reader)
#     except (OSError, PyPdfError, ValueError, KeyError, TypeError, IndexError, NotImplementedError) as error:
#         raise PdfIngestError("Không đọc được tệp PDF.") from error

#     if not has_text:
#         raise PdfIngestError("PDF không có lớp văn bản. Hãy dùng PDF có thể chọn chữ hoặc chạy OCR.")

#     namespace = sha256(path.name.casefold().encode("utf-8")).hexdigest()[:16]
#     ids: Counter[str] = Counter()
#     passages: list[dict] = []
#     for article in articles:
#         for topic, clause, first_page, last_page, text in _article_spans(article):
#             base_id = f"{namespace}:{article.number}"
#             if clause is not None:
#                 base_id += f"-{clause}"
#             ids[base_id] += 1
#             passage_id = base_id if ids[base_id] == 1 else f"{base_id}:{ids[base_id]}"
#             passages.append(
#                 {
#                     "id": passage_id,
#                     "document": path.name,
#                     "topic": topic or (
#                         str(article.number)
#                         if str(article.number).startswith("Phụ lục ")
#                         else f"Điều {article.number}"
#                     ),
#                     "article": article.number,
#                     "clause": clause,
#                     "point": None,
#                     "pdf_page": first_page,
#                     "pdf_end_page": last_page,
#                     "pdf_path": str(path.resolve()),
#                     "source_url": None,
#                     "text": text,
#                 }
#             )

#     if not passages:
#         raise PdfIngestError("Không tìm thấy điều khoản có nội dung trong PDF.")
#     return passages

# class RuleDataError(RuntimeError):
#     """Không có dữ liệu để tra cứu."""


# class EmbeddingError(RuntimeError):
#     """Lỗi khi tạo vector embedding từ Gemini API."""


# class EmbeddingRateLimitError(EmbeddingError):
#     """Vượt hạn mức tốc độ tạo embedding của Gemini API."""

#     def __init__(self, message: str, retry_after: float = 62.0) -> None:
#         super().__init__(message)
#         self.retry_after = retry_after


# @dataclass(frozen=True)
# class _FileVersion:
#     path: Path
#     size: int
#     modified_ns: int
#     changed_ns: int


# @dataclass(frozen=True)
# class _SearchIndex:
#     rules: list[dict]
#     warnings: tuple[str, ...]
#     idf: dict[str, float]
#     vectors: list[dict[str, float]]
#     filenames: tuple[str, ...]
#     embeddings: tuple[tuple[float, ...], ...] | None = None
#     embedding_model: str | None = None


# _index_lock = Lock()
# _cached_index: tuple[tuple[_FileVersion, ...], str, _SearchIndex] | None = None


# def _file_version(path: Path) -> _FileVersion | None:
#     try:
#         info = path.stat()
#     except FileNotFoundError:
#         return None
#     if not S_ISREG(info.st_mode):
#         return None
#     return _FileVersion(path, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


# def _discover_sources() -> tuple[tuple[_FileVersion, ...], list[str]]:
#     warnings = []
#     try:
#         paths = sorted(PDF_DIR.iterdir(), key=lambda path: (path.name.casefold(), path.name))
#     except FileNotFoundError:
#         return (), warnings
#     except OSError:
#         return (), ["Không thể quét thư mục data/pdfs."]

#     sources = []
#     for path in paths:
#         if path.suffix.casefold() != ".pdf":
#             continue
#         try:
#             version = _file_version(path)
#         except OSError:
#             warnings.append(f"{path.name}: không thể truy cập tệp.")
#             continue
#         if version is not None:
#             sources.append(version)
#     return tuple(sources), warnings


# @lru_cache(maxsize=64)
# def _read_pdf(version: _FileVersion) -> list[dict]:
#     rules = parse_pdf(version.path)
#     if _file_version(version.path) != version:
#         raise OSError("Tệp đã thay đổi trong khi đọc. Hãy thử lại.")
#     return rules


# def _normalize(text: str) -> str:
#     text = unicodedata.normalize("NFKD", text.casefold().replace("đ", "d"))
#     text = "".join(char for char in text if not unicodedata.combining(char))
#     return " ".join(re.findall(r"[a-z0-9]+", text))


# def _features(text: str) -> Counter[str]:
#     normalized = _normalize(text)
#     words = [word for word in normalized.split() if word not in STOP_WORDS]
#     counts = Counter(words)
#     counts.update(f"{left} {right}" for left, right in zip(words, words[1:]))
#     padded = f" {normalized} "
#     for phrase, aliases in SYNONYM_PHRASES:
#         if f" {phrase} " in padded:
#             for alias in aliases:
#                 alias_words = [word for word in alias.split() if word not in STOP_WORDS]
#                 counts.update(alias_words)
#                 counts.update(f"{left} {right}" for left, right in zip(alias_words, alias_words[1:]))
#     return counts


# def _vector(counts: Counter[str], idf: dict[str, float]) -> dict[str, float]:
#     weights = {
#         term: (1 + log(count)) * idf[term]
#         for term, count in counts.items()
#         if term in idf
#     }
#     norm = sqrt(sum(weight * weight for weight in weights.values()))
#     return {term: weight / norm for term, weight in weights.items()} if norm else {}


# def _l2_normalize(values: list[float] | tuple[float, ...]) -> tuple[float, ...]:
#     norm = sqrt(sum(value * value for value in values))
#     if not norm:
#         return ()
#     return tuple(value / norm for value in values)


# def _dot(left: tuple[float, ...], right: tuple[float, ...]) -> float:
#     if len(left) != len(right):
#         return 0.0
#     return sum(map(mul, left, right))


# def _embedding_config() -> tuple[str, str] | None:
#     api_key = os.getenv("GEMINI_API_KEY", "").strip()
#     if not api_key:
#         return None
#     model_id = os.getenv("GEMINI_EMBEDDING_MODEL", "").strip() or DEFAULT_EMBEDDING_MODEL
#     model_id = model_id.removeprefix("models/")
#     if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model_id):
#         return None
#     return api_key, model_id


# def _embedding_signature(config: tuple[str, str] | None) -> str:
#     if config is None:
#         return ""
#     api_key, model_id = config
#     key_hash = sha256(api_key.encode("utf-8")).hexdigest()[:12]
#     return f"{key_hash}:{model_id}:{EMBEDDING_DIM}"


# def _embedding_cache_path() -> Path:
#     return PDF_DIR.parent / ".embedding_cache.json"


# def _pdf_cache_path() -> Path:
#     return PDF_DIR.parent / ".pdf_cache.json"


# def _load_pdf_cache(cache_path: Path) -> dict[str, dict]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if not isinstance(data, dict) or data.get("version") != PDF_CACHE_VERSION or not isinstance(data.get("files"), dict):
#         return {}
#     return {
#         key: entry
#         for key, entry in data["files"].items()
#         if isinstance(key, str) and isinstance(entry, dict) and isinstance(entry.get("rules"), list)
#     }


# def _save_pdf_cache(cache_path: Path, entries: dict[str, dict]) -> None:
#     payload = {"version": PDF_CACHE_VERSION, "files": entries}
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _passage_embed_text(rule: dict) -> str:
#     return f"{rule['topic']}\n{rule['text']}"[:EMBEDDING_TEXT_LIMIT]


# def _text_hash(text: str) -> str:
#     return sha256(text.encode("utf-8")).hexdigest()


# def _load_embedding_cache(cache_path: Path, model_id: str) -> dict[str, tuple[float, ...]]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if (
#         not isinstance(data, dict)
#         or data.get("version") != 1
#         or data.get("model") != model_id
#         or data.get("dim") != EMBEDDING_DIM
#         or not isinstance(data.get("vectors"), dict)
#     ):
#         return {}
#     cached: dict[str, tuple[float, ...]] = {}
#     for key, values in data["vectors"].items():
#         if isinstance(key, str) and isinstance(values, list) and len(values) == EMBEDDING_DIM:
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 continue
#             if normalized:
#                 cached[key] = normalized
#     return cached


# def _save_embedding_cache(
#     cache_path: Path, model_id: str, vectors: dict[str, tuple[float, ...]]
# ) -> None:
#     payload = {
#         "version": 1,
#         "model": model_id,
#         "dim": EMBEDDING_DIM,
#         "vectors": {
#             key: [round(value, 6) for value in vector]
#             for key, vector in vectors.items()
#         },
#     }
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _batch_embed_texts(
#     texts: list[str], task_type: str, api_key: str, model_id: str
# ) -> list[tuple[float, ...]]:
#     vectors: list[tuple[float, ...]] = []
#     for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
#         batch = texts[start:start + EMBEDDING_BATCH_SIZE]
#         payload = {
#             "requests": [
#                 {
#                     "model": f"models/{model_id}",
#                     "content": {"parts": [{"text": text[:EMBEDDING_TEXT_LIMIT]}]},
#                     "taskType": task_type,
#                     "outputDimensionality": EMBEDDING_DIM,
#                 }
#                 for text in batch
#             ]
#         }
#         request = Request(
#             f"{EMBEDDING_API_ROOT}/{model_id}:batchEmbedContents",
#             data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
#             headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
#             method="POST",
#         )
#         try:
#             with urlopen(request, timeout=30) as response:
#                 response_data = json.load(response)
#         except HTTPError as error:
#             retry_after = 62.0
#             body_text = ""
#             if getattr(error, "fp", None) is not None:
#                 try:
#                     body_text = error.read().decode("utf-8", "ignore")
#                 except OSError:
#                     body_text = ""
#                 error.close()
#             if error.code == 429:
#                 match = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', body_text)
#                 if match:
#                     retry_after = max(5.0, float(match.group(1)) + 2.0)
#                 raise EmbeddingRateLimitError(
#                     "Đã chạm hạn mức tạo embedding.", retry_after=retry_after
#                 ) from None
#             raise EmbeddingError(f"Lỗi HTTP {error.code} khi tạo embedding.") from None
#         except (HTTPException, OSError, UnicodeError, json.JSONDecodeError):
#             raise EmbeddingError("Không thể kết nối dịch vụ embedding.") from None

#         embeddings = response_data.get("embeddings") if isinstance(response_data, dict) else None
#         if not isinstance(embeddings, list) or len(embeddings) != len(batch):
#             raise EmbeddingError("Phản hồi embedding không khớp số lượng đoạn.")
#         for item in embeddings:
#             values = item.get("values") if isinstance(item, dict) else None
#             if not isinstance(values, list) or not values:
#                 raise EmbeddingError("Vector embedding không hợp lệ.")
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 raise EmbeddingError("Vector embedding chứa giá trị không hợp lệ.") from None
#             if not normalized:
#                 raise EmbeddingError("Vector embedding có độ dài bằng 0.")
#             vectors.append(normalized)
#     return vectors


# def _build_embeddings(
#     rules: list[dict],
#     config: tuple[str, str] | None,
#     wait_on_rate_limit: bool = False,
#     verbose: bool = False,
# ) -> tuple[tuple[tuple[float, ...], ...] | None, str | None]:
#     if not rules or config is None:
#         return None, None
#     api_key, model_id = config
#     cache_path = _embedding_cache_path()
#     cached = _load_embedding_cache(cache_path, model_id)

#     passage_hashes: list[str] = []
#     missing_texts: dict[str, str] = {}
#     for rule in rules:
#         text = _passage_embed_text(rule)
#         digest = _text_hash(text)
#         passage_hashes.append(digest)
#         if digest not in cached and digest not in missing_texts:
#             missing_texts[digest] = text

#     missing_items = list(missing_texts.items())
#     if verbose:
#         print(f"Cần nhúng {len(missing_items)} đoạn mới (đã có cache {len(cached)} đoạn).")
#     index = 0
#     while index < len(missing_items):
#         batch = missing_items[index:index + EMBEDDING_BATCH_SIZE]
#         try:
#             new_vectors = _batch_embed_texts(
#                 [text for _, text in batch], "RETRIEVAL_DOCUMENT", api_key, model_id
#             )
#         except EmbeddingRateLimitError as error:
#             if not wait_on_rate_limit:
#                 return None, None
#             if verbose:
#                 print(f"Chạm hạn mức API, chờ {error.retry_after:.0f}s rồi chạy tiếp ({index}/{len(missing_items)}).")
#             time.sleep(error.retry_after)
#             continue
#         except EmbeddingError as error:
#             if verbose:
#                 print(f"Lỗi gọi embedding: {error}")
#             return None, None
#         for (digest, _), vector in zip(batch, new_vectors):
#             cached[digest] = vector
#         _save_embedding_cache(cache_path, model_id, cached)
#         index += len(batch)
#         if verbose:
#             print(f"Đã nhúng {index}/{len(missing_items)} đoạn.")

#     return tuple(cached[digest] for digest in passage_hashes), model_id


# def _embed_query(text: str, config: tuple[str, str] | None, expected_dim: int) -> tuple[float, ...] | None:
#     if config is None:
#         return None
#     api_key, model_id = config
#     try:
#         vectors = _batch_embed_texts([text], "RETRIEVAL_QUERY", api_key, model_id)
#     except EmbeddingError:
#         return None
#     vector = vectors[0]
#     return vector if len(vector) == expected_dim else None


# def _build_index(
#     rules: list[dict], warnings: list[str], embedding_config: tuple[str, str] | None = None
# ) -> _SearchIndex:
#     counts = [_features(rule["topic"] + "\n" + rule["text"]) for rule in rules]
#     frequencies = Counter(term for terms in counts for term in terms)
#     idf = {
#         term: 1 + log((1 + len(rules)) / (1 + frequency))
#         for term, frequency in frequencies.items()
#     }
#     filenames = tuple(sorted({rule["document"] for rule in rules}, key=lambda name: (-len(name), name)))
#     embeddings, embedding_model = _build_embeddings(rules, embedding_config)
#     return _SearchIndex(
#         rules,
#         tuple(warnings),
#         idf,
#         [_vector(terms, idf) for terms in counts],
#         filenames,
#         embeddings,
#         embedding_model,
#     )


# def _index() -> _SearchIndex:
#     global _cached_index
#     with _index_lock:
#         sources, warnings = _discover_sources()
#         embedding_config = _embedding_config()
#         signature = _embedding_signature(embedding_config)
#         if (
#             not warnings
#             and _cached_index is not None
#             and _cached_index[0] == sources
#             and _cached_index[1] == signature
#         ):
#             return _cached_index[2]

#         pdf_cache_path = _pdf_cache_path()
#         pdf_cache = _load_pdf_cache(pdf_cache_path) if sources else {}
#         updated_pdf_cache: dict[str, dict] = {}
#         pdf_cache_dirty = False

#         rules = []
#         for source in sources:
#             cache_key = str(source.path.resolve())
#             cached_entry = pdf_cache.get(cache_key)
#             if (
#                 cached_entry is not None
#                 and cached_entry.get("size") == source.size
#                 and cached_entry.get("modified_ns") == source.modified_ns
#                 and cached_entry.get("changed_ns") == source.changed_ns
#             ):
#                 cached_rules = cached_entry["rules"]
#                 rules.extend(cached_rules)
#                 updated_pdf_cache[cache_key] = cached_entry
#                 continue
#             try:
#                 parsed_rules = _read_pdf(source)
#                 rules.extend(parsed_rules)
#                 updated_pdf_cache[cache_key] = {
#                     "size": source.size,
#                     "modified_ns": source.modified_ns,
#                     "changed_ns": source.changed_ns,
#                     "rules": parsed_rules,
#                 }
#                 pdf_cache_dirty = True
#             except PdfIngestError as error:
#                 warnings.append(f"{source.path.name}: {error}")
#             except OSError:
#                 warnings.append(f"{source.path.name}: không đọc được tệp. Hãy thử lại.")

#         if sources and (pdf_cache_dirty or set(updated_pdf_cache) != set(pdf_cache)):
#             _save_pdf_cache(pdf_cache_path, updated_pdf_cache)

#         index = _build_index(rules, warnings, embedding_config)
#         # Retry files that were locked, incomplete or replaced on the next lookup.
#         if not warnings:
#             _cached_index = (sources, signature, index)
#         return index


# def _require_index() -> _SearchIndex:
#     index = _index()
#     if not index.rules:
#         message = "Chưa có PDF đọc được. Hãy thêm PDF có lớp văn bản vào data/pdfs."
#         raise RuleDataError(" ".join((message, *index.warnings)))
#     return index


# def load_rules() -> list[dict]:
#     """Trả các điều khoản đã đọc trong thư mục PDF."""
#     return [rule.copy() for rule in _require_index().rules]


# def index_warnings() -> tuple[str, ...]:
#     """Nạp chỉ mục và trả thông báo về các tệp chưa đọc được."""
#     return _index().warnings


# def retrieval_mode() -> str:
#     """Trả về chế độ tra cứu hiện tại ('hybrid' hoặc 'tfidf')."""
#     index = _index()
#     return "hybrid" if index.embeddings is not None else "tfidf"


# _DOC_PREFIX_PATTERN = (
#     r"(?:(?:trong|cua|theo|tai|tu|o)\s+)?"
#     r"(?:tep|file|pdf|van ban(?: so)?|bo luat|luat|nghi dinh(?: so)?|thong tu(?: so)?|quyet dinh(?: so)?|quy chuan(?: so)?|so)"
# )
# _LEGAL_REF_PATTERN = re.compile(
#     r"\b(?:(?:trong|cua|theo|tai|tu|o)\s+)?"
#     r"(?P<kind>van ban(?: so)?|bo luat|luat|nghi dinh(?: so)?|thong tu(?: so)?|quyet dinh(?: so)?|quy chuan(?: so)?)"
#     r"\s+(?P<num>\d+)"
#     r"(?:\s+(?P<year>\d{4}))?"
#     r"(?:\s+(?:tt|nd|qh|cp|bgtvt|bca|bxd|vbhn|vpqh|qcvn))*\b"
# )
# _KIND_HINTS = {
#     "thong tu": ("tt", "bgtvt", "bca", "bxd", "thong tu"),
#     "nghi dinh": ("nd", "cp", "nghi dinh"),
#     "van ban": ("vbhn", "vpqh", "van ban"),
#     "luat": ("qh", "luat", "vbhn"),
#     "bo luat": ("qh", "bo luat"),
#     "quyet dinh": ("qd", "quyet dinh"),
#     "quy chuan": ("qcvn", "quy chuan"),
# }


# def _match_legal_ref_files(kind: str, num: str, year: str | None, filenames: tuple[str, ...]) -> set[str]:
#     base_kind = kind.replace(" so", "").strip()
#     num_re = re.compile(rf"\b{re.escape(num)}\b")
#     year_re = re.compile(rf"\b{re.escape(year)}\b") if year else None
#     num_matches = [fn for fn in filenames if num_re.search(_normalize(Path(fn).stem))]
#     if not num_matches:
#         return set()
#     if len(num_matches) == 1:
#         return set(num_matches)

#     if year_re is not None:
#         year_matches = [fn for fn in num_matches if year_re.search(_normalize(Path(fn).stem))]
#         if len(year_matches) == 1:
#             return set(year_matches)
#         if year_matches:
#             num_matches = year_matches

#     hints = _KIND_HINTS.get(base_kind, ())
#     hint_matches = [
#         fn for fn in num_matches
#         if any(re.search(rf"\b{re.escape(h)}\b", _normalize(Path(fn).stem)) for h in hints)
#     ]
#     return set(hint_matches) if len(hint_matches) == 1 else set()


# def _source_references(text: str, filenames: tuple[str, ...]) -> tuple[str, set[str]]:
#     selected = set()
#     for filename in filenames:
#         stem = _normalize(Path(filename).stem)
#         full_name = re.escape(_normalize(filename))
#         pattern = rf"\b{full_name}\b"
#         if " " in stem:
#             pattern += rf"|\b(?:{_DOC_PREFIX_PATTERN}|trong|cua)\s+{re.escape(stem)}\b"
#             pattern += rf"|\b{re.escape(stem)}\b"
#         text, count = re.subn(pattern, " ", text)
#         if count:
#             selected.add(filename)

#     if not selected:
#         spans_to_remove: list[tuple[int, int]] = []
#         for match in _LEGAL_REF_PATTERN.finditer(text):
#             matched_files = _match_legal_ref_files(
#                 match.group("kind"), match.group("num"), match.group("year"), filenames
#             )
#             if matched_files:
#                 selected.update(matched_files)
#                 spans_to_remove.append(match.span())
#         for start, end in reversed(spans_to_remove):
#             text = f"{text[:start]} {text[end:]}"

#     return " ".join(text.split()), selected


# def retrieve_whole_article(question: str) -> list[dict] | None:
#     """Trả toàn điều nếu xác định được một PDF chứa điều đó."""
#     normalized = _normalize(question)
#     if not CITATION.search(normalized):
#         return None

#     index = _require_index()
#     normalized, selected = _source_references(normalized, index.filenames)
#     citations = list(CITATION.finditer(normalized))
#     if len(citations) != 1:
#         return None
#     citation = citations[0]
#     if citation["before"] or citation["after"]:
#         return None

#     remainder = f"{normalized[:citation.start()]} {normalized[citation.end():]}"
#     if re.search(r"\d", remainder) or POINT_REFERENCE.search(remainder):
#         return None
#     if not WHOLE_ARTICLE_REQUEST.search(remainder) and set(remainder.split()) - WHOLE_ARTICLE_WORDS:
#         return None

#     matches = [
#         rule for rule in index.rules
#         if _normalize(str(rule["article"])) == citation["article"]
#         and (not selected or rule["document"] in selected)
#     ]
#     if len({rule["document"] for rule in matches}) > 1:
#         return None
#     return [rule.copy() for rule in matches]


# def asks_for_appearance(question: str) -> bool:
#     """Câu hỏi về hình dạng/màu sắc: nội dung nằm trong ảnh nên cần hiện trang PDF."""
#     return VISUAL_INTENT.search(_normalize(question)) is not None


# def retrieve(question: str, limit: int = 4) -> list[dict]:
#     """Xếp hạng các đoạn PDF theo kết hợp TF-IDF và embedding (hybrid)."""
#     if limit <= 0 or not question.strip():
#         return []

#     index = _require_index()
#     normalized, selected = _source_references(_normalize(question), index.filenames)
#     normalized = VISUAL_INTENT.sub(" ", normalized)
#     citations = [
#         (match["article"], match["before"] or match["after"])
#         for match in CITATION.finditer(normalized)
#     ]
#     features = _features(normalized)
#     query_tfidf = _vector(features, index.idf)

#     query_embedding: tuple[float, ...] | None = None
#     if index.embeddings:
#         query_embedding = _embed_query(
#             question.strip(), _embedding_config(), len(index.embeddings[0])
#         )

#     use_hybrid = index.embeddings is not None and query_embedding is not None
#     candidates: list[tuple[float, float, dict]] = []
#     for idx, (rule, tfidf_vector) in enumerate(zip(index.rules, index.vectors)):
#         if selected and rule["document"] not in selected:
#             continue
#         if citations:
#             article, clause = _normalize(str(rule["article"])), _normalize(str(rule["clause"]))
#             if not any(a == article and (c is None or c == clause) for a, c in citations):
#                 continue

#         overlap = len(query_tfidf.keys() & tfidf_vector.keys())
#         has_lexical_match = overlap >= min(2, len(features) or 1)
#         tfidf_score = sum(
#             weight * tfidf_vector.get(term, 0.0) for term, weight in query_tfidf.items()
#         )
#         emb_score = max(0.0, _dot(query_embedding, index.embeddings[idx])) if use_hybrid else 0.0

#         if not citations:
#             if use_hybrid:
#                 if not has_lexical_match and emb_score < MIN_EMBEDDING_SCORE:
#                     continue
#             elif not has_lexical_match:
#                 continue

#         candidates.append((tfidf_score, emb_score, rule))

#     if not candidates:
#         return []

#     if not use_hybrid:
#         ranked = [(tfidf_score, rule) for tfidf_score, _, rule in candidates]
#     else:
#         max_tfidf = max(tfidf_score for tfidf_score, _, _ in candidates)
#         ranked = [
#             (
#                 (1.0 - HYBRID_EMBEDDING_WEIGHT) * (tfidf_score / max_tfidf if max_tfidf > 0 else 0.0)
#                 + HYBRID_EMBEDDING_WEIGHT * emb_score,
#                 rule,
#             )
#             for tfidf_score, emb_score, rule in candidates
#         ]

#     ranked.sort(key=lambda pair: pair[0], reverse=True)
#     top = ranked[:limit]
#     if SIGN_TOPIC.search(normalized) and limit >= 3:
#         is_sign = lambda pair: SIGN_DOC_MARKER in pair[1]["document"].lower()
#         sign_ranked = [pair for pair in ranked if is_sign(pair)]
#         missing = min(2, len(sign_ranked)) - sum(1 for pair in top if is_sign(pair))
#         if missing > 0:
#             extras = [pair for pair in sign_ranked if pair not in top][:missing]
#             drop = [pair for pair in reversed(top) if not is_sign(pair)][: len(extras)]
#             top = [pair for pair in top if pair not in drop] + extras
#     return [rule.copy() for _, rule in top]


# def warm_embedding_cache(wait_on_rate_limit: bool = True, verbose: bool = False) -> bool:
#     """Tạo trước toàn bộ cache embedding (chờ giữa các đợt nếu gặp giới hạn Free Tier)."""
#     global _cached_index
#     rules = load_rules()
#     config = _embedding_config()
#     if config is None and verbose:
#         print("Không thấy GEMINI_API_KEY (kiểm tra file .env cạnh retrieval.py) hoặc tên model embedding không hợp lệ.")
#     embeddings, _ = _build_embeddings(rules, config, wait_on_rate_limit=wait_on_rate_limit, verbose=verbose)
#     if embeddings is not None:
#         with _index_lock:
#             _cached_index = None
#         return True
#     return False


# if __name__ == "__main__":
#     from dotenv import load_dotenv

#     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
#     print("Đang tạo cache embedding cho toàn bộ PDF (có thể mất vài phút nếu dùng Free Tier)…")
#     ok = warm_embedding_cache(wait_on_rate_limit=True, verbose=True)
#     print("Hoàn tất Hybrid Embedding!" if ok else "Chưa tạo được embedding (kiểm tra GEMINI_API_KEY hoặc kết nối).")

#Chieu thu 7 2

# from collections import Counter
# from dataclasses import dataclass, field
# from functools import lru_cache
# from hashlib import sha256
# from http.client import HTTPException
# import json
# from math import log, sqrt
# from operator import mul
# import os
# from pathlib import Path
# import re
# from stat import S_ISREG
# from threading import Lock
# import time
# from typing import Iterator
# import unicodedata
# from urllib.error import HTTPError
# from urllib.request import Request, urlopen

# from pypdf import PdfReader
# from pypdf.errors import PyPdfError

# PDF_DIR = Path(__file__).resolve().parent / "data" / "pdfs"
# EMBEDDING_API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
# DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
# EMBEDDING_DIM = 768
# EMBEDDING_BATCH_SIZE = 100
# EMBEDDING_TEXT_LIMIT = 6000
# MIN_EMBEDDING_SCORE = 0.55
# HYBRID_EMBEDDING_WEIGHT = 0.55
# STOP_WORDS = frozenset(
#     "a ay cac can con cua da dang day de dieu duoc em gi ha hoi khi "
#     "khong la lai luc minh mot nao neu nhu nhung o oi phai ra roi sao se tai "
#     "thi the theo toi trong tu va vay ve vi voi xin".split()
# )
# CITATION = re.compile(
#     r"\b(?:khoan (?P<before>\d+[a-z]?) )?dieu (?P<article>\d+[a-z]?)"
#     r"(?: khoan (?P<after>\d+[a-z]?))?\b"
# )
# WHOLE_ARTICLE_WORDS = frozenset(
#     "ban bao biet cac cho co cu cua cung day dinh doc du dung gi giup gom hay het "
#     "ke khoan khong la liet luat minh nao nhu noi nguyen quy sao so tat the thong "
#     "toan toi tra trich trong tung van ve vi xem xin".split()
# )
# WHOLE_ARTICLE_REQUEST = re.compile(r"\b(?:toan (?:bo|van)|nguyen van|tat ca cac khoan)\b")
# POINT_REFERENCE = re.compile(r"\bdiem [a-z]\b")
# PDF_CACHE_VERSION = 2
# SYNONYM_PHRASES: tuple[tuple[str, tuple[str, ...]], ...] = (
#     ("dau xe", ("do xe",)),
#     ("do xe", ("dau xe",)),
#     ("non bao hiem", ("mu bao hiem",)),
#     ("mu bao hiem", ("non bao hiem",)),
#     ("queo trai", ("re trai",)),
#     ("queo phai", ("re phai",)),
#     ("re trai", ("queo trai",)),
#     ("re phai", ("queo phai",)),
#     ("xe may", ("xe mo to", "xe gan may")),
#     ("hinh gi", ("hinh dang", "mau sac")),
# )


# ARTICLE_START = re.compile(
#     r"^Điều[ \t]+(\d+[a-zđ]?)[ \t]*(?:[.:][ \t]*(.*))?$", re.IGNORECASE
# )
# APPENDIX_START = re.compile(r"^Phụ[ \t]+lục[ \t]+([A-ZĐ])$", re.IGNORECASE)
# CLAUSE_START = re.compile(
#     r"^(?:Khoản[ \t]+)?(\d+[a-zđ]?)(?:\.(\d+)\.(?=[ \t]|$)|\.(?:\d+)?(?=[ \t]|$))(?:[ \t]+(.*)|$)",
#     re.IGNORECASE,
# )
# POINT_START = re.compile(r"^[a-zđ]\)[ \t]*", re.IGNORECASE)
# SECTION_START = re.compile(
#     r"^(?:Chương|Mục|Tiểu mục|Phần)[ \t]+(?:[IVXLCDM]+|\d+)(?:[ \t]*[.:]|$)",
#     re.IGNORECASE,
# )
# FOOTNOTE_START = re.compile(
#     r"^\d+[ \t]+(?:Khoản này|Điểm này|Điều này|Cụm từ|Tên của|"
#     r"Khoản \d+[a-zđ]?(?: và khoản \d+[a-zđ]?)? Điều \d+[a-zđ]? của Luật số)[ \t]+",
#     re.IGNORECASE,
# )
# PAGE_NUMBER = re.compile(r"(?:Trang[ \t]+)?\d+(?:[ \t]*/[ \t]*\d+)?", re.IGNORECASE)
# GAZETTE_HEADER = re.compile(r"^(?:\d+[ \t]+)?CÔNG BÁO[ \t]*(?:/|SỐ)", re.IGNORECASE)
# GAZETTE_CONTINUED = re.compile(r"^\(Tiếp theo Công báo số [^)]+\)$", re.IGNORECASE)
# GAZETTE_NEXT = re.compile(r"^\(Xem tiếp Công báo số [^)]+\)$", re.IGNORECASE)
# CONSOLIDATION_OFFICE = {"VĂN PHÒNG QUỐC HỘI", "VAN PHONG QUOC HQI"}
# CERTIFICATION = re.compile(r"(?:Xác thực văn bản hợp nhất|Xac thuc van ban hop nhat)[ •]*", re.IGNORECASE)


# class PdfIngestError(RuntimeError):
#     """Lỗi đọc hoặc nhận diện điều khoản trong tài liệu PDF."""


# @dataclass
# class _Article:
#     number: int | str
#     title: str
#     page: int
#     lines: list[tuple[int, str]] = field(default_factory=list)


# def _number(raw: str) -> int | str:
#     return int(raw) if raw.isdecimal() else raw.casefold()


# def _page_lines(text: str) -> Iterator[str]:
#     lines = [
#         normalized
#         for line in text.splitlines()
#         if (normalized := " ".join(unicodedata.normalize("NFC", line.replace("\x00", " ")).split()))
#     ]
#     first = 1 if lines and PAGE_NUMBER.fullmatch(lines[0]) else 0
#     last = len(lines) - 1 if lines and PAGE_NUMBER.fullmatch(lines[-1]) else len(lines)
#     first = next((index + 1 for index, line in enumerate(lines) if GAZETTE_CONTINUED.fullmatch(line)), first)
#     if any(CERTIFICATION.fullmatch(line) for line in lines[first:last]):
#         for index in range(last - 1, first - 1, -1):
#             if lines[index] in CONSOLIDATION_OFFICE:
#                 last = index
#                 break
#     for line in lines[first:last]:
#         if FOOTNOTE_START.match(line):
#             break
#         if not (GAZETTE_HEADER.match(line) or GAZETTE_NEXT.fullmatch(line)):
#             yield line


# def _extract_articles(reader: PdfReader) -> tuple[list[_Article], bool]:
#     articles: list[_Article] = []
#     current: _Article | None = None
#     has_text = False
#     for page_number, page in enumerate(reader.pages, 1):
#         try:
#             text = page.extract_text() or ""
#         except PyPdfError:
#             continue
#         has_text |= bool(text.strip())
#         for line in _page_lines(text):
#             heading = ARTICLE_START.match(line)
#             appendix = None if heading else APPENDIX_START.match(line)
#             if heading:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(_number(heading[1]), heading[2] or "", page_number)
#             elif appendix:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(f"Phụ lục {appendix[1].upper()}", "", page_number)
#             elif current is not None and SECTION_START.match(line):
#                 articles.append(current)
#                 current = None
#             elif current is not None:
#                 current.lines.append((page_number, line))
#     if current is not None:
#         articles.append(current)
#     return articles, has_text


# def _format_text(lines: list[str]) -> str:
#     groups: list[list[str]] = [[]]
#     for line in lines:
#         if POINT_START.match(line) and groups[-1]:
#             groups.append([])
#         groups[-1].append(line)
#     return "\n\n".join(" ".join(group) for group in groups if group)


# def _article_spans(
#     article: _Article,
# ) -> Iterator[tuple[str, int | str | None, int, int, str]]:
#     is_appendix = isinstance(article.number, str) and article.number.startswith("Phụ lục ")
#     if is_appendix:
#         letter = re.escape(article.number.removeprefix("Phụ lục "))
#         item_pattern = re.compile(rf"^({letter}(?:\.\d+(?:\.\d+)?|\d+(?:\.\d+)?))\.?[ \t]+(.*)$")
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := item_pattern.match(line)) is not None
#             and not (marker[2] and marker[2][0].islower())
#         ]
#     else:
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := CLAUSE_START.match(line)) is not None
#         ]
#     if not markers:
#         if article.lines:
#             yield (
#                 article.title,
#                 None,
#                 article.page,
#                 article.lines[-1][0],
#                 _format_text([line for _, line in article.lines]),
#             )
#         return

#     # The title can wrap onto a second line before the first numbered clause.
#     title = " ".join(
#         [article.title, *(line for _, line in article.lines[:markers[0][0]])]
#     ).strip()
#     ends = [offset for offset, _, _ in markers[1:]] + [len(article.lines)]
#     for (offset, page, marker), end in zip(markers, ends):
#         lines = [line for _, line in article.lines[offset + 1:end]]
#         if is_appendix:
#             if marker[2]:
#                 lines.insert(0, marker[2])
#             clause: int | str = marker[1]
#         else:
#             if marker[3]:
#                 lines.insert(0, marker[3])
#             if marker[2] is not None:
#                 clause = (
#                     _number(marker[2])
#                     if marker[1].casefold() == str(article.number).casefold()
#                     else f"{marker[1].casefold()}.{marker[2]}"
#                 )
#             else:
#                 clause = _number(marker[1])
#         if lines:
#             yield title, clause, page, article.lines[end - 1][0], _format_text(lines)


# def parse_pdf(path: Path) -> list[dict]:
#     """Đọc PDF có lớp văn bản và giữ toàn bộ các điểm trong mỗi khoản."""
#     try:
#         reader = PdfReader(path)
#         if reader.is_encrypted and not reader.decrypt(""):
#             raise PdfIngestError("PDF yêu cầu mật khẩu.")
#         articles, has_text = _extract_articles(reader)
#     except (OSError, PyPdfError, ValueError, KeyError, TypeError, IndexError, NotImplementedError) as error:
#         raise PdfIngestError("Không đọc được tệp PDF.") from error

#     if not has_text:
#         raise PdfIngestError("PDF không có lớp văn bản. Hãy dùng PDF có thể chọn chữ hoặc chạy OCR.")

#     namespace = sha256(path.name.casefold().encode("utf-8")).hexdigest()[:16]
#     ids: Counter[str] = Counter()
#     passages: list[dict] = []
#     for article in articles:
#         for topic, clause, first_page, last_page, text in _article_spans(article):
#             base_id = f"{namespace}:{article.number}"
#             if clause is not None:
#                 base_id += f"-{clause}"
#             ids[base_id] += 1
#             passage_id = base_id if ids[base_id] == 1 else f"{base_id}:{ids[base_id]}"
#             passages.append(
#                 {
#                     "id": passage_id,
#                     "document": path.name,
#                     "topic": topic or (
#                         str(article.number)
#                         if str(article.number).startswith("Phụ lục ")
#                         else f"Điều {article.number}"
#                     ),
#                     "article": article.number,
#                     "clause": clause,
#                     "point": None,
#                     "pdf_page": first_page,
#                     "pdf_end_page": last_page,
#                     "pdf_path": str(path.resolve()),
#                     "source_url": None,
#                     "text": text,
#                 }
#             )

#     if not passages:
#         raise PdfIngestError("Không tìm thấy điều khoản có nội dung trong PDF.")
#     return passages

# class RuleDataError(RuntimeError):
#     """Không có dữ liệu để tra cứu."""


# class EmbeddingError(RuntimeError):
#     """Lỗi khi tạo vector embedding từ Gemini API."""


# class EmbeddingRateLimitError(EmbeddingError):
#     """Vượt hạn mức tốc độ tạo embedding của Gemini API."""

#     def __init__(self, message: str, retry_after: float = 62.0) -> None:
#         super().__init__(message)
#         self.retry_after = retry_after


# @dataclass(frozen=True)
# class _FileVersion:
#     path: Path
#     size: int
#     modified_ns: int
#     changed_ns: int


# @dataclass(frozen=True)
# class _SearchIndex:
#     rules: list[dict]
#     warnings: tuple[str, ...]
#     idf: dict[str, float]
#     vectors: list[dict[str, float]]
#     filenames: tuple[str, ...]
#     embeddings: tuple[tuple[float, ...], ...] | None = None
#     embedding_model: str | None = None


# _index_lock = Lock()
# _cached_index: tuple[tuple[_FileVersion, ...], str, _SearchIndex] | None = None


# def _file_version(path: Path) -> _FileVersion | None:
#     try:
#         info = path.stat()
#     except FileNotFoundError:
#         return None
#     if not S_ISREG(info.st_mode):
#         return None
#     return _FileVersion(path, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


# def _discover_sources() -> tuple[tuple[_FileVersion, ...], list[str]]:
#     warnings = []
#     try:
#         paths = sorted(PDF_DIR.iterdir(), key=lambda path: (path.name.casefold(), path.name))
#     except FileNotFoundError:
#         return (), warnings
#     except OSError:
#         return (), ["Không thể quét thư mục data/pdfs."]

#     sources = []
#     for path in paths:
#         if path.suffix.casefold() != ".pdf":
#             continue
#         try:
#             version = _file_version(path)
#         except OSError:
#             warnings.append(f"{path.name}: không thể truy cập tệp.")
#             continue
#         if version is not None:
#             sources.append(version)
#     return tuple(sources), warnings


# @lru_cache(maxsize=64)
# def _read_pdf(version: _FileVersion) -> list[dict]:
#     rules = parse_pdf(version.path)
#     if _file_version(version.path) != version:
#         raise OSError("Tệp đã thay đổi trong khi đọc. Hãy thử lại.")
#     return rules


# def _normalize(text: str) -> str:
#     text = unicodedata.normalize("NFKD", text.casefold().replace("đ", "d"))
#     text = "".join(char for char in text if not unicodedata.combining(char))
#     return " ".join(re.findall(r"[a-z0-9]+", text))


# def _features(text: str) -> Counter[str]:
#     normalized = _normalize(text)
#     words = [word for word in normalized.split() if word not in STOP_WORDS]
#     counts = Counter(words)
#     counts.update(f"{left} {right}" for left, right in zip(words, words[1:]))
#     padded = f" {normalized} "
#     for phrase, aliases in SYNONYM_PHRASES:
#         if f" {phrase} " in padded:
#             for alias in aliases:
#                 alias_words = [word for word in alias.split() if word not in STOP_WORDS]
#                 counts.update(alias_words)
#                 counts.update(f"{left} {right}" for left, right in zip(alias_words, alias_words[1:]))
#     return counts


# def _vector(counts: Counter[str], idf: dict[str, float]) -> dict[str, float]:
#     weights = {
#         term: (1 + log(count)) * idf[term]
#         for term, count in counts.items()
#         if term in idf
#     }
#     norm = sqrt(sum(weight * weight for weight in weights.values()))
#     return {term: weight / norm for term, weight in weights.items()} if norm else {}


# def _l2_normalize(values: list[float] | tuple[float, ...]) -> tuple[float, ...]:
#     norm = sqrt(sum(value * value for value in values))
#     if not norm:
#         return ()
#     return tuple(value / norm for value in values)


# def _dot(left: tuple[float, ...], right: tuple[float, ...]) -> float:
#     if len(left) != len(right):
#         return 0.0
#     return sum(map(mul, left, right))


# def _embedding_config() -> tuple[str, str] | None:
#     api_key = os.getenv("GEMINI_API_KEY", "").strip()
#     if not api_key:
#         return None
#     model_id = os.getenv("GEMINI_EMBEDDING_MODEL", "").strip() or DEFAULT_EMBEDDING_MODEL
#     model_id = model_id.removeprefix("models/")
#     if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model_id):
#         return None
#     return api_key, model_id


# def _embedding_signature(config: tuple[str, str] | None) -> str:
#     if config is None:
#         return ""
#     api_key, model_id = config
#     key_hash = sha256(api_key.encode("utf-8")).hexdigest()[:12]
#     return f"{key_hash}:{model_id}:{EMBEDDING_DIM}"


# def _embedding_cache_path() -> Path:
#     return PDF_DIR.parent / ".embedding_cache.json"


# def _pdf_cache_path() -> Path:
#     return PDF_DIR.parent / ".pdf_cache.json"


# def _load_pdf_cache(cache_path: Path) -> dict[str, dict]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if not isinstance(data, dict) or data.get("version") != PDF_CACHE_VERSION or not isinstance(data.get("files"), dict):
#         return {}
#     return {
#         key: entry
#         for key, entry in data["files"].items()
#         if isinstance(key, str) and isinstance(entry, dict) and isinstance(entry.get("rules"), list)
#     }


# def _save_pdf_cache(cache_path: Path, entries: dict[str, dict]) -> None:
#     payload = {"version": PDF_CACHE_VERSION, "files": entries}
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _passage_embed_text(rule: dict) -> str:
#     return f"{rule['topic']}\n{rule['text']}"[:EMBEDDING_TEXT_LIMIT]


# def _text_hash(text: str) -> str:
#     return sha256(text.encode("utf-8")).hexdigest()


# def _load_embedding_cache(cache_path: Path, model_id: str) -> dict[str, tuple[float, ...]]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if (
#         not isinstance(data, dict)
#         or data.get("version") != 1
#         or data.get("model") != model_id
#         or data.get("dim") != EMBEDDING_DIM
#         or not isinstance(data.get("vectors"), dict)
#     ):
#         return {}
#     cached: dict[str, tuple[float, ...]] = {}
#     for key, values in data["vectors"].items():
#         if isinstance(key, str) and isinstance(values, list) and len(values) == EMBEDDING_DIM:
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 continue
#             if normalized:
#                 cached[key] = normalized
#     return cached


# def _save_embedding_cache(
#     cache_path: Path, model_id: str, vectors: dict[str, tuple[float, ...]]
# ) -> None:
#     payload = {
#         "version": 1,
#         "model": model_id,
#         "dim": EMBEDDING_DIM,
#         "vectors": {
#             key: [round(value, 6) for value in vector]
#             for key, vector in vectors.items()
#         },
#     }
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _batch_embed_texts(
#     texts: list[str], task_type: str, api_key: str, model_id: str
# ) -> list[tuple[float, ...]]:
#     vectors: list[tuple[float, ...]] = []
#     for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
#         batch = texts[start:start + EMBEDDING_BATCH_SIZE]
#         payload = {
#             "requests": [
#                 {
#                     "model": f"models/{model_id}",
#                     "content": {"parts": [{"text": text[:EMBEDDING_TEXT_LIMIT]}]},
#                     "taskType": task_type,
#                     "outputDimensionality": EMBEDDING_DIM,
#                 }
#                 for text in batch
#             ]
#         }
#         request = Request(
#             f"{EMBEDDING_API_ROOT}/{model_id}:batchEmbedContents",
#             data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
#             headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
#             method="POST",
#         )
#         try:
#             with urlopen(request, timeout=30) as response:
#                 response_data = json.load(response)
#         except HTTPError as error:
#             retry_after = 62.0
#             body_text = ""
#             if getattr(error, "fp", None) is not None:
#                 try:
#                     body_text = error.read().decode("utf-8", "ignore")
#                 except OSError:
#                     body_text = ""
#                 error.close()
#             if error.code == 429:
#                 match = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', body_text)
#                 if match:
#                     retry_after = max(5.0, float(match.group(1)) + 2.0)
#                 raise EmbeddingRateLimitError(
#                     "Đã chạm hạn mức tạo embedding.", retry_after=retry_after
#                 ) from None
#             raise EmbeddingError(f"Lỗi HTTP {error.code} khi tạo embedding.") from None
#         except (HTTPException, OSError, UnicodeError, json.JSONDecodeError):
#             raise EmbeddingError("Không thể kết nối dịch vụ embedding.") from None

#         embeddings = response_data.get("embeddings") if isinstance(response_data, dict) else None
#         if not isinstance(embeddings, list) or len(embeddings) != len(batch):
#             raise EmbeddingError("Phản hồi embedding không khớp số lượng đoạn.")
#         for item in embeddings:
#             values = item.get("values") if isinstance(item, dict) else None
#             if not isinstance(values, list) or not values:
#                 raise EmbeddingError("Vector embedding không hợp lệ.")
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 raise EmbeddingError("Vector embedding chứa giá trị không hợp lệ.") from None
#             if not normalized:
#                 raise EmbeddingError("Vector embedding có độ dài bằng 0.")
#             vectors.append(normalized)
#     return vectors


# def _build_embeddings(
#     rules: list[dict],
#     config: tuple[str, str] | None,
#     wait_on_rate_limit: bool = False,
# ) -> tuple[tuple[tuple[float, ...], ...] | None, str | None]:
#     if not rules or config is None:
#         return None, None
#     api_key, model_id = config
#     cache_path = _embedding_cache_path()
#     cached = _load_embedding_cache(cache_path, model_id)

#     passage_hashes: list[str] = []
#     missing_texts: dict[str, str] = {}
#     for rule in rules:
#         text = _passage_embed_text(rule)
#         digest = _text_hash(text)
#         passage_hashes.append(digest)
#         if digest not in cached and digest not in missing_texts:
#             missing_texts[digest] = text

#     missing_items = list(missing_texts.items())
#     index = 0
#     while index < len(missing_items):
#         batch = missing_items[index:index + EMBEDDING_BATCH_SIZE]
#         try:
#             new_vectors = _batch_embed_texts(
#                 [text for _, text in batch], "RETRIEVAL_DOCUMENT", api_key, model_id
#             )
#         except EmbeddingRateLimitError as error:
#             if not wait_on_rate_limit:
#                 return None, None
#             time.sleep(error.retry_after)
#             continue
#         except EmbeddingError:
#             return None, None
#         for (digest, _), vector in zip(batch, new_vectors):
#             cached[digest] = vector
#         _save_embedding_cache(cache_path, model_id, cached)
#         index += len(batch)

#     return tuple(cached[digest] for digest in passage_hashes), model_id


# def _embed_query(text: str, config: tuple[str, str] | None, expected_dim: int) -> tuple[float, ...] | None:
#     if config is None:
#         return None
#     api_key, model_id = config
#     try:
#         vectors = _batch_embed_texts([text], "RETRIEVAL_QUERY", api_key, model_id)
#     except EmbeddingError:
#         return None
#     vector = vectors[0]
#     return vector if len(vector) == expected_dim else None


# def _build_index(
#     rules: list[dict], warnings: list[str], embedding_config: tuple[str, str] | None = None
# ) -> _SearchIndex:
#     counts = [_features(rule["topic"] + "\n" + rule["text"]) for rule in rules]
#     frequencies = Counter(term for terms in counts for term in terms)
#     idf = {
#         term: 1 + log((1 + len(rules)) / (1 + frequency))
#         for term, frequency in frequencies.items()
#     }
#     filenames = tuple(sorted({rule["document"] for rule in rules}, key=lambda name: (-len(name), name)))
#     embeddings, embedding_model = _build_embeddings(rules, embedding_config)
#     return _SearchIndex(
#         rules,
#         tuple(warnings),
#         idf,
#         [_vector(terms, idf) for terms in counts],
#         filenames,
#         embeddings,
#         embedding_model,
#     )


# def _index() -> _SearchIndex:
#     global _cached_index
#     with _index_lock:
#         sources, warnings = _discover_sources()
#         embedding_config = _embedding_config()
#         signature = _embedding_signature(embedding_config)
#         if (
#             not warnings
#             and _cached_index is not None
#             and _cached_index[0] == sources
#             and _cached_index[1] == signature
#         ):
#             return _cached_index[2]

#         pdf_cache_path = _pdf_cache_path()
#         pdf_cache = _load_pdf_cache(pdf_cache_path) if sources else {}
#         updated_pdf_cache: dict[str, dict] = {}
#         pdf_cache_dirty = False

#         rules = []
#         for source in sources:
#             cache_key = str(source.path.resolve())
#             cached_entry = pdf_cache.get(cache_key)
#             if (
#                 cached_entry is not None
#                 and cached_entry.get("size") == source.size
#                 and cached_entry.get("modified_ns") == source.modified_ns
#                 and cached_entry.get("changed_ns") == source.changed_ns
#             ):
#                 cached_rules = cached_entry["rules"]
#                 rules.extend(cached_rules)
#                 updated_pdf_cache[cache_key] = cached_entry
#                 continue
#             try:
#                 parsed_rules = _read_pdf(source)
#                 rules.extend(parsed_rules)
#                 updated_pdf_cache[cache_key] = {
#                     "size": source.size,
#                     "modified_ns": source.modified_ns,
#                     "changed_ns": source.changed_ns,
#                     "rules": parsed_rules,
#                 }
#                 pdf_cache_dirty = True
#             except PdfIngestError as error:
#                 warnings.append(f"{source.path.name}: {error}")
#             except OSError:
#                 warnings.append(f"{source.path.name}: không đọc được tệp. Hãy thử lại.")

#         if sources and (pdf_cache_dirty or set(updated_pdf_cache) != set(pdf_cache)):
#             _save_pdf_cache(pdf_cache_path, updated_pdf_cache)

#         index = _build_index(rules, warnings, embedding_config)
#         # Retry files that were locked, incomplete or replaced on the next lookup.
#         if not warnings:
#             _cached_index = (sources, signature, index)
#         return index


# def _require_index() -> _SearchIndex:
#     index = _index()
#     if not index.rules:
#         message = "Chưa có PDF đọc được. Hãy thêm PDF có lớp văn bản vào data/pdfs."
#         raise RuleDataError(" ".join((message, *index.warnings)))
#     return index


# def load_rules() -> list[dict]:
#     """Trả các điều khoản đã đọc trong thư mục PDF."""
#     return [rule.copy() for rule in _require_index().rules]


# def index_warnings() -> tuple[str, ...]:
#     """Nạp chỉ mục và trả thông báo về các tệp chưa đọc được."""
#     return _index().warnings


# def retrieval_mode() -> str:
#     """Trả về chế độ tra cứu hiện tại ('hybrid' hoặc 'tfidf')."""
#     index = _index()
#     return "hybrid" if index.embeddings is not None else "tfidf"


# def _source_references(text: str, filenames: tuple[str, ...]) -> tuple[str, set[str]]:
#     selected = set()
#     for filename in filenames:
#         stem = _normalize(Path(filename).stem)
#         full_name = re.escape(_normalize(filename))
#         pattern = rf"\b{full_name}\b"
#         if " " in stem:
#             pattern += rf"|\b(?:trong|cua|tep|file|pdf) {re.escape(stem)}\b"
#         text, count = re.subn(pattern, " ", text)
#         if count:
#             selected.add(filename)
#     return " ".join(text.split()), selected


# def retrieve_whole_article(question: str) -> list[dict] | None:
#     """Trả toàn điều nếu xác định được một PDF chứa điều đó."""
#     normalized = _normalize(question)
#     if not CITATION.search(normalized):
#         return None

#     index = _require_index()
#     normalized, selected = _source_references(normalized, index.filenames)
#     citations = list(CITATION.finditer(normalized))
#     if len(citations) != 1:
#         return None
#     citation = citations[0]
#     if citation["before"] or citation["after"]:
#         return None

#     remainder = f"{normalized[:citation.start()]} {normalized[citation.end():]}"
#     if re.search(r"\d", remainder) or POINT_REFERENCE.search(remainder):
#         return None
#     if not WHOLE_ARTICLE_REQUEST.search(remainder) and set(remainder.split()) - WHOLE_ARTICLE_WORDS:
#         return None

#     matches = [
#         rule for rule in index.rules
#         if _normalize(str(rule["article"])) == citation["article"]
#         and (not selected or rule["document"] in selected)
#     ]
#     if len({rule["document"] for rule in matches}) > 1:
#         return None
#     return [rule.copy() for rule in matches]


# def retrieve(question: str, limit: int = 4) -> list[dict]:
#     """Xếp hạng các đoạn PDF theo kết hợp TF-IDF và embedding (hybrid)."""
#     if limit <= 0 or not question.strip():
#         return []

#     index = _require_index()
#     normalized, selected = _source_references(_normalize(question), index.filenames)
#     citations = [
#         (match["article"], match["before"] or match["after"])
#         for match in CITATION.finditer(normalized)
#     ]
#     features = _features(normalized)
#     query_tfidf = _vector(features, index.idf)

#     query_embedding: tuple[float, ...] | None = None
#     if index.embeddings:
#         query_embedding = _embed_query(
#             question.strip(), _embedding_config(), len(index.embeddings[0])
#         )

#     use_hybrid = index.embeddings is not None and query_embedding is not None
#     candidates: list[tuple[float, float, dict]] = []
#     for idx, (rule, tfidf_vector) in enumerate(zip(index.rules, index.vectors)):
#         if selected and rule["document"] not in selected:
#             continue
#         if citations:
#             article, clause = _normalize(str(rule["article"])), _normalize(str(rule["clause"]))
#             if not any(a == article and (c is None or c == clause) for a, c in citations):
#                 continue

#         overlap = len(query_tfidf.keys() & tfidf_vector.keys())
#         has_lexical_match = overlap >= min(2, len(features) or 1)
#         tfidf_score = sum(
#             weight * tfidf_vector.get(term, 0.0) for term, weight in query_tfidf.items()
#         )
#         emb_score = max(0.0, _dot(query_embedding, index.embeddings[idx])) if use_hybrid else 0.0

#         if not citations:
#             if use_hybrid:
#                 if not has_lexical_match and emb_score < MIN_EMBEDDING_SCORE:
#                     continue
#             elif not has_lexical_match:
#                 continue

#         candidates.append((tfidf_score, emb_score, rule))

#     if not candidates:
#         return []

#     if not use_hybrid:
#         ranked = [(tfidf_score, rule) for tfidf_score, _, rule in candidates]
#     else:
#         max_tfidf = max(tfidf_score for tfidf_score, _, _ in candidates)
#         ranked = [
#             (
#                 (1.0 - HYBRID_EMBEDDING_WEIGHT) * (tfidf_score / max_tfidf if max_tfidf > 0 else 0.0)
#                 + HYBRID_EMBEDDING_WEIGHT * emb_score,
#                 rule,
#             )
#             for tfidf_score, emb_score, rule in candidates
#         ]

#     ranked.sort(key=lambda pair: pair[0], reverse=True)
#     return [rule.copy() for _, rule in ranked[:limit]]


# def warm_embedding_cache(wait_on_rate_limit: bool = True) -> bool:
#     """Tạo trước toàn bộ cache embedding (chờ giữa các đợt nếu gặp giới hạn Free Tier)."""
#     global _cached_index
#     rules = load_rules()
#     config = _embedding_config()
#     embeddings, _ = _build_embeddings(rules, config, wait_on_rate_limit=wait_on_rate_limit)
#     if embeddings is not None:
#         with _index_lock:
#             _cached_index = None
#         return True
#     return False


# if __name__ == "__main__":
#     from dotenv import load_dotenv

#     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
#     print("Đang tạo cache embedding cho toàn bộ PDF (có thể mất vài phút nếu dùng Free Tier)…")
#     ok = warm_embedding_cache(wait_on_rate_limit=True)
#     print("Hoàn tất Hybrid Embedding!" if ok else "Chưa tạo được embedding (kiểm tra GEMINI_API_KEY hoặc kết nối).")

# from collections import Counter
# from dataclasses import dataclass, field
# from functools import lru_cache
# from hashlib import sha256
# from http.client import HTTPException
# import json
# from math import log, sqrt
# from operator import mul
# import os
# from pathlib import Path
# import re
# from stat import S_ISREG
# from threading import Lock
# import time
# from typing import Iterator
# import unicodedata
# from urllib.error import HTTPError
# from urllib.request import Request, urlopen

# from pypdf import PdfReader
# from pypdf.errors import PyPdfError

# PDF_DIR = Path(__file__).resolve().parent / "data" / "pdfs"
# EMBEDDING_API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
# DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
# EMBEDDING_DIM = 768
# EMBEDDING_BATCH_SIZE = 100
# EMBEDDING_TEXT_LIMIT = 6000
# MIN_EMBEDDING_SCORE = 0.55
# HYBRID_EMBEDDING_WEIGHT = 0.55
# STOP_WORDS = frozenset(
#     "a ay cac can con cua da dang day de dieu duoc em gi ha hoi khi "
#     "khong la lai luc minh mot nao neu nhu nhung o oi phai ra roi sao se tai "
#     "thi the theo toi trong tu va vay ve vi voi xin".split()
# )
# CITATION = re.compile(
#     r"\b(?:khoan (?P<before>\d+[a-z]?) )?dieu (?P<article>\d+[a-z]?)"
#     r"(?: khoan (?P<after>\d+[a-z]?))?\b"
# )
# WHOLE_ARTICLE_WORDS = frozenset(
#     "ban bao biet cac cho co cu cua cung day dinh doc du dung gi giup gom hay het "
#     "ke khoan khong la liet luat minh nao nhu noi nguyen quy sao so tat the thong "
#     "toan toi tra trich trong tung van ve vi xem xin".split()
# )
# WHOLE_ARTICLE_REQUEST = re.compile(r"\b(?:toan (?:bo|van)|nguyen van|tat ca cac khoan)\b")
# POINT_REFERENCE = re.compile(r"\bdiem [a-z]\b")
# PDF_CACHE_VERSION = 2
# SYNONYM_PHRASES: tuple[tuple[str, tuple[str, ...]], ...] = (
#     ("dau xe", ("do xe",)),
#     ("do xe", ("dau xe",)),
#     ("non bao hiem", ("mu bao hiem",)),
#     ("mu bao hiem", ("non bao hiem",)),
#     ("queo trai", ("re trai",)),
#     ("queo phai", ("re phai",)),
#     ("re trai", ("queo trai",)),
#     ("re phai", ("queo phai",)),
#     ("xe may", ("xe mo to", "xe gan may")),
#     ("cam dau xe", ("cam do xe", "p 131", "p 130")),
#     ("cam do xe", ("p 131", "p 130")),
# )


# # Câu hỏi về hình dạng biển/vạch: bỏ cụm này khỏi TF-IDF (chữ "hình", "màu" xuất hiện khắp
# # phần vạch kẻ đường và kéo sai đoạn); hình thật nằm trong ảnh của PDF nên app sẽ hiện trang PDF.
# VISUAL_INTENT = re.compile(r"\b(?:hinh gi|hinh dang|hinh ve|mau gi|trong nhu the nao|nhin nhu the nao)\b")
# ARTICLE_START = re.compile(
#     r"^Điều[ \t]+(\d+[a-zđ]?)[ \t]*(?:[.:][ \t]*(.*))?$", re.IGNORECASE
# )
# APPENDIX_START = re.compile(r"^Phụ[ \t]+lục[ \t]+([A-ZĐ])$", re.IGNORECASE)
# CLAUSE_START = re.compile(
#     r"^(?:Khoản[ \t]+)?(\d+[a-zđ]?)(?:\.(\d+)\.(?=[ \t]|$)|\.(?:\d+)?(?=[ \t]|$))(?:[ \t]+(.*)|$)",
#     re.IGNORECASE,
# )
# POINT_START = re.compile(r"^[a-zđ]\)[ \t]*", re.IGNORECASE)
# SECTION_START = re.compile(
#     r"^(?:Chương|Mục|Tiểu mục|Phần)[ \t]+(?:[IVXLCDM]+|\d+)(?:[ \t]*[.:]|$)",
#     re.IGNORECASE,
# )
# FOOTNOTE_START = re.compile(
#     r"^\d+[ \t]+(?:Khoản này|Điểm này|Điều này|Cụm từ|Tên của|"
#     r"Khoản \d+[a-zđ]?(?: và khoản \d+[a-zđ]?)? Điều \d+[a-zđ]? của Luật số)[ \t]+",
#     re.IGNORECASE,
# )
# PAGE_NUMBER = re.compile(r"(?:Trang[ \t]+)?\d+(?:[ \t]*/[ \t]*\d+)?", re.IGNORECASE)
# GAZETTE_HEADER = re.compile(r"^(?:\d+[ \t]+)?CÔNG BÁO[ \t]*(?:/|SỐ)", re.IGNORECASE)
# GAZETTE_CONTINUED = re.compile(r"^\(Tiếp theo Công báo số [^)]+\)$", re.IGNORECASE)
# GAZETTE_NEXT = re.compile(r"^\(Xem tiếp Công báo số [^)]+\)$", re.IGNORECASE)
# CONSOLIDATION_OFFICE = {"VĂN PHÒNG QUỐC HỘI", "VAN PHONG QUOC HQI"}
# CERTIFICATION = re.compile(r"(?:Xác thực văn bản hợp nhất|Xac thuc van ban hop nhat)[ •]*", re.IGNORECASE)


# class PdfIngestError(RuntimeError):
#     """Lỗi đọc hoặc nhận diện điều khoản trong tài liệu PDF."""


# @dataclass
# class _Article:
#     number: int | str
#     title: str
#     page: int
#     lines: list[tuple[int, str]] = field(default_factory=list)


# def _number(raw: str) -> int | str:
#     return int(raw) if raw.isdecimal() else raw.casefold()


# def _page_lines(text: str) -> Iterator[str]:
#     lines = [
#         normalized
#         for line in text.splitlines()
#         if (normalized := " ".join(unicodedata.normalize("NFC", line.replace("\x00", " ")).split()))
#     ]
#     first = 1 if lines and PAGE_NUMBER.fullmatch(lines[0]) else 0
#     last = len(lines) - 1 if lines and PAGE_NUMBER.fullmatch(lines[-1]) else len(lines)
#     first = next((index + 1 for index, line in enumerate(lines) if GAZETTE_CONTINUED.fullmatch(line)), first)
#     if any(CERTIFICATION.fullmatch(line) for line in lines[first:last]):
#         for index in range(last - 1, first - 1, -1):
#             if lines[index] in CONSOLIDATION_OFFICE:
#                 last = index
#                 break
#     for line in lines[first:last]:
#         if FOOTNOTE_START.match(line):
#             break
#         if not (GAZETTE_HEADER.match(line) or GAZETTE_NEXT.fullmatch(line)):
#             yield line


# def _extract_articles(reader: PdfReader) -> tuple[list[_Article], bool]:
#     articles: list[_Article] = []
#     current: _Article | None = None
#     has_text = False
#     for page_number, page in enumerate(reader.pages, 1):
#         try:
#             text = page.extract_text() or ""
#         except PyPdfError:
#             continue
#         has_text |= bool(text.strip())
#         for line in _page_lines(text):
#             heading = ARTICLE_START.match(line)
#             appendix = None if heading else APPENDIX_START.match(line)
#             if heading:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(_number(heading[1]), heading[2] or "", page_number)
#             elif appendix:
#                 if current is not None:
#                     articles.append(current)
#                 current = _Article(f"Phụ lục {appendix[1].upper()}", "", page_number)
#             elif current is not None and SECTION_START.match(line):
#                 articles.append(current)
#                 current = None
#             elif current is not None:
#                 current.lines.append((page_number, line))
#     if current is not None:
#         articles.append(current)
#     return articles, has_text


# def _format_text(lines: list[str]) -> str:
#     groups: list[list[str]] = [[]]
#     for line in lines:
#         if POINT_START.match(line) and groups[-1]:
#             groups.append([])
#         groups[-1].append(line)
#     return "\n\n".join(" ".join(group) for group in groups if group)


# def _article_spans(
#     article: _Article,
# ) -> Iterator[tuple[str, int | str | None, int, int, str]]:
#     is_appendix = isinstance(article.number, str) and article.number.startswith("Phụ lục ")
#     if is_appendix:
#         letter = re.escape(article.number.removeprefix("Phụ lục "))
#         item_pattern = re.compile(rf"^({letter}(?:\.\d+(?:\.\d+)?|\d+(?:\.\d+)?))\.?[ \t]+(.*)$")
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := item_pattern.match(line)) is not None
#             and not (marker[2] and marker[2][0].islower())
#         ]
#     else:
#         markers = [
#             (offset, page, marker)
#             for offset, (page, line) in enumerate(article.lines)
#             if (marker := CLAUSE_START.match(line)) is not None
#         ]
#     if not markers:
#         if article.lines:
#             yield (
#                 article.title,
#                 None,
#                 article.page,
#                 article.lines[-1][0],
#                 _format_text([line for _, line in article.lines]),
#             )
#         return

#     # The title can wrap onto a second line before the first numbered clause.
#     title = " ".join(
#         [article.title, *(line for _, line in article.lines[:markers[0][0]])]
#     ).strip()
#     ends = [offset for offset, _, _ in markers[1:]] + [len(article.lines)]
#     for (offset, page, marker), end in zip(markers, ends):
#         lines = [line for _, line in article.lines[offset + 1:end]]
#         if is_appendix:
#             if marker[2]:
#                 lines.insert(0, marker[2])
#             clause: int | str = marker[1]
#         else:
#             if marker[3]:
#                 lines.insert(0, marker[3])
#             if marker[2] is not None:
#                 clause = (
#                     _number(marker[2])
#                     if marker[1].casefold() == str(article.number).casefold()
#                     else f"{marker[1].casefold()}.{marker[2]}"
#                 )
#             else:
#                 clause = _number(marker[1])
#         if lines:
#             yield title, clause, page, article.lines[end - 1][0], _format_text(lines)


# def parse_pdf(path: Path) -> list[dict]:
#     """Đọc PDF có lớp văn bản và giữ toàn bộ các điểm trong mỗi khoản."""
#     try:
#         reader = PdfReader(path)
#         if reader.is_encrypted and not reader.decrypt(""):
#             raise PdfIngestError("PDF yêu cầu mật khẩu.")
#         articles, has_text = _extract_articles(reader)
#     except (OSError, PyPdfError, ValueError, KeyError, TypeError, IndexError, NotImplementedError) as error:
#         raise PdfIngestError("Không đọc được tệp PDF.") from error

#     if not has_text:
#         raise PdfIngestError("PDF không có lớp văn bản. Hãy dùng PDF có thể chọn chữ hoặc chạy OCR.")

#     namespace = sha256(path.name.casefold().encode("utf-8")).hexdigest()[:16]
#     ids: Counter[str] = Counter()
#     passages: list[dict] = []
#     for article in articles:
#         for topic, clause, first_page, last_page, text in _article_spans(article):
#             base_id = f"{namespace}:{article.number}"
#             if clause is not None:
#                 base_id += f"-{clause}"
#             ids[base_id] += 1
#             passage_id = base_id if ids[base_id] == 1 else f"{base_id}:{ids[base_id]}"
#             passages.append(
#                 {
#                     "id": passage_id,
#                     "document": path.name,
#                     "topic": topic or (
#                         str(article.number)
#                         if str(article.number).startswith("Phụ lục ")
#                         else f"Điều {article.number}"
#                     ),
#                     "article": article.number,
#                     "clause": clause,
#                     "point": None,
#                     "pdf_page": first_page,
#                     "pdf_end_page": last_page,
#                     "pdf_path": str(path.resolve()),
#                     "source_url": None,
#                     "text": text,
#                 }
#             )

#     if not passages:
#         raise PdfIngestError("Không tìm thấy điều khoản có nội dung trong PDF.")
#     return passages

# class RuleDataError(RuntimeError):
#     """Không có dữ liệu để tra cứu."""


# class EmbeddingError(RuntimeError):
#     """Lỗi khi tạo vector embedding từ Gemini API."""


# class EmbeddingRateLimitError(EmbeddingError):
#     """Vượt hạn mức tốc độ tạo embedding của Gemini API."""

#     def __init__(self, message: str, retry_after: float = 62.0) -> None:
#         super().__init__(message)
#         self.retry_after = retry_after


# @dataclass(frozen=True)
# class _FileVersion:
#     path: Path
#     size: int
#     modified_ns: int
#     changed_ns: int


# @dataclass(frozen=True)
# class _SearchIndex:
#     rules: list[dict]
#     warnings: tuple[str, ...]
#     idf: dict[str, float]
#     vectors: list[dict[str, float]]
#     filenames: tuple[str, ...]
#     embeddings: tuple[tuple[float, ...], ...] | None = None
#     embedding_model: str | None = None


# _index_lock = Lock()
# _cached_index: tuple[tuple[_FileVersion, ...], str, _SearchIndex] | None = None


# def _file_version(path: Path) -> _FileVersion | None:
#     try:
#         info = path.stat()
#     except FileNotFoundError:
#         return None
#     if not S_ISREG(info.st_mode):
#         return None
#     return _FileVersion(path, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


# def _discover_sources() -> tuple[tuple[_FileVersion, ...], list[str]]:
#     warnings = []
#     try:
#         paths = sorted(PDF_DIR.iterdir(), key=lambda path: (path.name.casefold(), path.name))
#     except FileNotFoundError:
#         return (), warnings
#     except OSError:
#         return (), ["Không thể quét thư mục data/pdfs."]

#     sources = []
#     for path in paths:
#         if path.suffix.casefold() != ".pdf":
#             continue
#         try:
#             version = _file_version(path)
#         except OSError:
#             warnings.append(f"{path.name}: không thể truy cập tệp.")
#             continue
#         if version is not None:
#             sources.append(version)
#     return tuple(sources), warnings


# @lru_cache(maxsize=64)
# def _read_pdf(version: _FileVersion) -> list[dict]:
#     rules = parse_pdf(version.path)
#     if _file_version(version.path) != version:
#         raise OSError("Tệp đã thay đổi trong khi đọc. Hãy thử lại.")
#     return rules


# def _normalize(text: str) -> str:
#     text = unicodedata.normalize("NFKD", text.casefold().replace("đ", "d"))
#     text = "".join(char for char in text if not unicodedata.combining(char))
#     return " ".join(re.findall(r"[a-z0-9]+", text))


# def _features(text: str) -> Counter[str]:
#     normalized = _normalize(text)
#     words = [word for word in normalized.split() if word not in STOP_WORDS]
#     counts = Counter(words)
#     counts.update(f"{left} {right}" for left, right in zip(words, words[1:]))
#     padded = f" {normalized} "
#     for phrase, aliases in SYNONYM_PHRASES:
#         if f" {phrase} " in padded:
#             for alias in aliases:
#                 alias_words = [word for word in alias.split() if word not in STOP_WORDS]
#                 counts.update(alias_words)
#                 counts.update(f"{left} {right}" for left, right in zip(alias_words, alias_words[1:]))
#     return counts


# def _vector(counts: Counter[str], idf: dict[str, float]) -> dict[str, float]:
#     weights = {
#         term: (1 + log(count)) * idf[term]
#         for term, count in counts.items()
#         if term in idf
#     }
#     norm = sqrt(sum(weight * weight for weight in weights.values()))
#     return {term: weight / norm for term, weight in weights.items()} if norm else {}


# def _l2_normalize(values: list[float] | tuple[float, ...]) -> tuple[float, ...]:
#     norm = sqrt(sum(value * value for value in values))
#     if not norm:
#         return ()
#     return tuple(value / norm for value in values)


# def _dot(left: tuple[float, ...], right: tuple[float, ...]) -> float:
#     if len(left) != len(right):
#         return 0.0
#     return sum(map(mul, left, right))


# def _embedding_config() -> tuple[str, str] | None:
#     api_key = os.getenv("GEMINI_API_KEY", "").strip()
#     if not api_key:
#         return None
#     model_id = os.getenv("GEMINI_EMBEDDING_MODEL", "").strip() or DEFAULT_EMBEDDING_MODEL
#     model_id = model_id.removeprefix("models/")
#     if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model_id):
#         return None
#     return api_key, model_id


# def _embedding_signature(config: tuple[str, str] | None) -> str:
#     if config is None:
#         return ""
#     api_key, model_id = config
#     key_hash = sha256(api_key.encode("utf-8")).hexdigest()[:12]
#     return f"{key_hash}:{model_id}:{EMBEDDING_DIM}"


# def _embedding_cache_path() -> Path:
#     return PDF_DIR.parent / ".embedding_cache.json"


# def _pdf_cache_path() -> Path:
#     return PDF_DIR.parent / ".pdf_cache.json"


# def _load_pdf_cache(cache_path: Path) -> dict[str, dict]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if not isinstance(data, dict) or data.get("version") != PDF_CACHE_VERSION or not isinstance(data.get("files"), dict):
#         return {}
#     return {
#         key: entry
#         for key, entry in data["files"].items()
#         if isinstance(key, str) and isinstance(entry, dict) and isinstance(entry.get("rules"), list)
#     }


# def _save_pdf_cache(cache_path: Path, entries: dict[str, dict]) -> None:
#     payload = {"version": PDF_CACHE_VERSION, "files": entries}
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _passage_embed_text(rule: dict) -> str:
#     return f"{rule['topic']}\n{rule['text']}"[:EMBEDDING_TEXT_LIMIT]


# def _text_hash(text: str) -> str:
#     return sha256(text.encode("utf-8")).hexdigest()


# def _load_embedding_cache(cache_path: Path, model_id: str) -> dict[str, tuple[float, ...]]:
#     try:
#         data = json.loads(cache_path.read_text(encoding="utf-8"))
#     except (OSError, UnicodeError, json.JSONDecodeError):
#         return {}
#     if (
#         not isinstance(data, dict)
#         or data.get("version") != 1
#         or data.get("model") != model_id
#         or data.get("dim") != EMBEDDING_DIM
#         or not isinstance(data.get("vectors"), dict)
#     ):
#         return {}
#     cached: dict[str, tuple[float, ...]] = {}
#     for key, values in data["vectors"].items():
#         if isinstance(key, str) and isinstance(values, list) and len(values) == EMBEDDING_DIM:
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 continue
#             if normalized:
#                 cached[key] = normalized
#     return cached


# def _save_embedding_cache(
#     cache_path: Path, model_id: str, vectors: dict[str, tuple[float, ...]]
# ) -> None:
#     payload = {
#         "version": 1,
#         "model": model_id,
#         "dim": EMBEDDING_DIM,
#         "vectors": {
#             key: [round(value, 6) for value in vector]
#             for key, vector in vectors.items()
#         },
#     }
#     temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
#     try:
#         cache_path.parent.mkdir(parents=True, exist_ok=True)
#         temp_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
#         temp_path.replace(cache_path)
#     except OSError:
#         try:
#             temp_path.unlink(missing_ok=True)
#         except OSError:
#             pass


# def _batch_embed_texts(
#     texts: list[str], task_type: str, api_key: str, model_id: str
# ) -> list[tuple[float, ...]]:
#     vectors: list[tuple[float, ...]] = []
#     for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
#         batch = texts[start:start + EMBEDDING_BATCH_SIZE]
#         payload = {
#             "requests": [
#                 {
#                     "model": f"models/{model_id}",
#                     "content": {"parts": [{"text": text[:EMBEDDING_TEXT_LIMIT]}]},
#                     "taskType": task_type,
#                     "outputDimensionality": EMBEDDING_DIM,
#                 }
#                 for text in batch
#             ]
#         }
#         request = Request(
#             f"{EMBEDDING_API_ROOT}/{model_id}:batchEmbedContents",
#             data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
#             headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
#             method="POST",
#         )
#         try:
#             with urlopen(request, timeout=30) as response:
#                 response_data = json.load(response)
#         except HTTPError as error:
#             retry_after = 62.0
#             body_text = ""
#             if getattr(error, "fp", None) is not None:
#                 try:
#                     body_text = error.read().decode("utf-8", "ignore")
#                 except OSError:
#                     body_text = ""
#                 error.close()
#             if error.code == 429:
#                 match = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', body_text)
#                 if match:
#                     retry_after = max(5.0, float(match.group(1)) + 2.0)
#                 raise EmbeddingRateLimitError(
#                     "Đã chạm hạn mức tạo embedding.", retry_after=retry_after
#                 ) from None
#             raise EmbeddingError(f"Lỗi HTTP {error.code} khi tạo embedding.") from None
#         except (HTTPException, OSError, UnicodeError, json.JSONDecodeError):
#             raise EmbeddingError("Không thể kết nối dịch vụ embedding.") from None

#         embeddings = response_data.get("embeddings") if isinstance(response_data, dict) else None
#         if not isinstance(embeddings, list) or len(embeddings) != len(batch):
#             raise EmbeddingError("Phản hồi embedding không khớp số lượng đoạn.")
#         for item in embeddings:
#             values = item.get("values") if isinstance(item, dict) else None
#             if not isinstance(values, list) or not values:
#                 raise EmbeddingError("Vector embedding không hợp lệ.")
#             try:
#                 normalized = _l2_normalize([float(value) for value in values])
#             except (TypeError, ValueError):
#                 raise EmbeddingError("Vector embedding chứa giá trị không hợp lệ.") from None
#             if not normalized:
#                 raise EmbeddingError("Vector embedding có độ dài bằng 0.")
#             vectors.append(normalized)
#     return vectors


# def _build_embeddings(
#     rules: list[dict],
#     config: tuple[str, str] | None,
#     wait_on_rate_limit: bool = False,
#     verbose: bool = False,
# ) -> tuple[tuple[tuple[float, ...], ...] | None, str | None]:
#     if not rules or config is None:
#         return None, None
#     api_key, model_id = config
#     cache_path = _embedding_cache_path()
#     cached = _load_embedding_cache(cache_path, model_id)

#     passage_hashes: list[str] = []
#     missing_texts: dict[str, str] = {}
#     for rule in rules:
#         text = _passage_embed_text(rule)
#         digest = _text_hash(text)
#         passage_hashes.append(digest)
#         if digest not in cached and digest not in missing_texts:
#             missing_texts[digest] = text

#     missing_items = list(missing_texts.items())
#     if verbose:
#         print(f"Cần nhúng {len(missing_items)} đoạn mới (đã có cache {len(cached)} đoạn).")
#     index = 0
#     while index < len(missing_items):
#         batch = missing_items[index:index + EMBEDDING_BATCH_SIZE]
#         try:
#             new_vectors = _batch_embed_texts(
#                 [text for _, text in batch], "RETRIEVAL_DOCUMENT", api_key, model_id
#             )
#         except EmbeddingRateLimitError as error:
#             if not wait_on_rate_limit:
#                 return None, None
#             if verbose:
#                 print(f"Chạm hạn mức API, chờ {error.retry_after:.0f}s rồi chạy tiếp ({index}/{len(missing_items)}).")
#             time.sleep(error.retry_after)
#             continue
#         except EmbeddingError as error:
#             if verbose:
#                 print(f"Lỗi gọi embedding: {error}")
#             return None, None
#         for (digest, _), vector in zip(batch, new_vectors):
#             cached[digest] = vector
#         _save_embedding_cache(cache_path, model_id, cached)
#         index += len(batch)
#         if verbose:
#             print(f"Đã nhúng {index}/{len(missing_items)} đoạn.")

#     return tuple(cached[digest] for digest in passage_hashes), model_id


# def _embed_query(text: str, config: tuple[str, str] | None, expected_dim: int) -> tuple[float, ...] | None:
#     if config is None:
#         return None
#     api_key, model_id = config
#     try:
#         vectors = _batch_embed_texts([text], "RETRIEVAL_QUERY", api_key, model_id)
#     except EmbeddingError:
#         return None
#     vector = vectors[0]
#     return vector if len(vector) == expected_dim else None


# def _build_index(
#     rules: list[dict], warnings: list[str], embedding_config: tuple[str, str] | None = None
# ) -> _SearchIndex:
#     counts = [_features(rule["topic"] + "\n" + rule["text"]) for rule in rules]
#     frequencies = Counter(term for terms in counts for term in terms)
#     idf = {
#         term: 1 + log((1 + len(rules)) / (1 + frequency))
#         for term, frequency in frequencies.items()
#     }
#     filenames = tuple(sorted({rule["document"] for rule in rules}, key=lambda name: (-len(name), name)))
#     embeddings, embedding_model = _build_embeddings(rules, embedding_config)
#     return _SearchIndex(
#         rules,
#         tuple(warnings),
#         idf,
#         [_vector(terms, idf) for terms in counts],
#         filenames,
#         embeddings,
#         embedding_model,
#     )


# def _index() -> _SearchIndex:
#     global _cached_index
#     with _index_lock:
#         sources, warnings = _discover_sources()
#         embedding_config = _embedding_config()
#         signature = _embedding_signature(embedding_config)
#         if (
#             not warnings
#             and _cached_index is not None
#             and _cached_index[0] == sources
#             and _cached_index[1] == signature
#         ):
#             return _cached_index[2]

#         pdf_cache_path = _pdf_cache_path()
#         pdf_cache = _load_pdf_cache(pdf_cache_path) if sources else {}
#         updated_pdf_cache: dict[str, dict] = {}
#         pdf_cache_dirty = False

#         rules = []
#         for source in sources:
#             cache_key = str(source.path.resolve())
#             cached_entry = pdf_cache.get(cache_key)
#             if (
#                 cached_entry is not None
#                 and cached_entry.get("size") == source.size
#                 and cached_entry.get("modified_ns") == source.modified_ns
#                 and cached_entry.get("changed_ns") == source.changed_ns
#             ):
#                 cached_rules = cached_entry["rules"]
#                 rules.extend(cached_rules)
#                 updated_pdf_cache[cache_key] = cached_entry
#                 continue
#             try:
#                 parsed_rules = _read_pdf(source)
#                 rules.extend(parsed_rules)
#                 updated_pdf_cache[cache_key] = {
#                     "size": source.size,
#                     "modified_ns": source.modified_ns,
#                     "changed_ns": source.changed_ns,
#                     "rules": parsed_rules,
#                 }
#                 pdf_cache_dirty = True
#             except PdfIngestError as error:
#                 warnings.append(f"{source.path.name}: {error}")
#             except OSError:
#                 warnings.append(f"{source.path.name}: không đọc được tệp. Hãy thử lại.")

#         if sources and (pdf_cache_dirty or set(updated_pdf_cache) != set(pdf_cache)):
#             _save_pdf_cache(pdf_cache_path, updated_pdf_cache)

#         index = _build_index(rules, warnings, embedding_config)
#         # Retry files that were locked, incomplete or replaced on the next lookup.
#         if not warnings:
#             _cached_index = (sources, signature, index)
#         return index


# def _require_index() -> _SearchIndex:
#     index = _index()
#     if not index.rules:
#         message = "Chưa có PDF đọc được. Hãy thêm PDF có lớp văn bản vào data/pdfs."
#         raise RuleDataError(" ".join((message, *index.warnings)))
#     return index


# def load_rules() -> list[dict]:
#     """Trả các điều khoản đã đọc trong thư mục PDF."""
#     return [rule.copy() for rule in _require_index().rules]


# def index_warnings() -> tuple[str, ...]:
#     """Nạp chỉ mục và trả thông báo về các tệp chưa đọc được."""
#     return _index().warnings


# def retrieval_mode() -> str:
#     """Trả về chế độ tra cứu hiện tại ('hybrid' hoặc 'tfidf')."""
#     index = _index()
#     return "hybrid" if index.embeddings is not None else "tfidf"


# def _source_references(text: str, filenames: tuple[str, ...]) -> tuple[str, set[str]]:
#     selected = set()
#     for filename in filenames:
#         stem = _normalize(Path(filename).stem)
#         full_name = re.escape(_normalize(filename))
#         pattern = rf"\b{full_name}\b"
#         if " " in stem:
#             pattern += rf"|\b(?:trong|cua|tep|file|pdf) {re.escape(stem)}\b"
#         text, count = re.subn(pattern, " ", text)
#         if count:
#             selected.add(filename)
#     return " ".join(text.split()), selected


# def retrieve_whole_article(question: str) -> list[dict] | None:
#     """Trả toàn điều nếu xác định được một PDF chứa điều đó."""
#     normalized = _normalize(question)
#     if not CITATION.search(normalized):
#         return None

#     index = _require_index()
#     normalized, selected = _source_references(normalized, index.filenames)
#     citations = list(CITATION.finditer(normalized))
#     if len(citations) != 1:
#         return None
#     citation = citations[0]
#     if citation["before"] or citation["after"]:
#         return None

#     remainder = f"{normalized[:citation.start()]} {normalized[citation.end():]}"
#     if re.search(r"\d", remainder) or POINT_REFERENCE.search(remainder):
#         return None
#     if not WHOLE_ARTICLE_REQUEST.search(remainder) and set(remainder.split()) - WHOLE_ARTICLE_WORDS:
#         return None

#     matches = [
#         rule for rule in index.rules
#         if _normalize(str(rule["article"])) == citation["article"]
#         and (not selected or rule["document"] in selected)
#     ]
#     if len({rule["document"] for rule in matches}) > 1:
#         return None
#     return [rule.copy() for rule in matches]


# def asks_for_appearance(question: str) -> bool:
#     """Câu hỏi về hình dạng/màu sắc: nội dung nằm trong ảnh nên cần hiện trang PDF."""
#     return VISUAL_INTENT.search(_normalize(question)) is not None


# def retrieve(question: str, limit: int = 4) -> list[dict]:
#     """Xếp hạng các đoạn PDF theo kết hợp TF-IDF và embedding (hybrid)."""
#     if limit <= 0 or not question.strip():
#         return []

#     index = _require_index()
#     normalized, selected = _source_references(_normalize(question), index.filenames)
#     normalized = VISUAL_INTENT.sub(" ", normalized)
#     citations = [
#         (match["article"], match["before"] or match["after"])
#         for match in CITATION.finditer(normalized)
#     ]
#     features = _features(normalized)
#     query_tfidf = _vector(features, index.idf)

#     query_embedding: tuple[float, ...] | None = None
#     if index.embeddings:
#         query_embedding = _embed_query(
#             question.strip(), _embedding_config(), len(index.embeddings[0])
#         )

#     use_hybrid = index.embeddings is not None and query_embedding is not None
#     candidates: list[tuple[float, float, dict]] = []
#     for idx, (rule, tfidf_vector) in enumerate(zip(index.rules, index.vectors)):
#         if selected and rule["document"] not in selected:
#             continue
#         if citations:
#             article, clause = _normalize(str(rule["article"])), _normalize(str(rule["clause"]))
#             if not any(a == article and (c is None or c == clause) for a, c in citations):
#                 continue

#         overlap = len(query_tfidf.keys() & tfidf_vector.keys())
#         has_lexical_match = overlap >= min(2, len(features) or 1)
#         tfidf_score = sum(
#             weight * tfidf_vector.get(term, 0.0) for term, weight in query_tfidf.items()
#         )
#         emb_score = max(0.0, _dot(query_embedding, index.embeddings[idx])) if use_hybrid else 0.0

#         if not citations:
#             if use_hybrid:
#                 if not has_lexical_match and emb_score < MIN_EMBEDDING_SCORE:
#                     continue
#             elif not has_lexical_match:
#                 continue

#         candidates.append((tfidf_score, emb_score, rule))

#     if not candidates:
#         return []

#     if not use_hybrid:
#         ranked = [(tfidf_score, rule) for tfidf_score, _, rule in candidates]
#     else:
#         max_tfidf = max(tfidf_score for tfidf_score, _, _ in candidates)
#         ranked = [
#             (
#                 (1.0 - HYBRID_EMBEDDING_WEIGHT) * (tfidf_score / max_tfidf if max_tfidf > 0 else 0.0)
#                 + HYBRID_EMBEDDING_WEIGHT * emb_score,
#                 rule,
#             )
#             for tfidf_score, emb_score, rule in candidates
#         ]

#     ranked.sort(key=lambda pair: pair[0], reverse=True)
#     return [rule.copy() for _, rule in ranked[:limit]]


# def warm_embedding_cache(wait_on_rate_limit: bool = True, verbose: bool = False) -> bool:
#     """Tạo trước toàn bộ cache embedding (chờ giữa các đợt nếu gặp giới hạn Free Tier)."""
#     global _cached_index
#     rules = load_rules()
#     config = _embedding_config()
#     if config is None and verbose:
#         print("Không thấy GEMINI_API_KEY (kiểm tra file .env cạnh retrieval.py) hoặc tên model embedding không hợp lệ.")
#     embeddings, _ = _build_embeddings(rules, config, wait_on_rate_limit=wait_on_rate_limit, verbose=verbose)
#     if embeddings is not None:
#         with _index_lock:
#             _cached_index = None
#         return True
#     return False


# if __name__ == "__main__":
#     from dotenv import load_dotenv

#     load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
#     print("Đang tạo cache embedding cho toàn bộ PDF (có thể mất vài phút nếu dùng Free Tier)…")
#     ok = warm_embedding_cache(wait_on_rate_limit=True, verbose=True)
#     print("Hoàn tất Hybrid Embedding!" if ok else "Chưa tạo được embedding (kiểm tra GEMINI_API_KEY hoặc kết nối).")

from collections import Counter
from dataclasses import dataclass, field
from functools import lru_cache
from hashlib import sha256
from http.client import HTTPException
import json
from math import log, sqrt
from operator import mul
import os
from pathlib import Path
import re
from stat import S_ISREG
from threading import Lock
import time
from typing import Iterator
import unicodedata
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from pypdf import PdfReader
from pypdf.errors import PyPdfError

PDF_DIR = Path(__file__).resolve().parent / "data" / "pdfs"
EMBEDDING_API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIM = 768
EMBEDDING_BATCH_SIZE = 100
EMBEDDING_TEXT_LIMIT = 6000
MIN_EMBEDDING_SCORE = 0.55
HYBRID_EMBEDDING_WEIGHT = 0.55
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
PDF_CACHE_VERSION = 2
SYNONYM_PHRASES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("dau xe", ("do xe",)),
    ("do xe", ("dau xe",)),
    ("non bao hiem", ("mu bao hiem",)),
    ("mu bao hiem", ("non bao hiem",)),
    ("queo trai", ("re trai",)),
    ("queo phai", ("re phai",)),
    ("re trai", ("queo trai",)),
    ("re phai", ("queo phai",)),
    ("xe may", ("xe mo to", "xe gan may")),
    ("cam dau xe", ("cam do xe", "p 131", "p 130")),
    ("cam do xe", ("p 131", "p 130")),
    ("truoc bien", ("hieu luc", "vi tri dat bien")),
    ("sau bien", ("hieu luc", "vi tri dat bien")),
    ("bien dung dau xe", ("cam dung xe va do xe", "p 130", "p 131")),
    ("vuot den do", ("khong chap hanh hieu lenh cua den tin hieu giao thong", "tin hieu mau do", "den tin hieu giao thong")),
    ("den do", ("tin hieu mau do", "den tin hieu giao thong", "cam di")),
    ("den vang", ("tin hieu mau vang", "den tin hieu giao thong")),
    ("den xanh", ("tin hieu mau xanh", "den tin hieu giao thong")),
    ("chay qua toc do", ("vuot qua toc do", "toc do toi da", "qua toc do quy dinh")),
    ("nguoc chieu", ("di nguoc chieu", "cam di nguoc chieu")),
    ("uong ruou bia", ("nong do con", "trong mau hoac hoi tho co nong do con")),
    ("khong doi mu", ("khong doi mu bao hiem", "doi mu bao hiem")),
    ("vach vang net lien", ("vach 1 2", "vach 1 3", "phan chia hai chieu xe chay", "khong duoc lan lan")),
    ("mau vang net lien", ("vach 1 2", "vach 1 3", "phan chia hai chieu xe chay", "khong duoc lan lan")),
    ("de vach", ("lan lan", "khong duoc lan lan", "khong duoc de len vach")),
    ("vach trang net lien", ("vach 2 2", "phan chia cac lan xe cung chieu", "khong duoc lan lan")),
    ("chuyen lan", ("su dung lan duong", "chuyen lan duong", "tin hieu bao truoc", "lan duong lien ke", "khoang cach an toan")),
    ("doi lan", ("su dung lan duong", "chuyen lan duong", "tin hieu bao truoc", "lan duong lien ke")),
    ("giay to", ("dieu kien cua nguoi dieu khien phuong tien", "mang theo cac giay to", "chung nhan dang ky xe", "giay phep lai xe", "chung nhan bao hiem bat buoc")),
    ("mang theo giay to", ("dieu kien cua nguoi dieu khien phuong tien", "mang theo cac giay to", "chung nhan dang ky xe", "giay phep lai xe", "chung nhan bao hiem bat buoc")),
)


# Câu hỏi về hình dạng biển/vạch: bỏ cụm này khỏi TF-IDF (chữ "hình", "màu" xuất hiện khắp
# phần vạch kẻ đường và kéo sai đoạn); hình thật nằm trong ảnh của PDF nên app sẽ hiện trang PDF.
# Câu hỏi về biển/vạch/đèn: bảo đảm có đoạn từ QCVN (báo hiệu đường bộ) trong kết quả,
# vì các điều "dừng xe, đỗ xe" của Luật có nhiều từ trùng và dễ chiếm hết chỗ.
SIGN_TOPIC = re.compile(r"\b(?:bien|vach|bao hieu|den tin hieu|den do|den vang|den xanh)\b")
SIGN_DOC_MARKER = "qcvn"
VISUAL_INTENT = re.compile(r"\b(?:hinh gi|hinh dang|hinh ve|mau gi|trong nhu the nao|nhin nhu the nao)\b")
ARTICLE_START = re.compile(
    r"^Điều[ \t]+(\d+[a-zđ]?)[ \t]*(?:[.:][ \t]*(.*))?$", re.IGNORECASE
)
APPENDIX_START = re.compile(r"^Phụ[ \t]+lục[ \t]+([A-ZĐ])$", re.IGNORECASE)
CLAUSE_START = re.compile(
    r"^(?:Khoản[ \t]+)?(\d+[a-zđ]?)(?:\.(\d+)\.(?=[ \t]|$)|\.(?:\d+)?(?=[ \t]|$))(?:[ \t]+(.*)|$)",
    re.IGNORECASE,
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
        if (normalized := " ".join(unicodedata.normalize("NFC", line.replace("\x00", " ")).split()))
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
        try:
            text = page.extract_text() or ""
        except PyPdfError:
            continue
        has_text |= bool(text.strip())
        for line in _page_lines(text):
            heading = ARTICLE_START.match(line)
            appendix = None if heading else APPENDIX_START.match(line)
            if heading:
                if current is not None:
                    articles.append(current)
                current = _Article(_number(heading[1]), heading[2] or "", page_number)
            elif appendix:
                if current is not None:
                    articles.append(current)
                current = _Article(f"Phụ lục {appendix[1].upper()}", "", page_number)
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
    is_appendix = isinstance(article.number, str) and article.number.startswith("Phụ lục ")
    if is_appendix:
        letter = re.escape(article.number.removeprefix("Phụ lục "))
        item_pattern = re.compile(rf"^({letter}(?:\.\d+(?:\.\d+)?|\d+(?:\.\d+)?))\.?[ \t]+(.*)$")
        markers = [
            (offset, page, marker)
            for offset, (page, line) in enumerate(article.lines)
            if (marker := item_pattern.match(line)) is not None
            and not (marker[2] and marker[2][0].islower())
        ]
    else:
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
        if is_appendix:
            if marker[2]:
                lines.insert(0, marker[2])
            clause: int | str = marker[1]
        else:
            if marker[3]:
                lines.insert(0, marker[3])
            if marker[2] is not None:
                clause = (
                    _number(marker[2])
                    if marker[1].casefold() == str(article.number).casefold()
                    else f"{marker[1].casefold()}.{marker[2]}"
                )
            else:
                clause = _number(marker[1])
        if lines:
            yield title, clause, page, article.lines[end - 1][0], _format_text(lines)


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
                    "topic": topic or (
                        str(article.number)
                        if str(article.number).startswith("Phụ lục ")
                        else f"Điều {article.number}"
                    ),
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


class EmbeddingError(RuntimeError):
    """Lỗi khi tạo vector embedding từ Gemini API."""


class EmbeddingRateLimitError(EmbeddingError):
    """Vượt hạn mức tốc độ tạo embedding của Gemini API."""

    def __init__(self, message: str, retry_after: float = 62.0) -> None:
        super().__init__(message)
        self.retry_after = retry_after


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
    embeddings: tuple[tuple[float, ...], ...] | None = None
    embedding_model: str | None = None


_index_lock = Lock()
_cached_index: tuple[tuple[_FileVersion, ...], str, _SearchIndex] | None = None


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
    normalized = _normalize(text)
    words = [word for word in normalized.split() if word not in STOP_WORDS]
    counts = Counter(words)
    counts.update(f"{left} {right}" for left, right in zip(words, words[1:]))
    padded = f" {normalized} "
    for phrase, aliases in SYNONYM_PHRASES:
        if f" {phrase} " in padded:
            for alias in aliases:
                alias_words = [word for word in alias.split() if word not in STOP_WORDS]
                counts.update(alias_words)
                counts.update(f"{left} {right}" for left, right in zip(alias_words, alias_words[1:]))
    return counts


def _vector(counts: Counter[str], idf: dict[str, float]) -> dict[str, float]:
    weights = {
        term: (1 + log(count)) * idf[term]
        for term, count in counts.items()
        if term in idf
    }
    norm = sqrt(sum(weight * weight for weight in weights.values()))
    return {term: weight / norm for term, weight in weights.items()} if norm else {}


def _l2_normalize(values: list[float] | tuple[float, ...]) -> tuple[float, ...]:
    norm = sqrt(sum(value * value for value in values))
    if not norm:
        return ()
    return tuple(value / norm for value in values)


def _dot(left: tuple[float, ...], right: tuple[float, ...]) -> float:
    if len(left) != len(right):
        return 0.0
    return sum(map(mul, left, right))


def _embedding_config() -> tuple[str, str] | None:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    model_id = os.getenv("GEMINI_EMBEDDING_MODEL", "").strip() or DEFAULT_EMBEDDING_MODEL
    model_id = model_id.removeprefix("models/")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model_id):
        return None
    return api_key, model_id


def _embedding_signature(config: tuple[str, str] | None) -> str:
    if config is None:
        return ""
    api_key, model_id = config
    key_hash = sha256(api_key.encode("utf-8")).hexdigest()[:12]
    return f"{key_hash}:{model_id}:{EMBEDDING_DIM}"


def _embedding_cache_path() -> Path:
    return PDF_DIR.parent / ".embedding_cache.json"


def _pdf_cache_path() -> Path:
    return PDF_DIR.parent / ".pdf_cache.json"


def _load_pdf_cache(cache_path: Path) -> dict[str, dict]:
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}
    if not isinstance(data, dict) or data.get("version") != PDF_CACHE_VERSION or not isinstance(data.get("files"), dict):
        return {}
    return {
        key: entry
        for key, entry in data["files"].items()
        if isinstance(key, str) and isinstance(entry, dict) and isinstance(entry.get("rules"), list)
    }


def _save_pdf_cache(cache_path: Path, entries: dict[str, dict]) -> None:
    payload = {"version": PDF_CACHE_VERSION, "files": entries}
    temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        temp_path.replace(cache_path)
    except OSError:
        try:
            temp_path.unlink(missing_ok=True)
        except OSError:
            pass


def _passage_embed_text(rule: dict) -> str:
    return f"{rule['topic']}\n{rule['text']}"[:EMBEDDING_TEXT_LIMIT]


def _text_hash(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def _load_embedding_cache(cache_path: Path, model_id: str) -> dict[str, tuple[float, ...]]:
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}
    if (
        not isinstance(data, dict)
        or data.get("version") != 1
        or data.get("model") != model_id
        or data.get("dim") != EMBEDDING_DIM
        or not isinstance(data.get("vectors"), dict)
    ):
        return {}
    cached: dict[str, tuple[float, ...]] = {}
    for key, values in data["vectors"].items():
        if isinstance(key, str) and isinstance(values, list) and len(values) == EMBEDDING_DIM:
            try:
                normalized = _l2_normalize([float(value) for value in values])
            except (TypeError, ValueError):
                continue
            if normalized:
                cached[key] = normalized
    return cached


def _save_embedding_cache(
    cache_path: Path, model_id: str, vectors: dict[str, tuple[float, ...]]
) -> None:
    payload = {
        "version": 1,
        "model": model_id,
        "dim": EMBEDDING_DIM,
        "vectors": {
            key: [round(value, 6) for value in vector]
            for key, vector in vectors.items()
        },
    }
    temp_path = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
        temp_path.replace(cache_path)
    except OSError:
        try:
            temp_path.unlink(missing_ok=True)
        except OSError:
            pass


def _batch_embed_texts(
    texts: list[str], task_type: str, api_key: str, model_id: str
) -> list[tuple[float, ...]]:
    vectors: list[tuple[float, ...]] = []
    for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
        batch = texts[start:start + EMBEDDING_BATCH_SIZE]
        payload = {
            "requests": [
                {
                    "model": f"models/{model_id}",
                    "content": {"parts": [{"text": text[:EMBEDDING_TEXT_LIMIT]}]},
                    "taskType": task_type,
                    "outputDimensionality": EMBEDDING_DIM,
                }
                for text in batch
            ]
        }
        request = Request(
            f"{EMBEDDING_API_ROOT}/{model_id}:batchEmbedContents",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        try:
            with urlopen(request, timeout=30) as response:
                response_data = json.load(response)
        except HTTPError as error:
            retry_after = 62.0
            body_text = ""
            if getattr(error, "fp", None) is not None:
                try:
                    body_text = error.read().decode("utf-8", "ignore")
                except OSError:
                    body_text = ""
                error.close()
            if error.code == 429:
                match = re.search(r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', body_text)
                if match:
                    retry_after = max(5.0, float(match.group(1)) + 2.0)
                raise EmbeddingRateLimitError(
                    "Đã chạm hạn mức tạo embedding.", retry_after=retry_after
                ) from None
            raise EmbeddingError(f"Lỗi HTTP {error.code} khi tạo embedding.") from None
        except (HTTPException, OSError, UnicodeError, json.JSONDecodeError):
            raise EmbeddingError("Không thể kết nối dịch vụ embedding.") from None

        embeddings = response_data.get("embeddings") if isinstance(response_data, dict) else None
        if not isinstance(embeddings, list) or len(embeddings) != len(batch):
            raise EmbeddingError("Phản hồi embedding không khớp số lượng đoạn.")
        for item in embeddings:
            values = item.get("values") if isinstance(item, dict) else None
            if not isinstance(values, list) or not values:
                raise EmbeddingError("Vector embedding không hợp lệ.")
            try:
                normalized = _l2_normalize([float(value) for value in values])
            except (TypeError, ValueError):
                raise EmbeddingError("Vector embedding chứa giá trị không hợp lệ.") from None
            if not normalized:
                raise EmbeddingError("Vector embedding có độ dài bằng 0.")
            vectors.append(normalized)
    return vectors


def _build_embeddings(
    rules: list[dict],
    config: tuple[str, str] | None,
    wait_on_rate_limit: bool = False,
    verbose: bool = False,
) -> tuple[tuple[tuple[float, ...], ...] | None, str | None]:
    if not rules or config is None:
        return None, None
    api_key, model_id = config
    cache_path = _embedding_cache_path()
    cached = _load_embedding_cache(cache_path, model_id)

    passage_hashes: list[str] = []
    missing_texts: dict[str, str] = {}
    for rule in rules:
        text = _passage_embed_text(rule)
        digest = _text_hash(text)
        passage_hashes.append(digest)
        if digest not in cached and digest not in missing_texts:
            missing_texts[digest] = text

    missing_items = list(missing_texts.items())
    if verbose:
        print(f"Cần nhúng {len(missing_items)} đoạn mới (đã có cache {len(cached)} đoạn).")
    index = 0
    while index < len(missing_items):
        batch = missing_items[index:index + EMBEDDING_BATCH_SIZE]
        try:
            new_vectors = _batch_embed_texts(
                [text for _, text in batch], "RETRIEVAL_DOCUMENT", api_key, model_id
            )
        except EmbeddingRateLimitError as error:
            if not wait_on_rate_limit:
                return None, None
            if verbose:
                print(f"Chạm hạn mức API, chờ {error.retry_after:.0f}s rồi chạy tiếp ({index}/{len(missing_items)}).")
            time.sleep(error.retry_after)
            continue
        except EmbeddingError as error:
            if verbose:
                print(f"Lỗi gọi embedding: {error}")
            return None, None
        for (digest, _), vector in zip(batch, new_vectors):
            cached[digest] = vector
        _save_embedding_cache(cache_path, model_id, cached)
        index += len(batch)
        if verbose:
            print(f"Đã nhúng {index}/{len(missing_items)} đoạn.")

    return tuple(cached[digest] for digest in passage_hashes), model_id


def _embed_query(text: str, config: tuple[str, str] | None, expected_dim: int) -> tuple[float, ...] | None:
    if config is None:
        return None
    api_key, model_id = config
    try:
        vectors = _batch_embed_texts([text], "RETRIEVAL_QUERY", api_key, model_id)
    except EmbeddingError:
        return None
    vector = vectors[0]
    return vector if len(vector) == expected_dim else None


def _build_index(
    rules: list[dict], warnings: list[str], embedding_config: tuple[str, str] | None = None
) -> _SearchIndex:
    counts = [_features(rule["topic"] + "\n" + rule["text"]) for rule in rules]
    frequencies = Counter(term for terms in counts for term in terms)
    idf = {
        term: 1 + log((1 + len(rules)) / (1 + frequency))
        for term, frequency in frequencies.items()
    }
    filenames = tuple(sorted({rule["document"] for rule in rules}, key=lambda name: (-len(name), name)))
    embeddings, embedding_model = _build_embeddings(rules, embedding_config)
    return _SearchIndex(
        rules,
        tuple(warnings),
        idf,
        [_vector(terms, idf) for terms in counts],
        filenames,
        embeddings,
        embedding_model,
    )


def _index() -> _SearchIndex:
    global _cached_index
    with _index_lock:
        sources, warnings = _discover_sources()
        embedding_config = _embedding_config()
        signature = _embedding_signature(embedding_config)
        if (
            not warnings
            and _cached_index is not None
            and _cached_index[0] == sources
            and _cached_index[1] == signature
        ):
            return _cached_index[2]

        pdf_cache_path = _pdf_cache_path()
        pdf_cache = _load_pdf_cache(pdf_cache_path) if sources else {}
        updated_pdf_cache: dict[str, dict] = {}
        pdf_cache_dirty = False

        rules = []
        for source in sources:
            cache_key = str(source.path.resolve())
            cached_entry = pdf_cache.get(cache_key)
            if (
                cached_entry is not None
                and cached_entry.get("size") == source.size
                and cached_entry.get("modified_ns") == source.modified_ns
                and cached_entry.get("changed_ns") == source.changed_ns
            ):
                cached_rules = cached_entry["rules"]
                rules.extend(cached_rules)
                updated_pdf_cache[cache_key] = cached_entry
                continue
            try:
                parsed_rules = _read_pdf(source)
                rules.extend(parsed_rules)
                updated_pdf_cache[cache_key] = {
                    "size": source.size,
                    "modified_ns": source.modified_ns,
                    "changed_ns": source.changed_ns,
                    "rules": parsed_rules,
                }
                pdf_cache_dirty = True
            except PdfIngestError as error:
                warnings.append(f"{source.path.name}: {error}")
            except OSError:
                warnings.append(f"{source.path.name}: không đọc được tệp. Hãy thử lại.")

        if sources and (pdf_cache_dirty or set(updated_pdf_cache) != set(pdf_cache)):
            _save_pdf_cache(pdf_cache_path, updated_pdf_cache)

        index = _build_index(rules, warnings, embedding_config)
        # Retry files that were locked, incomplete or replaced on the next lookup.
        if not warnings:
            _cached_index = (sources, signature, index)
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


def retrieval_mode() -> str:
    """Trả về chế độ tra cứu hiện tại ('hybrid' hoặc 'tfidf')."""
    index = _index()
    return "hybrid" if index.embeddings is not None else "tfidf"


_DOC_PREFIX_PATTERN = (
    r"(?:(?:trong|cua|theo|tai|tu|o)\s+)?"
    r"(?:tep|file|pdf|van ban(?: so)?|bo luat|luat|nghi dinh(?: so)?|thong tu(?: so)?|quyet dinh(?: so)?|quy chuan(?: so)?|so)"
)
_LEGAL_REF_PATTERN = re.compile(
    r"\b(?:(?:trong|cua|theo|tai|tu|o)\s+)?"
    r"(?P<kind>van ban(?: so)?|bo luat|luat|nghi dinh(?: so)?|thong tu(?: so)?|quyet dinh(?: so)?|quy chuan(?: so)?)"
    r"\s+(?P<num>\d+)"
    r"(?:\s+(?P<year>\d{4}))?"
    r"(?:\s+(?:tt|nd|qh|cp|bgtvt|bca|bxd|vbhn|vpqh|qcvn))*\b"
)
_KIND_HINTS = {
    "thong tu": ("tt", "bgtvt", "bca", "bxd", "thong tu"),
    "nghi dinh": ("nd", "cp", "nghi dinh"),
    "van ban": ("vbhn", "vpqh", "van ban"),
    "luat": ("qh", "luat", "vbhn"),
    "bo luat": ("qh", "bo luat"),
    "quyet dinh": ("qd", "quyet dinh"),
    "quy chuan": ("qcvn", "quy chuan"),
}


def _match_legal_ref_files(kind: str, num: str, year: str | None, filenames: tuple[str, ...]) -> set[str]:
    base_kind = kind.replace(" so", "").strip()
    num_re = re.compile(rf"\b{re.escape(num)}\b")
    year_re = re.compile(rf"\b{re.escape(year)}\b") if year else None
    num_matches = [fn for fn in filenames if num_re.search(_normalize(Path(fn).stem))]
    if not num_matches:
        return set()
    if len(num_matches) == 1:
        return set(num_matches)

    if year_re is not None:
        year_matches = [fn for fn in num_matches if year_re.search(_normalize(Path(fn).stem))]
        if len(year_matches) == 1:
            return set(year_matches)
        if year_matches:
            num_matches = year_matches

    hints = _KIND_HINTS.get(base_kind, ())
    hint_matches = [
        fn for fn in num_matches
        if any(re.search(rf"\b{re.escape(h)}\b", _normalize(Path(fn).stem)) for h in hints)
    ]
    return set(hint_matches) if len(hint_matches) == 1 else set()


def _source_references(text: str, filenames: tuple[str, ...]) -> tuple[str, set[str]]:
    selected = set()
    for filename in filenames:
        stem = _normalize(Path(filename).stem)
        full_name = re.escape(_normalize(filename))
        pattern = rf"\b{full_name}\b"
        if " " in stem:
            pattern += rf"|\b(?:{_DOC_PREFIX_PATTERN}|trong|cua)\s+{re.escape(stem)}\b"
            pattern += rf"|\b{re.escape(stem)}\b"
        text, count = re.subn(pattern, " ", text)
        if count:
            selected.add(filename)

    if not selected:
        spans_to_remove: list[tuple[int, int]] = []
        for match in _LEGAL_REF_PATTERN.finditer(text):
            matched_files = _match_legal_ref_files(
                match.group("kind"), match.group("num"), match.group("year"), filenames
            )
            if matched_files:
                selected.update(matched_files)
                spans_to_remove.append(match.span())
        for start, end in reversed(spans_to_remove):
            text = f"{text[:start]} {text[end:]}"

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


def asks_for_appearance(question: str) -> bool:
    """Câu hỏi về hình dạng/màu sắc: nội dung nằm trong ảnh nên cần hiện trang PDF."""
    return VISUAL_INTENT.search(_normalize(question)) is not None


def retrieve(question: str, limit: int = 4) -> list[dict]:
    """Xếp hạng các đoạn PDF theo kết hợp TF-IDF và embedding (hybrid)."""
    if limit <= 0 or not question.strip():
        return []

    index = _require_index()
    normalized, selected = _source_references(_normalize(question), index.filenames)
    normalized = VISUAL_INTENT.sub(" ", normalized)
    citations = [
        (match["article"], match["before"] or match["after"])
        for match in CITATION.finditer(normalized)
    ]
    features = _features(normalized)
    query_tfidf = _vector(features, index.idf)

    query_embedding: tuple[float, ...] | None = None
    if index.embeddings:
        query_embedding = _embed_query(
            question.strip(), _embedding_config(), len(index.embeddings[0])
        )

    use_hybrid = index.embeddings is not None and query_embedding is not None
    candidates: list[tuple[float, float, dict]] = []
    for idx, (rule, tfidf_vector) in enumerate(zip(index.rules, index.vectors)):
        if selected and rule["document"] not in selected:
            continue
        if citations:
            article, clause = _normalize(str(rule["article"])), _normalize(str(rule["clause"]))
            if not any(a == article and (c is None or c == clause) for a, c in citations):
                continue

        overlap = len(query_tfidf.keys() & tfidf_vector.keys())
        has_lexical_match = overlap >= min(2, len(features) or 1)
        tfidf_score = sum(
            weight * tfidf_vector.get(term, 0.0) for term, weight in query_tfidf.items()
        )
        emb_score = max(0.0, _dot(query_embedding, index.embeddings[idx])) if use_hybrid else 0.0

        if not citations:
            if use_hybrid:
                if not has_lexical_match and emb_score < MIN_EMBEDDING_SCORE:
                    continue
            elif not has_lexical_match:
                continue

        candidates.append((tfidf_score, emb_score, rule))

    if not candidates:
        return []

    if not use_hybrid:
        ranked = [(tfidf_score, rule) for tfidf_score, _, rule in candidates]
    else:
        max_tfidf = max(tfidf_score for tfidf_score, _, _ in candidates)
        ranked = [
            (
                (1.0 - HYBRID_EMBEDDING_WEIGHT) * (tfidf_score / max_tfidf if max_tfidf > 0 else 0.0)
                + HYBRID_EMBEDDING_WEIGHT * emb_score,
                rule,
            )
            for tfidf_score, emb_score, rule in candidates
        ]

    ranked.sort(key=lambda pair: pair[0], reverse=True)
    top = ranked[:limit]
    if SIGN_TOPIC.search(normalized) and limit >= 3:
        is_sign = lambda pair: SIGN_DOC_MARKER in pair[1]["document"].lower()
        sign_ranked = [pair for pair in ranked if is_sign(pair)]
        missing = min(2, len(sign_ranked)) - sum(1 for pair in top if is_sign(pair))
        if missing > 0:
            extras = [pair for pair in sign_ranked if pair not in top][:missing]
            drop = [pair for pair in reversed(top) if not is_sign(pair)][: len(extras)]
            top = [pair for pair in top if pair not in drop] + extras
    return [rule.copy() for _, rule in top]


def warm_embedding_cache(wait_on_rate_limit: bool = True, verbose: bool = False) -> bool:
    """Tạo trước toàn bộ cache embedding (chờ giữa các đợt nếu gặp giới hạn Free Tier)."""
    global _cached_index
    rules = load_rules()
    config = _embedding_config()
    if config is None and verbose:
        print("Không thấy GEMINI_API_KEY (kiểm tra file .env cạnh retrieval.py) hoặc tên model embedding không hợp lệ.")
    embeddings, _ = _build_embeddings(rules, config, wait_on_rate_limit=wait_on_rate_limit, verbose=verbose)
    if embeddings is not None:
        with _index_lock:
            _cached_index = None
        return True
    return False


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
    print("Đang tạo cache embedding cho toàn bộ PDF (có thể mất vài phút nếu dùng Free Tier)…")
    ok = warm_embedding_cache(wait_on_rate_limit=True, verbose=True)
    print("Hoàn tất Hybrid Embedding!" if ok else "Chưa tạo được embedding (kiểm tra GEMINI_API_KEY hoặc kết nối).")