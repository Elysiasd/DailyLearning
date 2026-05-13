from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .domain import LearningActionCard, SourceItem


SCHEMA = """
CREATE TABLE IF NOT EXISTS source_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    external_id TEXT NOT NULL UNIQUE,
    source TEXT NOT NULL,
    source_kind TEXT NOT NULL,
    title TEXT NOT NULL,
    authors_json TEXT NOT NULL DEFAULT '[]',
    abstract TEXT NOT NULL DEFAULT '',
    url TEXT NOT NULL,
    code_url TEXT,
    published_at TEXT,
    fetched_at TEXT NOT NULL,
    raw_category TEXT,
    topics_json TEXT NOT NULL DEFAULT '[]',
    metadata_json TEXT NOT NULL DEFAULT '{}',
    relevance_score REAL NOT NULL DEFAULT 0,
    source_weight REAL NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_source_items_source ON source_items(source);
CREATE INDEX IF NOT EXISTS idx_source_items_published ON source_items(published_at);
CREATE INDEX IF NOT EXISTS idx_source_items_category ON source_items(raw_category);

CREATE TABLE IF NOT EXISTS digest_cards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_item_id INTEGER NOT NULL UNIQUE,
    one_liner TEXT NOT NULL,
    beginner_guide TEXT NOT NULL,
    prerequisites_json TEXT NOT NULL DEFAULT '[]',
    why_matters TEXT NOT NULL DEFAULT '',
    worth_reading TEXT NOT NULL DEFAULT '',
    reading_order TEXT NOT NULL DEFAULT '',
    related_links_json TEXT NOT NULL DEFAULT '[]',
    importance_score REAL NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(source_item_id) REFERENCES source_items(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS user_signals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_item_id INTEGER NOT NULL UNIQUE,
    favorite INTEGER NOT NULL DEFAULT 0,
    read INTEGER NOT NULL DEFAULT 0,
    ignored INTEGER NOT NULL DEFAULT 0,
    difficulty_rating INTEGER,
    topic_preference TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(source_item_id) REFERENCES source_items(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS learning_tracks (
    slug TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    level TEXT NOT NULL DEFAULT 'beginner',
    focus_json TEXT NOT NULL DEFAULT '[]',
    position INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS learning_nodes (
    slug TEXT PRIMARY KEY,
    track_slug TEXT NOT NULL,
    title TEXT NOT NULL,
    phase TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL DEFAULT '',
    difficulty INTEGER NOT NULL DEFAULT 1,
    prerequisites_json TEXT NOT NULL DEFAULT '[]',
    outcomes_json TEXT NOT NULL DEFAULT '[]',
    topics_json TEXT NOT NULL DEFAULT '[]',
    position INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(track_slug) REFERENCES learning_tracks(slug) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_learning_nodes_track ON learning_nodes(track_slug);

CREATE TABLE IF NOT EXISTS learning_lessons (
    node_slug TEXT PRIMARY KEY,
    overview TEXT NOT NULL DEFAULT '',
    plain_explanation TEXT NOT NULL DEFAULT '',
    key_terms_json TEXT NOT NULL DEFAULT '[]',
    mental_model TEXT NOT NULL DEFAULT '',
    mini_example TEXT NOT NULL DEFAULT '',
    common_misunderstandings_json TEXT NOT NULL DEFAULT '[]',
    learn_steps_json TEXT NOT NULL DEFAULT '[]',
    practice_prompt TEXT NOT NULL DEFAULT '',
    further_reading_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(node_slug) REFERENCES learning_nodes(slug) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_learning_lessons_node ON learning_lessons(node_slug);

CREATE TABLE IF NOT EXISTS learning_resources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    external_id TEXT NOT NULL UNIQUE,
    node_slug TEXT NOT NULL,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    source TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    language TEXT NOT NULL DEFAULT 'zh',
    difficulty INTEGER NOT NULL DEFAULT 1,
    summary TEXT NOT NULL DEFAULT '',
    topics_json TEXT NOT NULL DEFAULT '[]',
    estimated_minutes INTEGER NOT NULL DEFAULT 0,
    position INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(node_slug) REFERENCES learning_nodes(slug) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_learning_resources_node ON learning_resources(node_slug);
CREATE INDEX IF NOT EXISTS idx_learning_resources_type ON learning_resources(resource_type);

CREATE TABLE IF NOT EXISTS practice_tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    node_slug TEXT NOT NULL,
    title TEXT NOT NULL,
    goal TEXT NOT NULL DEFAULT '',
    steps_json TEXT NOT NULL DEFAULT '[]',
    deliverable TEXT NOT NULL DEFAULT '',
    difficulty INTEGER NOT NULL DEFAULT 1,
    estimated_minutes INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'not_started',
    started_at TEXT,
    completed_at TEXT,
    position INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(node_slug) REFERENCES learning_nodes(slug) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_practice_tasks_node ON practice_tasks(node_slug);

CREATE TABLE IF NOT EXISTS learning_action_cards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_item_id INTEGER NOT NULL UNIQUE,
    node_slug TEXT,
    action_type TEXT NOT NULL DEFAULT 'read',
    headline TEXT NOT NULL,
    why_relevant TEXT NOT NULL DEFAULT '',
    next_action TEXT NOT NULL DEFAULT '',
    difficulty INTEGER NOT NULL DEFAULT 1,
    estimated_minutes INTEGER NOT NULL DEFAULT 30,
    confidence REAL NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'ready',
    generated_by TEXT NOT NULL DEFAULT 'rules',
    quality_label TEXT NOT NULL DEFAULT '待判断',
    recommended_action TEXT NOT NULL DEFAULT '阅读',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(source_item_id) REFERENCES source_items(id) ON DELETE CASCADE,
    FOREIGN KEY(node_slug) REFERENCES learning_nodes(slug) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_learning_action_cards_node ON learning_action_cards(node_slug);

CREATE TABLE IF NOT EXISTS user_progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    node_slug TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'not_started',
    mastery_score REAL NOT NULL DEFAULT 0,
    notes TEXT NOT NULL DEFAULT '',
    last_opened_at TEXT,
    completed_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(node_slug) REFERENCES learning_nodes(slug) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_user_progress_status ON user_progress(status);
"""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _loads(value: str | None, default: Any) -> Any:
    if not value:
        return default
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return default


def _pending_digest(item: SourceItem) -> dict[str, Any]:
    importance = max(1.0, min(10.0, round(item.relevance_score + item.source_weight / 20, 1)))
    excerpt = item.abstract[:280].strip()
    return {
        "one_liner": f"待生成导读: {item.title}",
        "beginner_guide": excerpt or "原始摘要为空，等待后续补充导读。",
        "prerequisites": item.topics[:3] or ["AI 基础概念"],
        "why_matters": "这是一条社区动态，适合先判断是否和当前学习目标相关。",
        "worth_reading": "待 LLM 导读生成后判断；当前可先查看原帖。",
        "reading_order": "先看标题和原帖首段，再决定是否收藏到学习队列。",
        "related_links": [{"label": "原帖", "url": item.url}],
        "importance_score": importance,
        "status": "pending",
    }


class RadarRepository:
    def __init__(self, database_path: Path):
        self.database_path = database_path

    def connect(self) -> sqlite3.Connection:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.database_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def initialize(self) -> None:
        with closing(self.connect()) as conn:
            with conn:
                conn.executescript(SCHEMA)
                self._migrate_existing_schema(conn)

    def _migrate_existing_schema(self, conn: sqlite3.Connection) -> None:
        self._ensure_column(conn, "practice_tasks", "status", "TEXT NOT NULL DEFAULT 'not_started'")
        self._ensure_column(conn, "practice_tasks", "started_at", "TEXT")
        self._ensure_column(conn, "practice_tasks", "completed_at", "TEXT")
        self._ensure_column(conn, "learning_action_cards", "quality_label", "TEXT NOT NULL DEFAULT '待判断'")
        self._ensure_column(conn, "learning_action_cards", "recommended_action", "TEXT NOT NULL DEFAULT '阅读'")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_practice_tasks_status ON practice_tasks(status)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_learning_action_cards_quality ON learning_action_cards(quality_label)")
        now = utc_now()
        conn.execute(
            """
            UPDATE learning_action_cards
            SET recommended_action = CASE
                    WHEN recommended_action = '学习' THEN '收藏'
                    WHEN recommended_action = '尝试' THEN '转任务'
                    WHEN quality_label = '待判断' AND recommended_action = '阅读' THEN '重新归类'
                    ELSE recommended_action
                END,
                updated_at = ?
            WHERE recommended_action IN ('学习', '尝试')
               OR (quality_label = '待判断' AND recommended_action = '阅读')
            """,
            (now,),
        )
        conn.execute(
            """
            UPDATE user_progress
            SET status = 'done',
                completed_at = COALESCE(completed_at, ?),
                updated_at = ?
            WHERE COALESCE(mastery_score, 0) >= 1
              AND status != 'done'
            """,
            (now, now),
        )

    def _ensure_column(
        self,
        conn: sqlite3.Connection,
        table: str,
        column: str,
        definition: str,
    ) -> None:
        columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        if column not in columns:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")

    def upsert_source_items(self, items: list[SourceItem]) -> list[int]:
        saved_ids: list[int] = []
        now = utc_now()
        with closing(self.connect()) as conn:
            with conn:
                for item in items:
                    conn.execute(
                        """
                        INSERT INTO source_items (
                            external_id, source, source_kind, title, authors_json, abstract,
                            url, code_url, published_at, fetched_at, raw_category, topics_json,
                            metadata_json, relevance_score, source_weight, created_at, updated_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(external_id) DO UPDATE SET
                            source=excluded.source,
                            source_kind=excluded.source_kind,
                            title=excluded.title,
                            authors_json=excluded.authors_json,
                            abstract=excluded.abstract,
                            url=excluded.url,
                            code_url=excluded.code_url,
                            published_at=excluded.published_at,
                            fetched_at=excluded.fetched_at,
                            raw_category=excluded.raw_category,
                            topics_json=excluded.topics_json,
                            metadata_json=excluded.metadata_json,
                            relevance_score=excluded.relevance_score,
                            source_weight=excluded.source_weight,
                            updated_at=excluded.updated_at
                        """,
                        (
                            item.external_id,
                            item.source,
                            item.source_kind,
                            item.title,
                            _json(item.authors),
                            item.abstract,
                            item.url,
                            item.code_url,
                            item.published_at,
                            item.fetched_at,
                            item.raw_category,
                            _json(item.topics),
                            _json(item.metadata),
                            item.relevance_score,
                            item.source_weight,
                            now,
                            now,
                        ),
                    )
                    row = conn.execute(
                        "SELECT id FROM source_items WHERE external_id = ?",
                        (item.external_id,),
                    ).fetchone()
                    source_item_id = int(row["id"])
                    self._ensure_pending_digest(conn, source_item_id, item, now)
                    saved_ids.append(source_item_id)
        return saved_ids

    def _ensure_pending_digest(
        self,
        conn: sqlite3.Connection,
        source_item_id: int,
        item: SourceItem,
        now: str,
    ) -> None:
        digest = _pending_digest(item)
        conn.execute(
            """
            INSERT INTO digest_cards (
                source_item_id, one_liner, beginner_guide, prerequisites_json,
                why_matters, worth_reading, reading_order, related_links_json,
                importance_score, status, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(source_item_id) DO UPDATE SET
                importance_score=excluded.importance_score,
                one_liner=CASE WHEN digest_cards.status = 'pending' THEN excluded.one_liner ELSE digest_cards.one_liner END,
                beginner_guide=CASE WHEN digest_cards.status = 'pending' THEN excluded.beginner_guide ELSE digest_cards.beginner_guide END,
                prerequisites_json=CASE WHEN digest_cards.status = 'pending' THEN excluded.prerequisites_json ELSE digest_cards.prerequisites_json END,
                why_matters=CASE WHEN digest_cards.status = 'pending' THEN excluded.why_matters ELSE digest_cards.why_matters END,
                worth_reading=CASE WHEN digest_cards.status = 'pending' THEN excluded.worth_reading ELSE digest_cards.worth_reading END,
                reading_order=CASE WHEN digest_cards.status = 'pending' THEN excluded.reading_order ELSE digest_cards.reading_order END,
                related_links_json=CASE WHEN digest_cards.status = 'pending' THEN excluded.related_links_json ELSE digest_cards.related_links_json END,
                updated_at=excluded.updated_at
            """,
            (
                source_item_id,
                digest["one_liner"],
                digest["beginner_guide"],
                _json(digest["prerequisites"]),
                digest["why_matters"],
                digest["worth_reading"],
                digest["reading_order"],
                _json(digest["related_links"]),
                digest["importance_score"],
                digest["status"],
                now,
                now,
            ),
        )

    def upsert_digest_card(
        self,
        source_item_id: int,
        digest: dict[str, Any],
        *,
        status: str = "ready",
    ) -> None:
        now = utc_now()
        with closing(self.connect()) as conn:
            with conn:
                conn.execute(
                    """
                    INSERT INTO digest_cards (
                        source_item_id, one_liner, beginner_guide, prerequisites_json,
                        why_matters, worth_reading, reading_order, related_links_json,
                        importance_score, status, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(source_item_id) DO UPDATE SET
                        one_liner=excluded.one_liner,
                        beginner_guide=excluded.beginner_guide,
                        prerequisites_json=excluded.prerequisites_json,
                        why_matters=excluded.why_matters,
                        worth_reading=excluded.worth_reading,
                        reading_order=excluded.reading_order,
                        related_links_json=excluded.related_links_json,
                        importance_score=excluded.importance_score,
                        status=excluded.status,
                        updated_at=excluded.updated_at
                    """,
                    (
                        source_item_id,
                        digest.get("one_liner", ""),
                        digest.get("beginner_guide", ""),
                        _json(digest.get("prerequisites", [])),
                        digest.get("why_matters", ""),
                        digest.get("worth_reading", ""),
                        digest.get("reading_order", ""),
                        _json(digest.get("related_links", [])),
                        digest.get("importance_score", 0),
                        status,
                        now,
                        now,
                    ),
                )

    def seed_learning_content(self, seed: dict[str, Any]) -> dict[str, int]:
        now = utc_now()
        track_count = 0
        node_count = 0
        lesson_count = 0
        resource_count = 0
        task_count = 0
        with closing(self.connect()) as conn:
            with conn:
                for track in seed.get("tracks", []):
                    conn.execute(
                        """
                        INSERT INTO learning_tracks (
                            slug, title, description, level, focus_json, position, created_at, updated_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(slug) DO UPDATE SET
                            title=excluded.title,
                            description=excluded.description,
                            level=excluded.level,
                            focus_json=excluded.focus_json,
                            position=excluded.position,
                            updated_at=excluded.updated_at
                        """,
                        (
                            track["slug"],
                            track["title"],
                            track.get("description", ""),
                            track.get("level", "beginner"),
                            _json(track.get("focus", [])),
                            int(track.get("position", 0)),
                            now,
                            now,
                        ),
                    )
                    track_count += 1
                    for node in track.get("nodes", []):
                        conn.execute(
                            """
                            INSERT INTO learning_nodes (
                                slug, track_slug, title, phase, summary, difficulty,
                                prerequisites_json, outcomes_json, topics_json,
                                position, created_at, updated_at
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            ON CONFLICT(slug) DO UPDATE SET
                                track_slug=excluded.track_slug,
                                title=excluded.title,
                                phase=excluded.phase,
                                summary=excluded.summary,
                                difficulty=excluded.difficulty,
                                prerequisites_json=excluded.prerequisites_json,
                                outcomes_json=excluded.outcomes_json,
                                topics_json=excluded.topics_json,
                                position=excluded.position,
                                updated_at=excluded.updated_at
                            """,
                            (
                                node["slug"],
                                track["slug"],
                                node["title"],
                                node.get("phase", ""),
                                node.get("summary", ""),
                                int(node.get("difficulty", 1)),
                                _json(node.get("prerequisites", [])),
                                _json(node.get("outcomes", [])),
                                _json(node.get("topics", [])),
                                int(node.get("position", 0)),
                                now,
                                now,
                            ),
                        )
                        node_count += 1

                for lesson in seed.get("lessons", []):
                    conn.execute(
                        """
                        INSERT INTO learning_lessons (
                            node_slug, overview, plain_explanation, key_terms_json,
                            mental_model, mini_example, common_misunderstandings_json,
                            learn_steps_json, practice_prompt, further_reading_json,
                            created_at, updated_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(node_slug) DO UPDATE SET
                            overview=excluded.overview,
                            plain_explanation=excluded.plain_explanation,
                            key_terms_json=excluded.key_terms_json,
                            mental_model=excluded.mental_model,
                            mini_example=excluded.mini_example,
                            common_misunderstandings_json=excluded.common_misunderstandings_json,
                            learn_steps_json=excluded.learn_steps_json,
                            practice_prompt=excluded.practice_prompt,
                            further_reading_json=excluded.further_reading_json,
                            updated_at=excluded.updated_at
                        """,
                        (
                            lesson["node_slug"],
                            lesson.get("overview", ""),
                            lesson.get("plain_explanation", ""),
                            _json(lesson.get("key_terms", [])),
                            lesson.get("mental_model", ""),
                            lesson.get("mini_example", ""),
                            _json(lesson.get("common_misunderstandings", [])),
                            _json(lesson.get("learn_steps", [])),
                            lesson.get("practice_prompt", ""),
                            _json(lesson.get("further_reading", [])),
                            now,
                            now,
                        ),
                    )
                    lesson_count += 1

                for resource in seed.get("resources", []):
                    conn.execute(
                        """
                        INSERT INTO learning_resources (
                            external_id, node_slug, title, url, source, resource_type,
                            language, difficulty, summary, topics_json, estimated_minutes,
                            position, created_at, updated_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(external_id) DO UPDATE SET
                            node_slug=excluded.node_slug,
                            title=excluded.title,
                            url=excluded.url,
                            source=excluded.source,
                            resource_type=excluded.resource_type,
                            language=excluded.language,
                            difficulty=excluded.difficulty,
                            summary=excluded.summary,
                            topics_json=excluded.topics_json,
                            estimated_minutes=excluded.estimated_minutes,
                            position=excluded.position,
                            updated_at=excluded.updated_at
                        """,
                        (
                            resource["external_id"],
                            resource["node_slug"],
                            resource["title"],
                            resource["url"],
                            resource.get("source", ""),
                            resource.get("resource_type", "article"),
                            resource.get("language", "zh"),
                            int(resource.get("difficulty", 1)),
                            resource.get("summary", ""),
                            _json(resource.get("topics", [])),
                            int(resource.get("estimated_minutes", 0)),
                            int(resource.get("position", 0)),
                            now,
                            now,
                        ),
                    )
                    resource_count += 1

                for task in seed.get("tasks", []):
                    existing = conn.execute(
                        "SELECT id FROM practice_tasks WHERE node_slug = ? AND title = ?",
                        (task["node_slug"], task["title"]),
                    ).fetchone()
                    if existing:
                        conn.execute(
                            """
                            UPDATE practice_tasks SET
                                goal = ?,
                                steps_json = ?,
                                deliverable = ?,
                                difficulty = ?,
                                estimated_minutes = ?,
                                position = ?,
                                updated_at = ?
                            WHERE id = ?
                            """,
                            (
                                task.get("goal", ""),
                                _json(task.get("steps", [])),
                                task.get("deliverable", ""),
                                int(task.get("difficulty", 1)),
                                int(task.get("estimated_minutes", 0)),
                                int(task.get("position", 0)),
                                now,
                                int(existing["id"]),
                            ),
                        )
                    else:
                        conn.execute(
                            """
                            INSERT INTO practice_tasks (
                                node_slug, title, goal, steps_json, deliverable,
                                difficulty, estimated_minutes, position, created_at, updated_at
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                task["node_slug"],
                                task["title"],
                                task.get("goal", ""),
                                _json(task.get("steps", [])),
                                task.get("deliverable", ""),
                                int(task.get("difficulty", 1)),
                                int(task.get("estimated_minutes", 0)),
                                int(task.get("position", 0)),
                                now,
                                now,
                            ),
                        )
                    task_count += 1

        return {
            "tracks": track_count,
            "nodes": node_count,
            "lessons": lesson_count,
            "resources": resource_count,
            "tasks": task_count,
        }

    def list_tracks(self) -> list[dict[str, Any]]:
        with closing(self.connect()) as conn:
            rows = conn.execute(
                """
                SELECT
                    lt.slug,
                    lt.title,
                    lt.description,
                    lt.level,
                    lt.focus_json,
                    lt.position,
                    COUNT(DISTINCT ln.slug) AS node_count,
                    COUNT(DISTINCT CASE WHEN up.status = 'done' THEN ln.slug END) AS done_count,
                    COUNT(DISTINCT lr.id) AS resource_count,
                    COUNT(DISTINCT pt.id) AS task_count
                FROM learning_tracks lt
                LEFT JOIN learning_nodes ln ON ln.track_slug = lt.slug
                LEFT JOIN user_progress up ON up.node_slug = ln.slug
                LEFT JOIN learning_resources lr ON lr.node_slug = ln.slug
                LEFT JOIN practice_tasks pt ON pt.node_slug = ln.slug
                GROUP BY lt.slug
                ORDER BY lt.position, lt.slug
                """
            ).fetchall()
        return [self._row_to_track(row) for row in rows]

    def get_track_detail(self, slug: str) -> dict[str, Any] | None:
        with closing(self.connect()) as conn:
            track = conn.execute(
                "SELECT * FROM learning_tracks WHERE slug = ?",
                (slug,),
            ).fetchone()
            if not track:
                return None
            node_rows = conn.execute(
                """
                SELECT
                    ln.*,
                    COALESCE(up.status, 'not_started') AS progress_status,
                    COALESCE(up.mastery_score, 0) AS mastery_score,
                    COALESCE(up.notes, '') AS progress_notes
                FROM learning_nodes ln
                LEFT JOIN user_progress up ON up.node_slug = ln.slug
                WHERE ln.track_slug = ?
                ORDER BY ln.position, ln.slug
                """,
                (slug,),
            ).fetchall()
            resources = conn.execute(
                """
                SELECT lr.*
                FROM learning_resources lr
                INNER JOIN learning_nodes ln ON ln.slug = lr.node_slug
                WHERE ln.track_slug = ?
                ORDER BY lr.position, lr.title
                """,
                (slug,),
            ).fetchall()
            tasks = conn.execute(
                """
                SELECT pt.*
                FROM practice_tasks pt
                INNER JOIN learning_nodes ln ON ln.slug = pt.node_slug
                WHERE ln.track_slug = ?
                ORDER BY pt.position, pt.title
                """,
                (slug,),
            ).fetchall()

        detail = self._row_to_track(track)
        detail["nodes"] = [self._row_to_node(row) for row in node_rows]
        detail["resources"] = [self._row_to_resource(row) for row in resources]
        detail["tasks"] = [self._row_to_task(row) for row in tasks]
        return detail

    def list_lessons(
        self,
        *,
        query: str | None = None,
        track_slug: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        where: list[str] = []
        params: list[Any] = []
        if query:
            like = f"%{query}%"
            where.append(
                "("
                "ln.title LIKE ? OR lt.title LIKE ? OR ll.overview LIKE ? OR ll.plain_explanation LIKE ? "
                "OR ll.key_terms_json LIKE ? OR ll.mini_example LIKE ? OR ll.practice_prompt LIKE ?"
                ")"
            )
            params.extend([like, like, like, like, like, like, like])
        if track_slug:
            where.append("lt.slug = ?")
            params.append(track_slug)
        sql_where = f"WHERE {' AND '.join(where)}" if where else ""
        params.append(limit)
        with closing(self.connect()) as conn:
            rows = conn.execute(
                f"""
                SELECT
                    ll.*,
                    ln.slug AS node_slug,
                    ln.title AS node_title,
                    ln.phase AS node_phase,
                    ln.difficulty AS node_difficulty,
                    ln.position AS node_position,
                    lt.slug AS track_slug,
                    lt.title AS track_title,
                    lt.description AS track_description,
                    lt.level AS track_level
                FROM learning_lessons ll
                INNER JOIN learning_nodes ln ON ln.slug = ll.node_slug
                INNER JOIN learning_tracks lt ON lt.slug = ln.track_slug
                {sql_where}
                ORDER BY lt.position, ln.position, ln.slug
                LIMIT ?
                """,
                params,
            ).fetchall()
        return [self._row_to_lesson(row) for row in rows]

    def get_lesson(self, node_slug: str) -> dict[str, Any] | None:
        with closing(self.connect()) as conn:
            row = conn.execute(
                """
                SELECT
                    ll.*,
                    ln.slug AS node_slug,
                    ln.title AS node_title,
                    ln.phase AS node_phase,
                    ln.summary AS node_summary,
                    ln.difficulty AS node_difficulty,
                    ln.position AS node_position,
                    lt.slug AS track_slug,
                    lt.title AS track_title,
                    lt.description AS track_description,
                    lt.level AS track_level
                FROM learning_lessons ll
                INNER JOIN learning_nodes ln ON ln.slug = ll.node_slug
                INNER JOIN learning_tracks lt ON lt.slug = ln.track_slug
                WHERE ll.node_slug = ?
                LIMIT 1
                """,
                (node_slug,),
            ).fetchone()
        return self._row_to_lesson(row) if row else None

    def list_resources(
        self,
        *,
        query: str | None = None,
        track_slug: str | None = None,
        node_slug: str | None = None,
        resource_type: str | None = None,
        difficulty: int | None = None,
        max_minutes: int | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        where: list[str] = []
        params: list[Any] = []
        if query:
            like = f"%{query}%"
            where.append("(lr.title LIKE ? OR lr.summary LIKE ? OR lr.source LIKE ? OR lr.topics_json LIKE ?)")
            params.extend([like, like, like, like])
        if node_slug:
            where.append("lr.node_slug = ?")
            params.append(node_slug)
        if track_slug:
            where.append("lt.slug = ?")
            params.append(track_slug)
        if resource_type:
            where.append("lr.resource_type = ?")
            params.append(resource_type)
        if difficulty:
            where.append("lr.difficulty <= ?")
            params.append(int(difficulty))
        if max_minutes:
            where.append("(lr.estimated_minutes = 0 OR lr.estimated_minutes <= ?)")
            params.append(int(max_minutes))
        sql_where = f"WHERE {' AND '.join(where)}" if where else ""
        params.append(limit)
        with closing(self.connect()) as conn:
            rows = conn.execute(
                f"""
                SELECT
                    lr.*,
                    ln.title AS node_title,
                    lt.slug AS track_slug,
                    lt.title AS track_title
                FROM learning_resources lr
                LEFT JOIN learning_nodes ln ON ln.slug = lr.node_slug
                LEFT JOIN learning_tracks lt ON lt.slug = ln.track_slug
                {sql_where}
                ORDER BY lr.difficulty, lr.position, lr.title
                LIMIT ?
                """,
                params,
            ).fetchall()
        return [self._row_to_resource(row) for row in rows]

    def list_tasks(
        self,
        *,
        node_slug: str | None = None,
        track_slug: str | None = None,
        status: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        where: list[str] = []
        params: list[Any] = []
        if node_slug:
            where.append("pt.node_slug = ?")
            params.append(node_slug)
        if track_slug:
            where.append("lt.slug = ?")
            params.append(track_slug)
        if status:
            where.append("pt.status = ?")
            params.append(status)
        sql_where = f"WHERE {' AND '.join(where)}" if where else ""
        params.append(limit)
        with closing(self.connect()) as conn:
            rows = conn.execute(
                f"""
                SELECT
                    pt.*,
                    ln.title AS node_title,
                    lt.slug AS track_slug,
                    lt.title AS track_title,
                    COALESCE(up.status, 'not_started') AS progress_status
                FROM practice_tasks pt
                LEFT JOIN learning_nodes ln ON ln.slug = pt.node_slug
                LEFT JOIN learning_tracks lt ON lt.slug = ln.track_slug
                LEFT JOIN user_progress up ON up.node_slug = pt.node_slug
                {sql_where}
                ORDER BY
                    CASE pt.status
                        WHEN 'active' THEN 0
                        WHEN 'not_started' THEN 1
                        WHEN 'done' THEN 2
                        ELSE 3
                    END,
                    pt.position, pt.difficulty, pt.title
                LIMIT ?
                """,
                params,
        ).fetchall()
        return [self._row_to_task(row) for row in rows]

    def list_lesson_resources(self, node_slug: str, *, limit: int = 6) -> list[dict[str, Any]]:
        return self.list_resources(node_slug=node_slug, limit=limit)

    def list_lesson_tasks(self, node_slug: str, *, limit: int = 6) -> list[dict[str, Any]]:
        return self.list_tasks(node_slug=node_slug, limit=limit)

    def update_progress(self, node_slug: str, patch: dict[str, Any]) -> dict[str, Any] | None:
        with closing(self.connect()) as conn:
            exists = conn.execute(
                "SELECT slug FROM learning_nodes WHERE slug = ?",
                (node_slug,),
            ).fetchone()
        if not exists:
            return None

        now = utc_now()
        status = patch.get("status")
        mastery_score = patch.get("mastery_score")
        notes = patch.get("notes")
        if status == "done" and mastery_score is None:
            mastery_score = 1
        if status in {"not_started", "active", "blocked"} and mastery_score is not None and float(mastery_score) >= 1:
            mastery_score = 0.8 if status == "active" else 0
        completed_at = now if status == "done" else None
        with closing(self.connect()) as conn:
            with conn:
                conn.execute(
                    """
                    INSERT INTO user_progress (
                        node_slug, status, mastery_score, notes, last_opened_at,
                        completed_at, created_at, updated_at
                    )
                    VALUES (?, 'not_started', 0, '', ?, NULL, ?, ?)
                    ON CONFLICT(node_slug) DO NOTHING
                    """,
                    (node_slug, now, now, now),
                )
                current = conn.execute(
                    "SELECT mastery_score FROM user_progress WHERE node_slug = ?",
                    (node_slug,),
                ).fetchone()
                if status in {"not_started", "active", "blocked"} and mastery_score is None:
                    current_mastery = float(current["mastery_score"] if current else 0)
                    if current_mastery >= 1:
                        mastery_score = 0.8 if status in {"active", "blocked"} else 0
                    elif status == "active" and current_mastery <= 0:
                        mastery_score = 0.25
                    elif status == "not_started":
                        mastery_score = 0
                assignments = ["last_opened_at = ?", "updated_at = ?"]
                values: list[Any] = [now, now]
                if status is not None:
                    assignments.append("status = ?")
                    values.append(status)
                    assignments.append("completed_at = ?")
                    values.append(completed_at)
                if mastery_score is not None:
                    assignments.append("mastery_score = ?")
                    values.append(float(mastery_score))
                if notes is not None:
                    assignments.append("notes = ?")
                    values.append(str(notes))
                values.append(node_slug)
                conn.execute(
                    f"UPDATE user_progress SET {', '.join(assignments)} WHERE node_slug = ?",
                    values,
                )
                row = conn.execute(
                    "SELECT * FROM user_progress WHERE node_slug = ?",
                    (node_slug,),
                ).fetchone()
        return self._row_to_progress(row) if row else None

    def update_task_status(self, task_id: int, status: str) -> dict[str, Any] | None:
        if status not in {"not_started", "active", "done", "skipped"}:
            return None
        now = utc_now()
        with closing(self.connect()) as conn:
            with conn:
                task = conn.execute(
                    "SELECT id, node_slug FROM practice_tasks WHERE id = ?",
                    (task_id,),
                ).fetchone()
                if not task:
                    return None
                started_at = now if status == "active" else None
                completed_at = now if status in {"done", "skipped"} else None
                conn.execute(
                    """
                    UPDATE practice_tasks
                    SET
                        status = ?,
                        started_at = CASE WHEN ? IS NOT NULL THEN ? ELSE started_at END,
                        completed_at = ?,
                        updated_at = ?
                    WHERE id = ?
                    """,
                    (status, started_at, started_at, completed_at, now, task_id),
                )
                if status == "active":
                    self._upsert_progress_in_connection(
                        conn,
                        task["node_slug"],
                        {"status": "active", "mastery_score": 0.3},
                        now,
                    )
                elif status == "done":
                    remaining = conn.execute(
                        """
                        SELECT COUNT(*) AS c
                        FROM practice_tasks
                        WHERE node_slug = ? AND status NOT IN ('done', 'skipped')
                        """,
                        (task["node_slug"],),
                    ).fetchone()["c"]
                    self._upsert_progress_in_connection(
                        conn,
                        task["node_slug"],
                        {
                            "status": "done" if remaining == 0 else "active",
                            "mastery_score": 1 if remaining == 0 else 0.75,
                        },
                        now,
                    )
                row = self._task_row_by_id(conn, task_id)
        return self._row_to_task(row) if row else None

    def _upsert_progress_in_connection(
        self,
        conn: sqlite3.Connection,
        node_slug: str,
        patch: dict[str, Any],
        now: str,
    ) -> None:
        status = patch.get("status")
        mastery_score = patch.get("mastery_score")
        conn.execute(
            """
            INSERT INTO user_progress (
                node_slug, status, mastery_score, notes, last_opened_at,
                completed_at, created_at, updated_at
            )
            VALUES (?, 'not_started', 0, '', ?, NULL, ?, ?)
            ON CONFLICT(node_slug) DO NOTHING
            """,
            (node_slug, now, now, now),
        )
        assignments = ["last_opened_at = ?", "updated_at = ?"]
        values: list[Any] = [now, now]
        if status is not None:
            assignments.append("status = ?")
            values.append(status)
            assignments.append("completed_at = ?")
            values.append(now if status == "done" else None)
        if mastery_score is not None:
            assignments.append("mastery_score = ?")
            values.append(float(mastery_score))
        values.append(node_slug)
        conn.execute(
            f"UPDATE user_progress SET {', '.join(assignments)} WHERE node_slug = ?",
            values,
        )

    def _task_row_by_id(self, conn: sqlite3.Connection, task_id: int) -> sqlite3.Row | None:
        return conn.execute(
            """
            SELECT
                pt.*,
                ln.title AS node_title,
                lt.slug AS track_slug,
                lt.title AS track_title,
                COALESCE(up.status, 'not_started') AS progress_status
            FROM practice_tasks pt
            LEFT JOIN learning_nodes ln ON ln.slug = pt.node_slug
            LEFT JOIN learning_tracks lt ON lt.slug = ln.track_slug
            LEFT JOIN user_progress up ON up.node_slug = pt.node_slug
            WHERE pt.id = ?
            LIMIT 1
            """,
            (task_id,),
        ).fetchone()

    def upsert_learning_action_card(self, card: LearningActionCard) -> None:
        now = utc_now()
        with closing(self.connect()) as conn:
            with conn:
                conn.execute(
                    """
                    INSERT INTO learning_action_cards (
                        source_item_id, node_slug, action_type, headline, why_relevant,
                        next_action, difficulty, estimated_minutes, confidence, status,
                        generated_by, quality_label, recommended_action, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(source_item_id) DO UPDATE SET
                        node_slug=excluded.node_slug,
                        action_type=excluded.action_type,
                        headline=excluded.headline,
                        why_relevant=excluded.why_relevant,
                        next_action=excluded.next_action,
                        difficulty=excluded.difficulty,
                        estimated_minutes=excluded.estimated_minutes,
                        confidence=excluded.confidence,
                        status=excluded.status,
                        generated_by=excluded.generated_by,
                        quality_label=excluded.quality_label,
                        recommended_action=excluded.recommended_action,
                        updated_at=excluded.updated_at
                    """,
                    (
                        card.source_item_id,
                        card.node_slug,
                        card.action_type,
                        card.headline,
                        card.why_relevant,
                        card.next_action,
                        card.difficulty,
                        card.estimated_minutes,
                        card.confidence,
                        card.status,
                        card.generated_by,
                        card.quality_label,
                        card.recommended_action,
                        now,
                        now,
                    ),
                )

    def list_nodes_for_mapping(self) -> list[dict[str, Any]]:
        with closing(self.connect()) as conn:
            rows = conn.execute(
                """
                SELECT
                    ln.*,
                    lt.title AS track_title,
                    lt.slug AS track_slug
                FROM learning_nodes ln
                INNER JOIN learning_tracks lt ON lt.slug = ln.track_slug
                ORDER BY lt.position, ln.position
                """
            ).fetchall()
        return [self._row_to_node(row) for row in rows]

    def list_unclassified_source_items(
        self,
        *,
        limit: int = 50,
        source: str | None = None,
        source_kind: str | None = None,
    ) -> list[tuple[int, SourceItem]]:
        where = [
            """(
                lac.id IS NULL
                OR (
                    COALESCE(lac.quality_label, '待判断') = '待判断'
                    AND COALESCE(lac.recommended_action, '阅读') = '阅读'
                    AND COALESCE(lac.status, 'ready') = 'ready'
                    AND COALESCE(lac.why_relevant, '') NOT LIKE '规则无法确定价值%'
                )
            )""",
            "COALESCE(us.ignored, 0) = 0",
        ]
        params: list[Any] = []
        if source:
            where.append("si.source = ?")
            params.append(source)
        if source_kind:
            where.append("si.source_kind = ?")
            params.append(source_kind)
        params.append(limit)
        with closing(self.connect()) as conn:
            rows = conn.execute(
                f"""
                SELECT
                    si.id,
                    si.external_id,
                    si.source,
                    si.source_kind,
                    si.title,
                    si.authors_json,
                    si.abstract,
                    si.url,
                    si.code_url,
                    si.published_at,
                    si.fetched_at,
                    si.raw_category,
                    si.topics_json,
                    si.metadata_json,
                    si.relevance_score,
                    si.source_weight
                FROM source_items si
                LEFT JOIN learning_action_cards lac ON lac.source_item_id = si.id
                LEFT JOIN user_signals us ON us.source_item_id = si.id
                WHERE {" AND ".join(where)}
                ORDER BY si.source_weight DESC, si.relevance_score DESC, si.published_at DESC
                LIMIT ?
                """,
                params,
            ).fetchall()
        return [(int(row["id"]), self._row_to_source_item(row)) for row in rows]

    def list_inbox(
        self,
        *,
        limit: int = 50,
        query: str | None = None,
        node_slug: str | None = None,
        topic: str | None = None,
        quality: str | None = None,
        favorite: bool | None = None,
        read: bool | None = None,
        only_pending: bool = False,
        include_noise: bool = False,
    ) -> list[dict[str, Any]]:
        where = ["COALESCE(us.ignored, 0) = 0"]
        params: list[Any] = []
        if query:
            like = f"%{query}%"
            where.append("(si.title LIKE ? OR si.abstract LIKE ? OR lac.headline LIKE ? OR lac.why_relevant LIKE ?)")
            params.extend([like, like, like, like])
        if node_slug:
            where.append("lac.node_slug = ?")
            params.append(node_slug)
        if topic:
            where.append("si.topics_json LIKE ?")
            params.append(f"%{topic}%")
        if quality:
            where.append("COALESCE(lac.quality_label, '待判断') = ?")
            params.append(quality)
        elif not include_noise:
            where.append("COALESCE(lac.quality_label, '待判断') IN ('高价值学习线索', '待判断')")
        if favorite is not None:
            where.append("COALESCE(us.favorite, 0) = ?")
            params.append(1 if favorite else 0)
        if read is not None:
            where.append("COALESCE(us.read, 0) = ?")
            params.append(1 if read else 0)
        if only_pending:
            where.append("COALESCE(lac.status, 'pending') = 'pending'")
        params.append(limit)
        with closing(self.connect()) as conn:
            rows = conn.execute(
                f"""
                SELECT
                    si.id,
                    si.external_id,
                    si.source,
                    si.source_kind,
                    si.title,
                    si.abstract,
                    si.url,
                    si.published_at,
                    si.raw_category,
                    si.topics_json,
                    si.relevance_score,
                    si.source_weight,
                    lac.node_slug,
                    lac.action_type,
                    lac.headline,
                    lac.why_relevant,
                    lac.next_action,
                    lac.difficulty,
                    lac.estimated_minutes,
                    lac.confidence,
                    lac.status,
                    lac.generated_by,
                    lac.quality_label,
                    lac.recommended_action,
                    ln.title AS node_title,
                    lt.slug AS track_slug,
                    lt.title AS track_title,
                    COALESCE(us.favorite, 0) AS favorite,
                    COALESCE(us.read, 0) AS read,
                    COALESCE(us.ignored, 0) AS ignored
                FROM source_items si
                LEFT JOIN learning_action_cards lac ON lac.source_item_id = si.id
                LEFT JOIN learning_nodes ln ON ln.slug = lac.node_slug
                LEFT JOIN learning_tracks lt ON lt.slug = ln.track_slug
                LEFT JOIN user_signals us ON us.source_item_id = si.id
                WHERE {" AND ".join(where)}
                ORDER BY
                    CASE si.source_kind
                        WHEN 'paper' THEN 30
                        WHEN 'model' THEN 25
                        WHEN 'code' THEN 22
                        WHEN 'playbook' THEN 24
                        WHEN 'community' THEN 12
                        ELSE 8
                    END
                    + CASE COALESCE(lac.quality_label, '待判断')
                        WHEN '高价值学习线索' THEN 22
                        WHEN '工具动态' THEN 14
                        WHEN '待判断' THEN 4
                        ELSE -30
                    END
                    + si.relevance_score * 6 + COALESCE(lac.confidence, 0) * 10 DESC,
                    si.published_at DESC,
                    si.id DESC
                LIMIT ?
                """,
                params,
        ).fetchall()
        return [self._row_to_inbox_item(row) for row in rows]

    def get_inbox_item(self, source_item_id: int) -> dict[str, Any] | None:
        with closing(self.connect()) as conn:
            row = conn.execute(
                """
                SELECT
                    si.id,
                    si.external_id,
                    si.source,
                    si.source_kind,
                    si.title,
                    si.abstract,
                    si.url,
                    si.published_at,
                    si.raw_category,
                    si.topics_json,
                    si.relevance_score,
                    si.source_weight,
                    lac.node_slug,
                    lac.action_type,
                    lac.headline,
                    lac.why_relevant,
                    lac.next_action,
                    lac.difficulty,
                    lac.estimated_minutes,
                    lac.confidence,
                    lac.status,
                    lac.generated_by,
                    lac.quality_label,
                    lac.recommended_action,
                    ln.title AS node_title,
                    lt.slug AS track_slug,
                    lt.title AS track_title,
                    COALESCE(us.favorite, 0) AS favorite,
                    COALESCE(us.read, 0) AS read,
                    COALESCE(us.ignored, 0) AS ignored
                FROM source_items si
                LEFT JOIN learning_action_cards lac ON lac.source_item_id = si.id
                LEFT JOIN learning_nodes ln ON ln.slug = lac.node_slug
                LEFT JOIN learning_tracks lt ON lt.slug = ln.track_slug
                LEFT JOIN user_signals us ON us.source_item_id = si.id
                WHERE si.id = ?
                LIMIT 1
                """,
                (source_item_id,),
            ).fetchone()
        return self._row_to_inbox_item(row) if row else None

    def list_radar(
        self,
        *,
        limit: int = 20,
        query: str | None = None,
        topic: str | None = None,
        include_ignored: bool = False,
    ) -> list[dict[str, Any]]:
        where: list[str] = []
        params: list[Any] = []
        if query:
            like = f"%{query}%"
            where.append(
                "(si.title LIKE ? OR si.abstract LIKE ? OR si.raw_category LIKE ? OR si.topics_json LIKE ?)"
            )
            params.extend([like, like, like, like])
        if topic:
            where.append("si.topics_json LIKE ?")
            params.append(f"%{topic}%")
        if not include_ignored:
            where.append("COALESCE(us.ignored, 0) = 0")
        sql_where = f"WHERE {' AND '.join(where)}" if where else ""
        params.append(limit)
        return self._query_items(sql_where, params)

    def search(self, query: str, *, limit: int = 50) -> list[dict[str, Any]]:
        return self.list_radar(limit=limit, query=query, include_ignored=False)

    def list_pending_digest_source_items(
        self,
        *,
        limit: int = 10,
        source: str | None = None,
    ) -> list[tuple[int, SourceItem]]:
        where = ["dc.status = 'pending'"]
        params: list[Any] = []
        if source:
            where.append("si.source = ?")
            params.append(source)
        params.append(limit)

        with closing(self.connect()) as conn:
            rows = conn.execute(
                f"""
                SELECT
                    si.id,
                    si.external_id,
                    si.source,
                    si.source_kind,
                    si.title,
                    si.authors_json,
                    si.abstract,
                    si.url,
                    si.code_url,
                    si.published_at,
                    si.fetched_at,
                    si.raw_category,
                    si.topics_json,
                    si.metadata_json,
                    si.relevance_score,
                    si.source_weight
                FROM source_items si
                INNER JOIN digest_cards dc ON dc.source_item_id = si.id
                WHERE {" AND ".join(where)}
                ORDER BY si.source_weight DESC, si.relevance_score DESC, si.published_at DESC
                LIMIT ?
                """,
                params,
            ).fetchall()

        return [(int(row["id"]), self._row_to_source_item(row)) for row in rows]

    def get_item(self, source_item_id: int) -> dict[str, Any] | None:
        items = self._query_items("WHERE si.id = ?", [source_item_id, 1])
        return items[0] if items else None

    def learning_queue(self, *, limit: int = 50) -> list[dict[str, Any]]:
        return self._query_items(
            "WHERE COALESCE(us.favorite, 0) = 1 AND COALESCE(us.ignored, 0) = 0",
            [limit],
        )

    def update_signal(self, source_item_id: int, patch: dict[str, Any]) -> dict[str, Any] | None:
        allowed = {
            "favorite": lambda value: 1 if value else 0,
            "read": lambda value: 1 if value else 0,
            "ignored": lambda value: 1 if value else 0,
            "difficulty_rating": lambda value: int(value) if value is not None else None,
            "topic_preference": lambda value: str(value) if value is not None else None,
        }
        if not self.get_item(source_item_id):
            return None

        now = utc_now()
        with closing(self.connect()) as conn:
            with conn:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO user_signals (source_item_id, created_at, updated_at)
                    VALUES (?, ?, ?)
                    """,
                    (source_item_id, now, now),
                )
                assignments: list[str] = []
                values: list[Any] = []
                for key, caster in allowed.items():
                    if key in patch:
                        assignments.append(f"{key} = ?")
                        values.append(caster(patch[key]))
                if assignments:
                    assignments.append("updated_at = ?")
                    values.append(now)
                    values.append(source_item_id)
                    conn.execute(
                        f"UPDATE user_signals SET {', '.join(assignments)} WHERE source_item_id = ?",
                        values,
                    )
        return self.get_item(source_item_id)

    def stats(self) -> dict[str, Any]:
        with closing(self.connect()) as conn:
            total = conn.execute("SELECT COUNT(*) AS c FROM source_items").fetchone()["c"]
            pending = conn.execute(
                "SELECT COUNT(*) AS c FROM digest_cards WHERE status = 'pending'"
            ).fetchone()["c"]
            ready = conn.execute(
                "SELECT COUNT(*) AS c FROM digest_cards WHERE status = 'ready'"
            ).fetchone()["c"]
            favorites = conn.execute(
                "SELECT COUNT(*) AS c FROM user_signals WHERE favorite = 1"
            ).fetchone()["c"]
            action_cards = conn.execute(
                "SELECT COUNT(*) AS c FROM learning_action_cards"
            ).fetchone()["c"]
            tracks = conn.execute("SELECT COUNT(*) AS c FROM learning_tracks").fetchone()["c"]
            nodes = conn.execute("SELECT COUNT(*) AS c FROM learning_nodes").fetchone()["c"]
            lessons = conn.execute("SELECT COUNT(*) AS c FROM learning_lessons").fetchone()["c"]
            resources = conn.execute(
                "SELECT COUNT(*) AS c FROM learning_resources"
            ).fetchone()["c"]
            tasks = conn.execute("SELECT COUNT(*) AS c FROM practice_tasks").fetchone()["c"]
            task_status_rows = conn.execute(
                "SELECT status, COUNT(*) AS count FROM practice_tasks GROUP BY status"
            ).fetchall()
            progress_done = conn.execute(
                "SELECT COUNT(*) AS c FROM user_progress WHERE status = 'done'"
            ).fetchone()["c"]
            by_source = conn.execute(
                "SELECT source, COUNT(*) AS count FROM source_items GROUP BY source ORDER BY count DESC"
            ).fetchall()
        return {
            "total_items": total,
            "pending_digests": pending,
            "ready_digests": ready,
            "favorites": favorites,
            "action_cards": action_cards,
            "tracks": tracks,
            "nodes": nodes,
            "lessons": lessons,
            "resources": resources,
            "tasks": tasks,
            "task_status": {row["status"]: row["count"] for row in task_status_rows},
            "progress_done": progress_done,
            "by_source": [dict(row) for row in by_source],
        }

    def dashboard(self) -> dict[str, Any]:
        stats = self.stats()
        tracks = self.list_tracks()
        progress = self.list_progress(limit=300)
        resources = self.list_resources(limit=8)
        inbox = self.list_inbox(limit=8)
        tasks = self.list_tasks(limit=8)

        nodes_total = max(int(stats.get("nodes") or 0), 1)
        done_count = int(stats.get("progress_done") or 0)
        active_nodes = [item for item in progress if item.get("status") == "active"]
        blocked_nodes = [item for item in progress if item.get("status") == "blocked"]
        not_started_nodes = [item for item in progress if item.get("status") == "not_started"]
        next_node = active_nodes[0] if active_nodes else (not_started_nodes[0] if not_started_nodes else (progress[0] if progress else None))
        focus_resources = [
            resource for resource in resources
            if next_node and resource.get("node_slug") == next_node.get("node_slug")
        ][:2]
        today_resources = list(focus_resources)
        if len(today_resources) < 2:
            seen_resource_ids = {resource.get("id") for resource in today_resources}
            for resource in resources:
                if resource.get("id") in seen_resource_ids:
                    continue
                today_resources.append(resource)
                seen_resource_ids.add(resource.get("id"))
                if len(today_resources) >= 2:
                    break
        today_task = next((task for task in tasks if task.get("status") == "active"), None)
        if today_task is None:
            today_task = next((task for task in tasks if task.get("status") == "not_started"), None)

        return {
            "stats": stats,
            "completion": {
                "done_nodes": done_count,
                "total_nodes": int(stats.get("nodes") or 0),
                "percent": round(done_count / nodes_total, 4),
                "active_nodes": len(active_nodes),
                "blocked_nodes": len(blocked_nodes),
            },
            "learning_focus": next_node,
            "tracks": tracks,
            "recent_resources": resources,
            "inbox_highlights": inbox,
            "next_tasks": tasks,
            "today": {
                "focus_node": next_node,
                "resources": today_resources,
                "task": today_task,
                "inbox_count": len(inbox),
                "suggestion": next_node.get("next_suggestion") if next_node else "先初始化学习路线和资源。",
            },
            "blocked_nodes": blocked_nodes[:6],
            "source_mix": stats.get("by_source", []),
        }

    def list_play_radar(self, *, limit: int = 3) -> list[dict[str, Any]]:
        with closing(self.connect()) as conn:
            rows = conn.execute(
                """
                SELECT
                    si.id,
                    si.external_id,
                    si.source,
                    si.source_kind,
                    si.title,
                    si.abstract,
                    si.url,
                    si.published_at,
                    si.raw_category,
                    si.topics_json,
                    si.relevance_score,
                    si.source_weight,
                    lac.node_slug,
                    lac.action_type,
                    lac.headline,
                    lac.why_relevant,
                    lac.next_action,
                    lac.difficulty,
                    lac.estimated_minutes,
                    lac.confidence,
                    lac.status,
                    lac.generated_by,
                    lac.quality_label,
                    lac.recommended_action,
                    ln.title AS node_title,
                    lt.slug AS track_slug,
                    lt.title AS track_title,
                    COALESCE(us.favorite, 0) AS favorite,
                    COALESCE(us.read, 0) AS read,
                    COALESCE(us.ignored, 0) AS ignored
                FROM source_items si
                LEFT JOIN learning_action_cards lac ON lac.source_item_id = si.id
                LEFT JOIN learning_nodes ln ON ln.slug = lac.node_slug
                LEFT JOIN learning_tracks lt ON lt.slug = ln.track_slug
                LEFT JOIN user_signals us ON us.source_item_id = si.id
                WHERE si.source_kind = 'playbook'
                  AND COALESCE(us.ignored, 0) = 0
                  AND COALESCE(lac.quality_label, '待判断') IN ('高价值学习线索', '待判断')
                ORDER BY
                    CASE
                        WHEN si.topics_json LIKE '%Token效率%' THEN 18
                        WHEN si.topics_json LIKE '%AI玩法%' THEN 14
                        WHEN si.topics_json LIKE '%Agent工作流%' THEN 12
                        ELSE 4
                    END
                    + si.relevance_score * 7
                    + COALESCE(lac.confidence, 0) * 10
                    + COALESCE(us.favorite, 0) * 8 DESC,
                    si.published_at DESC,
                    si.id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [self._row_to_inbox_item(row) for row in rows]

    def study_today(self) -> dict[str, Any]:
        stats = self.stats()
        tasks = self.list_tasks(limit=20)
        active_task = next((task for task in tasks if task.get("status") == "active"), None)
        next_task = active_task or next((task for task in tasks if task.get("status") == "not_started"), None)
        progress = self.list_progress(limit=300)
        active_nodes = [item for item in progress if item.get("status") == "active"]
        not_started_nodes = [item for item in progress if item.get("status") == "not_started"]
        focus_node = None
        if next_task:
            focus_node = next((item for item in progress if item.get("node_slug") == next_task.get("node_slug")), None)
        if focus_node is None:
            focus_node = active_nodes[0] if active_nodes else (not_started_nodes[0] if not_started_nodes else (progress[0] if progress else None))

        lesson = self.get_lesson(focus_node["node_slug"]) if focus_node else None
        resources = self.list_resources(node_slug=focus_node["node_slug"], limit=2) if focus_node else []
        if len(resources) < 2:
            seen = {resource.get("external_id") for resource in resources}
            for resource in self.list_resources(limit=8):
                if resource.get("external_id") in seen:
                    continue
                resources.append(resource)
                seen.add(resource.get("external_id"))
                if len(resources) >= 2:
                    break
        inbox = self.list_inbox(limit=3, include_noise=False)
        play_radar = self.list_play_radar(limit=3)
        task_status = stats.get("task_status", {})

        return {
            "stats": stats,
            "focus_node": focus_node,
            "lesson": self._lesson_to_brief(lesson) if lesson else None,
            "task": next_task,
            "resources": resources[:2],
            "inbox": inbox[:3],
            "play_radar": play_radar[:3],
            "task_counts": {
                "active": int(task_status.get("active") or 0),
                "not_started": int(task_status.get("not_started") or 0),
                "done": int(task_status.get("done") or 0),
                "skipped": int(task_status.get("skipped") or 0),
            },
            "suggestion": self._today_suggestion(focus_node, next_task, resources, inbox),
        }

    def list_progress(self, *, limit: int = 200) -> list[dict[str, Any]]:
        with closing(self.connect()) as conn:
            rows = conn.execute(
                """
                SELECT
                    ln.slug AS node_slug,
                    ln.title AS node_title,
                    ln.track_slug,
                    lt.title AS track_title,
                    ln.phase,
                    ln.difficulty,
                    ln.position,
                    COALESCE(up.status, 'not_started') AS status,
                    COALESCE(up.mastery_score, 0) AS mastery_score,
                    COALESCE(up.notes, '') AS notes,
                    up.last_opened_at,
                    up.completed_at,
                    COUNT(DISTINCT lr.id) AS resource_count,
                    COUNT(DISTINCT pt.id) AS task_count,
                    COUNT(DISTINCT CASE WHEN pt.status = 'done' THEN pt.id END) AS done_task_count,
                    COUNT(DISTINCT CASE WHEN pt.status = 'active' THEN pt.id END) AS active_task_count
                FROM learning_nodes ln
                INNER JOIN learning_tracks lt ON lt.slug = ln.track_slug
                LEFT JOIN user_progress up ON up.node_slug = ln.slug
                LEFT JOIN learning_resources lr ON lr.node_slug = ln.slug
                LEFT JOIN practice_tasks pt ON pt.node_slug = ln.slug
                GROUP BY ln.slug
                ORDER BY lt.position, ln.position
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [self._row_to_progress_summary(row) for row in rows]

    def _query_items(self, sql_where: str, params: list[Any]) -> list[dict[str, Any]]:
        with closing(self.connect()) as conn:
            rows = conn.execute(
                f"""
                SELECT
                    si.id,
                    si.external_id,
                    si.source,
                    si.source_kind,
                    si.title,
                    si.authors_json,
                    si.abstract,
                    si.url,
                    si.code_url,
                    si.published_at,
                    si.fetched_at,
                    si.raw_category,
                    si.topics_json,
                    si.metadata_json,
                    si.relevance_score,
                    si.source_weight,
                    dc.one_liner,
                    dc.beginner_guide,
                    dc.prerequisites_json,
                    dc.why_matters,
                    dc.worth_reading,
                    dc.reading_order,
                    dc.related_links_json,
                    dc.importance_score,
                    dc.status AS digest_status,
                    COALESCE(us.favorite, 0) AS favorite,
                    COALESCE(us.read, 0) AS read,
                    COALESCE(us.ignored, 0) AS ignored,
                    us.difficulty_rating,
                    us.topic_preference
                FROM source_items si
                LEFT JOIN digest_cards dc ON dc.source_item_id = si.id
                LEFT JOIN user_signals us ON us.source_item_id = si.id
                {sql_where}
                ORDER BY
                    (si.source_weight + si.relevance_score * 8 + COALESCE(us.favorite, 0) * 5 - COALESCE(us.ignored, 0) * 100) DESC,
                    si.published_at DESC,
                    si.id DESC
                LIMIT ?
                """,
                params,
            ).fetchall()
        return [self._row_to_item(row) for row in rows]

    def _row_to_item(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "external_id": row["external_id"],
            "source": row["source"],
            "source_kind": row["source_kind"],
            "title": row["title"],
            "authors": _loads(row["authors_json"], []),
            "abstract": row["abstract"],
            "url": row["url"],
            "code_url": row["code_url"],
            "published_at": row["published_at"],
            "fetched_at": row["fetched_at"],
            "raw_category": row["raw_category"],
            "topics": _loads(row["topics_json"], []),
            "metadata": _loads(row["metadata_json"], {}),
            "relevance_score": row["relevance_score"],
            "source_weight": row["source_weight"],
            "digest": {
                "status": row["digest_status"] or "pending",
                "one_liner": row["one_liner"] or "",
                "beginner_guide": row["beginner_guide"] or "",
                "prerequisites": _loads(row["prerequisites_json"], []),
                "why_matters": row["why_matters"] or "",
                "worth_reading": row["worth_reading"] or "",
                "reading_order": row["reading_order"] or "",
                "related_links": _loads(row["related_links_json"], []),
                "importance_score": row["importance_score"] or 0,
            },
            "user_signal": {
                "favorite": bool(row["favorite"]),
                "read": bool(row["read"]),
                "ignored": bool(row["ignored"]),
                "difficulty_rating": row["difficulty_rating"],
                "topic_preference": row["topic_preference"],
            },
        }

    def _row_to_source_item(self, row: sqlite3.Row) -> SourceItem:
        return SourceItem(
            external_id=row["external_id"],
            source=row["source"],
            source_kind=row["source_kind"],
            title=row["title"],
            authors=_loads(row["authors_json"], []),
            abstract=row["abstract"],
            url=row["url"],
            code_url=row["code_url"],
            published_at=row["published_at"],
            fetched_at=row["fetched_at"],
            topics=_loads(row["topics_json"], []),
            raw_category=row["raw_category"],
            relevance_score=row["relevance_score"],
            source_weight=row["source_weight"],
            metadata=_loads(row["metadata_json"], {}),
        )

    def _row_to_track(self, row: sqlite3.Row) -> dict[str, Any]:
        focus_json = row["focus_json"] if "focus_json" in row.keys() else "[]"
        return {
            "slug": row["slug"],
            "title": row["title"],
            "description": row["description"],
            "level": row["level"],
            "focus": _loads(focus_json, []),
            "position": row["position"],
            "node_count": row["node_count"] if "node_count" in row.keys() else 0,
            "done_count": row["done_count"] if "done_count" in row.keys() else 0,
            "resource_count": row["resource_count"] if "resource_count" in row.keys() else 0,
            "task_count": row["task_count"] if "task_count" in row.keys() else 0,
            "completion": self._ratio(
                row["done_count"] if "done_count" in row.keys() else 0,
                row["node_count"] if "node_count" in row.keys() else 0,
            ),
        }

    def _row_to_node(self, row: sqlite3.Row) -> dict[str, Any]:
        track_title = row["track_title"] if "track_title" in row.keys() else None
        track_slug = row["track_slug"] if "track_slug" in row.keys() else None
        progress_status = row["progress_status"] if "progress_status" in row.keys() else None
        mastery_score = row["mastery_score"] if "mastery_score" in row.keys() else 0
        progress_notes = row["progress_notes"] if "progress_notes" in row.keys() else ""
        return {
            "slug": row["slug"],
            "track_slug": row["track_slug"],
            "track_title": track_title,
            "title": row["title"],
            "phase": row["phase"],
            "summary": row["summary"],
            "difficulty": row["difficulty"],
            "prerequisites": _loads(row["prerequisites_json"], []),
            "outcomes": _loads(row["outcomes_json"], []),
            "topics": _loads(row["topics_json"], []),
            "position": row["position"],
            "progress": {
                "status": progress_status or "not_started",
                "mastery_score": mastery_score or 0,
                "notes": progress_notes or "",
            },
        }

    def _row_to_lesson(self, row: sqlite3.Row) -> dict[str, Any]:
        if row is None:
            return {}
        return {
            "node_slug": row["node_slug"],
            "node_title": row["node_title"],
            "node_phase": row["node_phase"] if "node_phase" in row.keys() else None,
            "node_summary": row["node_summary"] if "node_summary" in row.keys() else None,
            "node_difficulty": row["node_difficulty"] if "node_difficulty" in row.keys() else None,
            "node_position": row["node_position"] if "node_position" in row.keys() else None,
            "track_slug": row["track_slug"],
            "track_title": row["track_title"],
            "track_description": row["track_description"] if "track_description" in row.keys() else None,
            "track_level": row["track_level"] if "track_level" in row.keys() else None,
            "overview": row["overview"],
            "plain_explanation": row["plain_explanation"],
            "key_terms": _loads(row["key_terms_json"], []),
            "mental_model": row["mental_model"],
            "mini_example": row["mini_example"],
            "common_misunderstandings": _loads(row["common_misunderstandings_json"], []),
            "learn_steps": _loads(row["learn_steps_json"], []),
            "practice_prompt": row["practice_prompt"],
            "further_reading": _loads(row["further_reading_json"], []),
        }

    def _lesson_to_brief(self, lesson: dict[str, Any]) -> dict[str, Any]:
        terms = lesson.get("key_terms") or []
        term_cards = []
        for term in terms[:5]:
            if isinstance(term, str):
                term_cards.append({"term": term, "explanation": ""})
            else:
                term_cards.append({
                    "term": term.get("term", ""),
                    "explanation": self._trim_text(term.get("explanation", ""), 96),
                })
        key_points = [
            self._trim_text(lesson.get("overview", ""), 150),
            self._trim_text(lesson.get("mental_model", ""), 150),
        ]
        key_points = [point for point in key_points if point]
        return {
            "node_slug": lesson.get("node_slug"),
            "node_title": lesson.get("node_title"),
            "track_title": lesson.get("track_title"),
            "headline": self._trim_text(lesson.get("overview", ""), 180),
            "key_points": key_points[:3],
            "terms": term_cards,
            "example": self._trim_text(lesson.get("mini_example", ""), 220),
            "today_action": self._trim_text(lesson.get("practice_prompt", ""), 180),
            "deep_read_available": bool(lesson.get("plain_explanation") or lesson.get("learn_steps")),
        }

    def _today_suggestion(
        self,
        focus_node: dict[str, Any] | None,
        task: dict[str, Any] | None,
        resources: list[dict[str, Any]],
        inbox: list[dict[str, Any]],
    ) -> str:
        if not focus_node:
            return "先导入学习路线，再从第一个知识点开始。"
        if task and task.get("status") == "active":
            return "今天先收尾正在进行的任务，别继续加新材料。"
        if task:
            return "先读 3 分钟短讲义，再启动一个可交付任务。"
        if resources:
            return "今天先看一个精选资源，再把它转成自己的笔记或小实验。"
        if inbox:
            return "先处理三条高价值情报，留下能服务当前节点的内容。"
        return "先打开学堂短讲义，确认这个节点是否值得继续。"

    def _trim_text(self, value: str | None, limit: int) -> str:
        text = " ".join(str(value or "").split())
        if len(text) <= limit:
            return text
        return text[: max(0, limit - 1)].rstrip() + "…"

    def _row_to_resource(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"] if "id" in row.keys() else None,
            "external_id": row["external_id"],
            "node_slug": row["node_slug"],
            "node_title": row["node_title"] if "node_title" in row.keys() else None,
            "track_slug": row["track_slug"] if "track_slug" in row.keys() else None,
            "track_title": row["track_title"] if "track_title" in row.keys() else None,
            "title": row["title"],
            "url": row["url"],
            "source": row["source"],
            "resource_type": row["resource_type"],
            "language": row["language"],
            "difficulty": row["difficulty"],
            "summary": row["summary"],
            "topics": _loads(row["topics_json"], []),
            "estimated_minutes": row["estimated_minutes"],
            "position": row["position"],
        }

    def _row_to_task(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"] if "id" in row.keys() else None,
            "node_slug": row["node_slug"],
            "node_title": row["node_title"] if "node_title" in row.keys() else None,
            "track_slug": row["track_slug"] if "track_slug" in row.keys() else None,
            "track_title": row["track_title"] if "track_title" in row.keys() else None,
            "title": row["title"],
            "goal": row["goal"],
            "steps": _loads(row["steps_json"], []),
            "deliverable": row["deliverable"],
            "difficulty": row["difficulty"],
            "estimated_minutes": row["estimated_minutes"],
            "status": row["status"] if "status" in row.keys() else "not_started",
            "started_at": row["started_at"] if "started_at" in row.keys() else None,
            "completed_at": row["completed_at"] if "completed_at" in row.keys() else None,
            "position": row["position"],
            "progress_status": row["progress_status"] if "progress_status" in row.keys() else None,
        }

    def _row_to_progress(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "node_slug": row["node_slug"],
            "status": row["status"],
            "mastery_score": row["mastery_score"],
            "notes": row["notes"],
            "last_opened_at": row["last_opened_at"],
            "completed_at": row["completed_at"],
        }

    def _row_to_progress_summary(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "node_slug": row["node_slug"],
            "node_title": row["node_title"],
            "track_slug": row["track_slug"],
            "track_title": row["track_title"],
            "phase": row["phase"],
            "difficulty": row["difficulty"],
            "position": row["position"],
            "status": row["status"],
            "mastery_score": row["mastery_score"],
            "notes": row["notes"],
            "last_opened_at": row["last_opened_at"],
            "completed_at": row["completed_at"],
            "resource_count": row["resource_count"],
            "task_count": row["task_count"],
            "done_task_count": row["done_task_count"] if "done_task_count" in row.keys() else 0,
            "active_task_count": row["active_task_count"] if "active_task_count" in row.keys() else 0,
            "blocked_reason": self._blocked_reason(row),
            "next_suggestion": self._progress_suggestion(row),
        }

    def _blocked_reason(self, row: sqlite3.Row) -> str:
        if row["status"] != "blocked":
            return ""
        if row["notes"]:
            return row["notes"]
        if row["resource_count"] == 0:
            return "这个节点缺少可直接打开的学习资源。"
        if row["task_count"] == 0:
            return "这个节点还没有绑定实战任务，容易只看不练。"
        return "需要补齐前置知识或拆小当前任务。"

    def _progress_suggestion(self, row: sqlite3.Row) -> str:
        status = row["status"]
        task_count = int(row["task_count"] or 0)
        done_task_count = int(row["done_task_count"] if "done_task_count" in row.keys() else 0)
        active_task_count = int(row["active_task_count"] if "active_task_count" in row.keys() else 0)
        if status == "done":
            return "进入同路线的下一个节点，或复盘这个节点的实战产出。"
        if status == "blocked":
            return "先写下卡住点，再打开一个关联资源或把任务拆成 30 分钟小步。"
        if active_task_count:
            return "继续完成当前进行中的实战任务。"
        if task_count and done_task_count < task_count:
            return "启动一个实战任务，用交付物验证理解。"
        if row["resource_count"]:
            return "先打开一个资源学习 20 分钟，再更新掌握度。"
        return "先阅读学堂讲义，并补充一个可执行任务。"

    def _row_to_inbox_item(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "external_id": row["external_id"],
            "source": row["source"],
            "source_kind": row["source_kind"],
            "title": row["title"],
            "abstract": row["abstract"],
            "url": row["url"],
            "published_at": row["published_at"],
            "raw_category": row["raw_category"],
            "topics": _loads(row["topics_json"], []),
            "relevance_score": row["relevance_score"],
            "source_weight": row["source_weight"],
            "action_card": {
                "node_slug": row["node_slug"],
                "action_type": row["action_type"],
                "headline": row["headline"] or row["title"],
                "why_relevant": row["why_relevant"] or "",
                "next_action": row["next_action"] or "",
                "difficulty": row["difficulty"] or 1,
                "estimated_minutes": row["estimated_minutes"] or 30,
                "confidence": row["confidence"] or 0,
                "status": row["status"] or "ready",
                "generated_by": row["generated_by"] or "rules",
                "quality_label": row["quality_label"] if "quality_label" in row.keys() and row["quality_label"] else "待判断",
                "recommended_action": row["recommended_action"] if "recommended_action" in row.keys() and row["recommended_action"] else "阅读",
            },
            "node_title": row["node_title"] if "node_title" in row.keys() else None,
            "track_slug": row["track_slug"] if "track_slug" in row.keys() else None,
            "track_title": row["track_title"] if "track_title" in row.keys() else None,
            "user_signal": {
                "favorite": bool(row["favorite"]),
                "read": bool(row["read"]),
                "ignored": bool(row["ignored"]),
            },
        }

    def _ratio(self, done: Any, total: Any) -> float:
        try:
            total_value = float(total)
            if total_value <= 0:
                return 0.0
            return round(float(done) / total_value, 2)
        except (TypeError, ValueError):
            return 0.0
