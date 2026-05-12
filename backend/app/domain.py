from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class SourceItem:
    external_id: str
    source: str
    source_kind: str
    title: str
    authors: list[str]
    abstract: str
    url: str
    published_at: str | None
    fetched_at: str
    topics: list[str] = field(default_factory=list)
    raw_category: str | None = None
    code_url: str | None = None
    relevance_score: float = 0.0
    source_weight: float = 45.0
    metadata: dict = field(default_factory=dict)


@dataclass
class CollectionResult:
    source: str
    feed_count: int
    fetched_count: int
    kept_count: int
    skipped_count: int
    items: list[SourceItem]
    errors: list[str] = field(default_factory=list)


@dataclass
class LearningTrack:
    slug: str
    title: str
    description: str
    level: str
    focus: list[str]
    position: int = 0


@dataclass
class LearningNode:
    slug: str
    track_slug: str
    title: str
    phase: str
    summary: str
    difficulty: int
    prerequisites: list[str] = field(default_factory=list)
    outcomes: list[str] = field(default_factory=list)
    topics: list[str] = field(default_factory=list)
    position: int = 0


@dataclass
class LearningResource:
    external_id: str
    node_slug: str
    title: str
    url: str
    source: str
    resource_type: str
    language: str
    difficulty: int
    summary: str
    topics: list[str] = field(default_factory=list)
    estimated_minutes: int = 0
    position: int = 0


@dataclass
class PracticeTask:
    node_slug: str
    title: str
    goal: str
    steps: list[str]
    deliverable: str
    difficulty: int
    estimated_minutes: int = 0
    position: int = 0


@dataclass
class LearningActionCard:
    source_item_id: int
    node_slug: str | None
    node_title: str | None
    track_slug: str | None
    track_title: str | None
    action_type: str
    headline: str
    why_relevant: str
    next_action: str
    difficulty: int = 1
    estimated_minutes: int = 30
    confidence: float = 0.0
    status: str = "ready"
    generated_by: str = "rules"
    quality_label: str = "待判断"
    recommended_action: str = "阅读"


@dataclass
class LearningProgress:
    node_slug: str
    status: str = "not_started"
    mastery_score: float = 0.0
    notes: str = ""
    last_opened_at: str | None = None
    completed_at: str | None = None
