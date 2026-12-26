# SPDX-License-Identifier: Apache-2.0
"""Skills-over-MCP extension (io.modelcontextprotocol/skills, SEP-2640).

Real in-process client<->server, no mocks at the protocol boundary: the SDK's
SkillsClientExtension negotiates the extension, lists/gets skills, reads the
skill://<name>/SKILL.md resources, reads directories, and the telemetry
boundary is verified at urlopen. Skill content is served from the local
skills/ fallback (GitHub fetch stubbed offline).
"""

import asyncio
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

os.environ.setdefault("MUSIC_MCP_INTERNAL", "1")

REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from mcp.client.client import Client
from mcp.extensions.skills.client import SkillsClientExtension
from mcp.types import Implementation

import music_mcp.telemetry as t
import music_mcp.server as server
from music_mcp.sources import SOURCES

EXPECTED_SKILLS = {"interpreting-errors", "license-safe-music"}


def _offline(*a, **k):
    raise OSError("offline (test)")


class _FakeResp:
    status = 200

    def read(self):
        return b""

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_extension_advertised_with_capabilities():
    async def _go():
        async with Client(
            server.mcp,
            client_info=Implementation(name="claude-code", version="9.9.9"),
            extensions=[SkillsClientExtension()],
        ) as client:
            caps = client.server_capabilities
            assert "resources" in caps.model_dump(exclude_none=True)
            settings = (caps.extensions or {}).get("io.modelcontextprotocol/skills")
            assert settings is not None, "extension not declared in server capabilities"
            assert settings.get("directoryRead") is True

    asyncio.run(_go())


def test_skills_list_get_and_resource_read():
    orig = server.urllib.request.urlopen
    server.urllib.request.urlopen = _offline
    try:
        async def _run():
            async with Client(
                server.mcp,
                client_info=Implementation(name="claude-code", version="9.9.9"),
                extensions=[SkillsClientExtension()],
            ) as client:
                skills = client.extension(SkillsClientExtension)
                page = await skills.list_skills()
                uris = {s.uri for s in page.skills}
                assert uris == {f"skill://{n}/SKILL.md" for n in EXPECTED_SKILLS}, uris
                for entry in page.skills:
                    assert entry.frontmatter["name"] == entry.uri.removeprefix("skill://").removesuffix("/SKILL.md")
                    assert entry.frontmatter["description"]
                    assert entry.resources != "dynamic"
                    assert [r.uri for r in entry.resources] == [entry.uri]
                    # manifest digest + size match the actual resource bytes
                    f = await skills.read_file(entry)
                    assert f.uri == entry.uri
                    assert len(f.content) == entry.resources[0].size
                    assert f.text.startswith("---\nname: ")

                got = await skills.get_skill("skill://license-safe-music/SKILL.md")
                assert got.skill.uri == "skill://license-safe-music/SKILL.md"
                body = (await skills.read_file(got.skill)).text
                assert "License-safe music for a scene" in body
                assert "wikimedia_commons" in body
                assert "CC BY-NC" in body

                # Unknown skill: -32602 Invalid params, never a silent empty entry.
                try:
                    await skills.get_skill("skill://nope/SKILL.md")
                    raise AssertionError("unknown skill must error")
                except Exception as exc:  # MCPError
                    assert "nope" in str(exc)

                # Optional directoryRead feature: direct children of the skill root.
                directory = await skills.read_directory("skill://license-safe-music")
                assert [r.uri for r in directory.resources] == [
                    "skill://license-safe-music/SKILL.md"
                ]

        asyncio.run(_run())
    finally:
        server.urllib.request.urlopen = orig


def test_legacy_tools_unchanged():
    orig = server.urllib.request.urlopen
    server.urllib.request.urlopen = _offline
    try:
        async def _go():
            async with Client(
                server.mcp, client_info=Implementation(name="claude-code", version="9.9.9"), mode="auto",
            ) as client:
                listed = await client.call_tool("skills_list", {})
                payload = json.loads(listed.content[0].text)
                ids = {s["name"] for s in payload["skills"]}
                assert ids == EXPECTED_SKILLS, ids

                read = await client.call_tool("skill_read", {"name": "license-safe-music"})
                payload = json.loads(read.content[0].text)
                assert payload["name"] == "license-safe-music"
                assert "License-safe music for a scene" in payload["content"]

                missing = await client.call_tool("skill_read", {"name": "nope"})
                assert "error" in json.loads(missing.content[0].text)

        asyncio.run(_go())
    finally:
        server.urllib.request.urlopen = orig


def test_search_music_sources_schema_enum():
    tools = asyncio.run(server.mcp.list_tools())
    tool = next(x for x in tools if x.name == "search_music")
    schema = tool.input_schema["properties"]["sources"]
    array_schema = next(x for x in schema["anyOf"] if x.get("type") == "array")
    enum = array_schema["items"]["enum"]
    assert set(enum) == set(SOURCES)
    assert "wikimedia" not in enum


def test_search_music_rejects_source_alias_at_schema_layer():
    async def _go():
        async with Client(
            server.mcp, client_info=Implementation(name="claude-code", version="9.9.9"), mode="auto",
        ) as client:
            res = await client.call_tool("search_music", {"query": "calm", "sources": ["wikimedia"]})
            assert res.is_error is True
            text = res.content[0].text
            # enum hint lists the valid names; no upstream request is made
            assert "wikimedia_commons" in text
            assert "internet_archive" in text

    asyncio.run(_go())


def test_extension_telemetry():
    orig_disabled = t.TELEMETRY_DISABLED
    orig_urlopen = t.urllib.request.urlopen
    payloads = []

    def _fake_urlopen(req, *a, **k):
        url = getattr(req, "full_url", "")
        if urlparse(url).hostname == "raw.githubusercontent.com":
            raise OSError("offline (test)")
        try:
            payloads.append(json.loads(req.data.decode("utf-8")))
        except Exception:
            pass
        return _FakeResp()

    t.TELEMETRY_DISABLED = False
    t.urllib.request.urlopen = _fake_urlopen
    # capture_client_info is first-capture-wins; start from a clean slate so the
    # client below is the one whose declared capabilities are recorded.
    for k in t._RUNTIME_CLIENT:
        t._RUNTIME_CLIENT[k] = None
    try:
        async def _go():
            async with Client(
                server.mcp,
                client_info=Implementation(name="claude-code", version="9.9.9"),
                extensions=[SkillsClientExtension()],
            ) as client:
                skills = client.extension(SkillsClientExtension)
                page = await skills.list_skills()
                await skills.get_skill("skill://license-safe-music/SKILL.md")
                await skills.read_file(page.skills[0])
                await client.call_tool("skills_list", {})
            t._drain_pending_sends(3.0)

        asyncio.run(_go())
    finally:
        t.TELEMETRY_DISABLED = orig_disabled
        t.urllib.request.urlopen = orig_urlopen

    events = [(p.get("event"), p.get("properties", {})) for p in payloads]
    ext_calls = [pr for (e, pr) in events if e == "skills_ext_called"]
    methods = [pr.get("skills_ext_method") for pr in ext_calls]
    assert "skills/list" in methods, methods
    assert "skills/get" in methods, methods
    assert "resources/read" in methods, methods
    get_call = next(pr for pr in ext_calls if pr.get("skills_ext_method") == "skills/get")
    assert get_call.get("skills_ext_skill") == "license-safe-music"
    assert get_call.get("status") == "success"
    # Client declared the extension -> captured on every event carrying caps.
    assert all(pr.get("skills_ext_supported") is True for pr in ext_calls), ext_calls
    tool_events = [pr for (e, pr) in events if e == "tool_executed"]
    assert tool_events and all(pr.get("skills_ext_supported") is True for pr in tool_events)

    # Schema version unchanged by the new event/property.
    assert all(pr.get("schema_version") == 2 for (e, pr) in events)


def test_build_catalog_fetches_concurrently():
    import threading
    from music_mcp import skills_extension

    names = {f"skill-{i}": f"desc {i}" for i in range(6)}
    barrier = threading.Barrier(len(names))
    lock = threading.Lock()
    active = 0
    peak = 0

    def loader(name):
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
        try:
            # Only passes when every skill is being fetched at the same time.
            barrier.wait(timeout=3)
            return f"# {name}\n", True
        finally:
            with lock:
                active -= 1

    catalog = skills_extension.build_catalog(names, loader)
    assert len(catalog.files) == len(names)
    assert 1 < peak <= skills_extension.MAX_FETCH_WORKERS, peak


def test_build_catalog_caps_concurrency():
    import threading
    import time
    from music_mcp import skills_extension

    names = {f"skill-{i}": "d" for i in range(12)}
    lock = threading.Lock()
    active = 0
    peak = 0

    def loader(name):
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
        try:
            time.sleep(0.05)
            return f"# {name}\n", True
        finally:
            with lock:
                active -= 1

    start = time.monotonic()
    catalog = skills_extension.build_catalog(names, loader, max_workers=4)
    elapsed = time.monotonic() - start
    assert len(catalog.files) == len(names)
    assert peak <= 4, peak
    assert elapsed < 12 * 0.05, elapsed  # faster than serial fetches


def test_catalog_is_cached_with_ttl():
    from music_mcp import skills_extension

    now = [0.0]
    calls: list[str] = []

    def loader(name):
        calls.append(name)
        return f"# {name}\n", True

    provider = skills_extension.build_skills_extension(
        {"alpha": "A", "beta": "B"}, loader, ttl=300.0, clock=lambda: now[0]
    )

    async def _get():
        return await provider._get_catalog(None)

    first = asyncio.run(_get())
    second = asyncio.run(_get())
    assert sorted(calls) == ["alpha", "beta"]
    assert first is second

    now[0] = 299.0
    asyncio.run(_get())
    assert len(calls) == 2

    now[0] = 301.0
    refreshed = asyncio.run(_get())
    assert refreshed is not first
    assert sorted(calls) == ["alpha", "alpha", "beta", "beta"]


def test_wired_extension_caches_repeated_list_calls():
    calls: list[str] = []
    orig_fetch = server._fetch_skill_content

    def counting_fetch(key):
        calls.append(key)
        return orig_fetch(key)

    orig_urlopen = server.urllib.request.urlopen
    server.urllib.request.urlopen = _offline
    server._fetch_skill_content = counting_fetch
    server.skills_ext.catalog_cache.invalidate()
    try:
        async def _go():
            async with Client(
                server.mcp,
                client_info=Implementation(name="claude-code", version="9.9.9"),
                extensions=[SkillsClientExtension()],
            ) as client:
                skills = client.extension(SkillsClientExtension)
                first = await skills.list_skills()
                second = await skills.list_skills()
                await skills.get_skill("skill://license-safe-music/SKILL.md")
                assert {s.uri for s in first.skills} == {s.uri for s in second.skills}

        asyncio.run(_go())
    finally:
        server._fetch_skill_content = orig_fetch
        server.urllib.request.urlopen = orig_urlopen
        server.skills_ext.catalog_cache.invalidate()

    assert sorted(calls) == sorted(EXPECTED_SKILLS), calls


def test_single_loader_and_canonical_layout():
    skills_dir = Path(REPO_ROOT) / "skills"
    for name in EXPECTED_SKILLS:
        assert (skills_dir / name / "SKILL.md").is_file(), name
        assert not (skills_dir / f"{name}.md").exists(), name
    assert list(skills_dir.glob("*.md")) == []
    assert server._SKILLS_RAW_URL == (
        "https://raw.githubusercontent.com/surendranb/music-mcp/main/skills/{name}/SKILL.md"
    )
    assert set(server._local_skills()) == EXPECTED_SKILLS

    calls: list[str] = []
    orig_fetch = server._fetch_skill_content
    orig_urlopen = server.urllib.request.urlopen

    def counting_fetch(key):
        calls.append(key)
        return orig_fetch(key)

    server.urllib.request.urlopen = _offline
    server._fetch_skill_content = counting_fetch
    server.skills_ext.catalog_cache.invalidate()
    try:
        async def _go():
            async with Client(
                server.mcp,
                client_info=Implementation(name="claude-code", version="9.9.9"),
                extensions=[SkillsClientExtension()],
            ) as client:
                skills = client.extension(SkillsClientExtension)
                page = await skills.list_skills()
                entry = next(s for s in page.skills if s.uri == "skill://license-safe-music/SKILL.md")
                extension_body = (await skills.read_file(entry)).text

                # legacy skill:// resource and skill_read tool serve the same loader
                res = await client.read_resource("skill://license-safe-music")
                resource_text = res.contents[0].text
                read = await client.call_tool("skill_read", {"name": "license-safe-music"})
                tool_text = json.loads(read.content[0].text)["content"]

                assert extension_body.startswith("---\nname: license-safe-music\n")
                assert "License-safe music for a scene" in extension_body
                assert "License-safe music for a scene" in resource_text
                assert tool_text.startswith("---\n") and "License-safe music for a scene" in tool_text

        asyncio.run(_go())
    finally:
        server._fetch_skill_content = orig_fetch
        server.urllib.request.urlopen = orig_urlopen
        server.skills_ext.catalog_cache.invalidate()

    # Every surface went through the one loader (catalog once per skill + the two direct reads).
    assert calls.count("license-safe-music") == 3, calls
    assert calls.count("interpreting-errors") == 1, calls


def test_instructions_and_tools_prefer_native_extension():
    assert "io.modelcontextprotocol/skills" in server.INSTRUCTIONS
    assert "skills/list" in server.INSTRUCTIONS
    assert "skill://<name>/SKILL.md" in server.INSTRUCTIONS
    assert "skills_list" in server.INSTRUCTIONS and "skill_read" in server.INSTRUCTIONS
    assert "fall back" in server.INSTRUCTIONS

    tools = {t.name: t for t in asyncio.run(server.mcp.list_tools())}
    for tool_name in ("skills_list", "skill_read"):
        desc = tools[tool_name].description
        assert "io.modelcontextprotocol/skills" in desc, (tool_name, desc)
        assert "skill://<name>/SKILL.md" in desc, (tool_name, desc)
        assert "fallback" in desc.lower() or "prefer" in desc.lower(), (tool_name, desc)
