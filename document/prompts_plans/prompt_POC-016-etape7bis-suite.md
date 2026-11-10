Tu travailles dans le repo ProspectionLinkedIn avec Claude Code dans VS Code.

Je viens de faire un /clear pour réduire le contexte. Tu dois reprendre proprement à partir de la
documentation projet, mais sans relire tout le repository.

## Ticket à traiter

Ticket : POC-016
Titre : Extraction des rubriques « Expérience » et « Infos » — suite de l'étape 7 bis
Objectif : exploiter le relevé (lancé par l'utilisateur) sur les « … plus » et la page
`/details/experience/`, corriger les sélecteurs, écrire le mode `run_poc002 --complement`, puis
accompagner les runs réels de lecture complémentaire et remesurer avant / après.

Critère d'acceptation :
* relevé lu : « … plus » cache-t-il du texte à `inner_text` (écart de longueur après clic,
  requêtes xhr/fetch) ? la page de détail donne-t-elle toute la liste (postes lus contre annoncés,
  plus de « Tout afficher ») ? sélecteurs corrigés dans `selectors.py` d'après les dumps ;
* **périmètre** (décidé le 10/11) : 67 provisoires + 3 vides (Charlotte Levêque, Aleth Merquiol,
  Michael HALO) ; réduit aux listes tronquées (environ 25 + 3) si « … plus » n'est qu'une coupure
  CSS. Liste d'URL calculée en lecture seule (verdict non stocké, D3), passée à
  `profils_a_completer` ;
* `--complement` : même boucle que `lire_lot` (blocage → arrêt, page non chargée non marquée,
  garde-fou des vides), écriture par `enregistrer_lecture_complementaire` (colonnes v4 seules),
  paliers, bilan en longueurs ;
* runs **lancés par l'utilisateur**, 2 lancements par jour au plus, **sauvegarde datée avant chaque
  run** (magasin + journal, MD5), contrôle `mode=ro` après : 131 URL, aucun écart hors colonnes du
  parcours, colonnes v3 inchangées, **131 `commentaire_client` identiques** ;
* re-mesure : `run_poc016_evaluation --controle --avant` contre `--controle` (lot 1, lot 2, lus en
  entier / en partie, compromis, cas 7 bis), en rappelant que le lot 2 a déjà été vu ;
* `config/scoring_rules.json` inchangé ; verdict et indicateurs calculés, non stockés.

La branche attendue est `master` (390 tests).

## Commande du relevé (si pas encore lancé)

```powershell
uv run python -m source.backend.adapters.scraping.run_poc002 --releve `
  https://www.linkedin.com/in/marc-michaud-a21605161/ `
  https://www.linkedin.com/in/myriam-korchi-a830558/ `
  https://www.linkedin.com/in/j%C3%A9r%C3%A9my-azoulay-7189a8398/ `
  https://www.linkedin.com/in/charlotte-lev%C3%AAque%F0%9F%94%A5coaching-professionnel-6158a15/
```

Rien d'écrit ; dumps dans `tests/temp/` (gitignore, données
personnelles). Coller la sortie console à l'agent.

## Périmètre autorisé

* `source/backend/adapters/scraping/run_poc002.py`, `selectors.py`, `profile_email.py` (lecture)
* `source/backend/adapters/storage/profile_store.py`, `run_poc016_evaluation.py`
* `source/backend/core/parcours.py` si le texte de la page de détail a une autre forme
* tests ciblés correspondants

Hors périmètre : `config/scoring_rules.json`, exports, ré-import, POC-018, toute modification de
`commentaire_client`, tout run LinkedIn lancé par l'agent, refactoring global, renommage,
suppression de fichier, secrets.

## Documents à lire en premier

1. `CLAUDE.md`
2. `document/claude_code/AGENTS.md`
3. `document/claude_code/handoff.md` — sections 25 et 26
4. `document/Backlog.md` — section `## POC-016`, décisions du 10/11
5. `document/claude_code/task_list.md` — ligne POC-016
6. `document/prompts_plans/plan_POC-016.md` — « Étape 7 bis »

Puis : `run_poc002.py` (`--releve`, `lire_lot`), `selectors.py`, `profile_email.py` (fin du
fichier), `profile_store.py` (`profils_a_completer`, `enregistrer_lecture_complementaire`) et les
dumps `tests/temp/poc016_releve_*` s'ils existent (ne jamais en afficher le texte brut).

## État vérifié au 10/11/2026

* Tests : **390 passed**.
* Magasin : v4, 131 profils, 131 lus, 0 complété, empreinte `fce8560d732355f0ee4d3d43631d51b3` ;
  journal `d3bf1938fafdc22ac82f7a6e6b0c969d`. Si l'empreinte a changé, s'arrêter et le signaler.
* Sauvegardes dans `D:\Documents\Dev\_backup_prospection` (texte brut : étape 11).
* Afficher les noms avec `sys.stdout.reconfigure(encoding="utf-8")`.

## Méthode obligatoire

Étape 1 — Vérifier branche, état Git, tests, empreintes ; lire le relevé ; ne rien modifier.
Étape 2 — Plan court du mode `--complement` (sélecteurs, lecture, liste d'URL, paliers) ; attendre
la validation ; l'ajouter à `plan_POC-016.md` ; commit `docs: POC-016 plan — …`.
Étape 3 — Implémentation, petit diff, tests ciblés ; commande de run donnée à l'utilisateur,
sauvegarde datée avant chaque run.
Étape 4 — Vérification : `uv run pytest tests/ -q` ;
`uv run python -m source.backend.adapters.storage.run_poc016_evaluation --controle` (et `--avant`).
Étape 5 — Fin de session : `Backlog.md`, `task_list.md` (nb tests), `handoff.md`, `CLAUDE.md` ;
prompt suivant ; commit `docs: POC-016 étape 7 bis — …`.

## Contraintes de style

Réponses en français, commentaires de code en anglais, affirmations taguées [Code] /
[Documentation] / [Inférence], jamais de correction silencieuse d'une donnée métier.
