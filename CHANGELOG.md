# Changelog

**English** · [Français](CHANGELOG.fr.md)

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
