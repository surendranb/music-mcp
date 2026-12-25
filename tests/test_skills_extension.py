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
