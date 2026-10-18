"""Private SQLite memory store for explicit, user-authored notes."""

import hashlib
import json
import os
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path


EXPORT_FORMAT = "elia.memory-export.v1"
MAX_NOTE_LENGTH = 100_000
MAX_TAG_LENGTH = 80
MAX_SCOPE_LENGTH = 160


class StoreError(Exception):
    """An expected store or user-data error."""


def utc_now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _normalize_note(text):
    if not isinstance(text, str) or not text.strip():
        raise StoreError("A memory note cannot be empty.")
    text = text.strip()
    if len(text) > MAX_NOTE_LENGTH:
        raise StoreError("A note cannot exceed 100,000 characters.")
    return text


def _normalize_scope(scope):
    if not isinstance(scope, str):
        raise StoreError("Scope must be text.")
    scope = (scope or "personal").strip()
    if not scope or len(scope) > MAX_SCOPE_LENGTH or any(ord(c) < 32 or ord(c) == 127 for c in scope):
        raise StoreError("Scope must be 1-160 printable characters.")
    return scope


def _normalize_id(value):
    if not isinstance(value, str):
        raise StoreError("Memory ID must be a UUID.")
    try:
        normalized = str(uuid.UUID(value))
    except (ValueError, AttributeError, TypeError) as exc:
        raise StoreError("Memory ID must be a UUID.") from exc
    if normalized != value.lower():
        raise StoreError("Memory ID must be a UUID.")
    return normalized


def _normalize_tags(tags):
    result = []
    for tag in tags or []:
        if not isinstance(tag, str):
            raise StoreError("Tags must be text.")
        tag = tag.strip()
        if not tag or len(tag) > MAX_TAG_LENGTH or any(ord(c) < 32 for c in tag):
            raise StoreError("Tags must be 1-80 characters.")
        if tag not in result:
            result.append(tag)
    return result


def _private_directory(path):
    path = Path(path).expanduser()
    if path.is_symlink():
        raise StoreError("ELIA data directory cannot be a symbolic link.")
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not path.is_dir():
        raise StoreError("ELIA data location is not a directory.")
    if path.stat().st_mode & 0o077:
        raise StoreError(
            "ELIA data directory is accessible to group or others; restrict it to its owner first."
        )
    return path


class MemoryStore:
    def __init__(self, home):
        self.home = _private_directory(home)
        self.path = self.home / "elia.sqlite3"
        if self.path.is_symlink():
            raise StoreError("ELIA database cannot be a symbolic link.")
        existed = self.path.exists()
        if existed and not self.path.is_file():
            raise StoreError("ELIA database path is not a regular file.")
        if existed and self.path.stat().st_mode & 0o077:
            raise StoreError("ELIA database is accessible to group or others; restrict it to its owner first.")
        old_umask = os.umask(0o077)
        try:
            self.db = sqlite3.connect(str(self.path), timeout=10.0)
        finally:
            os.umask(old_umask)
        if not existed:
            self.path.chmod(0o600)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.execute("PRAGMA busy_timeout = 10000")
        self.db.execute("PRAGMA secure_delete = ON")
        self._migrate()

    def close(self):
        self.db.close()

    def _migrate(self):
        try:
            self.db.executescript(
                """
                BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    applied_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS source_events (
                    id TEXT PRIMARY KEY,
                    recorded_at TEXT NOT NULL,
                    kind TEXT NOT NULL CHECK (kind IN ('user_note', 'user_correction')),
                    scope TEXT NOT NULL,
                    content TEXT NOT NULL,
                    content_sha256 TEXT NOT NULL,
                    previous_source_event_id TEXT REFERENCES source_events(id)
                );
                CREATE TABLE IF NOT EXISTS memories (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    scope TEXT NOT NULL,
                    body TEXT NOT NULL,
                    tags_json TEXT NOT NULL,
                    review_state TEXT NOT NULL DEFAULT 'user_note',
                    source_event_id TEXT NOT NULL REFERENCES source_events(id)
                );
                CREATE TABLE IF NOT EXISTS memory_revisions (
                    memory_id TEXT NOT NULL REFERENCES memories(id) ON DELETE CASCADE,
                    revision INTEGER NOT NULL,
                    changed_at TEXT NOT NULL,
                    previous_source_event_id TEXT NOT NULL REFERENCES source_events(id),
                    PRIMARY KEY (memory_id, revision)
                );
                CREATE INDEX IF NOT EXISTS memories_scope_updated
                    ON memories(scope, updated_at DESC);
                CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(
                    memory_id UNINDEXED,
                    body,
                    tags,
                    tokenize='porter unicode61'
                );
                INSERT OR IGNORE INTO schema_migrations(version, applied_at)
                    VALUES (1, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'));
                COMMIT;
                """
            )
        except sqlite3.Error as exc:
            self.db.rollback()
            if "fts5" in str(exc).lower():
                raise StoreError("This SQLite build does not include FTS5 search.") from exc
            raise StoreError("Could not initialize ELIA's memory database: {}".format(exc)) from exc
        self._migrate_fts()

    def _migrate_fts(self):
        row = self.db.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'memory_fts'"
        ).fetchone()
        if row is None or not row["sql"]:
            raise StoreError("ELIA's memory search index is missing; the memory database was not changed.")
        if "porter" in row["sql"].lower():
            try:
                with self.db:
                    self.db.execute(
                        "INSERT OR IGNORE INTO schema_migrations(version, applied_at) "
                        "VALUES (2, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))"
                    )
            except sqlite3.Error as exc:
                raise StoreError("Could not record the memory search-index version.") from exc
            return

        staging_table = "memory_fts_porter_migration"
        try:
            self.db.execute("BEGIN IMMEDIATE")
            staging = self.db.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
                (staging_table,),
            ).fetchone()
            if staging:
                raise StoreError(
                    "A prior memory search-index migration artifact needs inspection; the existing index was preserved."
                )
            self.db.execute(
                "CREATE VIRTUAL TABLE memory_fts_porter_migration USING fts5("
                "memory_id UNINDEXED, body, tags, tokenize='porter unicode61')"
            )
            cursor = self.db.execute(
                "SELECT id, body, tags_json FROM memories ORDER BY id"
            )
            while True:
                rows = cursor.fetchmany(128)
                if not rows:
                    break
                batch = []
                for item in rows:
                    try:
                        tags = json.loads(item["tags_json"])
                    except (TypeError, json.JSONDecodeError) as exc:
                        raise StoreError(
                            "Could not rebuild the derived search index because stored tag data is invalid."
                        ) from exc
                    if not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags):
                        raise StoreError(
                            "Could not rebuild the derived search index because stored tag data is invalid."
                        )
                    batch.append((item["id"], item["body"], " ".join(tags)))
                self.db.executemany(
                    "INSERT INTO memory_fts_porter_migration(memory_id, body, tags) VALUES (?, ?, ?)",
                    batch,
                )
            self.db.execute("DROP TABLE memory_fts")
            self.db.execute(
                "ALTER TABLE memory_fts_porter_migration RENAME TO memory_fts"
            )
            self.db.execute(
                "INSERT OR IGNORE INTO schema_migrations(version, applied_at) "
                "VALUES (2, strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))"
            )
            self.db.commit()
        except StoreError:
            self.db.rollback()
            raise
        except sqlite3.Error as exc:
            self.db.rollback()
            if "fts5" in str(exc).lower():
                raise StoreError(
                    "SQLite could not rebuild the FTS5 search index; the existing index was preserved."
                ) from exc
            raise StoreError(
                "Could not rebuild ELIA's derived memory search index; the existing index was preserved."
            ) from exc

    def remember(self, body, scope="personal", tags=None):
        body = _normalize_note(body)
        scope = _normalize_scope(scope)
        tags = _normalize_tags(tags)
        memory_id = str(uuid.uuid4())
        event_id = str(uuid.uuid4())
        now = utc_now()
        with self.db:
            self.db.execute(
                "INSERT INTO source_events VALUES (?, ?, 'user_note', ?, ?, ?, NULL)",
                (event_id, now, scope, body, _sha256(body)),
            )
            self.db.execute(
                "INSERT INTO memories VALUES (?, ?, ?, ?, ?, ?, 'user_note', ?)",
                (memory_id, now, now, scope, body, json.dumps(tags, ensure_ascii=False), event_id),
            )
            self.db.execute(
                "INSERT INTO memory_fts(memory_id, body, tags) VALUES (?, ?, ?)",
                (memory_id, body, " ".join(tags)),
            )
        return memory_id

    @staticmethod
    def _fts_query(query):
        tokens = re.findall(r"[^\W_]+", query, flags=re.UNICODE)
        if not tokens:
            raise StoreError("Search needs at least one letter or number.")
        return " AND ".join('"{}"'.format(token.replace('"', '""')) for token in tokens[:20])

    def search(self, query, scope=None, limit=10):
        query = self._fts_query(query)
        if not 1 <= limit <= 100:
            raise StoreError("Search limit must be between 1 and 100.")
        sql = (
            "SELECT m.id, m.created_at, m.updated_at, m.scope, m.body, m.tags_json, "
            "m.source_event_id, bm25(memory_fts) AS relevance "
            "FROM memory_fts JOIN memories m ON m.id = memory_fts.memory_id "
            "WHERE memory_fts MATCH ?"
        )
        args = [query]
        if scope:
            sql += " AND m.scope = ?"
            args.append(_normalize_scope(scope))
        sql += " ORDER BY relevance, m.updated_at DESC LIMIT ?"
        args.append(limit)
        try:
            rows = self.db.execute(sql, args).fetchall()
        except sqlite3.Error as exc:
            raise StoreError("Search could not be completed: {}".format(exc)) from exc
        return [dict(row) for row in rows]

    def explain(self, memory_id):
        memory_id = _normalize_id(memory_id)
        row = self.db.execute(
            "SELECT * FROM memories WHERE id = ?", (memory_id,)
        ).fetchone()
        if not row:
            raise StoreError("No memory found with ID {}.".format(memory_id))
        current = self.db.execute(
            "SELECT * FROM source_events WHERE id = ?", (row["source_event_id"],)
        ).fetchone()
        history = self.db.execute(
            "SELECT r.revision, r.changed_at, e.id AS source_event_id, e.kind, "
            "e.recorded_at, e.content, e.content_sha256 "
            "FROM memory_revisions r JOIN source_events e ON e.id = r.previous_source_event_id "
            "WHERE r.memory_id = ? ORDER BY r.revision",
            (memory_id,),
        ).fetchall()
        return {"memory": dict(row), "current_source": dict(current), "history": [dict(r) for r in history]}

    def correct(self, memory_id, body):
        memory_id = _normalize_id(memory_id)
        body = _normalize_note(body)
        now = utc_now()
        event_id = str(uuid.uuid4())
        with self.db:
            row = self.db.execute(
                "SELECT * FROM memories WHERE id = ?", (memory_id,)
            ).fetchone()
            if not row:
                raise StoreError("No memory found with ID {}.".format(memory_id))
            revision = self.db.execute(
                "SELECT COALESCE(MAX(revision), 0) + 1 FROM memory_revisions WHERE memory_id = ?",
                (memory_id,),
            ).fetchone()[0]
            self.db.execute(
                "INSERT INTO source_events VALUES (?, ?, 'user_correction', ?, ?, ?, ?)",
                (event_id, now, row["scope"], body, _sha256(body), row["source_event_id"]),
            )
            self.db.execute(
                "INSERT INTO memory_revisions VALUES (?, ?, ?, ?)",
                (memory_id, revision, now, row["source_event_id"]),
            )
            self.db.execute(
                "UPDATE memories SET body = ?, updated_at = ?, source_event_id = ? WHERE id = ?",
                (body, now, event_id, memory_id),
            )
            self.db.execute("DELETE FROM memory_fts WHERE memory_id = ?", (memory_id,))
            self.db.execute(
                "INSERT INTO memory_fts(memory_id, body, tags) VALUES (?, ?, ?)",
                (memory_id, body, " ".join(json.loads(row["tags_json"]))),
            )
        return event_id

    def forget(self, memory_id):
        memory_id = _normalize_id(memory_id)
        with self.db:
            row = self.db.execute(
                "SELECT source_event_id FROM memories WHERE id = ?", (memory_id,)
            ).fetchone()
            if not row:
                return False
            event_ids = [r[0] for r in self.db.execute(
                "SELECT previous_source_event_id FROM memory_revisions WHERE memory_id = ?",
                (memory_id,),
            )]
            event_ids.append(row[0])
            self.db.execute("DELETE FROM memory_fts WHERE memory_id = ?", (memory_id,))
            self.db.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
            # Source corrections point to their prior source; delete newest first.
            self.db.executemany("DELETE FROM source_events WHERE id = ?", [(item,) for item in reversed(event_ids)])
        return True

    def export_data(self):
        exported = []
        self.db.execute("BEGIN")
        try:
            rows = self.db.execute("SELECT * FROM memories ORDER BY created_at, id").fetchall()
            for row in rows:
                revisions = self.db.execute(
                    "SELECT revision, changed_at, previous_source_event_id FROM memory_revisions "
                    "WHERE memory_id = ? ORDER BY revision", (row["id"],)
                ).fetchall()
                ids = [item["previous_source_event_id"] for item in revisions]
                ids.append(row["source_event_id"])
                placeholders = ",".join("?" for _ in ids)
                sources = self.db.execute(
                    "SELECT id, recorded_at, kind, scope, content, content_sha256, previous_source_event_id FROM source_events "
                    "WHERE id IN ({}) ORDER BY recorded_at, id".format(placeholders), ids
                ).fetchall()
                exported.append({
                    "id": row["id"],
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                    "scope": row["scope"],
                    "body": row["body"],
                    "tags": json.loads(row["tags_json"]),
                    "review_state": row["review_state"],
                    "current_source_event_id": row["source_event_id"],
                    "sources": [dict(source) for source in sources],
                    "revisions": [dict(rev) for rev in revisions],
                })
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return {"format": EXPORT_FORMAT, "exported_at": utc_now(), "memories": exported}

    def restore(self, payload):
        memories = validate_export(payload)
        source_total = sum(len(item["sources"]) for item in memories)
        try:
            self.db.execute("BEGIN IMMEDIATE")
            if (self.db.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
                    or self.db.execute("SELECT COUNT(*) FROM source_events").fetchone()[0]):
                raise StoreError("Restore only works with an empty ELIA store; it never merges or replaces existing data.")
            for item in memories:
                source_by_id = {source["id"]: source for source in item["sources"]}
                source_chain = []
                source_id = item["current_source_event_id"]
                while source_id is not None:
                    source_chain.append(source_by_id[source_id])
                    source_id = source_by_id[source_id]["previous_source_event_id"]
                for source in reversed(source_chain):
                    self.db.execute(
                        "INSERT INTO source_events VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (source["id"], source["recorded_at"], source["kind"], source["scope"],
                         source["content"], source["content_sha256"], source["previous_source_event_id"]),
                    )
                self.db.execute(
                    "INSERT INTO memories VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (item["id"], item["created_at"], item["updated_at"], item["scope"],
                     item["body"], json.dumps(item["tags"], ensure_ascii=False),
                     item["review_state"], item["current_source_event_id"]),
                )
                self.db.executemany(
                    "INSERT INTO memory_revisions VALUES (?, ?, ?, ?)",
                    [(item["id"], rev["revision"], rev["changed_at"], rev["previous_source_event_id"])
                     for rev in item["revisions"]],
                )
                self.db.execute(
                    "INSERT INTO memory_fts(memory_id, body, tags) VALUES (?, ?, ?)",
                    (item["id"], item["body"], " ".join(item["tags"])),
                )
            self.db.commit()
        except StoreError:
            self.db.rollback()
            raise
        except sqlite3.Error as exc:
            self.db.rollback()
            raise StoreError("Restore failed without keeping a partial import: {}".format(exc)) from exc
        return len(memories), source_total


def validate_export(payload):
    if not isinstance(payload, dict) or payload.get("format") != EXPORT_FORMAT:
        raise StoreError("Unrecognized ELIA export format.")
    memories = payload.get("memories")
    if not isinstance(memories, list):
        raise StoreError("Export memories field must be a list.")
    seen_memories = set()
    seen_events = set()
    for item in memories:
        if not isinstance(item, dict):
            raise StoreError("Invalid memory record in export.")
        required = {"id", "created_at", "updated_at", "scope", "body", "tags", "review_state",
                    "current_source_event_id", "sources", "revisions"}
        if not required.issubset(item):
            raise StoreError("Export memory is missing required fields.")
        for field in ("id", "current_source_event_id"):
            item[field] = _normalize_id(item[field])
        if item["id"] in seen_memories:
            raise StoreError("Duplicate memory ID in export.")
        seen_memories.add(item["id"])
        if not isinstance(item["tags"], list) or any(not isinstance(tag, str) for tag in item["tags"]):
            raise StoreError("Memory tags must be a list of strings.")
        if not isinstance(item["revisions"], list):
            raise StoreError("Memory revisions must be a list.")
        if not all(isinstance(item[field], str) for field in ("created_at", "updated_at")):
            raise StoreError("Invalid memory timestamps in export.")
        if _normalize_note(item["body"]) != item["body"]:
            raise StoreError("Memory text is not in canonical form.")
        if _normalize_scope(item["scope"]) != item["scope"]:
            raise StoreError("Memory scope is not in canonical form.")
        if _normalize_tags(item["tags"]) != item["tags"]:
            raise StoreError("Memory tags are not in canonical form.")
        if item["review_state"] != "user_note":
            raise StoreError("Unsupported memory review state in export.")
        if not isinstance(item["sources"], list) or not item["sources"]:
            raise StoreError("Every memory must include its source evidence.")
        source_ids = set()
        source_by_id = {}
        for source in item["sources"]:
            if not isinstance(source, dict):
                raise StoreError("Invalid source event in export.")
            if not {"id", "recorded_at", "kind", "scope", "content", "content_sha256",
                    "previous_source_event_id"}.issubset(source):
                raise StoreError("Source event is missing required fields.")
            source["id"] = _normalize_id(source["id"])
            if source["id"] in seen_events or source["id"] in source_ids:
                raise StoreError("Duplicate source event ID in export.")
            seen_events.add(source["id"])
            source_ids.add(source["id"])
            source_by_id[source["id"]] = source
            if source["kind"] not in ("user_note", "user_correction"):
                raise StoreError("Unsupported source event type in export.")
            parent_id = source["previous_source_event_id"]
            if parent_id is not None and (not isinstance(parent_id, str) or not parent_id):
                raise StoreError("Invalid source-event parent identifier in export.")
            if parent_id is not None:
                source["previous_source_event_id"] = _normalize_id(parent_id)
            if not isinstance(source["recorded_at"], str) or not isinstance(source["content"], str):
                raise StoreError("Invalid source event content or timestamp in export.")
            if _normalize_note(source["content"]) != source["content"]:
                raise StoreError("Source text is not in canonical form.")
            if _normalize_scope(source["scope"]) != source["scope"] or source["scope"] != item["scope"]:
                raise StoreError("Source event scope does not match its memory scope.")
            if source["content_sha256"] != _sha256(source["content"]):
                raise StoreError("A source evidence hash in the export does not match its content.")
        if item["current_source_event_id"] not in source_ids:
            raise StoreError("Current memory does not link to included source evidence.")
        current_source = source_by_id[item["current_source_event_id"]]
        if (current_source["content"] != item["body"] or current_source["scope"] != item["scope"]
                or current_source["kind"] != ("user_note" if not item["revisions"] else "user_correction")):
            raise StoreError("Current memory and current source evidence do not match.")
        for expected_revision, revision in enumerate(item["revisions"], 1):
            if not isinstance(revision, dict):
                raise StoreError("Invalid memory revision chain in export.")
            previous_id = revision.get("previous_source_event_id")
            if (type(revision.get("revision")) is not int
                    or revision.get("revision") != expected_revision
                    or not isinstance(revision.get("changed_at"), str)
                    or not isinstance(previous_id, str)):
                raise StoreError("Invalid memory revision chain in export.")
            previous_id = _normalize_id(previous_id)
            if previous_id not in source_ids:
                raise StoreError("Invalid memory revision chain in export.")
            revision["previous_source_event_id"] = previous_id
        chain = []
        event_id = item["current_source_event_id"]
        while event_id is not None:
            if event_id in chain:
                raise StoreError("Source event history contains a cycle.")
            if event_id not in source_by_id:
                raise StoreError("Source event history references missing evidence.")
            chain.append(event_id)
            event_id = source_by_id[event_id]["previous_source_event_id"]
        chain.reverse()
        if (set(chain) != source_ids or [rev["previous_source_event_id"] for rev in item["revisions"]] != chain[:-1]
                or len(chain) != len(item["revisions"]) + 1):
            raise StoreError("Memory correction history is not a complete source chain.")
        if item["created_at"] != source_by_id[chain[0]]["recorded_at"] or item["updated_at"] != current_source["recorded_at"]:
            raise StoreError("Memory timestamps do not match the linked source events.")
        for position, source_id in enumerate(chain):
            source = source_by_id[source_id]
            expected_kind = "user_note" if position == 0 else "user_correction"
            expected_parent = None if position == 0 else chain[position - 1]
            if source["kind"] != expected_kind or source["previous_source_event_id"] != expected_parent:
                raise StoreError("Memory source chain is malformed.")
            if source["scope"] != item["scope"]:
                raise StoreError("Memory source history crosses scope boundaries.")
            if position > 0 and item["revisions"][position - 1]["changed_at"] != source["recorded_at"]:
                raise StoreError("Correction timestamp does not match its source event.")
        if len(item["sources"]) != len(item["revisions"]) + 1:
            raise StoreError("Export source history and revision count do not match.")
    return memories
