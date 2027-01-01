# Changelog

**English** · [Français](CHANGELOG.fr.md)

## 1.0.1

Maintenance only: nothing changes in the integration or the card.

- Tests: dependencies follow Home Assistant's own constraints, so a new
  release of one of them no longer breaks the test suite.

## 1.0.0

First stable version: the roadmap is complete.

- README: troubleshooting, known limitations and removal sections, in
  English and French.
- Card: the chart has a translated accessible label.
- A test checks that every card and editor string has a French translation
  with the same placeholders.

## 0.4.0

- Period comparison in the card: totals of the chart period with their
  change, and the earlier period as dashed lines in the chart and the
  tooltip. New `compare` option: `previous` (default), `year` (same weekdays,
  52 weeks earlier) or `none`, also in the visual editor.
- The `koko_analytics/stats` websocket command takes `compare` and returns
  `previous_days`; days without visits are filled with zeros.

## 0.3.0

- New `koko_analytics.get_stats` action: statistics of a site over any
  period (daily or monthly rows, totals, top posts and referrers), returned
  to automations and scripts. Targets a site or its device.
- French README and changelog; help texts in the card editor.

## 0.2.0

- Built-in Lovelace card: live pageviews, key figures with trends, 7/30/90-day
  chart in bars or lines, top posts and referrers, visual editor, theme and
  dark mode, English and French.

## 0.1.2

- Post titles are decoded (`&rsquo;` showed as-is).

## 0.1.1

- Fix setup failure "HTTP 400 on /realtime". A realtime failure no longer
  stops the other sensors.

## 0.1.0

- First usable version: UI setup with an application password or a public
  dashboard, re-authentication, reconfiguration, options; sensors for today,
  7 and 30 days with trends, last hour, top post and top referrer;
  connectivity sensor; diagnostics.

## 0.0.1

- Project skeleton, icon, CI and automatic releases (pre-release).
