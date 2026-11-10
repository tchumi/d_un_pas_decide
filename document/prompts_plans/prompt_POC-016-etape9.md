Tu travailles dans le repo ProspectionLinkedIn avec Claude Code dans VS Code.

Je viens de faire un /clear pour réduire le contexte. Tu dois reprendre proprement à partir de la
documentation projet, mais sans relire tout le repository.

## Ticket à traiter

Ticket : POC-016
Titre : Extraction des rubriques « Expérience » et « Infos » — étape 9, mesure du verdict estimé
Objectif : mesurer le verdict estimé par `estimer_verdict` (`core/parcours.py`, étape 8 close le
10/11/2026) contre les annotations du client (`commentaire_client`), en mémoire, **sans rien écrire
dans le magasin**, pour décider de la suite : réglage des signaux, étape 7 bis (lecture
complémentaire) et présentation au client (étape 10).

Critère d'acceptation (étape 9, voir `plan_POC-016.md`, « Actualisation du 05/11/2026 » et
« Étape 8 ») :
* évaluateur étendu (`run_poc014_evaluation` ou module voisin) : verdict estimé contre verdict
  client, **réglage sur le lot 1 (81), contrôle sur le lot 2 (50)**, chiffres séparés ;
* matrice de confusion (excellent / bon / mauvais / rien à voir / indéterminé) et décision
  **à contacter / à écarter** (excellent et bon contre mauvais et rien à voir), excellent à part ;
* découpage **lus en entier / lus en partie**, et décompte des cas « client mauvais, estimé bon ou
  excellent, lecture incomplète » : c'est ce chiffre qui décide de l'étape 7 bis ;
* Edouard Pierre signalé comme erreur d'annotation connue (verdict correct « bon », call du 05/11) ;
* comparaison avec les règles v2 sur le titre (même lot, même découpage), pour dire ce que le
  parcours apporte ;
* motifs de chaque désaccord lisibles (signal en cause), **sans recopier de texte brut** dans un
  fichier versionné ;
* tout réglage d'un signal se fait sur le lot 1 seulement, puis est contrôlé sur le lot 2 ; chaque
  réglage est proposé à l'utilisateur avant d'être codé ;
* verdict et indicateurs **calculés, non stockés** (D3) ; `config/scoring_rules.json` inchangé.

La branche attendue est `master` (361 tests).

## Périmètre autorisé

* l'évaluateur (`run_poc014_evaluation` et ses tests) ou un module pur voisin si le plan le justifie
* `source/backend/core/parcours.py` et `tests/unit/test_parcours.py`, pour un réglage validé
* lecture seule du magasin (`mode=ro`), scripts d'aperçu dans le scratchpad

Hors périmètre :
* `config/scoring_rules.json`, exports, ré-import, POC-018 (colonnes dans l'Excel) ;
* toute écriture du magasin (dont `commentaire_client` et l'effacement de dates de lecture) ;
* tout run LinkedIn réel. L'étape 7 bis (lecture complémentaire, relecture des 3 vides) ne se
  décide **qu'en proposition**, avec plan et sauvegarde, pour une session ultérieure ;
* pas de refactoring global, pas de renommage de module, pas de suppression de fichier, pas de
  modification de secrets.

## Documents à lire en premier

Lis uniquement ces fichiers au démarrage :

1. `CLAUDE.md`
2. `document/claude_code/AGENTS.md`
3. `document/claude_code/handoff.md` — section 24 (étape 8 et « Points de vigilance »)
4. `document/Backlog.md` — uniquement la section `## POC-016`
5. `document/claude_code/task_list.md` — ligne POC-016
6. `document/prompts_plans/plan_POC-016.md` — « Actualisation du 05/11/2026 » et « Étape 8 »

Puis (OBLIGATOIRE avant d'écrire une ligne) :
* l'évaluateur `run_poc014_evaluation` et ses appelants / tests ;
* `source/backend/core/parcours.py` (`deriver_signaux`, `estimer_verdict`).

Ne lis pas tout le repo.

## État vérifié au 10/11/2026

* Tests : **361 passed**.
* Magasin : 131 profils, 131 lus, 131 commentaires, `user_version` 3, empreinte
  `7dbf676c090080275011b0870900b03b`. `journal_collecte.csv` : `d3bf1938fafdc22ac82f7a6e6b0c969d`.
  Si l'empreinte a changé, s'arrêter et le signaler.
* Aperçu de l'étape 8 : excellent 7, bon 36, mauvais 53, rien à voir 32, indéterminé 3 ; lus en
  entier 17, en partie 114.
* Points à surveiller : « coach de vie » détecté 0 fois ; « activité en parallèle » sur 76
  profils ; employeurs publics non listés (pompes funèbres publiques, Hospices civils de Lyon,
  DDETS, SDIS).
* Afficher les noms avec `sys.stdout.reconfigure(encoding="utf-8")` (emojis, console cp1252).

## Branche et sécurité Git

```powershell
git status --short
git branch --show-current
```

Ne fais jamais : git reset --hard ; checkout destructif ; suppression de fichiers ; amend de
commit ; modification de fichiers non liés au ticket.

## Méthode obligatoire

Étape 1 — Lecture et diagnostic, sans modifier aucun fichier.

Étape 2 — Plan court : résumé (5 lignes max), fichiers, risque principal (sur-apprentissage sur le
lot 1, comme `profil_dirigeant`), tests prévus, plan en 3 à 5 étapes, questions bloquantes
(notamment la correspondance entre les libellés de `commentaire_client` et les 5 verdicts).
Attends ma validation, puis sauvegarde le plan dans `plan_POC-016.md` (section « Étape 9 ») et
commit `docs: POC-016 plan — étape 9 …`.

Étape 3 — Implémentation contrôlée : petit diff, tests ciblés.

Étape 4 — Vérification :

```powershell
uv run pytest tests/unit/ -v
uv run pytest tests/ -q
```

Étape 5 — Fin de session (OBLIGATOIRE) : `Backlog.md` (section POC-016), `task_list.md` (avec nb
tests), `handoff.md`, `CLAUDE.md` (« État actuel », deux lignes) ; prompt du suivant dans
`document/prompts_plans/` (étape 7 bis, étape 10 ou suite de l'étape 9) ; commit
`docs: POC-016 étape 9 — description courte`.

## Contraintes de style

* Réponses en français, commentaires de code en anglais.
* Affirmations taguées [Code] / [Documentation] / [Inférence].
* Ne corrige jamais silencieusement une donnée métier sensible.

## Première réponse attendue

Ne modifie aucun fichier. Vérifie la branche, l'état Git, la suite de tests (361) et l'empreinte du
magasin ; lis les fichiers listés ; résume l'étape 9 ; propose le plan court ; attends ma
validation.
