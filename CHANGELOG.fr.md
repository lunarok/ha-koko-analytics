# Historique des versions

[English](CHANGELOG.md) · **Français**

## 1.0.1

Maintenance uniquement : rien ne change dans l'intégration ni dans la carte.

- Tests : les dépendances suivent les contraintes de Home Assistant, pour
  qu'une nouvelle version de l'une d'elles ne casse plus la suite de tests.

## 1.0.0

Première version stable : la feuille de route est terminée.

- README : sections dépannage, limites connues et désinstallation, en anglais
  et en français.
- Carte : le graphique a un libellé d'accessibilité traduit.
- Un test vérifie que chaque texte de la carte et de l'éditeur a sa
  traduction française, avec les mêmes variables.

## 0.4.0

- Comparaison de périodes dans la carte : totaux de la période du graphique
  avec leur évolution, et la période antérieure en pointillés dans le
  graphique et l'infobulle. Nouvelle option `compare` : `previous` (par
  défaut), `year` (mêmes jours de la semaine, 52 semaines plus tôt) ou `none`,
  aussi dans l'éditeur visuel.
- La commande websocket `koko_analytics/stats` accepte `compare` et renvoie
  `previous_days` ; les jours sans visite valent zéro.

## 0.3.0

- Nouvelle action `koko_analytics.get_stats` : statistiques d'un site sur une
  période au choix (lignes par jour ou par mois, totaux, articles les plus lus
  et référents), renvoyées aux automatisations et aux scripts. Elle cible un
  site ou son appareil.
- README et historique des versions en français ; textes d'aide dans
  l'éditeur de la carte.

## 0.2.0

- Carte Lovelace intégrée : pages vues en temps réel, chiffres clés avec
  tendances, graphique sur 7, 30 ou 90 jours en barres ou en courbes, articles
  les plus lus et référents, éditeur visuel, thème et mode sombre, français et
  anglais.

## 0.1.2

- Les titres des articles sont décodés (`&rsquo;` s'affichait tel quel).

## 0.1.1

- Correction de l'échec de configuration « HTTP 400 sur /realtime ». Une
  erreur sur le temps réel n'arrête plus les autres capteurs.

## 0.1.0

- Première version utilisable : configuration dans l'interface avec un mot de
  passe d'application ou un tableau de bord public, réauthentification,
  reconfiguration, options ; capteurs du jour, sur 7 et 30 jours avec
  tendances, de la dernière heure, article le plus lu et principal référent ;
  capteur de connexion ; diagnostics.

## 0.0.1

- Squelette du projet, icône, CI et releases automatiques (pré-release).
