# Plan POC-018 — Verdict estimé et variables intermédiaires dans le fichier Excel

Validé par l'utilisateur le 11/11/2026 (« ok go »), sur les trois recommandations.

## Résumé

Ajouter à l'export (CSV et classeur) 8 colonnes calculées après `commentaire_client` :
`verdict_estime`, `motif_verdict`, `coach_business_en_cours`, `anciennete_coach`,
`activite_parallele`, `fonction_publique`, `ancien_dirigeant_prive`, `lecture`. Verdict calculé
comme la mesure de POC-016 (`textes_du_parcours`, complément compris), jamais stocké (D3), aucun
texte brut exporté. Ré-import : colonnes acceptées et ignorées ; anciens classeurs à 17 et 16
colonnes acceptés. Régénération de l'Excel des 131 profils pour le mail de l'étape 10.

## Décisions

1. `textes_du_parcours` déplacé **sans changement** dans `core/parcours.py` (fonction pure,
   aucune règle) ; `run_poc016_evaluation` l'importe de là. Évite qu'un adaptateur dépende d'un
   script `run_*` et toute duplication (critère « mêmes verdicts »).
2. Valeurs :
   - `verdict_estime` : mots du client, accentués (`excellent`, `bon`, `mauvais`, `rien à voir`,
     `indéterminé`) ;
   - `motif_verdict` : motifs séparés par « ; » ; un « bon » sans motif → « aucun critère
     négatif » ;
   - `anciennete_coach` : années, virgule décimale (« 1,5 »), vide si aucun poste de coach en
     cours ;
   - `lecture` : `entière` / `partielle` / `page vide` (aucun poste lu) ;
   - colonnes oui/non vides si le verdict est indéterminé ; les 8 colonnes vides si le profil
     n'a pas été lu.
3. `run_poc001` / `run_poc003` / `run_poc004` ne passent pas le texte : leurs 8 colonnes sortent
   vides (documenté). L'Excel du client ne sort que par `run_poc015`.

## Fichiers

- `source/backend/core/parcours.py` (ajout de `textes_du_parcours`, aucune règle modifiée)
- `source/backend/adapters/storage/run_poc016_evaluation.py` (import)
- `source/backend/adapters/storage/csv_export.py`, `xlsx_export.py`, `run_poc015.py`
- `tests/unit/test_csv_export.py`, `tests/unit/test_xlsx_export.py`
- `profile_store.py` **non touché** : le ré-import ne lit que `url`, `commentaire_client`,
  `ne_plus_traiter`, `statut_coordonnees` ; `enregistrer_profils` que `_CHAMPS_COMPLETABLES`.

## Risques

- Texte brut dans le fichier : lignes construites sur `PROFILE_CSV_FIELDS` seulement, test dédié.
- Exclusion `ne_plus_traiter` : `run_poc015` garde `lister_profils`, parcours joint par URL en
  `mode=ro`.

## Étapes

1. Plan commité.
2. Code (parcours, csv_export, xlsx_export, run_poc015, run_poc016_evaluation).
3. Tests ciblés puis suite complète.
4. Régénération `run_poc015` (lecture seule) ; contrôle : 131 lignes, 131 annotations, Edouard
   Pierre, verdicts = `mesurer_profils` sur 131, empreintes inchangées, aucun texte brut.
5. Relecture du mail, fin de session.

---

## Suite du 12/11/2026 — noms de colonnes et proposition de contact

Validé par l'utilisateur le 12/11/2026, avant l'envoi du mail (aucun classeur à 25 colonnes n'a
été envoyé au client).

**Constats** :
- [Code] `verdict_estime` ne dépend que de la rubrique « Expérience » : « Infos » ne produit que
  `longueur_infos` et `infos_coupee`, lus par aucune règle. Le titre n'y entre pas non plus.
- [Documentation] La combinaison recommandée dans le mail (titre au seuil 60, moins les profils que
  l'outil juge mauvais ou rien à voir) n'existe pas dans le code : chiffres calculés par un script
  du scratchpad à l'étape 10 (19 contactés, 14 bons ou excellents, sur chacun des deux lots).

**Décisions** :
1. `verdict_estime` → **`verdict_experience`** (export seulement ; le verdict n'est pas stocké).
2. `score` exporté sous le nom **`score_titre`** ; le magasin garde la colonne `score` (pas de
   migration). `categorie` et `justification` **gardent leur nom**.
3. Nouvelle colonne calculée **`proposition_contact`**, en tête des colonnes du parcours :
   - « à contacter » : retenu par le titre (`score` ≥ seuil, `categorie` ≠ catégorie d'exclusion,
     comme `selectionner_profils_interessants`) et verdict ni « mauvais » ni « rien à voir »
     (un « indéterminé » retenu par le titre reste à contacter) ;
   - « écarté par le titre » ;
   - « écarté par l'expérience » : retenu par le titre, verdict mauvais ou rien à voir ;
   - vide : profil non lu (pas de lecture du parcours).
   Seuil et exclusion lus dans `config/scoring_rules.json`, non modifié.
4. Ré-import : les en-têtes déjà envoyés au client (09/09, 16 colonnes ; 22/10, 17 colonnes)
   restent acceptés avec `score`. L'en-tête à 25 colonnes, jamais envoyé, n'est pas gardé.

**Fichiers** : `core/parcours.py` (fonction pure), `csv_export.py`, `xlsx_export.py`,
`run_poc015.py`, `tests/unit/test_csv_export.py`, `tests/unit/test_xlsx_export.py`,
`tests/unit/test_parcours.py` si besoin.

**Contrôle** : Excel régénéré par `run_poc015` (131 lignes, 26 colonnes) ; `proposition_contact`
recompté par lot = 19 à contacter dont 14 bons ou excellents, sur chaque lot, sinon arrêt avant
commit ; empreinte du magasin inchangée (`98e9e4dd…7bb`, journal `d3bf1938…6d`).
