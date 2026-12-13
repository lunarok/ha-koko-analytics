import type { HomeAssistant } from "./types";

const STRINGS = {
  en: {
    today: "Today",
    days_7: "7 days",
    days_30: "30 days",
    visitors: "visitors",
    pageviews: "pageviews",
    last_hour: "pageviews in the last hour",
    top_posts: "Top posts",
    top_referrers: "Top referrers",
    no_data: "No data yet",
    no_entry: "Choose a Koko Analytics site in the card settings.",
    not_found: "This Koko Analytics site is not loaded.",
    loading: "Loading…",
    change: "vs previous period",
    chart_title: "Last {days} days",
    // editor
    entry: "Site",
    title: "Title",
    period: "Chart period",
    chart_type: "Chart type",
    bar: "Bars",
    line: "Lines",
    show_chart: "Show the chart",
    show_posts: "Show top posts",
    show_referrers: "Show top referrers",
    max_items: "Items per list",
    days: "{days} days",
    card_description: "Visitors, pageviews, trends and top lists of a WordPress site.",
  },
  fr: {
    today: "Aujourd'hui",
    days_7: "7 jours",
    days_30: "30 jours",
    visitors: "visiteurs",
    pageviews: "pages vues",
    last_hour: "pages vues dans la dernière heure",
    top_posts: "Articles les plus lus",
    top_referrers: "Principaux référents",
    no_data: "Pas encore de données",
    no_entry: "Choisissez un site Koko Analytics dans les réglages de la carte.",
    not_found: "Ce site Koko Analytics n'est pas chargé.",
    loading: "Chargement…",
    change: "par rapport à la période précédente",
    chart_title: "{days} derniers jours",
    entry: "Site",
    title: "Titre",
    period: "Période du graphique",
    chart_type: "Type de graphique",
    bar: "Barres",
    line: "Courbes",
    show_chart: "Afficher le graphique",
    show_posts: "Afficher les articles les plus lus",
    show_referrers: "Afficher les principaux référents",
    max_items: "Éléments par liste",
    days: "{days} jours",
    card_description: "Visiteurs, pages vues, tendances et classements d'un site WordPress.",
  },
} as const;

export type StringKey = keyof (typeof STRINGS)["en"];

export function language(hass?: HomeAssistant): "en" | "fr" {
  const lang = hass?.locale?.language ?? hass?.language ?? navigator.language;
  return lang?.toLowerCase().startsWith("fr") ? "fr" : "en";
}

export function localize(
  hass: HomeAssistant | undefined,
  key: StringKey,
  vars: Record<string, string | number> = {},
): string {
  let text: string = STRINGS[language(hass)][key] ?? STRINGS.en[key];
  for (const [name, value] of Object.entries(vars)) {
    text = text.replace(`{${name}}`, String(value));
  }
  return text;
}

export function formatNumber(hass: HomeAssistant | undefined, value: number): string {
  return new Intl.NumberFormat(hass?.locale?.language ?? hass?.language).format(value);
}

export function formatDate(hass: HomeAssistant | undefined, isoDate: string): string {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Intl.DateTimeFormat(hass?.locale?.language ?? hass?.language, {
    weekday: "short",
    day: "numeric",
    month: "short",
  }).format(new Date(year, month - 1, day));
}
