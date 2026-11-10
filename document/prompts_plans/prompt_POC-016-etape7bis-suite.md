Tu travailles dans le repo ProspectionLinkedIn avec Claude Code dans VS Code.

Je viens de faire un /clear pour réduire le contexte. Tu dois reprendre proprement à partir de la
documentation projet, mais sans relire tout le repository.

## Ticket à traiter

Ticket : POC-016
Titre : Extraction des rubriques « Expérience » et « Infos » — fin de l'étape 7 bis
Objectif : contrôler le run `run_poc002 --complement` (28 profils, lancé par l'utilisateur), puis
remesurer avant / après et préparer l'étape 10 (présentation).

Critère d'acceptation :
* sauvegarde datée prise avant le run (magasin + journal, MD5 identiques aux originaux) ;
* contrôle `mode=ro` contre cette sauvegarde : 131 URL, **aucun écart hors des 3 colonnes v4**
  (`texte_experience_complet`, `texte_infos_complet`, `date_lecture_complementaire`), colonnes v3
  inchangées, **131 `commentaire_client` identiques**, profils complétés = ceux de la sortie,
  `user_version` 4, `integrity_check` ok, journal inchangé ;
* échecs (bloc du détail absent, ex. Charlotte Levêque) non marqués et listés ;
* re-mesure : `run_poc016_evaluation --controle --avant` contre `--controle` (lot 1, lot 2, lus en
  entier / en partie, cas « client mauvais, estimé à contacter, lecture incomplète », compromis
  v2 ≥ 60 moins les « mauvais » / « rien à voir » estimés à recalculer) ; rappeler que le lot 2 a
  déjà été vu et que « En formation » a été trouvé sur le lot 1 ;
* aucun réglage nouveau sans accord ; `config/scoring_rules.json` inchangé ; verdict non stocké (D3).

La branche attendue est `master` (396 tests).

## Commandes du run (si pas encore lancé — par l'utilisateur, jamais par l'agent)

```powershell
# 1. Sauvegarde datee (magasin + journal), puis empreintes a comparer
$j = Get-Date -Format yyyy-MM-dd
$b = "D:\Documents\Dev\_backup_prospection"
Copy-Item profils.db "$b\profils_avant_complement_run1_$j.db"
Copy-Item journal_collecte.csv "$b\journal_collecte_avant_complement_run1_$j.csv"
Get-FileHash profils.db, "$b\profils_avant_complement_run1_$j.db", journal_collecte.csv, "$b\journal_collecte_avant_complement_run1_$j.csv" -Algorithm MD5 | Format-Table Hash, Path

# 2. Run de lecture complementaire (28 profils, environ 15 a 30 minutes)
uv run python -m source.backend.adapters.scraping.run_poc002 --complement
```

## Périmètre autorisé

* lecture seule du magasin et des sauvegardes ; scripts de contrôle dans le scratchpad
* `run_poc016_evaluation.py` (affichage du compromis si utile), tests ciblés
* `run_poc002.py`, `selectors.py`, `profile_email.py` seulement si le run révèle un défaut

Hors périmètre : `config/scoring_rules.json`, exports, ré-import, POC-018, toute modification de
`commentaire_client`, tout run LinkedIn lancé par l'agent, refactoring, renommage, suppression de
fichier, secrets.

## Documents à lire en premier

1. `CLAUDE.md`
2. `document/claude_code/AGENTS.md`
3. `document/claude_code/handoff.md` — section 26
4. `document/Backlog.md` — section `## POC-016`, décisions du 10/11
5. `document/claude_code/task_list.md` — ligne POC-016
6. `document/prompts_plans/plan_POC-016.md` — « Étape 7 bis »

Puis : `run_poc002.py` (`main_complement`, `urls_a_completer`, `_lecteur_complement`, `lire_lot`),
`profile_store.py` (`enregistrer_lecture_complementaire`), `run_poc016_evaluation.py`.

## État vérifié au 10/11/2026

* Tests : **396 passed**.
* Magasin : v4, 131 profils, 131 lus, 0 complété, empreinte `fce8560d732355f0ee4d3d43631d51b3` ;
  journal `d3bf1938fafdc22ac82f7a6e6b0c969d`. Si l'empreinte a changé sans run, s'arrêter.
* Base « avant » : lot 1 25 contactés dont 14 (56 %), lus en entier 43, cas 4 ; lot 2 18 dont 13
  (72 %), lus en entier 34, cas 1.
* Dumps du relevé dans `tests/temp/` (données personnelles, à supprimer par l'utilisateur).
* Afficher les noms avec `sys.stdout.reconfigure(encoding="utf-8")`.

## Méthode obligatoire

Étape 1 — Vérifier branche, Git, tests, empreintes ; lire la sortie du run ; ne rien modifier.
Étape 2 — Contrôle en lecture seule contre la sauvegarde ; re-mesure avant / après.
Étape 3 — Plan court si un correctif ou un 2e run est nécessaire ; attendre la validation.
Étape 4 — `uv run pytest tests/ -q` ; évaluation `--controle` et `--controle --avant`.
Étape 5 — Fin de session : `Backlog.md`, `task_list.md` (nb tests), `handoff.md`, `CLAUDE.md` ;
prompt de l'étape 10 ; commit `docs: POC-016 étape 7 bis — …`.

## Contraintes de style

Réponses en français, commentaires de code en anglais, affirmations taguées [Code] /
[Documentation] / [Inférence], jamais de correction silencieuse d'une donnée métier.
