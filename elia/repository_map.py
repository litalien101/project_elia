"""Fast, read-only repository inventory for bounded ELIA inference."""
import hashlib
import json
import os
import re
from pathlib import Path


class RepositoryMapError(ValueError):
    """An invalid repository root or an exceeded map budget."""


DEFAULT_IGNORED_DIRS = frozenset((
    ".git", ".hg", ".svn", ".venv", "venv", "node_modules", "__pycache__",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", "dist", "build", "target",
    "coverage", "htmlcov", ".tox", "vendor", "Pods",
))

AUTHORITY_RULES = (
    ("AGENTS.md", "contributor instructions", 1),
    ("README.md", "project overview", 2),
    ("ARCHITECTURE.md", "architecture", 3),
    ("VISION.md", "vision", 4),
    ("ROADMAP.md", "roadmap", 5),
    ("pyproject.toml", "Python project manifest", 6),
    ("package.json", "JavaScript project manifest", 7),
    ("Cargo.toml", "Rust project manifest", 8),
    ("go.mod", "Go project manifest", 9),
    ("Makefile", "build entrypoint", 10),
)
AUTHORITY_NAMES = {name: (role, priority) for name, role, priority in AUTHORITY_RULES}

def _artifact_class(relative):
    name = Path(relative).name
    if ".pre-" in name or name.endswith((".bak", ".orig", "~")):
        return "historical_backup"
    if name.endswith((".pyc", ".pyo", ".o", ".obj")):
        return "generated_artifact"
    return "current"


SENSITIVE_BASENAMES = frozenset((
    ".env", ".env.local", ".env.production", "credentials", "secrets",
    "id_rsa", "id_ed25519", "server.key", "private.key",
))
SENSITIVE_SUFFIXES = frozenset((".pem", ".key", ".p12", ".pfx", ".kdbx"))
SELECTOR_STOP_WORDS = frozenset((
    "a", "an", "and", "are", "be", "by", "can", "does", "for", "from",
    "how", "i", "in", "is", "it", "me", "my", "of", "on", "or", "the",
    "this", "to", "what", "why", "with", "you",
))


def _path_tokens(value):
    return frozenset(token for token in re.findall(r"[a-z0-9]+", value.lower())
                     if token not in SELECTOR_STOP_WORDS and len(token) > 1)


def _sensitive_risk(relative):
    path = Path(relative)
    basename = path.name.lower()
    if basename in SENSITIVE_BASENAMES or basename.startswith(".env."):
        return True
    if path.suffix.lower() in SENSITIVE_SUFFIXES:
        return True
    return any(part.lower() in ("secrets", "credentials", "private") for part in path.parts)


LANGUAGE_BY_SUFFIX = {
    ".py": "Python", ".js": "JavaScript", ".ts": "TypeScript", ".tsx": "TypeScript",
    ".jsx": "JavaScript", ".java": "Java", ".go": "Go", ".rs": "Rust",
    ".c": "C", ".h": "C/C++ header", ".cc": "C++", ".cpp": "C++",
    ".html": "HTML", ".css": "CSS", ".json": "JSON", ".toml": "TOML",
    ".yaml": "YAML", ".yml": "YAML", ".md": "Markdown", ".sql": "SQL",
    ".sh": "Shell", ".ps1": "PowerShell",
}


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _headings(text, limit=24):
    headings = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") and stripped.lstrip("#").strip():
            headings.append(stripped[:240])
            if len(headings) >= limit:
                break
    return headings


def _authority_record(root, relative, size, max_bytes):
    path = root / relative
    result = {
        "path": relative,
        "name": path.name,
        "role": AUTHORITY_NAMES[path.name][0],
        "priority": AUTHORITY_NAMES[path.name][1],
        "bytes": size,
        "readable": False,
        "read_limit": max_bytes,
        "headings": [],
        "sha256": None,
        "hash_scope": None,
    }
    try:
        with path.open("rb") as stream:
            data = stream.read(max_bytes + 1)
    except (OSError, ValueError):
        result["read_error"] = True
        return result
    result["readable"] = True
    result["hash_scope"] = "full" if len(data) <= max_bytes else "prefix"
    result["sha256"] = hashlib.sha256(data[:max_bytes]).hexdigest()
    try:
        text = data[:max_bytes].decode("utf-8")
    except UnicodeDecodeError:
        result["decodeable_utf8"] = False
        return result
    result["decodeable_utf8"] = True
    result["headings"] = _headings(text)
    result["truncated"] = len(data) > max_bytes
    return result


class RepositoryMapper:
    """Build a metadata-first map without reading arbitrary source contents.

    The mapper deliberately reads only small authority files. Code and data
    files are represented by path, size, language, and a stat fingerprint so a
    later targeted reader can select the smallest useful evidence bundle.
    """

    schema = "RepositoryMap.v1"

    def __init__(self, root, max_files=20000, authority_bytes=65536, ignored_dirs=None):
        if not isinstance(root, (str, os.PathLike)):
            raise RepositoryMapError("repository root must be a path")
        path = Path(root).expanduser()
        if not path.is_absolute():
            raise RepositoryMapError("repository root must be absolute")
        if path.is_symlink() or not path.is_dir():
            raise RepositoryMapError("repository root must be a real directory")
        if not isinstance(max_files, int) or not 1 <= max_files <= 200000:
            raise RepositoryMapError("max_files must be between 1 and 200,000")
        if not isinstance(authority_bytes, int) or not 1024 <= authority_bytes <= 1024 * 1024:
            raise RepositoryMapError("authority_bytes must be between 1 KiB and 1 MiB")
        self.root = path
        self.max_files = max_files
        self.authority_bytes = authority_bytes
        self.ignored_dirs = frozenset(ignored_dirs or DEFAULT_IGNORED_DIRS)

    def build(self):
        files = []
        authorities = []
        components = {}
        languages = {}
        skipped_dirs = []
        errors = []
        stack = [self.root]
        truncated = False
        while stack:
            current = stack.pop()
            try:
                entries = sorted(os.scandir(current), key=lambda item: item.name)
            except OSError as exc:
                errors.append({"path": self._relative(current), "kind": "directory_read", "error": type(exc).__name__})
                continue
            for entry in entries:
                name = entry.name
                if entry.is_dir(follow_symlinks=False):
                    if name in self.ignored_dirs:
                        skipped_dirs.append(self._relative(Path(entry.path)))
                    else:
                        stack.append(Path(entry.path))
                    continue
                if not entry.is_file(follow_symlinks=False):
                    continue
                if len(files) >= self.max_files:
                    truncated = True
                    continue
                try:
                    stat = entry.stat(follow_symlinks=False)
                except OSError as exc:
                    errors.append({"path": self._relative(Path(entry.path)), "kind": "stat", "error": type(exc).__name__})
                    continue
                relative = self._relative(Path(entry.path))
                suffix = Path(name).suffix.lower()
                language = LANGUAGE_BY_SUFFIX.get(suffix, "other")
                top = relative.split("/", 1)[0] if "/" in relative else "."
                item = {
                    "path": relative,
                    "bytes": stat.st_size,
                    "language": language,
                    "artifact_class": _artifact_class(relative),
                    "sensitive_risk": _sensitive_risk(relative),
                    "fingerprint": "{}:{}".format(stat.st_size, getattr(stat, "st_mtime_ns", 0)),
                }
                files.append(item)
                languages[language] = languages.get(language, 0) + 1
                component = components.setdefault(top, {"files": 0, "bytes": 0})
                component["files"] += 1
                component["bytes"] += stat.st_size
                if name in AUTHORITY_NAMES:
                    authorities.append(_authority_record(self.root, relative, stat.st_size, self.authority_bytes))
        files.sort(key=lambda item: item["path"])
        authorities.sort(key=lambda item: (item["priority"], item["path"]))
        return {
            "schema": self.schema,
            "root_name": self.root.name or str(self.root),
            "root_path": str(self.root),
            "scan": {
                "files": len(files),
                "bytes": sum(item["bytes"] for item in files),
                "current_files": sum(item["artifact_class"] == "current" for item in files),
                "historical_backup_files": sum(item["artifact_class"] == "historical_backup" for item in files),
                "generated_artifact_files": sum(item["artifact_class"] == "generated_artifact" for item in files),
                "sensitive_risk_files": sum(item.get("sensitive_risk", False) for item in files),
                "truncated": truncated,
                "max_files": self.max_files,
                "ignored_directories": sorted(self.ignored_dirs),
                "skipped_directories": sorted(skipped_dirs),
                "errors": errors,
            },
            "components": {key: components[key] for key in sorted(components)},
            "languages": {key: languages[key] for key in sorted(languages)},
            "authority_candidates": authorities,
            "files": files,
        }

    def _relative(self, path):
        try:
            return path.relative_to(self.root).as_posix() or "."
        except ValueError:
            return str(path)




def select_paths(repository_map, question, max_paths=8, max_file_chars=6000, max_total_chars=24000):
    """Rank safe current paths using only map metadata and question words."""
    if not isinstance(repository_map, dict) or repository_map.get("schema") != "RepositoryMap.v1":
        raise RepositoryMapError("repository_map must be a RepositoryMap.v1 object")
    if not isinstance(question, str) or not question.strip() or len(question) > 4000:
        raise RepositoryMapError("selection question must contain 1 to 4,000 characters")
    if not isinstance(max_paths, int) or not 1 <= max_paths <= 32:
        raise RepositoryMapError("max_paths must be between 1 and 32")
    if not isinstance(max_file_chars, int) or not 512 <= max_file_chars <= 50000:
        raise RepositoryMapError("max_file_chars must be between 512 and 50,000")
    if not isinstance(max_total_chars, int) or not 1000 <= max_total_chars <= 100000:
        raise RepositoryMapError("max_total_chars must be between 1,000 and 100,000")
    terms = _path_tokens(question)
    priorities = {item.get("path"): item.get("priority", 100)
                  for item in repository_map.get("authority_candidates", [])}
    files = repository_map.get("files")
    if not isinstance(files, list):
        raise RepositoryMapError("repository map file index is missing")
    candidates = []
    skipped = {"historical_backup": 0, "generated_artifact": 0,
               "sensitive_risk": 0, "oversized": 0, "context_budget": 0}
    for item in files:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            continue
        artifact_class = item.get("artifact_class", "current")
        if artifact_class in skipped:
            skipped[artifact_class] += 1
            continue
        if item.get("sensitive_risk", False):
            skipped["sensitive_risk"] += 1
            continue
        if not isinstance(item.get("bytes"), int) or item["bytes"] > max_file_chars:
            skipped["oversized"] += 1
            continue
        path = item["path"]
        path_terms = _path_tokens(path)
        overlap = sorted(terms.intersection(path_terms))
        score = len(overlap) * 10
        reasons = []
        if overlap:
            reasons.append("path terms: " + ", ".join(overlap))
        if path in priorities:
            score += max(1, 30 - priorities[path])
            reasons.append("authority candidate")
        if path.startswith("docs/") or "/docs/" in path:
            score += 1
        if path.endswith(("README.md", "AGENTS.md")):
            score += 2
        if not reasons:
            reasons.append("small current file fallback")
        candidates.append({"path": path, "score": score, "reasons": reasons,
                           "bytes": item["bytes"], "language": item.get("language", "other")})
    candidates.sort(key=lambda item: (-item["score"], item["bytes"], item["path"]))
    selected = []
    selected_chars = 0
    for item in candidates:
        if len(selected) >= max_paths:
            break
        if selected_chars + item["bytes"] > max_total_chars:
            skipped["context_budget"] += 1
            continue
        selected.append(item)
        selected_chars += item["bytes"]
    return {
        "schema": "RepositorySelection.v1",
        "question": question.strip(),
        "paths": [item["path"] for item in selected],
        "selected_chars": selected_chars,
        "max_total_chars": max_total_chars,
        "candidates": candidates[:max_paths * 3],
        "omitted_candidates": max(0, len(candidates) - len(selected)),
        "skipped": skipped,
        "selection_complete": not repository_map.get("scan", {}).get("truncated", False),
        "reason": "Metadata-only ranking; source contents were not used to choose paths.",
    }


def prompt_view(repository_map, max_chars=10000, max_paths=256, max_authorities=8):
    """Return a bounded map view, refusing to hide an oversized authority set."""
    if not isinstance(repository_map, dict) or repository_map.get("schema") != "RepositoryMap.v1":
        raise RepositoryMapError("repository_map must be a RepositoryMap.v1 object")
    if not isinstance(max_chars, int) or not 1000 <= max_chars <= 100000:
        raise RepositoryMapError("max_chars must be between 1,000 and 100,000")
    if not isinstance(max_paths, int) or not 1 <= max_paths <= 256:
        raise RepositoryMapError("max_paths must be between 1 and 256")
    if not isinstance(max_authorities, int) or not 1 <= max_authorities <= 32:
        raise RepositoryMapError("max_authorities must be between 1 and 32")
    files = repository_map.get("files")
    if not isinstance(files, list):
        raise RepositoryMapError("repository map file index is missing")
    current_files = [item for item in files
                     if item.get("artifact_class", "current") == "current"
                     and not item.get("sensitive_risk", False)]
    selected = current_files[:max_paths]
    authority_candidates = repository_map.get("authority_candidates", [])
    if not isinstance(authority_candidates, list):
        raise RepositoryMapError("repository authority index is invalid")
    compact_authorities = []
    for item in authority_candidates[:max_authorities]:
        if not isinstance(item, dict):
            continue
        compact_authorities.append({
            "path": item.get("path"),
            "role": item.get("role"),
            "priority": item.get("priority"),
            "bytes": item.get("bytes"),
            "sha256": item.get("sha256"),
            "headings": list(item.get("headings", []))[:4],
        })
    view = {
        "schema": "RepositoryContext.v1",
        "root_name": repository_map.get("root_name"),
        "scan": repository_map.get("scan"),
        "components": repository_map.get("components"),
        "languages": repository_map.get("languages"),
        "authority_candidates": compact_authorities,
        "authority_candidates_omitted": max(0, len(authority_candidates) - len(compact_authorities)),
        "file_index": {
            "paths": [item.get("path") for item in selected],
            "omitted": max(0, len(current_files) - len(selected)),
            "historical_backup_files_omitted": sum(item.get("artifact_class", "current") == "historical_backup" for item in files),
            "sensitive_risk_files_omitted": sum(item.get("sensitive_risk", False) for item in files),
            "complete": len(current_files) <= max_paths and not repository_map.get("scan", {}).get("truncated", False),
        },
    }
    encoded = _canonical(view)
    if len(encoded) > max_chars:
        raise RepositoryMapError("repository context exceeds the configured prompt budget; select a narrower scope")
    return view


def read_bundle(root, paths, max_total_chars=24000, max_file_chars=12000):
    """Read an explicit, stable source bundle without silent truncation."""
    if not isinstance(root, (str, os.PathLike)):
        raise RepositoryMapError("repository root must be a path")
    root = Path(root).expanduser()
    if not root.is_absolute() or root.is_symlink() or not root.is_dir():
        raise RepositoryMapError("repository root must be an absolute real directory")
    if not isinstance(paths, (list, tuple)) or not paths or len(paths) > 64:
        raise RepositoryMapError("source bundle needs 1 to 64 relative paths")
    if not isinstance(max_total_chars, int) or not 1000 <= max_total_chars <= 100000:
        raise RepositoryMapError("max_total_chars must be between 1,000 and 100,000")
    if not isinstance(max_file_chars, int) or not 512 <= max_file_chars <= 50000:
        raise RepositoryMapError("max_file_chars must be between 512 and 50,000")
    normalized = []
    for value in paths:
        if not isinstance(value, str) or not value or os.path.isabs(value):
            raise RepositoryMapError("bundle paths must be relative strings")
        relative = Path(value)
        if any(part in ("", ".", "..") for part in relative.parts):
            raise RepositoryMapError("bundle paths cannot escape the repository root")
        normalized.append(relative.as_posix())
    if len(set(normalized)) != len(normalized):
        raise RepositoryMapError("bundle paths must be unique")
    files = []
    total_chars = 0
    for relative in sorted(normalized):
        path = root / relative
        if path.is_symlink() or not path.is_file():
            raise RepositoryMapError("bundle path is not a regular non-symlink file: " + relative)
        if _sensitive_risk(relative):
            raise RepositoryMapError("bundle path is classified as sensitive and cannot be sent to a model: " + relative)
        try:
            data = path.read_bytes()
        except OSError as exc:
            raise RepositoryMapError("could not read bundle path: " + relative) from exc
        if len(data) > max_file_chars:
            raise RepositoryMapError("bundle file exceeds its explicit size budget: " + relative)
        try:
            content = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise RepositoryMapError("bundle file is not UTF-8 text: " + relative) from exc
        total_chars += len(content)
        if total_chars > max_total_chars:
            raise RepositoryMapError("source bundle exceeds its explicit context budget")
        files.append({
            "path": relative,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "content": content,
        })
    return {"schema": "RepositoryBundle.v1", "root_name": root.name or str(root), "files": files, "total_chars": total_chars}
