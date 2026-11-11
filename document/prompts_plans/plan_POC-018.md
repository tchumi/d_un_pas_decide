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
