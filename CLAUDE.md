# Working on ha-koko-analytics

Home Assistant custom integration (HACS) for WordPress sites running the
Koko Analytics plugin. Domain: `koko_analytics`.

## Rules

- **Public repository, no personal context.** Never commit a real site name,
  address, username, password or application password: not in code, tests,
  fixtures, screenshots or docs. Use `example.com` and `blog.example.org`.
  Fixtures use invented post titles and referrers.
- **No links to Claude conversations.** No `claude.ai/code/...` URL and no
  `Claude-Session:` line in commit messages, PR titles, PR bodies or release
  notes. CI (`pr-rules.yml`) fails if one is found.
- **Every PR bumps `version` in `custom_components/koko_analytics/manifest.json`**
  (SemVer, above the latest `v*` tag). Merging the PR tags `v<version>` and
  publishes a GitHub release with the PR title and body as notes, so write
  the PR body as release notes. `0.0.x` and `-pre` versions are pre-releases.
- Do not use the Koko Analytics logo or brand. The icon in `docs/brand/` is
  original artwork; README says the project is not affiliated with ibericode.
- Code and comments in English.
- **Every PR keeps docs, notes and labels in English and French**
  (`pr-rules.yml` checks it):
  - `README.md` and `README.fr.md` change together;
  - each PR that touches the integration or the card adds a version entry to
    `CHANGELOG.md` and `CHANGELOG.fr.md`;
  - the PR body is the release note: English first, then a `## Français`
    section with the same content;
  - built-in docs are translated too: `strings.json` = `translations/en.json`,
    with `translations/fr.json` complete (`tests/test_translations.py`),
    including config-flow `data_description`, action fields and errors;
    every card and editor label and helper is in `frontend/src/localize.ts`
    in `en` and `fr` (`frontend/test/localize.test.ts`).

## Koko Analytics API

- Supported: Koko Analytics **2.0 or later**. The REST namespace is still
  `koko-analytics/v1` in 2.x.
- Always send `start_date` and `end_date` (`YYYY-MM-DD`, site timezone).
- `/realtime` counts the last 5 minutes by default: pass `since` as
  `@<unix timestamp>`: the plugin's strtotime() check rejects a bare number
  (HTTP 400). A realtime failure must not fail the whole update.
- `/totals` may return numbers as strings: cast to `int`.
- `/posts` items with `post_id == 0` are plain paths (for example `/`).
- Responses are cached 60 s by the plugin: never poll faster.
- One `/stats` call over 60 days feeds every period sensor; with `/posts`,
  `/referrers` and `/realtime` that makes 4 calls per update.
- Tests that fire a scheduled refresh must await
  `hass.async_block_till_done(wait_background_tasks=True)`.

## Lovelace card

- Source in `frontend/` (TypeScript + Lit, bundled by esbuild). The build
  goes to `custom_components/koko_analytics/dist/`, which is git-ignored:
  CI builds it to check it, and the release workflow builds it into the zip.
- `frontend.py` serves it at `/koko_analytics_static/<content hash>/...`
  and loads it with `add_extra_js_url`; `frontend`, `http` and
  `websocket_api` are `after_dependencies`, so tests run without them.
- The card reads live values from the sensors and the daily series from the
  `koko_analytics/stats` websocket command, which also maps statistic keys
  to entity ids. `koko_analytics/entries` feeds the editor.
- Period comparison: `koko_analytics/stats` takes `compare` (`previous` or
  `year`, which is 52 weeks earlier to keep weekdays) and returns
  `previous_days`, zero-filled to the same length as `days`. Ranges that end
  before today are cached in `hass.data` (they never change).
- Card commands: `cd frontend && npm ci && npm run typecheck && npm test &&
  npm run build`.

## Action

- `services.py`: `koko_analytics.get_stats` (`SupportsResponse.ONLY`),
  targeted by `config_entry_id` or `device_id`; registered in `async_setup`.
  Fields are described in `services.yaml` and translated in `strings.json`.

## Layout and commands

- `custom_components/koko_analytics/`: the integration; `brand/` holds the
  PNG icons read by Home Assistant 2026.3+.
- `docs/brand/`: SVG sources. PNGs are rendered from them (256 px high,
  `@2x` at 512 px).
- `tests/`: pytest with `pytest-homeassistant-custom-component`.
- Lint: `ruff check . && ruff format --check .`; tests: `pytest`.
- Python 3.14 (required by current Home Assistant).
