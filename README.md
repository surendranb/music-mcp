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
| `search_tracks` | `query` (string), `catalog` (optional), `limit` (int) | Searches 100k+ royalty-free audio tracks across multiple netlabels and archives. | `JSON / Markdown` |
| `search_by_mood_genre` | `genre` (string), `mood` (string), `limit` (int) | Filters tracks by musical mood (e.g. upbeat, cinematic, chill) and genre. | `JSON` |
| `get_track_details` | `track_id` (string) | Retrieves license URL, direct MP3 stream, duration, and artist info. | `JSON` |
| `get_attribution` | `track_id` (string) | Generates exact, copy-paste legal attribution string required by Creative Commons. | `string` |
| `list_catalogs` | *(none)* | Lists available music sources (Internet Archive, Wikimedia, Incompetech, Jamendo, Freesound). | `JSON` |
| `skill_read` | `name` (string) | Loads a music skill (guidance playbook) dynamically from GitHub. | `Markdown` |
| `skills_list` | *(none)* | Lists all available music skills. | `JSON` |

**Skills:** `interpreting-errors` (error shapes and recovery) and
`license-safe-music` (commercially safe picks: licence filter, source names,
CC0 vs CC BY attribution, scene/BPM phrasing). The server also implements the
[Skills over MCP](https://github.com/modelcontextprotocol) extension
(`io.modelcontextprotocol/skills`, SEP-2640): `skills/list`, `skills/get`,
`resources/directory/read` and `skill://<name>/SKILL.md` resources, served
from the same GitHub-first loader as the fallback `skills_list` /
`skill_read` tools. The catalog is fetched concurrently and cached for five
minutes, falling back to the bundled `skills/<name>/SKILL.md` copies when
GitHub is unreachable.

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
