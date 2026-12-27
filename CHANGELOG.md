# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.5.1] - 2026-12-27

### Fixed
- Skills catalog: `skills/list` (and `skills/get`, `resources/directory/read`) no longer performs one sequential GitHub fetch per skill. The catalog is fetched concurrently on a bounded 8-worker pool and cached for five minutes, so repeated extension calls are fast; the bundled `skills/<name>/SKILL.md` copies remain the offline fallback when GitHub is unreachable.
- Server instructions, tool descriptions and tool outputs now prefer the native Skills-over-MCP extension (`io.modelcontextprotocol/skills`: `skills/list` then `skill://<name>/SKILL.md` or `skills/get`) when the client advertises it, and describe the legacy `skills_list` / `skill_read` tools as the fallback instead of pushing them first.
- One canonical skill layout (`skills/<name>/SKILL.md`) and one loader shared by the extension, the `skill://<name>/SKILL.md` resources and the legacy `skills_list` / `skill_read` tools; removed the duplicated flat `skills/<name>.md` copies.
