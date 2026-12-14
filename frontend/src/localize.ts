import type { HomeAssistant } from "./types";

export const STRINGS = {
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
    chart_label: "Visitors and pageviews per day",
    vs_previous: "vs the {days} days before",
    vs_year: "vs the same days a year earlier",
    previous_period: "Previous period",
    year_before: "A year earlier",
    // editor
    entry: "Site",
    title: "Title",
    period: "Chart period",
    chart_type: "Chart type",
    compare: "Compare with",
    none: "Nothing",
    bar: "Bars",
    line: "Lines",
    show_chart: "Show the chart",
    show_posts: "Show top posts",
    show_referrers: "Show top referrers",
    max_items: "Items per list",
    days: "{days} days",
    card_description: "Visitors, pageviews, trends and top lists of a WordPress site.",
    entry_helper: "A WordPress site added with the Koko Analytics integration.",
    title_helper: "Leave empty to use the site name.",
    period_helper: "Days shown in the chart.",
    chart_type_helper: "Bars stack pageviews behind visitors; lines show both curves.",
    max_items_helper: "Posts and referrers listed, from 1 to 20.",
    compare_helper:
      "Totals of the chart period with their change, and the earlier period drawn as dashed lines. \"A year earlier\" uses the same weekdays, 52 weeks before.",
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
    chart_label: "Visiteurs et pages vues par jour",
    vs_previous: "par rapport aux {days} jours précédents",
    vs_year: "par rapport aux mêmes jours un an plus tôt",
    previous_period: "Période précédente",
    year_before: "Un an plus tôt",
    entry: "Site",
    title: "Titre",
    period: "Période du graphique",
    chart_type: "Type de graphique",
    compare: "Comparer avec",
    none: "Rien",
    bar: "Barres",
    line: "Courbes",
    show_chart: "Afficher le graphique",
    show_posts: "Afficher les articles les plus lus",
    show_referrers: "Afficher les principaux référents",
    max_items: "Éléments par liste",
    days: "{days} jours",
    card_description: "Visiteurs, pages vues, tendances et classements d'un site WordPress.",
    entry_helper: "Un site WordPress ajouté avec l'intégration Koko Analytics.",
    title_helper: "Laisser vide pour utiliser le nom du site.",
    period_helper: "Jours affichés dans le graphique.",
    chart_type_helper: "Les barres superposent pages vues et visiteurs ; les courbes montrent les deux.",
    max_items_helper: "Articles et référents listés, de 1 à 20.",
    compare_helper:
      "Totaux de la période du graphique avec leur évolution, et la période antérieure en pointillés. « Un an plus tôt » prend les mêmes jours de la semaine, 52 semaines avant.",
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
