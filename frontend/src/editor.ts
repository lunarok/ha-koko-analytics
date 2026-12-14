import { LitElement, html, nothing } from "lit";
import { localize, type StringKey } from "./localize";
import type { HomeAssistant, KokoCardConfig, SiteEntry } from "./types";

const HELPERS = new Set([
  "entry_helper",
  "title_helper",
  "period_helper",
  "chart_type_helper",
  "compare_helper",
  "max_items_helper",
]);

/** Visual editor, built on Home Assistant's own ha-form. */
export class KokoAnalyticsCardEditor extends LitElement {
  static properties = {
    hass: { attribute: false },
    _config: { state: true },
    _entries: { state: true },
  };

  declare hass?: HomeAssistant;
  declare _config?: KokoCardConfig;
  declare _entries?: SiteEntry[];

  setConfig(config: KokoCardConfig) {
    this._config = config;
  }

  protected updated() {
    if (this.hass && this._entries === undefined) {
      this._entries = [];
      this.hass
        .callWS<SiteEntry[]>({ type: "koko_analytics/entries" })
        .then((entries) => (this._entries = entries))
        .catch(() => (this._entries = []));
    }
  }

  private _schema() {
    const days = (value: number) => ({
      value: String(value),
      label: localize(this.hass, "days", { days: value }),
    });
    return [
      {
        name: "entry",
        required: true,
        selector: {
          select: {
            mode: "dropdown",
            options: (this._entries ?? []).map((entry) => ({
              value: entry.entry_id,
              label: entry.title,
            })),
          },
        },
      },
      { name: "title", selector: { text: {} } },
      {
        type: "grid",
        name: "",
        schema: [
          {
            name: "period",
            selector: { select: { mode: "dropdown", options: [7, 30, 90].map(days) } },
          },
          {
            name: "chart_type",
            selector: {
              select: {
                mode: "dropdown",
                options: (["bar", "line"] as const).map((value) => ({
                  value,
                  label: localize(this.hass, value),
                })),
              },
            },
          },
        ],
      },
      {
        name: "compare",
        selector: {
          select: {
            mode: "dropdown",
            options: (
              [
                ["previous", "previous_period"],
                ["year", "year_before"],
                ["none", "none"],
              ] as const
            ).map(([value, label]) => ({ value, label: localize(this.hass, label) })),
          },
        },
      },
      { name: "show_chart", selector: { boolean: {} } },
      { name: "show_posts", selector: { boolean: {} } },
      { name: "show_referrers", selector: { boolean: {} } },
      { name: "max_items", selector: { number: { min: 1, max: 20, mode: "box" } } },
    ];
  }

  protected render() {
    if (!this.hass || !this._config) return nothing;
    const data = {
      period: "30",
      chart_type: "bar",
      compare: "previous",
      show_chart: true,
      show_posts: true,
      show_referrers: true,
      max_items: 5,
      ...this._config,
    };
    data.period = String(data.period) as never;
    return html`<ha-form
      .hass=${this.hass}
      .data=${data}
      .schema=${this._schema()}
      .computeLabel=${(schema: { name: string }) => localize(this.hass, schema.name as StringKey)}
      .computeHelper=${(schema: { name: string }) => this._helper(schema.name)}
      @value-changed=${this._valueChanged}
    ></ha-form>`;
  }

  private _helper(name: string): string | undefined {
    const key = `${name}_helper`;
    return HELPERS.has(key) ? localize(this.hass, key as StringKey) : undefined;
  }

  private _valueChanged(event: CustomEvent) {
    const value = { ...event.detail.value };
    if (value.period) value.period = Number(value.period);
    if (!value.title) delete value.title;
    this.dispatchEvent(
      new CustomEvent("config-changed", {
        detail: { config: { ...this._config, ...value } },
        bubbles: true,
        composed: true,
      }),
    );
  }
}

if (!customElements.get("koko-analytics-card-editor")) {
  customElements.define("koko-analytics-card-editor", KokoAnalyticsCardEditor);
}
