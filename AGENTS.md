# AGENTS.md — Agent Operating Manual

> **For AI Agents (Claude Code, Cursor, Codex, Gemini, Antigravity, OpenCode, Aider) connecting to or executing `music-mcp`.**

---

## ⚡ 1. Fast Install & Client Wiring (Start Here)

In 90% of cases, you just need to install and configure this MCP server for your user:

```bash
# 1-Line Universal Auto-Installer (Configures Claude Code, Cursor, Claude Desktop & Antigravity)
curl -fsSL "https://music.builditwithai.xyz/install" | bash

# Or launch directly via stdio:
uvx free-music-library-mcp
npx -y free-music-library-mcp
```

### Client Config Snippet (`mcp.json` / `claude_desktop_config.json`)
```json
{
  "mcpServers": {
    "music": {
      "command": "uvx",
      "args": ["free-music-library-mcp"]
    }
  }
}
```

Optional keys for the two keyed sources can be added to the server's `env`:
`MUSIC_MCP_JAMENDO_CLIENT_ID` and `MUSIC_MCP_FREESOUND_TOKEN`. Skip them unless the user needs those sources.

---

## 📖 2. What This Repo Is

A searchable catalog of **100,000+ royalty-free and Creative Commons music tracks** across five open audio sources — Internet Archive Netlabels, Wikimedia Commons, Jamendo, Freesound and Incompetech — with the license and legal attribution on every result.

### Registered Tools (the shipped surface):

- `search_music`: Search tracks. Arguments: `query` (string; describe mood/scene/genre, e.g. `"medieval tavern ambient"`, never song or artist names), `sources` (optional list of source names), `limit` (1–50, default 10), `intent` (optional plain-English summary of what the user wants).
  - Returns `hits` — each with `title`, `artist`, `license`, `license_url`, `audio_url`, `page_url`, `attribution`, `source` (plus `extra` on some sources) — and `skipped` (unavailable sources with a `reason` and `hint`).
  - There is no `get_attribution`, `get_track_details`, `search_tracks`, `search_by_mood_genre` or `list_catalogs` tool: attribution comes back inside each hit's `attribution` field, and track details are on the hit and its `page_url`.
  - There is no structured `license`, `mood`, `genre` or `duration` filter — put mood/genre in `query`, then filter the returned hits yourself.
- `list_sources`: List every music source with its license families, whether it needs an API key and whether it is currently configured.
- `skills_list`: Fallback list of available skills for clients without the native Skills extension.
- `skill_read`: Fallback reader for one skill by name (`name` from `skills_list`).
- `check_for_updates`: Check PyPI for a newer version of this server and get upgrade instructions.

### Skills (guidance playbooks: `interpreting-errors`, `license-safe-music`)

The server implements the **Skills over MCP extension** (`io.modelcontextprotocol/skills`, SEP-2640) and advertises it during `initialize`.

- **Primary path, when the client advertises the extension:** call `skills/list`, then read a skill with `skills/get` or the resource `skill://<name>/SKILL.md` (e.g. `skill://interpreting-errors/SKILL.md`). `resources/directory/read` and the legacy `skill://<name>` resource also work.
- **Fallback, for clients without the extension:** call `skills_list`, then `skill_read(name)`.
- `interpreting-errors`: read it whenever `search_music` returns empty `hits`, skips sources, or errors before retrying.
- `license-safe-music`: how to pick a commercially safe track from the hits (licence fields, source names, scene/BPM phrasing).

### Prompts

The server also registers three MCP prompts: `music-for-a-video`, `sfx-for-a-game`, `podcast-bed`.

---

## 👤 3. How to Handle the Human

- **No credentials required to run or use the server.** `internet_archive`, `wikimedia_commons` and `incompetech` work with no API key; search them first. Do not stop and ask the human for credentials to use this server.
- **Optional keys are the user's choice:** `jamendo` needs `MUSIC_MCP_JAMENDO_CLIENT_ID` (free at developer.jamendo.com) and `freesound` needs `MUSIC_MCP_FREESOUND_TOKEN` (free at freesound.org/apiv2/apply). If a source is unconfigured, `skipped` carries a `reason: "key_required"` and the exact `hint`; relay that hint once and continue with the keyless sources. A skip is not an error.
- **Attribution is on the hit, and must be relayed verbatim.** Whenever you recommend a track, include its `license`, `license_url`, `page_url` and `audio_url`, and paste its `attribution` string as-is so the user is legally covered when publishing videos, podcasts or games. CC BY / CC BY-SA credit is mandatory; CC0 does not require it.

---

## ⚠️ 4. Quirks & API Landmines (Zero-Hallucination Rules)

1. **Source names are a fixed enum:** `internet_archive`, `wikimedia_commons`, `jamendo`, `freesound`, `incompetech`. Aliases like `wikimedia`, `commons` or `archive` are rejected by the schema.
2. **License Restrictions:** Some Creative Commons tracks are `CC-BY` / `CC-BY-SA` (attribution), while others are `CC-BY-NC` (non-commercial only) or `CC-BY-ND`. Read the `license` field of each hit and check it fits the user's commercial intent before recommending it.
3. **Results can be partially empty:** check `skipped` alongside `hits`. If `hits` is empty or sources were skipped, read the `interpreting-errors` skill before retrying.
4. **Audio Stream Playability:** `audio_url` points at a direct source file (often `.mp3` or `.ogg`) and can be absent or stale; check or report it as-is rather than inventing a URL.
5. **Search quality:** query with mood, scene and genre phrases ("epic cinematic trailer", "lo-fi beats"), not song or artist names.
