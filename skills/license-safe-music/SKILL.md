---
title: License-safe music for a scene
description: "Pick commercially safe background music from the library: filter by CC0/CC BY licence, name the right sources, and match the scene mood/BPM."
---

# License-safe music for a scene

Use this skill when the user asks for a track for a video, podcast, reel, ad
or game and the use is commercial (or unknown). The server returns license and
attribution on every hit; this skill is how to pick a commercially safe one.

## 1. Know what you can filter on

`search_music` takes only `query`, `sources`, `limit` (1–50, default 10) and
`intent`. There is **no** `license`, `bpm`, `vocals` or `duration` parameter —
filtering on those is done by **you** over the hits returned:

| Want to filter by | How |
|---|---|
| licence | read the `license` field of each hit (section 3) |
| source | pass `sources=[...]` with exact names (section 2) |
| BPM | `extra.bpm` on `incompetech` hits only (section 5) |
| no vocals / duration | query wording + the `title`, `duration`, `extra.feel` fields (section 6) |

Always pass `intent`: a plain-English sentence of the use, e.g.
`intent="calm background bed for a beauty-salon anniversary reel, commercial
use, no vocals"`. It does not change the search results.

## 2. Source names (the only accepted values)

`sources` accepts exactly these five names; anything else is rejected by the
tool schema:

| `sources` value | Key needed | Good for | Licence family it returns |
|---|---|---|---|
| `internet_archive` | none | netlabel / Free Music Archive albums, broad genres | CC0 / CC BY / CC BY-SA / CC BY-NC / CC BY-ND, or `See item page` |
| `wikimedia_commons` | none | classical, ambient, field recordings, loops | CC0 / Public domain / CC BY / CC BY-SA, or `See file page` |
| `incompetech` | none | 1,400+ Kevin MacLeod tracks, every mood, **CC BY 4.0 only** | `CC BY 4.0` |
| `jamendo` | `MUSIC_MCP_JAMENDO_CLIENT_ID` | large CC catalogue | CC BY / CC BY-SA / CC BY-NC-SA / CC BY-ND |
| `freesound` | `MUSIC_MCP_FREESOUND_TOKEN` | loops and short sounds | CC0 / CC BY / CC BY-NC |

- Write `wikimedia_commons`, not `wikimedia`, `commons` or `archive` — the
  schema enum rejects aliases.
- Keyless sources are `internet_archive`, `wikimedia_commons`, `incompetech`.
  If `jamendo` or `freesound` has no key, the result lists them under
  `skipped` with `reason: "key_required"` — that is not an error. Tell the
  user once (env var name + free signup site are in the `hint`) and continue
  with the keyless sources.
- When the user wants a guaranteed commercially safe pick and no key is
  configured, `incompetech` is the simplest: every hit is `CC BY 4.0`, so one
  attribution line is all you need.

## 3. Licence filter: what is commercially safe

Every hit carries `license` and `license_url`. Classify the `license` string:

| `license` value looks like | Commercial use | What the user must do |
|---|---|---|
| `CC0 / Public Domain`, `CC0`, `Public domain` | **allowed**, no condition | nothing required; crediting is good practice |
| `CC BY 4.0`, `CC BY 3.0`, `CC BY 2.0` … | **allowed** | credit the `attribution` string verbatim |
| `CC BY-SA 4.0`, `CC BY-SA 3.0` … | **allowed** | credit verbatim **and** any adaptation must be shared under the same licence — say so |
| `CC BY-NC …`, `CC BY-NC-SA …`, `CC BY-NC-ND …`, `CC BY-NC-ND` | **not allowed** | drop this hit for commercial use |
| `CC BY-ND …` | allowed verbatim only | credit verbatim; no editing/remixing/remixing-into-a-video-track if it modifies the work |
| `See item page`, `See file page`, `See sound page`, bare `CC` | **unverified** | do not recommend as commercially safe; open `page_url` or pick another hit |

Match on the whole token: `CC BY` is not a match for `CC BY-NC` and
`CC BY-SA` is a superset of `CC BY` — test for `NC` first, then `ND`, then
`CC BY-SA`, then `CC BY`, then `CC0`/`Public domain`.

Freesound returns its licence as a Creative Commons URL or name (e.g.
`http://creativecommons.org/publicdomain/zero/1.0/`,
`.../licenses/by/4.0/`, `.../licenses/by-nc/4.0/`) — apply the same rule to
the URL (`zero` = CC0, `by` = CC BY, `by-nc` = non-commercial).

## 4. Attribution

- Never invent a licence or an attribution. Every hit already has an
  `attribution` string and a `license_url`; relay them **verbatim**.
- **CC BY / CC BY-SA** — the attribution is mandatory. Put it in the video
  description, podcast show notes or credits screen exactly as returned, and
  give the user the `license_url` too.
- **CC0 / Public Domain** — no credit required. You may still include the
  `attribution` string as a courtesy.
- **incompetech** hits are all `CC BY 4.0` with `license_url`
  `https://creativecommons.org/licenses/by/4.0/` — the attribution returned
  is the credit line to paste (`"<title> — Kevin MacLeod (CC BY 4.0, via
  incompetech.com)"`).

## 5. Scene, mood and BPM phrasing

Put the scene into `query` as **mood + genre/instrument + purpose** — 2–4
plain words, never a song or artist name. Every source is a keyword search,
so extra words narrow the result (archive.org matches all words).

| Scene | Query to try | Aim for BPM (incompetech `extra.bpm`) |
|---|---|---|
| podcast intro / calm bed | `calm ambient piano instrumental` | 60–100 |
| beauty / salon / lifestyle reel | `soft relaxing acoustic instrumental` | 70–100 |
| social story, upbeat promo | `upbeat energetic pop instrumental` | 100–130 |
| trailer / action | `epic cinematic trailer` | 120–150+ |
| vlog / nostalgia | `warm acoustic folk` | 80–110 |
| medieval / game tavern | `medieval tavern lute` | any |
| lo-fi study | `lo-fi beats chill` | 70–95 |

BPM is only in the hits' metadata for `incompetech`: `extra.bpm` is a string
of digits, and `"0"` means the catalogue has no BPM for that track. For the
other sources there is no BPM field — convey tempo with query words (`fast`,
`driving`, `upbeat` vs `slow`, `calm`, `ambient`) and check `extra.feel`
(incompetech only, e.g. `"Calming, Relaxed"`). If the user gave a BPM target,
search `incompetech` with the scene words, then keep hits whose `extra.bpm`
is within about ±10 of the target.

## 6. No vocals, and matching a duration

- **No vocals:** there is no server-side filter. Put `instrumental` in the
  query, avoid words like `song`, `vocal`, `choir`, and check the hit's
  `title` and `extra.feel` for vocal hints. When unsure, open `page_url`
  before recommending.
- **Duration:** `duration` is in **seconds** on every hit except
  `internet_archive` (where it is `null`). Raise `limit` (up to 50) and pick
  the hits closest to the target length; for an intro/outro bed look for
  15–60 s, for a reel the reel length ±3 s. If the track is far too long,
  say so and suggest trimming or ask for another search.

## 7. Worked flow

1. `list_sources` — see which sources are configured (keyless ones always are).
2. `search_music(query="calm ambient piano instrumental",
   sources=["incompetech", "wikimedia_commons", "internet_archive"],
   limit=15, intent="calm background bed for a podcast, commercial use,
   no vocals")`.
3. Drop every hit whose `license` is non-commercial (`NC`), no-derivatives
   (`ND`, unless used verbatim), or unverified (`See … page`).
4. Keep 3 candidates that match the mood/BPM/duration; prefer `CC0` when the
   user wants zero obligations, `CC BY`/`CC BY 4.0` otherwise.
5. Show each candidate with: title, artist, duration, `page_url`,
   `audio_url`, `license`, `license_url` and the `attribution` string
   verbatim — and state whether credit is mandatory.
6. If `hits` is empty or a source was `skipped`, read the
   `interpreting-errors` skill before retrying — use the native Skills
   extension (`skills/list` → `skill://interpreting-errors/SKILL.md`) when
   available, otherwise `skills_list` → `skill_read`. Broaden the query or
   drop `sources` rather than repeating it.

## 8. What never to do

- Never recommend a `CC BY-NC` or `See … page` track as commercially safe.
- Never invent a licence, a licence URL or an attribution line.
- Never pass `wikimedia`, `archive`, `commons` or any alias in `sources` —
  use the five exact enum names from section 2.
- Never assume `jamendo` only returns CC BY / CC BY-SA: read each hit's
  `license` — non-commercial variants come back too.
