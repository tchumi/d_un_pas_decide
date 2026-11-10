Tu travailles dans le repo ProspectionLinkedIn avec Claude Code dans VS Code.

Je viens de faire un /clear. Tu reprends **POC-016 à l'étape 7, dernier run de lecture**. Ne relis
pas tout le repository.

## Ticket à traiter

Ticket : POC-016
Titre : Extraction des rubriques « Expérience » et « Infos » — étape 7, run 6
Objectif : lire les 26 derniers profils non lus du lot 2 (collecte 07/10), palier 30 (105/131 lus
le 10/11). Sauvegarde **avant** le run et contrôle après. Puis bilan de l'étape 7 sur les 131.

Critères (étape 7) : inchangés, voir `plan_POC-016.md`, « Étape 7 ». Le code est fait et a tourné en
réel cinq fois (5, 10, 30, 30 puis 30 lus ; 2 vides au total).

Déjà en place (commit `bc45786`) : `MAX_PROFILES = 30` et `PAUSE_ENTRE_PROFILS = (15.0, 45.0)` s.
Après le run 6 : 131/131 lus (si aucun échec) ; `profils_a_lire` doit alors renvoyer 0 profil.

La branche attendue est `master` (330 tests).

## Périmètre autorisé

* `source/backend/adapters/scraping/run_poc002.py` (constantes `MAX_PROFILES` et `PAUSE_ENTRE_PROFILS` seulement, sauf
  anomalie argumentée)
* lecture seule du magasin pour le lot nominatif, le contrôle et le bilan

Hors périmètre : signaux et verdict (étape 8), évaluateur (étape 9), `config/scoring_rules.json`,
exports, toute écriture de `commentaire_client`, relecture de Charlotte Levêque, Aleth Merquiol et
Gabriel De Almeida (étape 8).

## Documents à lire en premier

1. `CLAUDE.md`
2. `document/prompts_plans/plan_POC-016.md` — « Étape 7 »
3. `document/claude_code/handoff.md` — section 23 (dont « Run 5 »)

## État vérifié au 10/11/2026

* Tests : **330 passed**.
* Magasin : 131 profils, 105 lus (lot 1 : 81/81 ; lot 2 : 24/50), 131 commentaires, `user_version` 3,
  empreinte `57fa73ee26fa1c5fd1b00deed69bb278`. `journal_collecte.csv` : `d3bf1938fafdc22ac82f7a6e6b0c969d`.
  Si l'empreinte du magasin a changé depuis, s'arrêter et le signaler.
* Lancements du 10/11 : 1 (run 5). Un 2e est possible le même jour, sinon le 11/11.
* Aucune sauvegarde prise pour le run 6 : **à prendre le jour du run, avant que l'utilisateur
  lance la commande** (`profils_avant_lecture_run6_AAAA-MM-JJ.db` + journal, MD5 vérifiés). Ne pas
  donner la commande tant que la sauvegarde n'est pas faite.

## Interdit

* lancer soi-même un run LinkedIn réel ;
* lancer un run qui écrit le magasin sans sauvegarde datée du magasin et de `journal_collecte.csv`
  juste avant ;
* écrire dans `commentaire_client` ; modifier `config/scoring_rules.json` ;
* contourner une page de blocage ; plus de 2 lancements par jour.

## Rappels

* Runs lancés par l'utilisateur : sauvegarde, lot nominatif, commande
  (`uv run python -m source.backend.adapters.scraping.run_poc002`), sortie collée, contrôle ligne à
  ligne contre la sauvegarde (`mode=ro`), `commentaire_client` compris, les déjà lus inchangés texte
  compris. Les colonnes du parcours s'appellent `texte_experience`, `texte_infos`,
  `date_lecture_parcours`. Afficher les noms avec `sys.stdout.reconfigure(encoding="utf-8")`
  (emojis, console cp1252 ; `-I` ignore `PYTHONIOENCODING`).
* Sauvegardes contenant du texte brut (étape 11) : `profils_avant_lecture_run2_2026-11-09.db`,
  `profils_avant_lecture_run3_2026-11-09.db`, `profils_apres_lecture_run4_2026-11-09.db`,
  `profils_avant_lecture_run5_2026-11-10.db`, plus celle du run 6.
* Relever les fins « Tout afficher » (49/105 au 10/11, comptées sur la fin du texte d'Expérience)
  et les profils vides ou quasi vides (vides : Charlotte Levêque, Aleth Merquiol).
* Réponses en français, commentaires de code en anglais, affirmations taguées
  [Code] / [Documentation] / [Inférence].

## Première réponse attendue

Ne modifie aucun fichier. Vérifie la branche, l'état Git, la suite de tests (330) et l'empreinte du
magasin. Propose la sauvegarde et le lot nominatif du run 6 (26 profils), et attends la validation.
