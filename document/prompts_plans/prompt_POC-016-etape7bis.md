Tu travailles dans le repo ProspectionLinkedIn avec Claude Code dans VS Code.

Je viens de faire un /clear pour réduire le contexte. Tu dois reprendre proprement à partir de la
documentation projet, mais sans relire tout le repository.

## Ticket à traiter

Ticket : POC-016
Titre : Extraction des rubriques « Expérience » et « Infos » — étape 7 bis, lecture complémentaire
Objectif : lire la partie du parcours que la première visite n'a pas vue (listes de postes
tronquées « Tout afficher », paragraphes coupés « … plus ») et relire les 3 profils vides, pour que
le verdict estimé ne passe à côté d'aucun critère éliminatoire. Puis remesurer avec
`run_poc016_evaluation --controle`. Décidé par l'utilisateur le 10/11/2026, avant la présentation
au client (étape 10).

Critère d'acceptation :
* **relevé sans écriture** d'abord (mode `--releve` ou voisin) sur quelques profils tronqués :
  la page `/details/experience/` et l'ouverture des « … plus » sont vérifiées sur DOM réel,
  sélecteurs centralisés dans `selectors.py` ; on mesure si « … plus » cache du texte ou n'est
  qu'une coupure CSS ;
* **périmètre décidé dans le plan** : les 10 cas « client mauvais, estimé à contacter, lecture
  incomplète » d'abord, ou les 114 profils lus en partie, plus les 3 vides (Charlotte Levêque,
  Aleth Merquiol, Michael HALO) ;
* **écriture sur des profils déjà lus** : aujourd'hui refusée par `deja_lu`. Nouvelle voie
  explicite (texte complémentaire ou remplacement, avec date), plan validé et **sauvegarde datée
  avant chaque run** (magasin + journal, MD5), contrôle `mode=ro` après : 131 URL, aucun écart hors
  colonnes du parcours, **131 `commentaire_client` identiques** ;
* **migration de schéma** seulement si le plan la justifie (plan validé, sauvegarde) ;
* runs réels **lancés par l'utilisateur** (paliers, 2 lancements par jour au plus, arrêt immédiat
  sur blocage, D5/D6) ;
* re-mesure : mêmes chiffres que l'étape 9 (lot 1, lot 2, lus en entier / en partie, compromis,
  cas 7 bis), avant et après, en rappelant que le lot 2 a déjà été vu ;
* verdict et indicateurs **calculés, non stockés** (D3) ; `config/scoring_rules.json` inchangé.

La branche attendue est `master` (373 tests).

## Périmètre autorisé

* `source/backend/adapters/scraping/run_poc002.py` et `selectors.py` (lecture complémentaire)
* `source/backend/adapters/storage/profile_store.py` (voie d'écriture sur profils déjà lus)
* `source/backend/core/parcours.py` si le texte complet change la lecture des indicateurs
* tests ciblés : `tests/unit/test_parcours.py`, `test_parcours_evaluation.py`, tests du magasin et
  de `run_poc002`

Hors périmètre :
* `config/scoring_rules.json`, exports, ré-import, POC-018 ;
* toute modification de `commentaire_client` ;
* tout run LinkedIn lancé par l'agent (donner la commande à l'utilisateur) ;
* pas de refactoring global, pas de renommage de module, pas de suppression de fichier, pas de
  modification de secrets.

## Documents à lire en premier

Lis uniquement ces fichiers au démarrage :

1. `CLAUDE.md`
2. `document/claude_code/AGENTS.md`
3. `document/claude_code/handoff.md` — sections 23 (étape 7), 24 et 25
4. `document/Backlog.md` — uniquement la section `## POC-016`
5. `document/claude_code/task_list.md` — ligne POC-016
6. `document/prompts_plans/plan_POC-016.md` — « Étape 7 » et « Étape 9 »

Puis (OBLIGATOIRE avant d'écrire une ligne) :
* `run_poc002.py` (mode lecture et `--releve`) et `selectors.py` ;
* `profile_store.py` : `profils_a_lire`, `enregistrer_lecture_parcours`, `deja_lu` ;
* `core/parcours.py` : `liste_tronquee`, `experience_coupee`, `infos_coupee` ;
* `adapters/storage/run_poc016_evaluation.py`.

Ne lis pas tout le repo.

## État vérifié au 10/11/2026

* Tests : **373 passed**.
* Magasin : 131 profils, 131 lus, 131 commentaires, `user_version` 3, empreinte
  `d8796b3e161ed2d8fb767437c18aaec7` (note d'Edouard Pierre corrigée le 10/11).
  `journal_collecte.csv` : `d3bf1938fafdc22ac82f7a6e6b0c969d`. Si l'empreinte a changé,
  s'arrêter et le signaler.
* Lus en entier : 17 (dont les 3 vides) ; lus en partie : 114. « Tout afficher » sur 54 profils.
* Cas « client mauvais, estimé à contacter, lecture incomplète » : 7 (lot 1) + 3 (lot 2).
* Sauvegardes dans `D:\Documents\Dev\_backup_prospection`. Elles contiennent le texte brut : la
  suppression (étape 11) devra aussi les couvrir.
* Afficher les noms avec `sys.stdout.reconfigure(encoding="utf-8")`.

## Branche et sécurité Git

```powershell
git status --short
git branch --show-current
```

Ne fais jamais : git reset --hard ; checkout destructif ; suppression de fichiers ; amend de
commit ; modification de fichiers non liés au ticket.

## Méthode obligatoire

Étape 1 — Lecture et diagnostic, sans modifier aucun fichier.

Étape 2 — Plan court : résumé (5 lignes max), fichiers, risque principal (blocage LinkedIn,
réécriture d'un profil déjà lu, perte du texte de la première lecture), tests prévus, plan en 3 à
5 étapes, questions bloquantes (périmètre 10 ou 114 profils, remplacement ou complément du texte,
migration ou non). Attends ma validation, puis sauvegarde le plan dans `plan_POC-016.md` (section
« Étape 7 bis ») et commit `docs: POC-016 plan — étape 7 bis …`.

Étape 3 — Implémentation contrôlée : petit diff, tests ciblés ; commandes de run données à
l'utilisateur, sauvegarde datée avant chaque run.

Étape 4 — Vérification :

```powershell
uv run pytest tests/unit/ -v
uv run pytest tests/ -q
uv run python -m source.backend.adapters.storage.run_poc016_evaluation --controle
```

Étape 5 — Fin de session (OBLIGATOIRE) : `Backlog.md` (section POC-016), `task_list.md` (avec nb
tests), `handoff.md`, `CLAUDE.md` (« État actuel », deux lignes) ; prompt du suivant dans
`document/prompts_plans/` (suite de l'étape 7 bis ou étape 10) ; commit
`docs: POC-016 étape 7 bis — description courte`.

## Contraintes de style

* Réponses en français, commentaires de code en anglais.
* Affirmations taguées [Code] / [Documentation] / [Inférence].
* Ne corrige jamais silencieusement une donnée métier sensible.

## Première réponse attendue

Ne modifie aucun fichier. Vérifie la branche, l'état Git, la suite de tests (373) et l'empreinte du
magasin ; lis les fichiers listés ; résume l'étape 7 bis ; propose le plan court ; attends ma
validation.
