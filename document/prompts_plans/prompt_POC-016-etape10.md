Tu travailles dans le repo ProspectionLinkedIn avec Claude Code dans VS Code.

Je viens de faire un /clear pour réduire le contexte. Tu dois reprendre proprement à partir de la
documentation projet, mais sans relire tout le repository.

## Ticket à traiter

Ticket : POC-016
Titre : Extraction des rubriques « Expérience » et « Infos » — étape 10, présentation au client
Objectif : préparer la présentation au client des résultats du verdict estimé (étapes 8, 9 et
7 bis), avant tout changement de la note ; échéance annoncée fin de la semaine du 09/11, sans
engagement ferme.

Critère d'acceptation :
* document de présentation dans `document/compte_rendu/` (brouillon, envoyé ou présenté par
  l'utilisateur), en français, lisible par le client sans connaître le code ;
* chiffres repris de `run_poc016_evaluation --controle` et `--controle --avant` relancés en
  lecture seule, jamais recopiés de mémoire : lot 1 et lot 2, verdict estimé contre règles v2 et
  compromis (v2 ≥ 60 moins les « mauvais » / « rien à voir » estimés), avant / après lecture
  complémentaire ;
* réserves explicites : lot 2 déjà vu (réglage du stage), « En formation » trouvé sur le lot 1,
  3 profils vides côté LinkedIn, excellents mal repérés ;
* questions au client listées : exceptions à sa grille (activité en parallèle, fonction publique :
  12 bons perdus à l'étape 9, plus Manuela Marquis), désaccords sur lecture entière (Alejandra
  DROUILLARD, Stéphanie GOYON, Myriam Korchi), suite (POC-018, durée de conservation du texte,
  étape 11) ;
* minimisation : pas de texte brut de profil recopié dans le document ; noms seulement là où le
  client doit trancher ;
* aucun réglage nouveau ; `config/scoring_rules.json`, magasin et `commentaire_client` inchangés ;
  verdict non stocké (D3).

La branche attendue est `master` (396 tests).

## Périmètre autorisé

* `document/compte_rendu/` (nouveau fichier de présentation)
* lecture seule du magasin via `run_poc016_evaluation.py` ; scripts d'appoint dans le scratchpad

Hors périmètre : `config/scoring_rules.json`, code de scoring et de scraping, exports, ré-import,
POC-018, toute modification de `commentaire_client`, tout run LinkedIn, refactoring, renommage,
suppression de fichier, secrets, envoi au client (fait par l'utilisateur).

## Documents à lire en premier

1. `CLAUDE.md`
2. `document/claude_code/AGENTS.md`
3. `document/claude_code/handoff.md` — sections 25 à 27
4. `document/Backlog.md` — section `## POC-016`, entrées du 10/11 et du 11/11
5. `document/claude_code/task_list.md` — ligne POC-016
6. `document/prompts_plans/plan_POC-016.md` — « Étapes actualisées », « Grille du client »,
   « Étape 9 », « Étape 7 bis »

Puis : `run_poc016_evaluation.py` (sorties à reprendre) ; le dernier compte rendu client de
`document/compte_rendu/` (ton et format).

## État vérifié au 11/11/2026

* Tests : **396 passed**.
* Magasin : v4, 131 profils, 131 lus, 25 complétés, empreinte `98e9e4ddaaa449be9b1fa6cf657c17bb` ;
  journal `d3bf1938fafdc22ac82f7a6e6b0c969d`. Si l'empreinte a changé, s'arrêter.
* Après lecture complémentaire : lot 1 22 contactés dont 13 (59 %, rappel 50 %), compromis 14/19
  (74 %), cas 0 ; lot 2 18 dont 13 (72 %, rappel 68 %), compromis 14/19 (74 %), cas 0.
* Le compromis n'est pas affiché par l'évaluateur : le recalculer (retenu v2 et décision estimée
  différente de « à écarter »).
* Afficher les noms avec `sys.stdout.reconfigure(encoding="utf-8")`.

## Méthode obligatoire

Étape 1 — Vérifier branche, Git, tests, empreintes ; relancer l'évaluation ; ne rien modifier.
Étape 2 — Plan court du document (sections, chiffres, questions) ; attendre la validation.
Étape 3 — Rédaction du brouillon ; relecture par l'utilisateur.
Étape 4 — `uv run pytest tests/ -q` (inchangé attendu).
Étape 5 — Fin de session : `Backlog.md`, `task_list.md` (nb tests), `handoff.md`, `CLAUDE.md` ;
prompt de la suite ; commit `docs: POC-016 étape 10 — …`.

## Contraintes de style

Réponses en français, commentaires de code en anglais, affirmations taguées [Code] /
[Documentation] / [Inférence], jamais de correction silencieuse d'une donnée métier.
