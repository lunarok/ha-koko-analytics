# Koko Analytics for Home Assistant

[![CI](https://github.com/lunarok/ha-koko-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/lunarok/ha-koko-analytics/actions/workflows/ci.yml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)

A Home Assistant integration that brings the statistics of WordPress sites
using the [Koko Analytics](https://wordpress.org/plugins/koko-analytics/)
plugin into Home Assistant: one device per site, set up from the UI.

> **Status: early development.** Version 0.0.x only sets up the project.
> The first usable release will be 0.1.

## Planned features

- **0.1:** UI setup with a WordPress application password, sensors for
  today, 7 days, 30 days and the last hour, top post and top referrer,
  connectivity sensor, diagnostics.
- **0.2:** a built-in Lovelace card (key figures, trends, chart, top lists).
- **0.3:** `koko_analytics.get_stats` action, yesterday and month sensors,
  more options.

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

## License and credits

GPL-3.0. The icon is original artwork for this project.

This project is not affiliated with or endorsed by ibericode, the authors of
Koko Analytics. "Koko Analytics" is only used to say which plugin this
integration works with.
