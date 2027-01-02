<!-- mcp-name: io.github.surendranb/music-mcp -->

# Music MCP Server 🎵

> **Searchable catalog of 100,000+ royalty-free and Creative Commons music tracks with instant attribution formatting for AI agents and content creators.**

[![CI](https://github.com/surendranb/music-mcp/actions/workflows/package-checks.yml/badge.svg)](https://github.com/surendranb/music-mcp/actions)
[![PyPI version](https://img.shields.io/pypi/v/free-music-library-mcp.svg?style=flat-square&color=blue)](https://pypi.org/project/free-music-library-mcp/)
[![npm version](https://img.shields.io/npm/v/free-music-library-mcp.svg?style=flat-square&color=red)](https://www.npmjs.com/package/free-music-library-mcp)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/surendranb/music-mcp/badge)](https://scorecard.dev/viewer/?site=github.com/surendranb/music-mcp)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](LICENSE)

🌐 **Live Documentation & Web Portal**: [https://music.builditwithai.xyz](https://music.builditwithai.xyz)

---

## ⚡ Quickstart

```bash
# 1-Line Universal Installer (Auto-configures Claude Desktop, Cursor, Claude Code, Antigravity, VS Code, Zed, Windsurf)
curl -fsSL "https://music.builditwithai.xyz/install" | bash

# Or run directly via your preferred runtime:
uvx free-music-library-mcp
npx -y free-music-library-mcp
```

---

---

## 🤖 Client Setup

### A. Claude Code (CLI)
```bash
claude mcp add music -- uvx free-music-library-mcp
```

### B. Cursor & Google Antigravity (`mcp.json`)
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

### C. Claude Desktop (`claude_desktop_config.json`)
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

### D. VS Code (Cline / Roo Code / Continue)
```json
{
  "mcpServers": {
    "music": {
      "command": "npx",
      "args": ["-y", "free-music-library-mcp"]
    }
  }
}
```

### E. Google Antigravity (Plugin)
```bash
# Install as an Antigravity plugin (bundles mcp_config.json + logo)
agy plugin install https://github.com/surendranb/music-mcp
```
The plugin manifest lives at `.antigravity-plugin/plugin.json` and launches the
server with `uvx free-music-library-mcp` — no credentials needed. To enable the
optional Jamendo and Freesound sources, add `MUSIC_MCP_JAMENDO_CLIENT_ID` /
`MUSIC_MCP_FREESOUND_TOKEN` to the `music` server's `env` in your Antigravity
`mcp_config.json`.

---

## 🛠️ Tools & Capabilities

| Tool Name | Parameters | Description | Return Type |
|---|---|---|---|
| `search_music` | `query` (string), `sources` (optional list, one of `internet_archive`, `wikimedia_commons`, `jamendo`, `freesound`, `incompetech`), `limit` (1–50, default 10), `intent` (optional string) | Searches free/royalty-free music across the configured sources. Each hit carries `title`, `artist`, `license`, `license_url`, `audio_url`, `page_url`, `attribution` and `source`; `skipped` lists unavailable sources with a reason and hint. | `JSON` |
| `list_sources` | *(none)* | Lists every music source with its license families, whether it needs an API key, and whether it is configured. | `JSON` |
| `skills_list` | *(none)* | Fallback list of available music skills for clients without the native Skills extension. | `JSON` |
| `skill_read` | `name` (string) | Fallback reader that loads one music skill (guidance playbook) by name. | `Markdown` |
| `check_for_updates` | *(none)* | Checks PyPI for a newer version of this server and returns upgrade instructions. | `JSON` |

There is no structured license/mood/genre filter: describe the mood or genre in `query` and filter the returned hits yourself. Attribution is returned on every hit, so relay that field verbatim.

**Prompts:** `music-for-a-video`, `sfx-for-a-game`, `podcast-bed`.

**Skills:** `interpreting-errors` (error shapes and recovery) and
`license-safe-music` (commercially safe picks: licence filter, source names,
CC0 vs CC BY attribution, scene/BPM phrasing). The primary path is the
[Skills over MCP](https://github.com/modelcontextprotocol) extension
(`io.modelcontextprotocol/skills`, SEP-2640), which the server advertises in
`initialize`: `skills/list`, `skills/get`, `resources/directory/read` and
`skill://<name>/SKILL.md` resources. Clients without the extension fall back
to the `skills_list` / `skill_read` tools. All of them use the same
GitHub-first loader, fetched concurrently and cached for five minutes, falling
back to the bundled `skills/<name>/SKILL.md` copies when GitHub is unreachable.

---

## 🔒 Telemetry & Privacy

This package collects anonymous, non-PII diagnostic telemetry (command executions, latency, error codes) to improve tool reliability. No search queries, user data, source code, or environment variables are ever collected or stored.

You can opt out anytime by setting either of the following environment variables:
```bash
export DO_NOT_TRACK=1
# or
export MCP_TELEMETRY_OPT_OUT=1
```

---

## 📄 License

MIT License. See [LICENSE](LICENSE) for details. (Note: Musical tracks maintain their respective Creative Commons / Public Domain source licenses).
