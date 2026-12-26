# SPDX-License-Identifier: Apache-2.0

"""Skills over MCP extension (`io.modelcontextprotocol/skills`, SEP-2640).

Advertises the extension through the MCP SDK's `Skills` provider, serving
`skills/list`, `skills/get`, `resources/directory/read`, and the
`skill://<skill-name>/SKILL.md` resources. Content comes from the same
GitHub-first skill loader `skills_list` / `skill_read` use, so skills stay
updatable on GitHub without a release; those tools and the `skill://<name>`
resources remain the fallback for clients that do not implement the extension.

The catalog is fetched concurrently (one worker per skill, capped) and cached
for a short TTL, so repeated list/get/read calls never block on GitHub.
"""

from __future__ import annotations

import asyncio
import json
import re
import threading
import time
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor

from mcp.extensions.skills.catalog import SkillCatalog
from mcp.extensions.skills.server import Skills

DEFAULT_CATALOG_TTL = 300.0
MAX_FETCH_WORKERS = 8

_FRONTMATTER_RE = re.compile(r"\A---\r?\n.*?\r?\n---[ \t]*(?:\r?\n|\Z)", re.DOTALL)


def _skill_body(raw: str) -> str:
    """The markdown body with any legacy frontmatter stripped and one trailing newline."""
    body = _FRONTMATTER_RE.sub("", raw, count=1).lstrip("\r\n").rstrip()
    return body + "\n"


def conformant_skill_md(name: str, description: str, raw: str) -> str:
    """A spec-conformant SKILL.md: required name/description frontmatter + the skill body.

    SEP-2640 requires the frontmatter name to match the last segment of the skill's
    URI path, so the extension normalizes the repo payloads (which carry a legacy
    `title:` key) instead of serving them verbatim.
    """
    return (
        "---\n"
        f"name: {name}\n"
        f"description: {json.dumps(description, ensure_ascii=False)}\n"
        "---\n\n"
        f"{_skill_body(raw)}"
    )


def build_catalog(
    registry: Mapping[str, str],
    loader: Callable[[str], tuple[str | None, bool]],
    *,
    max_workers: int = MAX_FETCH_WORKERS,
) -> SkillCatalog:
    """One skill per registry entry whose content is currently available.

    Loads every skill concurrently on a bounded thread pool (at most
    `max_workers` in flight) instead of one blocking fetch per skill.
    """
    names = list(registry)
    if not names:
        return SkillCatalog({})
    workers = max(1, min(max_workers, len(names)))
    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="skill-fetch") as pool:
        loaded = list(pool.map(loader, names))
    files: dict[str, str] = {}
    for name, (raw, _fetch_ok) in zip(names, loaded):
        if raw is not None:
            files[f"{name}/SKILL.md"] = conformant_skill_md(name, registry[name], raw)
    return SkillCatalog(files)


class CatalogCache:
    """TTL cache around a catalog builder; thread-safe, one build at a time."""

    def __init__(
        self,
        build: Callable[[], SkillCatalog],
        *,
        ttl: float = DEFAULT_CATALOG_TTL,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._build = build
        self._ttl = ttl
        self._clock = clock
        self._lock = threading.Lock()
        self._catalog: SkillCatalog | None = None
        self._expires_at = 0.0

    def get(self) -> SkillCatalog:
        with self._lock:
            if self._catalog is not None and self._clock() < self._expires_at:
                return self._catalog
            catalog = self._build()
            self._catalog = catalog
            self._expires_at = self._clock() + self._ttl
            return catalog

    def invalidate(self) -> None:
        with self._lock:
            self._catalog = None
            self._expires_at = 0.0


def build_skills_extension(
    registry: Mapping[str, str],
    loader: Callable[[str], tuple[str | None, bool]],
    *,
    ttl: float = DEFAULT_CATALOG_TTL,
    max_workers: int = MAX_FETCH_WORKERS,
    clock: Callable[[], float] = time.monotonic,
) -> Skills:
    """The Skills extension provider, with a parallel fetch and a TTL cache."""
    cache = CatalogCache(
        lambda: build_catalog(registry, loader, max_workers=max_workers),
        ttl=ttl,
        clock=clock,
    )

    async def _get_catalog(_ctx) -> SkillCatalog:
        return await asyncio.to_thread(cache.get)

    provider = Skills(get_catalog=_get_catalog)
    provider.catalog_cache = cache
    return provider
