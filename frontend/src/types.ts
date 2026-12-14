export interface HassEntity {
  entity_id: string;
  state: string;
  attributes: Record<string, unknown>;
  last_updated: string;
}

export interface HomeAssistant {
  states: Record<string, HassEntity>;
  language: string;
  locale?: { language: string };
  callWS<T>(msg: Record<string, unknown>): Promise<T>;
}

export type Period = 7 | 30 | 90;
export type ChartType = "bar" | "line";
export type Compare = "none" | "previous" | "year";

export interface KokoCardConfig {
  type: string;
  entry: string;
  title?: string;
  period?: Period;
  chart_type?: ChartType;
  compare?: Compare;
  show_chart?: boolean;
  show_posts?: boolean;
  show_referrers?: boolean;
  max_items?: number;
}

export interface DayStats {
  date: string;
  visitors: number;
  pageviews: number;
}

export interface SiteStats {
  title: string;
  url: string;
  site_date: string;
  days: DayStats[];
  compare?: "previous" | "year" | null;
  previous_days?: DayStats[] | null;
  entities: Record<string, string>;
}

export interface SiteEntry {
  entry_id: string;
  title: string;
}

export interface PostItem {
  title: string;
  url: string;
  visitors: number;
  pageviews: number;
}

export interface ReferrerItem {
  referrer: string;
  url: string;
  visitors: number;
  pageviews: number;
}
