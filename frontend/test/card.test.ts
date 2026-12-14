import { beforeEach, describe, expect, it, vi } from "vitest";
import "../src/koko-analytics-card";
import type { KokoAnalyticsCard } from "../src/koko-analytics-card";
import type { HassEntity, HomeAssistant, SiteStats } from "../src/types";

const ENTITIES: Record<string, string> = {
  visitors_today: "sensor.example_blog_visitors_today",
  pageviews_today: "sensor.example_blog_pageviews_today",
  visitors_7_days: "sensor.example_blog_visitors_7_days",
  pageviews_7_days: "sensor.example_blog_pageviews_7_days",
  visitors_30_days: "sensor.example_blog_visitors_30_days",
  pageviews_30_days: "sensor.example_blog_pageviews_30_days",
  pageviews_last_hour: "sensor.example_blog_pageviews_last_hour",
  top_post: "sensor.example_blog_top_post_7_days",
  top_referrer: "sensor.example_blog_top_referrer_7_days",
};

const STATS: SiteStats = {
  title: "Example Blog",
  url: "https://example.com",
  site_date: "2026-12-13",
  days: Array.from({ length: 30 }, (_, i) => ({
    date: `2026-11-${String(i + 14).padStart(2, "0")}`.replace("2026-11-31", "2026-12-01"),
    visitors: i + 1,
    pageviews: 2 * (i + 1),
  })),
  entities: ENTITIES,
};

function entity(entity_id: string, state: string, attributes = {}): HassEntity {
  return { entity_id, state, attributes, last_updated: "2026-12-13T09:00:00Z" };
}

function makeHass(language = "en", lastHour = "12"): HomeAssistant {
  const states: Record<string, HassEntity> = {};
  const add = (key: string, state: string, attributes = {}) => {
    states[ENTITIES[key]] = entity(ENTITIES[key], state, attributes);
  };
  add("visitors_today", "60");
  add("pageviews_today", "120");
  add("visitors_7_days", "399", { change: 14 });
  add("pageviews_7_days", "798", { change: -5.5 });
  add("visitors_30_days", "1365", { change: 193.5 });
  add("pageviews_30_days", "2730", { change: 0 });
  add("pageviews_last_hour", lastHour);
  add("top_post", "Example Blog", {
    posts: [
      { title: "Example Blog", url: "https://example.com/", visitors: 30, pageviews: 41 },
      { title: "Growing tomatoes", url: "https://example.com/tomatoes/", visitors: 20, pageviews: 24 },
    ],
  });
  add("top_referrer", "search.example.net", {
    referrers: [
      { referrer: "search.example.net", url: "https://search.example.net", visitors: 21, pageviews: 25 },
    ],
  });
  return {
    states,
    language,
    locale: { language },
    callWS: vi.fn(async (msg: Record<string, unknown>) => {
      if (msg.type === "koko_analytics/stats") {
        if (!msg.compare) return STATS;
        return {
          ...STATS,
          compare: msg.compare,
          previous_days: STATS.days.map((day) => ({
            date: day.date.replace("2026", "2025"),
            visitors: 10,
            pageviews: day.pageviews,
          })),
        };
      }
      return [{ entry_id: "abc", title: "Example Blog" }];
    }) as HomeAssistant["callWS"],
  };
}

async function mount(config: Record<string, unknown>, hass = makeHass()) {
  const card = document.createElement("koko-analytics-card") as KokoAnalyticsCard;
  card.setConfig({ type: "custom:koko-analytics-card", entry: "abc", ...config });
  card.hass = hass;
  document.body.appendChild(card);
  await card.updateComplete;
  // Wait for the websocket answer and the re-render.
  await new Promise((resolve) => setTimeout(resolve, 0));
  await card.updateComplete;
  const chart = card.shadowRoot!.querySelector("koko-analytics-chart") as HTMLElement & {
    updateComplete?: Promise<unknown>;
  } | null;
  await chart?.updateComplete;
  return { card, hass, root: card.shadowRoot!, chart };
}

describe("koko-analytics-card", () => {
  beforeEach(() => {
    document.body.innerHTML = "";
  });

  it("renders the header, key figures and trends", async () => {
    const { root, hass } = await mount({});
    expect(hass.callWS).toHaveBeenCalledWith({
      type: "koko_analytics/stats",
      entry_id: "abc",
      days: 30,
      compare: "previous",
    });
    expect(root.querySelector(".title")?.textContent).toBe("Example Blog");
    expect(root.querySelector(".live")?.classList.contains("active")).toBe(true);
    expect(root.querySelector(".live-count")?.textContent).toBe("12");

    const text = (selector: string) =>
      [...root.querySelectorAll(selector)].map((el) =>
        el.textContent!.replace(/\s+/g, " ").trim(),
      );
    expect(text(".figure .value")).toEqual(["60", "399", "1,365"]);
    expect(text(".figure .unit")[1]).toBe("visitors ▲ +14 %");
    expect(root.querySelector(".trend.down")?.textContent).toContain("-5.5 %");
    expect(root.querySelector(".trend.flat")).not.toBeNull();
  });

  it("draws one bar pair per day and shows a tooltip on hover", async () => {
    const { chart } = await mount({ period: 30 });
    const svgRoot = chart!.shadowRoot!;
    expect(svgRoot.querySelectorAll("rect.bar.visitors")).toHaveLength(30);
    expect(svgRoot.querySelectorAll("rect.bar.pageviews")).toHaveLength(30);

    svgRoot.querySelectorAll("rect.hit")[29].dispatchEvent(new Event("mouseenter"));
    await chart!.updateComplete;
    const tooltip = svgRoot.querySelector(".tooltip")!.textContent!.replace(/\s+/g, " ");
    expect(tooltip).toContain("30 visitors");
    expect(tooltip).toContain("60 pageviews");
  });

  it("compares the period with the one before", async () => {
    const { root, chart } = await mount({});
    const comparison = root.querySelector(".comparison")!.textContent!.replace(/\s+/g, " ");
    // 465 visitors now, 300 before: +55 %. Pageviews are equal.
    expect(comparison).toContain("465 visitors ▲ +55 % (300)");
    expect(comparison).toContain("930 pageviews ▶ 0 % (930)");
    expect(comparison).toContain("vs the 30 days before");
    const svgRoot = chart!.shadowRoot!;
    expect(svgRoot.querySelectorAll("polyline.previous")).toHaveLength(2);
    expect(svgRoot.querySelector(".legend")!.textContent).toContain("Previous period");
    svgRoot.querySelectorAll("rect.hit")[0].dispatchEvent(new Event("mouseenter"));
    await chart!.updateComplete;
    expect(svgRoot.querySelector(".tooltip .before")!.textContent!.replace(/\s+/g, " ")).toContain(
      "10 visitors",
    );
  });

  it("compares with a year earlier, in French", async () => {
    const { root, hass, chart } = await mount({ compare: "year" }, makeHass("fr"));
    expect(hass.callWS).toHaveBeenCalledWith(expect.objectContaining({ compare: "year" }));
    expect(root.querySelector(".comparison")!.textContent).toContain(
      "par rapport aux mêmes jours un an plus tôt",
    );
    expect(chart!.shadowRoot!.querySelector(".legend")!.textContent).toContain("Un an plus tôt");
  });

  it("can turn the comparison off", async () => {
    const { root, hass, chart } = await mount({ compare: "none" });
    expect(hass.callWS).toHaveBeenCalledWith({
      type: "koko_analytics/stats",
      entry_id: "abc",
      days: 30,
    });
    expect(root.querySelector(".comparison")).toBeNull();
    expect(chart!.shadowRoot!.querySelectorAll("polyline.previous")).toHaveLength(0);
  });

  it("draws lines when asked", async () => {
    const { chart } = await mount({ chart_type: "line", compare: "none" });
    expect(chart!.shadowRoot!.querySelectorAll("polyline")).toHaveLength(2);
    expect(chart!.shadowRoot!.querySelectorAll("rect.bar")).toHaveLength(0);
  });

  it("lists posts and referrers as links, limited by max_items", async () => {
    const { root } = await mount({ max_items: 1 });
    const rows = root.querySelectorAll("a.row");
    expect(rows).toHaveLength(2);
    expect(rows[0].getAttribute("href")).toBe("https://example.com/");
    expect(rows[0].getAttribute("target")).toBe("_blank");
    expect(rows[1].textContent).toContain("search.example.net");
  });

  it("hides sections and translates to French", async () => {
    const { root } = await mount(
      { show_chart: false, show_posts: false, title: "Mon blog" },
      makeHass("fr", "0"),
    );
    expect(root.querySelector("koko-analytics-chart")).toBeNull();
    expect(root.querySelector(".title")?.textContent).toBe("Mon blog");
    expect(root.querySelector(".live")?.classList.contains("active")).toBe(false);
    expect(root.textContent).toContain("Aujourd'hui");
    expect(root.textContent).toContain("Principaux référents");
    expect(root.textContent).not.toContain("Articles les plus lus");
  });

  it("asks for a site when none is configured", async () => {
    const { root } = await mount({ entry: "" });
    expect(root.textContent).toContain("Choose a Koko Analytics site");
  });

  it("registers itself in the card picker", () => {
    expect(window.customCards?.some((card) => card.type === "koko-analytics-card")).toBe(true);
  });

  it("builds a stub config from the first site", async () => {
    const Card = customElements.get("koko-analytics-card") as unknown as {
      getStubConfig(hass: HomeAssistant): Promise<{ entry: string }>;
    };
    expect(await Card.getStubConfig(makeHass())).toEqual({ entry: "abc" });
  });
});

describe("koko-analytics-card-editor", () => {
  it("labels and explains its fields in the user's language", async () => {
    const editor = document.createElement("koko-analytics-card-editor") as HTMLElement & {
      hass: HomeAssistant;
      setConfig(config: object): void;
      updateComplete: Promise<unknown>;
    };
    editor.hass = makeHass("fr");
    editor.setConfig({ type: "custom:koko-analytics-card", entry: "abc" });
    document.body.appendChild(editor);
    await editor.updateComplete;
    await new Promise((resolve) => setTimeout(resolve, 0));
    await editor.updateComplete;
    const form = editor.shadowRoot!.querySelector("ha-form") as HTMLElement & {
      schema: { name: string; selector?: { select?: { options: { label: string }[] } } }[];
      computeLabel(schema: { name: string }): string;
      computeHelper(schema: { name: string }): string | undefined;
    };
    expect(form.computeLabel({ name: "period" })).toBe("Période du graphique");
    expect(form.computeHelper({ name: "title" })).toBe("Laisser vide pour utiliser le nom du site.");
    expect(form.computeHelper({ name: "show_chart" })).toBeUndefined();
    expect(form.computeLabel({ name: "compare" })).toBe("Comparer avec");
    expect(form.computeHelper({ name: "compare" })).toContain("52 semaines");
    expect(form.schema[0].selector!.select!.options[0].label).toBe("Example Blog");
  });
});
