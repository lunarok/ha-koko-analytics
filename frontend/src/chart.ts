import { LitElement, css, html, nothing, svg } from "lit";
import { formatDate, formatNumber, localize } from "./localize";
import type { ChartType, DayStats, HomeAssistant } from "./types";

const WIDTH = 600;
const HEIGHT = 160;
const PAD_TOP = 8;

/** Visitors and pageviews per day, in bars or lines, with a tooltip on hover. */
export class KokoAnalyticsChart extends LitElement {
  static properties = {
    hass: { attribute: false },
    days: { attribute: false },
    type: {},
    _hovered: { state: true },
  };

  declare hass?: HomeAssistant;
  declare days: DayStats[];
  declare type: ChartType;
  declare _hovered: number | null;

  constructor() {
    super();
    this.days = [];
    this.type = "bar";
    this._hovered = null;
  }

  private _y(value: number, max: number): number {
    return HEIGHT - (value / max) * (HEIGHT - PAD_TOP);
  }

  protected render() {
    const days = this.days;
    if (!days.length) return nothing;
    const max = Math.max(1, ...days.map((day) => day.pageviews));
    const step = WIDTH / days.length;
    const barWidth = Math.max(1, step * 0.7);
    const hovered = this._hovered === null ? undefined : days[this._hovered];

    const marks =
      this.type === "line"
        ? svg`
          <polyline class="pageviews line" points=${days
            .map((day, i) => `${i * step + step / 2},${this._y(day.pageviews, max)}`)
            .join(" ")}></polyline>
          <polyline class="visitors line" points=${days
            .map((day, i) => `${i * step + step / 2},${this._y(day.visitors, max)}`)
            .join(" ")}></polyline>`
        : days.map((day, i) => {
            const x = i * step + (step - barWidth) / 2;
            return svg`
              <rect class="pageviews bar" x=${x} width=${barWidth}
                y=${this._y(day.pageviews, max)}
                height=${HEIGHT - this._y(day.pageviews, max)}></rect>
              <rect class="visitors bar" x=${x} width=${barWidth}
                y=${this._y(day.visitors, max)}
                height=${HEIGHT - this._y(day.visitors, max)}></rect>`;
          });

    return html`
      <div class="chart" @mouseleave=${() => (this._hovered = null)}>
        <svg viewBox="0 0 ${WIDTH} ${HEIGHT}" preserveAspectRatio="none" role="img">
          <line class="axis" x1="0" x2=${WIDTH} y1=${HEIGHT} y2=${HEIGHT}></line>
          ${marks}
          ${this._hovered === null
            ? nothing
            : svg`<rect class="highlight" x=${this._hovered * step} width=${step}
                y="0" height=${HEIGHT}></rect>`}
          ${days.map(
            (_day, i) => svg`<rect class="hit" data-index=${i} x=${i * step}
              width=${step} y="0" height=${HEIGHT}
              @mouseenter=${() => (this._hovered = i)}
              @click=${() => (this._hovered = i)}></rect>`,
          )}
        </svg>
        ${hovered
          ? html`<div
              class="tooltip ${this._hovered! > days.length / 2 ? "left" : "right"}"
              style="--x: ${((this._hovered! + 0.5) / days.length) * 100}%"
            >
              <div class="date">${formatDate(this.hass, hovered.date)}</div>
              <div><span class="dot visitors"></span>${formatNumber(this.hass, hovered.visitors)}
                ${localize(this.hass, "visitors")}</div>
              <div><span class="dot pageviews"></span>${formatNumber(this.hass, hovered.pageviews)}
                ${localize(this.hass, "pageviews")}</div>
            </div>`
          : nothing}
        <div class="legend">
          <span><span class="dot visitors"></span>${localize(this.hass, "visitors")}</span>
          <span><span class="dot pageviews"></span>${localize(this.hass, "pageviews")}</span>
        </div>
      </div>
    `;
  }

  static styles = css`
    :host {
      display: block;
      --koko-visitors: var(--primary-color, #03a9f4);
      --koko-pageviews: var(--accent-color, #ff9800);
    }
    .chart {
      position: relative;
    }
    svg {
      display: block;
      width: 100%;
      height: 140px;
      overflow: visible;
    }
    .axis {
      stroke: var(--divider-color, #e0e0e0);
      stroke-width: 1;
      vector-effect: non-scaling-stroke;
    }
    .bar.pageviews {
      fill: var(--koko-pageviews);
      opacity: 0.35;
    }
    .bar.visitors {
      fill: var(--koko-visitors);
    }
    .line {
      fill: none;
      stroke-width: 2;
      vector-effect: non-scaling-stroke;
      stroke-linejoin: round;
    }
    .line.visitors {
      stroke: var(--koko-visitors);
    }
    .line.pageviews {
      stroke: var(--koko-pageviews);
    }
    .hit {
      fill: transparent;
      cursor: crosshair;
    }
    .highlight {
      fill: var(--primary-text-color, #000);
      opacity: 0.06;
    }
    .tooltip {
      position: absolute;
      top: 0;
      left: var(--x);
      padding: 6px 8px;
      border-radius: 6px;
      background: var(--card-background-color, #fff);
      color: var(--primary-text-color);
      box-shadow: var(--ha-card-box-shadow, 0 2px 6px rgba(0, 0, 0, 0.25));
      border: 1px solid var(--divider-color, #e0e0e0);
      font-size: 12px;
      line-height: 1.5;
      white-space: nowrap;
      pointer-events: none;
      z-index: 1;
    }
    .tooltip.right {
      transform: translateX(8px);
    }
    .tooltip.left {
      transform: translateX(calc(-100% - 8px));
    }
    .tooltip .date {
      font-weight: 500;
    }
    .legend {
      display: flex;
      gap: 16px;
      margin-top: 6px;
      font-size: 12px;
      color: var(--secondary-text-color);
    }
    .dot {
      display: inline-block;
      width: 8px;
      height: 8px;
      border-radius: 50%;
      margin-right: 6px;
    }
    .dot.visitors {
      background: var(--koko-visitors);
    }
    .dot.pageviews {
      background: var(--koko-pageviews);
    }
  `;
}

if (!customElements.get("koko-analytics-chart")) {
  customElements.define("koko-analytics-chart", KokoAnalyticsChart);
}
