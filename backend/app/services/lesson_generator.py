from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import httpx

from ..config import Settings
from ..database import RadarRepository
from .learning_seed import SEED_PATH, load_learning_seed


LESSON_FIELDS = {
    "overview": "",
    "plain_explanation": "",
    "key_terms": [],
    "mental_model": "",
    "mini_example": "",
    "common_misunderstandings": [],
    "learn_steps": [],
    "practice_prompt": "",
    "further_reading": [],
}


def _parse_json_object(content: str) -> dict[str, Any]:
    text = content.strip()
    if not text:
        raise ValueError("empty LLM response")
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        text = text[start : end + 1]
    return json.loads(text)


def _normalise_lesson(raw: dict[str, Any], fallback: dict[str, Any]) -> dict[str, Any]:
    lesson = {"node_slug": fallback["node_slug"], **LESSON_FIELDS}
    for key in LESSON_FIELDS:
        value = raw.get(key, fallback.get(key, LESSON_FIELDS[key]))
        if key in {"key_terms", "common_misunderstandings", "learn_steps", "further_reading"}:
            lesson[key] = value if isinstance(value, list) else []
        else:
            lesson[key] = str(value or "")
    return lesson


def _node_order(seed: dict[str, Any]) -> list[str]:
    slugs: list[str] = []
    for track in seed.get("tracks", []):
        for node in track.get("nodes", []):
            slugs.append(node["slug"])
    return slugs


def _replace_seed_lessons(
    generated_lessons: list[dict[str, Any]],
    *,
    seed_path: Path = SEED_PATH,
) -> int:
    seed = load_learning_seed(seed_path)
    generated_by_slug = {lesson["node_slug"]: lesson for lesson in generated_lessons}
    existing_by_slug = {lesson["node_slug"]: lesson for lesson in seed.get("lessons", [])}
    ordered_lessons: list[dict[str, Any]] = []
    for slug in _node_order(seed):
        if slug in generated_by_slug:
            ordered_lessons.append(generated_by_slug[slug])
        elif slug in existing_by_slug:
            ordered_lessons.append(existing_by_slug[slug])
    seed["lessons"] = ordered_lessons
    seed_path.write_text(
        json.dumps(seed, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return len(generated_lessons)


def sync_lessons_seed_from_repository(
    repository: RadarRepository,
    *,
    seed_path: Path = SEED_PATH,
) -> int:
    seed = load_learning_seed(seed_path)
    existing_by_slug = {lesson["node_slug"]: lesson for lesson in seed.get("lessons", [])}
    db_lessons = {lesson["node_slug"]: lesson for lesson in repository.list_lessons(limit=500)}
    ordered_lessons: list[dict[str, Any]] = []
    for slug in _node_order(seed):
        if slug in db_lessons:
            ordered_lessons.append(db_lessons[slug])
        elif slug in existing_by_slug:
            ordered_lessons.append(existing_by_slug[slug])
    seed["lessons"] = ordered_lessons
    seed_path.write_text(
        json.dumps(seed, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return len(ordered_lessons)


async def _generate_one_lesson(
    settings: Settings,
    lesson: dict[str, Any],
    resources: list[dict[str, Any]],
    tasks: list[dict[str, Any]],
) -> dict[str, Any]:
    resource_lines = [
        f"- {resource['title']} | {resource['resource_type']} | {resource['url']} | {resource.get('summary', '')}"
        for resource in resources[:6]
    ]
    task_lines = [
        f"- {task['title']} | {task.get('goal', '')} | 交付物: {task.get('deliverable', '')}"
        for task in tasks[:4]
    ]
    compact_topic = lesson.get("node_slug") in {
        "classic-algorithms",
        "tokenization-context",
        "mcp-protocol",
        "coding-agent-workflow",
        "prompt-context-engineering",
        "deep-learning-basics",
        "local-ai-web-app",
    }
    extra_note = "- 这一题请优先保证 JSON 完整可解析，语言尽量简洁。\n\n" if compact_topic else ""
    prompt_parts = [
        "你是一个中文 AI 学堂讲师，正在为初学者写一份可以直接放进本地 Web 应用的知识点讲义。",
        "请根据知识点、当前短讲义、关联资源和实战任务，扩写成结构化课程内容。",
        "只返回严格 JSON，不要 Markdown，不要解释，不要代码块。JSON 字段必须为: ",
        "overview, plain_explanation, key_terms, mental_model, mini_example, ",
        "common_misunderstandings, learn_steps, practice_prompt, further_reading。\n\n",
        "写作要求:\n",
        "- 中文为主，英文技术名保留英文。\n",
        "- 不要空泛导读，要像文本课堂一样讲清楚知识点。\n",
        "- 必须返回完整 JSON，所有字符串用普通双引号，不要输出换行转义之外的非法字符。\n",
        "- overview 100-160 字。\n",
        "- plain_explanation 350-600 字。\n",
        "- key_terms 6-8 项，每项为 {\"term\":\"...\",\"explanation\":\"...\"}。\n",
        "- mental_model 180-320 字。\n",
        "- mini_example 220-420 字，给具体场景或极小代码思路，但不要输出 Markdown 代码块。\n",
        "- common_misunderstandings 5-7 条。\n",
        "- learn_steps 6-8 条，按学习顺序排列。\n",
        "- practice_prompt 180-320 字，要能指导学习者动手完成。\n",
        "- further_reading 使用关联资源，格式为 {\"title\":\"...\",\"url\":\"...\"}。\n\n",
        extra_note,
        f"路线: {lesson.get('track_title')} / {lesson.get('node_phase')}\n",
        f"知识点: {lesson.get('node_title')} ({lesson.get('node_slug')})\n",
        f"当前概要: {lesson.get('overview')}\n",
        f"当前白话解释: {lesson.get('plain_explanation')}\n",
        f"当前术语: {json.dumps(lesson.get('key_terms', []), ensure_ascii=False)}\n\n",
        "关联资源:\n",
        ("\n".join(resource_lines) if resource_lines else "- 暂无外部资源"),
        "\n\n实战任务:\n",
        ("\n".join(task_lines) if task_lines else "- 暂无实战任务"),
    ]
    prompt = "".join(prompt_parts)
    payload = {
        "model": settings.llm_model,
        "messages": [
            {"role": "system", "content": "你只输出严格 JSON 对象。"},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.3,
        "max_tokens": 2600,
        "response_format": {"type": "json_object"},
    }
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
    url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
    timeout = httpx.Timeout(150.0, connect=20.0)
    async with httpx.AsyncClient(timeout=timeout) as client:
        last_error: Exception | None = None
        for attempt in range(2):
            request_payload = payload
            if attempt == 1:
                request_payload = dict(payload)
                request_payload["temperature"] = 0.1
                request_payload["max_tokens"] = 2200
            try:
                response = await client.post(url, json=request_payload, headers=headers)
                if response.status_code == 400 and "response_format" in response.text:
                    fallback_payload = dict(request_payload)
                    fallback_payload.pop("response_format", None)
                    response = await client.post(url, json=fallback_payload, headers=headers)
                response.raise_for_status()
                content = response.json()["choices"][0]["message"]["content"]
                return _normalise_lesson(_parse_json_object(content), lesson)
            except Exception as exc:  # pragma: no cover - depends on external API.
                last_error = exc
        raise last_error or RuntimeError("lesson generation failed")


async def generate_lessons(
    settings: Settings,
    repository: RadarRepository,
    *,
    limit: int = 15,
    node_slug: str | None = None,
    write_seed: bool = False,
    concurrency: int = 2,
    only_short: bool = False,
) -> dict[str, Any]:
    if not settings.llm_configured:
        return {
            "generated_count": 0,
            "updated_seed": False,
            "errors": ["LLM is not configured"],
        }

    lessons = repository.list_lessons(limit=300)
    if node_slug:
        lessons = [lesson for lesson in lessons if lesson["node_slug"] == node_slug]
    if only_short:
        lessons = [
            lesson
            for lesson in lessons
            if len(lesson.get("plain_explanation", "")) < 300 or len(lesson.get("key_terms", [])) < 6
        ]
    lessons = lessons[:limit]
    generated: list[dict[str, Any]] = []
    errors: list[str] = []

    semaphore = asyncio.Semaphore(max(1, concurrency))

    async def generate_one(lesson: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any] | None, str | None]:
        try:
            async with semaphore:
                resources = repository.list_lesson_resources(lesson["node_slug"], limit=8)
                tasks = repository.list_lesson_tasks(lesson["node_slug"], limit=6)
                generated_lesson = await _generate_one_lesson(settings, lesson, resources, tasks)
            return lesson, generated_lesson, None
        except Exception as exc:  # pragma: no cover - depends on external API.
            return lesson, None, f"{lesson['node_slug']}: {type(exc).__name__}: {exc!r}"

    tasks = [asyncio.create_task(generate_one(lesson)) for lesson in lessons]
    for task in asyncio.as_completed(tasks):
        lesson, generated_lesson, error = await task
        if generated_lesson:
            repository.seed_learning_content({"lessons": [generated_lesson]})
            generated.append(generated_lesson)
            if write_seed:
                _replace_seed_lessons(generated)
        if error:
            errors.append(error)

    updated_seed = False
    if write_seed and generated:
        sync_lessons_seed_from_repository(repository)
        updated_seed = True
    return {
        "generated_count": len(generated),
        "updated_seed": updated_seed,
        "errors": errors,
    }
