# Koko Analytics pour Home Assistant

[English](README.md) · **Français**

[![CI](https://github.com/lunarok/ha-koko-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/lunarok/ha-koko-analytics/actions/workflows/ci.yml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)

Une intégration Home Assistant qui ramène les statistiques des sites
WordPress équipés de l'extension
[Koko Analytics](https://wordpress.org/plugins/koko-analytics/) : un appareil
par site, configuré depuis l'interface.

## Fonctionnalités

- Configuration depuis l'interface, un appareil par site, avec un mot de passe
  d'application WordPress, ou sans compte pour un tableau de bord public.
- Réauthentification quand le mot de passe d'application est révoqué, et
  reconfiguration de l'adresse et du compte.
- Une mise à jour groupée par site (4 appels à l'API), toutes les 5 minutes
  par défaut.

| Entité | Remarques |
|---|---|
| Visiteurs aujourd'hui, Pages vues aujourd'hui | `total_increasing`, remis à zéro à minuit dans le fuseau du site |
| Visiteurs 7 jours, Pages vues 7 jours | Attribut `change` : % par rapport aux 7 jours précédents |
| Visiteurs 30 jours, Pages vues 30 jours | Attribut `change` : % par rapport aux 30 jours précédents |
| Pages vues dernière heure | Compteur en temps réel de Koko Analytics |
| Article le plus lu (7 jours) | Titre ; l'attribut `posts` liste `title`, `url`, `visitors`, `pageviews` |
| Principal référent (7 jours) | Domaine ; l'attribut `referrers` liste `referrer`, `url`, `visitors`, `pageviews` |
| Visiteurs et pages vues hier, ce mois-ci | Désactivés par défaut |
| Connexion | Diagnostic : le site et son API répondent |

Les listes `posts` et `referrers` ne sont pas enregistrées dans la base de
l'historique (recorder).

Home Assistant affiche les unités (`visitors`, `pageviews`) en anglais, quelle
que soit la langue : c'est un choix de Home Assistant pour garder des
statistiques stables.

**Options :** fréquence de mise à jour (1 à 60 minutes) et nombre d'articles
et de référents gardés (1 à 100, 10 par défaut).

## Carte Lovelace

![Carte Koko Analytics](docs/card.png)

L'intégration fournit sa propre carte : rien à ajouter aux ressources du
tableau de bord. Modifiez un tableau de bord, choisissez *Ajouter une carte*,
puis **Koko Analytics**, et choisissez le site dans l'éditeur visuel.

- En-tête avec le nom du site et les pages vues de la dernière heure (le point
  pulse quand il y en a).
- Visiteurs et pages vues aujourd'hui, sur 7 jours et sur 30 jours, avec la
  variation par rapport à la période précédente.
- Graphique des 7, 30 ou 90 derniers jours, en barres ou en courbes, avec une
  infobulle.
- Comparaison de périodes : totaux de la période du graphique avec leur
  évolution, et la période antérieure en pointillés (aussi dans l'infobulle).
  Comparez avec les jours juste avant, ou avec les mêmes jours un an plus tôt
  (52 semaines avant, pour garder les mêmes jours de la semaine). Les périodes
  passées sont lues une fois puis gardées en mémoire.
- Articles les plus lus et principaux référents, avec un lien vers l'article
  ou le référent.
- Suit le thème de Home Assistant, mode sombre compris ; en français et en
  anglais.

```yaml
type: custom:koko-analytics-card
entry: 01JEXAMPLEENTRYID       # rempli par l'éditeur visuel
title: Mon blog                # facultatif, nom du site par défaut
period: 30                     # 7, 30 ou 90
chart_type: bar                # bar (barres) ou line (courbes)
compare: previous              # previous (période précédente), year (un an plus tôt) ou none
show_chart: true
show_posts: true
show_referrers: true
max_items: 5
```

## Action : `koko_analytics.get_stats`

Lit les statistiques d'un site sur une période au choix et les renvoie à
l'automatisation ou au script qui l'appelle.

| Champ | Par défaut | Remarques |
|---|---|---|
| `config_entry_id` ou `device_id` | | Le site, ou son appareil |
| `start_date`, `end_date` | 7 derniers jours | Dates dans le fuseau du site, toutes deux incluses |
| `group` | `day` | `day` (jour) ou `month` (mois) |
| `include` | `[totals]` | Au choix : `totals`, `posts`, `referrers` |
| `limit` | 10 | Nombre d'articles et de référents (1 à 100) |

La réponse contient `site`, `url`, `start_date`, `end_date`, `group`, les
lignes `stats` (`date`, `visitors`, `pageviews`) et ce que `include` a
demandé.

Bilan hebdomadaire chaque lundi matin :

```yaml
triggers:
  - trigger: time
    at: "08:00:00"
conditions:
  - condition: time
    weekday: mon
actions:
  - action: koko_analytics.get_stats
    data:
      device_id: 0123456789abcdef0123456789abcdef
      start_date: "{{ (now() - timedelta(days=7)).date() }}"
      end_date: "{{ (now() - timedelta(days=1)).date() }}"
      include: [totals, posts]
      limit: 3
    response_variable: report
  - action: notify.notify
    data:
      title: "{{ report.site }} : la semaine dernière"
      message: >-
        {{ report.totals.visitors }} visiteurs, {{ report.totals.pageviews }} pages vues.
        Articles les plus lus : {{ report.posts | map(attribute='title') | join(', ') }}
```

## Prérequis

- Home Assistant 2026.3 ou plus récent.
- Koko Analytics **2.0 ou plus récent** sur chaque site WordPress.
- Un utilisateur WordPress ayant la capacité `view_koko_analytics` et un
  [mot de passe d'application](https://wordpress.org/documentation/article/application-passwords/),
  sauf si le tableau de bord des statistiques du site est public.

## Installation

1. Dans HACS, ajoutez `https://github.com/lunarok/ha-koko-analytics` comme
   dépôt personnalisé de type *Intégration*.
2. Installez **Koko Analytics** et redémarrez Home Assistant.
3. Dans WordPress, créez un mot de passe d'application : *Utilisateurs →
   Profil → Mots de passe d'application*. Utilisez un compte qui peut voir les
   statistiques.
4. Dans Home Assistant, allez dans *Paramètres → Appareils et services →
   Ajouter une intégration → Koko Analytics* et saisissez l'adresse du site
   (`https://example.com`), le nom d'utilisateur et le mot de passe
   d'application.

## Dépannage

| Message | À vérifier |
|---|---|
| Site injoignable | L'adresse, et que le site est en ligne depuis Home Assistant. |
| L'API REST WordPress est désactivée ou bloquée | `/wp-json` doit répondre : une extension de sécurité ou le serveur web peut la bloquer. |
| Koko Analytics n'est pas installé ou pas activé | L'extension est active sur ce site. |
| Koko Analytics est trop ancien | Mettez l'extension à jour en 2.0 ou plus récent. |
| Nom d'utilisateur ou mot de passe d'application refusé | Utilisez un mot de passe d'application, pas celui de connexion. S'il est révoqué plus tard, Home Assistant en demande un nouveau. |
| Ce compte ne peut pas voir les statistiques | Donnez au compte la capacité `view_koko_analytics`, ou utilisez un administrateur. |

- *Paramètres → Appareils et services → Koko Analytics → ⋮ → Télécharger
  les diagnostics* donne l'état du site sans le nom d'utilisateur ni le mot
  de passe.
- Le capteur **Connexion** passe à « Déconnecté » quand le site ne répond
  plus ; les autres capteurs deviennent indisponibles jusqu'à son retour.
- Si la carte n'apparaît pas après une mise à jour, rafraîchissez le
  navigateur (Ctrl+F5, ou videz le cache de l'application mobile).

## Limites connues

- Les unités restent en anglais (voir plus haut).
- Aujourd'hui est une journée en cours : les comparaisons qui l'incluent sont
  un peu basses en début de journée. Les capteurs et la carte comparent de la
  même façon.
- Koko Analytics garde ses réponses en cache 60 secondes : une mise à jour
  plus fréquente qu'une fois par minute n'est pas proposée.
- Les articles les plus lus et les principaux référents portent sur les
  7 derniers jours.

## Désinstallation

1. Retirez la carte de vos tableaux de bord.
2. *Paramètres → Appareils et services → Koko Analytics → ⋮ → Supprimer*,
   pour chaque site.
3. Dans HACS, supprimez **Koko Analytics**, puis redémarrez Home Assistant.
4. Dans WordPress, révoquez le mot de passe d'application : *Utilisateurs →
   Profil → Mots de passe d'application*.

## Historique des versions

Voir [CHANGELOG.fr.md](CHANGELOG.fr.md) et les
[releases](https://github.com/lunarok/ha-koko-analytics/releases).

## Licence et crédits

GPL-3.0. L'icône est une création originale pour ce projet.

Ce projet n'est ni affilié à ibericode, l'éditeur de Koko Analytics, ni
approuvé par lui. Le nom « Koko Analytics » sert seulement à dire avec quelle
extension fonctionne l'intégration.
