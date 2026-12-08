# Plan POC-021 — Lot de 100 nouveaux profils, accéléré, avant la suppression du texte

Validé par l'utilisateur le 08/12/2026 (« ok pour 100, sans enrichissement web, vas-y »).

## Contexte

- Pas de réponse du client au mail du 12/11 au 08/12 (échéance interne de POC-016 étape 11).
  L'utilisateur choisit de collecter le lot **avant** la suppression du texte, pour un seul
  passage figeage / contrôle / suppression (ordre recommandé par `Backlog.md`, POC-021).
- Échéance annoncée au client pour la suppression : **12/12/2026**, non négociable.

## État au départ (vérifié le 08/12/2026)

- `master` ; magasin v5, 181 profils, 181 lus et figés, texte présent.
- Empreintes inchangées depuis le 12/11 : magasin `c627a943ebb8b880aa03d0f5975cea1f`, journal
  `1004381645d669d476880667fee75e85`. `run_poc016_suppression --controler` : 0 cellule
  divergente, 181 × 26. 454 tests.
- [Code] `france_historique` encore active sans `max_pages` alors qu'épuisée (10 pages sur 10 le
  12/11) : chaque lancement chargerait 10 pages de résultats pour 0 profil nouveau.
- [Code] `LOT_DEBUT = "2026-11-12"` : `--reprise` couvrirait aussi les 50 profils de POC-019,
  et le complément pourrait toucher un profil déjà figé (texte modifié → contrôle cassé).

## Décisions

1. **Taille** : 100 profils nouveaux, 4 lancements de 25 (`max_profils_par_run` inchangé à 25),
   sans paliers progressifs 10/20 (3 lancements sans blocage le 12/11).
2. **Cadence** : jusqu'à 3 lancements par jour (décision de l'utilisateur, au-delà de la règle des
   2 du 05/11) ; arrêt au premier blocage, pas de relance le même jour après un blocage.
3. **Calendrier** : collecte du 08/12 au 10/12 au soir au plus tard ; **11/12 : export, figeage,
   contrôle, suppression du texte, quel que soit l'état du lot**. 12/12 en réserve.
   Un profil collecté non lu n'a pas de texte : il ne bloque pas la suppression.
4. **Requêtes** : `france_historique` désactivée (`active: false`) ; les 7 régions jamais lancées
   restent actives, dans l'ordre du fichier, `max_pages` 3, sans `max_profils` par région.
5. **Reprise** : `LOT_DEBUT = "2026-12-08"` ; `--reprise` ne touche que le nouveau lot.
6. **Enrichissement web** (`run_poc004`) : exclu.
7. **Excel envoyé le 12/11** copié avant d'être écrasé par `run_poc015` :
   `_backup_prospection/profils_magasin_envoye_client_2026-11-12.{xlsx,csv}`
   (MD5 xlsx `567862ee1cf25b7fcc4aa5116eec7cc4`, csv `d60dd56cf63b63510614e66a414056d2`).

## Code

- `config/requetes_recherche.json` : `france_historique` → `active: false`. Rien d'autre.
- `run_poc019.py` : `LOT_DEBUT` → `"2026-12-08"` et commentaires. Aucune autre modification.
- Tests : aucun ajusté (`test_run_poc019` passe `LOT_DEBUT` comme date, sans dépendre de sa
  valeur ; aucun test ne lit le drapeau `active` de `france_historique`). 454 passed.

## Runs réels (lancés par l'utilisateur)

Avant chaque lancement : sauvegarde datée du magasin et du journal dans `_backup_prospection`
(MD5 notés). Commande : `uv run python -m source.backend.adapters.scraping.run_poc019 --profils 25`.

Après chaque lancement, contrôle en `mode=ro` contre la sauvegarde : nouvelles URL seulement,
les 181 lignes existantes identiques (dont 131 `commentaire_client`), `user_version` 5,
`integrity_check` ok, nouvelles lignes scorées et lues ; doublons d'adresse (`identifiant_url` +
nom normalisé), fusion `run_poc020` sur décision de l'utilisateur.

## Clôture (11/12/2026 au plus tard)

`run_poc015` (181 + N lignes, 26 colonnes) ; `run_poc016_suppression --figer` (nouveaux seuls) ;
`--controler` : 0 écart ; puis POC-016 étape 11 (suppression du texte des 181 + N), avec
l'inventaire des fichiers à texte brut complété des sauvegardes de ce lot.

## Risques

- Compte LinkedIn de l'utilisateur : cadence accélérée ; garde-fou = arrêt au premier blocage.
- Échéance du 12/12 : la suppression du 11/12 ne dépend pas de la fin de la collecte.
- Finalité : le client ne s'est plus manifesté depuis le 12/11 ; collecte décidée par
  l'utilisateur en connaissance de cause.
