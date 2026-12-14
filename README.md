# Koko Analytics for Home Assistant

**English** · [Français](README.fr.md)

[![CI](https://github.com/lunarok/ha-koko-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/lunarok/ha-koko-analytics/actions/workflows/ci.yml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)

A Home Assistant integration that brings the statistics of WordPress sites
using the [Koko Analytics](https://wordpress.org/plugins/koko-analytics/)
plugin into Home Assistant: one device per site, set up from the UI.

## Features

- Set up from the UI, one device per site, with a WordPress application
  password or anonymously for a public dashboard.
- Re-authentication when the application password is revoked, and
  reconfiguration of the URL and account.
- One grouped update per site (4 API calls), every 5 minutes by default.

| Entity | Notes |
|---|---|
| Visitors today, Pageviews today | `total_increasing`, reset at midnight in the site's timezone |
| Visitors 7 days, Pageviews 7 days | `change` attribute: % versus the previous 7 days |
| Visitors 30 days, Pageviews 30 days | `change` attribute: % versus the previous 30 days |
| Pageviews last hour | Realtime count from Koko Analytics |
| Top post (7 days) | Title; `posts` attribute lists `title`, `url`, `visitors`, `pageviews` |
| Top referrer (7 days) | Domain; `referrers` attribute lists `referrer`, `url`, `visitors`, `pageviews` |
| Visitors/Pageviews yesterday, this month | Disabled by default |
| Connection | Diagnostic: the site and its API answer |

The `posts` and `referrers` lists are not stored in the recorder database.

Home Assistant shows units (`visitors`, `pageviews`) in English whatever the
language: Home Assistant does this to keep statistics stable.

**Options:** update interval (1 to 60 minutes) and number of posts and
referrers kept (1 to 100, default 10).

## Lovelace card

![Koko Analytics card](docs/card.png)

The integration ships its own card: nothing to add to your dashboard
resources. Edit a dashboard, choose *Add card* and pick **Koko Analytics**,
then choose the site in the visual editor.

- Header with the site name and the pageviews of the last hour (the dot
  pulses when there are some).
- Visitors and pageviews today, over 7 days and over 30 days, with the
  change versus the previous period.
- Chart of the last 7, 30 or 90 days, in bars or lines, with a tooltip.
- Period comparison: totals of the chart period with their change, and the
  earlier period drawn as dashed lines (also in the tooltip). Compare with the
  days just before, or with the same days a year earlier (52 weeks before, so
  that weekdays match). Past periods are read once and kept in memory.
- Top posts and top referrers, linked to the post or the referrer.
- Follows the Home Assistant theme, dark mode included; English and French.

```yaml
type: custom:koko-analytics-card
entry: 01JEXAMPLEENTRYID       # set by the visual editor
title: My blog                 # optional, defaults to the site name
period: 30                     # 7, 30 or 90
chart_type: bar                # bar or line
compare: previous              # previous, year or none
show_chart: true
show_posts: true
show_referrers: true
max_items: 5
```

## Action: `koko_analytics.get_stats`

Reads the statistics of a site over any period and returns them to the
automation or script that called it.

| Field | Default | Notes |
|---|---|---|
| `config_entry_id` or `device_id` | | The site, or its device |
| `start_date`, `end_date` | last 7 days | Dates in the site's timezone, both included |
| `group` | `day` | `day` or `month` |
| `include` | `[totals]` | Any of `totals`, `posts`, `referrers` |
| `limit` | 10 | Number of posts and referrers (1 to 100) |

The response holds `site`, `url`, `start_date`, `end_date`, `group`, the
`stats` rows (`date`, `visitors`, `pageviews`) and what `include` asked for.

Weekly report every Monday morning:

```yaml
triggers:
  - trigger: time
    at: "08:00:00"
conditions:
  - condition: time
    weekday: mon
actions:
  - action: koko_analytics.get_stats
    data:
      device_id: 0123456789abcdef0123456789abcdef
      start_date: "{{ (now() - timedelta(days=7)).date() }}"
      end_date: "{{ (now() - timedelta(days=1)).date() }}"
      include: [totals, posts]
      limit: 3
    response_variable: report
  - action: notify.notify
    data:
      title: "{{ report.site }}: last week"
      message: >-
        {{ report.totals.visitors }} visitors, {{ report.totals.pageviews }} pageviews.
        Top posts: {{ report.posts | map(attribute='title') | join(', ') }}
```

## Requirements

- Home Assistant 2026.3 or later.
- Koko Analytics **2.0 or later** on each WordPress site.
- A WordPress user with the `view_koko_analytics` capability and an
  [application password](https://wordpress.org/documentation/article/application-passwords/),
  unless the site's analytics dashboard is public.

## Installation

1. In HACS, add `https://github.com/lunarok/ha-koko-analytics` as a custom
   repository of type *Integration*.
2. Install **Koko Analytics** and restart Home Assistant.
3. In WordPress, create an application password: *Users → Profile →
   Application passwords*. Use an account that can view the analytics.
4. In Home Assistant, go to *Settings → Devices & services → Add
   integration → Koko Analytics* and enter the site URL
   (`https://example.com`), the username and the application password.

## Troubleshooting

| Message | What to check |
|---|---|
| Cannot reach the site | The URL, and that the site is online from Home Assistant. |
| The WordPress REST API is disabled or blocked | `/wp-json` must answer: a security plugin or the web server may block it. |
| Koko Analytics is not installed or not active | The plugin is active on that site. |
| Koko Analytics is too old | Update the plugin to 2.0 or later. |
| Username or application password refused | Use an application password, not the login password. When it is revoked later, Home Assistant asks for a new one. |
| This account cannot view the statistics | Give the account the `view_koko_analytics` capability, or use an administrator. |

- *Settings → Devices & services → Koko Analytics → ⋮ → Download
  diagnostics* gives the site's state without the username and password.
- The **Connection** sensor turns off when the site stops answering; the
  other sensors become unavailable until it answers again.
- If the card does not show up after an update, refresh the browser
  (Ctrl+F5, or clear the cache of the companion app).

## Known limitations

- Units stay in English (see above).
- Today is a day in progress: comparisons that include today are a little
  low early in the day. The sensors and the card compare the same way.
- Koko Analytics caches its answers for 60 seconds, so updates faster than
  one minute are not offered.
- Top posts and top referrers cover the last 7 days.

## Removal

1. Remove the card from your dashboards.
2. *Settings → Devices & services → Koko Analytics → ⋮ → Delete*, for each
   site.
3. In HACS, remove **Koko Analytics**, then restart Home Assistant.
4. In WordPress, revoke the application password: *Users → Profile →
   Application passwords*.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) and the [releases](https://github.com/lunarok/ha-koko-analytics/releases).

## License and credits

GPL-3.0. The icon is original artwork for this project.

This project is not affiliated with or endorsed by ibericode, the authors of
Koko Analytics. "Koko Analytics" is only used to say which plugin this
integration works with.
