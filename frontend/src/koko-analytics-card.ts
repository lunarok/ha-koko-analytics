import { LitElement, css, html, nothing } from "lit";
import "./chart";
import "./editor";
import { formatNumber, localize, type StringKey } from "./localize";
import type {
  DayStats,
  HomeAssistant,
  KokoCardConfig,
  PostItem,
  ReferrerItem,
  SiteEntry,
  SiteStats,
} from "./types";

const DEFAULTS = {
  period: 30,
  chart_type: "bar",
  compare: "previous",
  show_chart: true,
  show_posts: true,
  show_referrers: true,
  max_items: 5,
} as const;

const KEY_FIGURES: { label: StringKey; period: string }[] = [
  { label: "today", period: "today" },
  { label: "days_7", period: "7_days" },
  { label: "days_30", period: "30_days" },
];

export class KokoAnalyticsCard extends LitElement {
  static properties = {
    hass: { attribute: false },
    _config: { state: true },
    _stats: { state: true },
    _error: { state: true },
  };

  declare hass?: HomeAssistant;
  declare _config?: KokoCardConfig;
  declare _stats?: SiteStats;
  declare _error?: StringKey;

  private _fetchKey?: string;

  static getConfigElement() {
    return document.createElement("koko-analytics-card-editor");
  }

  static async getStubConfig(hass: HomeAssistant): Promise<Partial<KokoCardConfig>> {
    const entries = await hass
      .callWS<SiteEntry[]>({ type: "koko_analytics/entries" })
      .catch(() => [] as SiteEntry[]);
    return { entry: entries[0]?.entry_id ?? "" };
  }

  setConfig(config: KokoCardConfig) {
    if (!config) throw new Error("Invalid configuration");
    this._config = { ...DEFAULTS, ...config };
    this._fetchKey = undefined;
  }

  getCardSize() {
    const config = this._config ?? DEFAULTS;
    return 3 + (config.show_chart ? 3 : 0) + (config.show_posts ? 3 : 0) + (config.show_referrers ? 3 : 0);
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6, rows: "auto" };
  }

  private _entity(key: string) {
    const entityId = this._stats?.entities[key];
    return entityId ? this.hass?.states[entityId] : undefined;
  }

  protected updated() {
    if (!this.hass || !this._config?.entry) return;
    // Refetch the daily series when the config changes or the site updates.
    const today = this._entity("visitors_today");
    const { entry, period, compare } = this._config;
    const key = `${entry}|${period}|${compare}|${today?.last_updated ?? ""}`;
    if (key === this._fetchKey) return;
    this._fetchKey = key;
    this._fetch();
  }

  private async _fetch() {
    try {
      const compare = this._config!.compare ?? DEFAULTS.compare;
      this._stats = await this.hass!.callWS<SiteStats>({
        type: "koko_analytics/stats",
        entry_id: this._config!.entry,
        days: this._config!.period,
        ...(compare === "none" ? {} : { compare }),
      });
      this._error = undefined;
    } catch (_err) {
      this._error = "not_found";
    }
  }

  private _number(key: string): number | undefined {
    const value = Number(this._entity(key)?.state);
    return Number.isFinite(value) ? value : undefined;
  }

  private _trend(key: string) {
    return this._change(this._entity(key)?.attributes.change);
  }

  private _change(change: unknown) {
    if (typeof change !== "number") return nothing;
    const direction = change > 0 ? "up" : change < 0 ? "down" : "flat";
    const arrow = direction === "up" ? "▲" : direction === "down" ? "▼" : "▶";
    const sign = change > 0 ? "+" : "";
    return html`<span
      class="trend ${direction}"
      title=${localize(this.hass, "change")}
      >${arrow} ${sign}${formatNumber(this.hass, change)} %</span
    >`;
  }

  private _figure(label: StringKey, period: string) {
    const visitors = this._number(`visitors_${period}`);
    const pageviews = this._number(`pageviews_${period}`);
    return html`
      <div class="figure">
        <div class="label">${localize(this.hass, label)}</div>
        <div class="value">${visitors === undefined ? "–" : formatNumber(this.hass, visitors)}</div>
        <div class="unit">${localize(this.hass, "visitors")} ${this._trend(`visitors_${period}`)}</div>
        <div class="secondary">
          ${pageviews === undefined ? "–" : formatNumber(this.hass, pageviews)}
          ${localize(this.hass, "pageviews")} ${this._trend(`pageviews_${period}`)}
        </div>
      </div>
    `;
  }

  /** Totals of the chart period, versus the earlier period. */
  private _comparison(period: number) {
    const stats = this._stats!;
    const previous = stats.previous_days;
    if (!stats.compare || !previous?.length) return nothing;
    const total = (days: DayStats[], key: "visitors" | "pageviews") =>
      days.reduce((sum, day) => sum + day[key], 0);
    const figure = (key: "visitors" | "pageviews") => {
      const current = total(stats.days, key);
      const before = total(previous, key);
      const change = before ? Math.round(((current - before) * 1000) / before) / 10 : undefined;
      return html`<span class="total ${key}">
        <span class="total-value">${formatNumber(this.hass, current)}</span>
        ${localize(this.hass, key)} ${this._change(change)}
        <span class="total-before">(${formatNumber(this.hass, before)})</span>
      </span>`;
    };
    return html`<div class="comparison">
      ${figure("visitors")} ${figure("pageviews")}
      <span class="vs"
        >${localize(this.hass, stats.compare === "year" ? "vs_year" : "vs_previous", {
          days: period,
        })}</span
      >
    </div>`;
  }

  private _list<T extends PostItem | ReferrerItem>(
    title: StringKey,
    items: T[],
    label: (item: T) => string,
  ) {
    const max = Math.max(1, ...items.map((item) => item.pageviews));
    return html`
      <div class="list">
        <div class="list-title">${localize(this.hass, title)}</div>
        ${items.length
          ? items.map(
              (item) => html`
                <a class="row" href=${item.url} target="_blank" rel="noopener noreferrer">
                  <span class="bar" style="width: ${(item.pageviews / max) * 100}%"></span>
                  <span class="name">${label(item)}</span>
                  <span class="count">${formatNumber(this.hass, item.pageviews)}</span>
                </a>
              `,
            )
          : html`<div class="empty">${localize(this.hass, "no_data")}</div>`}
      </div>
    `;
  }

  protected render() {
    const config = this._config;
    if (!config) return nothing;
    if (!config.entry) {
      return html`<ha-card><div class="message">${localize(this.hass, "no_entry")}</div></ha-card>`;
    }
    if (this._error) {
      return html`<ha-card><div class="message">${localize(this.hass, this._error)}</div></ha-card>`;
    }
    if (!this._stats) {
      return html`<ha-card><div class="message">${localize(this.hass, "loading")}</div></ha-card>`;
    }

    const lastHour = this._number("pageviews_last_hour") ?? 0;
    const maxItems = config.max_items ?? DEFAULTS.max_items;
    const posts = ((this._entity("top_post")?.attributes.posts as PostItem[]) ?? []).slice(0, maxItems);
    const referrers = (
      (this._entity("top_referrer")?.attributes.referrers as ReferrerItem[]) ?? []
    ).slice(0, maxItems);

    return html`
      <ha-card>
        <div class="header">
          <a class="title" href=${this._stats.url} target="_blank" rel="noopener noreferrer"
            >${config.title || this._stats.title}</a
          >
          <div class="live ${lastHour > 0 ? "active" : ""}">
            <span class="pulse"></span>
            <span class="live-count">${formatNumber(this.hass, lastHour)}</span>
            <span class="live-label">${localize(this.hass, "last_hour")}</span>
          </div>
        </div>
        <div class="figures">
          ${KEY_FIGURES.map(({ label, period }) => this._figure(label, period))}
        </div>
        ${config.show_chart
          ? html`<div class="section">
              <div class="section-title">
                ${localize(this.hass, "chart_title", { days: config.period ?? DEFAULTS.period })}
              </div>
              ${this._comparison(config.period ?? DEFAULTS.period)}
              <koko-analytics-chart
                .hass=${this.hass}
                .days=${this._stats.days}
                .previous=${this._stats.compare ? this._stats.previous_days : null}
                .previousLabel=${localize(
                  this.hass,
                  this._stats.compare === "year" ? "year_before" : "previous_period",
                )}
                .type=${config.chart_type ?? DEFAULTS.chart_type}
              ></koko-analytics-chart>
            </div>`
          : nothing}
        ${config.show_posts || config.show_referrers
          ? html`<div class="lists section">
              ${config.show_posts ? this._list("top_posts", posts, (post) => post.title) : nothing}
              ${config.show_referrers
                ? this._list("top_referrers", referrers, (referrer) => referrer.referrer)
                : nothing}
            </div>`
          : nothing}
      </ha-card>
    `;
  }

  static styles = css`
    ha-card {
      padding: 16px;
      --koko-up: var(--success-color, #43a047);
      --koko-down: var(--error-color, #db4437);
    }
    .message {
      color: var(--secondary-text-color);
    }
    .header {
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 16px;
    }
    .title {
      font-size: 20px;
      font-weight: 500;
      color: var(--primary-text-color);
      text-decoration: none;
    }
    .live {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 13px;
      color: var(--secondary-text-color);
    }
    .live-count {
      font-weight: 600;
      color: var(--primary-text-color);
    }
    .pulse {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--disabled-text-color, #bdbdbd);
    }
    .live.active .pulse {
      background: var(--koko-up);
      animation: pulse 1.6s ease-out infinite;
    }
    @keyframes pulse {
      0% {
        box-shadow: 0 0 0 0 color-mix(in srgb, var(--koko-up) 60%, transparent);
      }
      100% {
        box-shadow: 0 0 0 8px transparent;
      }
    }
    @media (prefers-reduced-motion: reduce) {
      .live.active .pulse {
        animation: none;
      }
    }
    .figures {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 12px;
    }
    .figure .label {
      font-size: 13px;
      color: var(--secondary-text-color);
    }
    .figure .value {
      font-size: 26px;
      font-weight: 500;
      line-height: 1.2;
      color: var(--primary-text-color);
    }
    .figure .unit,
    .figure .secondary {
      font-size: 12px;
      color: var(--secondary-text-color);
    }
    .trend {
      font-size: 12px;
      font-weight: 500;
      white-space: nowrap;
    }
    .trend.up {
      color: var(--koko-up);
    }
    .trend.down {
      color: var(--koko-down);
    }
    .trend.flat {
      color: var(--secondary-text-color);
    }
    .section {
      margin-top: 20px;
    }
    .section-title,
    .list-title {
      font-size: 14px;
      font-weight: 500;
      margin-bottom: 8px;
      color: var(--primary-text-color);
    }
    .comparison {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      gap: 4px 16px;
      margin-bottom: 8px;
      font-size: 13px;
      color: var(--secondary-text-color);
    }
    .total-value {
      font-size: 16px;
      font-weight: 500;
      color: var(--primary-text-color);
    }
    .total-before,
    .vs {
      font-size: 12px;
    }
    .lists {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 16px;
    }
    .row {
      position: relative;
      display: flex;
      justify-content: space-between;
      gap: 8px;
      padding: 5px 8px;
      margin-bottom: 3px;
      border-radius: 4px;
      font-size: 13px;
      color: var(--primary-text-color);
      text-decoration: none;
      overflow: hidden;
    }
    .row .bar {
      position: absolute;
      inset: 0 auto 0 0;
      background: var(--primary-color, #03a9f4);
      opacity: 0.12;
      border-radius: 4px;
    }
    .row:hover .bar {
      opacity: 0.22;
    }
    .row .name {
      position: relative;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .row .count {
      position: relative;
      font-variant-numeric: tabular-nums;
      color: var(--secondary-text-color);
    }
    .empty {
      font-size: 13px;
      color: var(--secondary-text-color);
    }
    @media (max-width: 450px) {
      .figure .value {
        font-size: 20px;
      }
    }
  `;
}

if (!customElements.get("koko-analytics-card")) {
  customElements.define("koko-analytics-card", KokoAnalyticsCard);
}

declare global {
  interface Window {
    customCards?: Record<string, unknown>[];
  }
}

window.customCards = window.customCards ?? [];
if (!window.customCards.some((card) => card.type === "koko-analytics-card")) {
  window.customCards.push({
    type: "koko-analytics-card",
    name: "Koko Analytics",
    description: localize(undefined, "card_description"),
    preview: true,
    documentationURL: "https://github.com/lunarok/ha-koko-analytics",
  });
}
