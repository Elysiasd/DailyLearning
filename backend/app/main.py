from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .api_models import ProgressPatch, SignalPatch, TaskPatch
from .config import get_settings
from .database import RadarRepository
from .services.digest import generate_pending_digests
from .services.lesson_generator import generate_lessons
from .services.learning_mapper import classify_pending_source_items, classify_source_item
from .services.learning_seed import load_learning_seed
from .services.radar import collect_all, collect_frontier, collect_linux_do, collect_playbook
from .services.scheduler import daily_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    repository = RadarRepository(settings.database_path)
    repository.initialize()
    repository.seed_learning_content(load_learning_seed())
    app.state.settings = settings
    app.state.repository = repository
    app.state.collect_lock = asyncio.Lock()

    scheduler_task = asyncio.create_task(daily_scheduler(settings, repository))
    startup_task = None
    if settings.collect_on_startup:
        startup_task = asyncio.create_task(collect_all(settings, repository))
    try:
        yield
    finally:
        scheduler_task.cancel()
        if startup_task:
            startup_task.cancel()


app = FastAPI(title="本地 AI 学习系统", version="0.2.0", lifespan=lifespan)

settings_for_cors = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings_for_cors.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def repo() -> RadarRepository:
    return app.state.repository


@app.get("/api/health")
async def health() -> dict:
    settings = app.state.settings
    return {
        "ok": True,
        "database_path": str(settings.database_path),
        "llm_configured": settings.llm_configured,
        "stats": repo().stats(),
    }


@app.get("/api/config")
async def config() -> dict:
    settings = app.state.settings
    return {
        "timezone": settings.timezone,
        "daily_time": settings.daily_time,
        "llm_configured": settings.llm_configured,
        "linux_do_feeds": settings.linux_do_feed_urls,
    }


@app.get("/api/dashboard")
async def dashboard() -> dict:
    return repo().dashboard()


@app.get("/api/study/today")
async def study_today() -> dict:
    return repo().study_today()


@app.post("/api/collect")
async def collect(source: Literal["all", "linux_do", "frontier", "playbook"] = "all") -> dict:
    async with app.state.collect_lock:
        if source == "linux_do":
            result = await collect_linux_do(app.state.settings, repo())
        elif source == "frontier":
            result = await collect_frontier(app.state.settings, repo())
        elif source == "playbook":
            result = await collect_playbook(app.state.settings, repo())
        else:
            result = await collect_all(app.state.settings, repo())
    return result


@app.post("/api/digests/generate")
async def generate_digests(
    limit: int = Query(default=10, ge=1, le=50),
    concurrency: int = Query(default=2, ge=1, le=6),
    source: str | None = "linux.do",
) -> dict:
    return await generate_pending_digests(
        app.state.settings,
        repo(),
        limit=limit,
        concurrency=concurrency,
        source=source,
    )


@app.post("/api/source-items/classify")
async def classify_pending(
    limit: int = Query(default=50, ge=1, le=200),
    source: str | None = None,
) -> dict:
    return await classify_pending_source_items(
        app.state.settings,
        repo(),
        limit=limit,
        source=source,
    )


@app.post("/api/source-items/{source_item_id}/classify")
async def classify_one(source_item_id: int) -> dict:
    item = await classify_source_item(app.state.settings, repo(), source_item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@app.get("/api/tracks")
async def tracks() -> dict:
    return {"tracks": repo().list_tracks()}


@app.get("/api/tracks/{slug}")
async def track_detail(slug: str) -> dict:
    track = repo().get_track_detail(slug)
    if not track:
        raise HTTPException(status_code=404, detail="Track not found")
    return track


@app.get("/api/resources")
async def resources(
    q: str | None = None,
    track_slug: str | None = None,
    node_slug: str | None = None,
    resource_type: str | None = None,
    difficulty: int | None = Query(default=None, ge=1, le=5),
    max_minutes: int | None = Query(default=None, ge=1, le=3000),
    limit: int = Query(default=100, ge=1, le=200),
) -> dict:
    return {
        "resources": repo().list_resources(
            query=q,
            track_slug=track_slug,
            node_slug=node_slug,
            resource_type=resource_type,
            difficulty=difficulty,
            max_minutes=max_minutes,
            limit=limit,
        )
    }


@app.get("/api/lessons")
async def lessons(
    q: str | None = None,
    track_slug: str | None = None,
    limit: int = Query(default=100, ge=1, le=200),
) -> dict:
    return {
        "lessons": repo().list_lessons(
            query=q,
            track_slug=track_slug,
            limit=limit,
        )
    }


@app.get("/api/lessons/{node_slug}")
async def lesson_detail(node_slug: str) -> dict:
    lesson = repo().get_lesson(node_slug)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    lesson["resources"] = repo().list_lesson_resources(node_slug)
    lesson["tasks"] = repo().list_lesson_tasks(node_slug)
    return lesson


@app.post("/api/lessons/generate")
async def generate_lesson_content(
    limit: int = Query(default=15, ge=1, le=50),
    node_slug: str | None = None,
    write_seed: bool = True,
    concurrency: int = Query(default=2, ge=1, le=4),
    only_short: bool = False,
) -> dict:
    return await generate_lessons(
        app.state.settings,
        repo(),
        limit=limit,
        node_slug=node_slug,
        write_seed=write_seed,
        concurrency=concurrency,
        only_short=only_short,
    )


@app.get("/api/tasks")
async def tasks(
    node_slug: str | None = None,
    track_slug: str | None = None,
    status: str | None = None,
    limit: int = Query(default=100, ge=1, le=200),
) -> dict:
    return {"tasks": repo().list_tasks(node_slug=node_slug, track_slug=track_slug, status=status, limit=limit)}


@app.patch("/api/tasks/{task_id}")
async def update_task(task_id: int, patch: TaskPatch) -> dict:
    if patch.status is None:
        raise HTTPException(status_code=400, detail="No task status provided")
    task = repo().update_task_status(task_id, patch.status)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.get("/api/progress")
async def progress(limit: int = Query(default=200, ge=1, le=300)) -> dict:
    return {"items": repo().list_progress(limit=limit)}


@app.patch("/api/progress/{node_slug}")
async def update_progress(node_slug: str, patch: ProgressPatch) -> dict:
    progress_item = repo().update_progress(node_slug, patch.model_dump(exclude_unset=True))
    if not progress_item:
        raise HTTPException(status_code=404, detail="Node not found")
    return progress_item


@app.get("/api/inbox")
async def inbox(
    limit: int = Query(default=50, ge=1, le=100),
    q: str | None = None,
    node_slug: str | None = None,
    topic: str | None = None,
    quality: str | None = None,
    favorite: bool | None = None,
    read: bool | None = None,
    only_pending: bool = False,
    include_noise: bool = False,
) -> dict:
    return {
        "items": repo().list_inbox(
            limit=limit,
            query=q,
            node_slug=node_slug,
            topic=topic,
            quality=quality,
            favorite=favorite,
            read=read,
            only_pending=only_pending,
            include_noise=include_noise,
        )
    }


@app.get("/api/radar")
async def radar(
    limit: int = Query(default=20, ge=1, le=100),
    q: str | None = None,
    topic: str | None = None,
    include_ignored: bool = False,
) -> dict:
    return {
        "items": repo().list_radar(
            limit=limit,
            query=q,
            topic=topic,
            include_ignored=include_ignored,
        )
    }


@app.get("/api/search")
async def search(q: str = Query(min_length=1), limit: int = Query(default=50, ge=1, le=100)) -> dict:
    return {"items": repo().search(q, limit=limit)}


@app.get("/api/items/{source_item_id}")
async def item_detail(source_item_id: int) -> dict:
    item = repo().get_item(source_item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@app.patch("/api/items/{source_item_id}/signal")
async def update_signal(source_item_id: int, patch: SignalPatch) -> dict:
    item = repo().update_signal(source_item_id, patch.model_dump(exclude_unset=True))
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@app.get("/api/learning-queue")
async def learning_queue(limit: int = Query(default=50, ge=1, le=100)) -> dict:
    return {"items": repo().learning_queue(limit=limit)}
