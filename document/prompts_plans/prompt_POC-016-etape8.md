Tu travailles dans le repo ProspectionLinkedIn avec Claude Code dans VS Code.

Je viens de faire un /clear pour réduire le contexte. Tu dois reprendre proprement à partir de la
documentation projet, mais sans relire tout le repository.

## Ticket à traiter

Ticket : POC-016
Titre : Extraction des rubriques « Expérience » et « Infos » — étape 8, signaux et verdict estimé
Objectif : à partir du texte des 131 profils lus (étape 7 close le 10/11/2026), dériver en mémoire
les signaux de parcours et un **verdict estimé** selon la grille du client (rien à voir / mauvais /
bon / excellent), par des fonctions pures dans `core/`, **sans rien écrire dans le magasin**.

Critère d'acceptation (étape 8, voir `plan_POC-016.md`, « Actualisation du 05/11/2026 ») :
* nouveaux signaux dans `core/parcours.py` : coach business en activité, coach de vie, activité en
  parallèle, ancien dirigeant privé, fonction publique (contrat « Fonctionnaire » **et** employeurs
  publics), associatif (employeurs), coach récent (< 2 ans, non cumulé) ;
* verdict selon la grille, **critères négatifs d'abord** : (a) pas coach business en activité →
  rien à voir ; (b) fonction publique, activité en parallèle ou coach de vie → mauvais ; (c) ancien
  dirigeant privé → excellent ; (d) sinon → bon ;
* correction des 3 défauts connus du lecteur de postes (`lire_postes`) : poste sans dates ignoré
  (Anne-Laure F, Mathieu Destrez Coaching), postes regroupés sous un employeur mal découpés
  (Christian Boucheny, EDF), « Chef d'entreprise » non reconnu comme direction ;
* **règle de l'utilisateur (10/11) : ne jamais passer à côté d'un élément éliminatoire situé dans
  la partie non lue.** Détection de la lecture incomplète : liste tronquée (« Tout afficher » en fin
  d'Expérience, 54 profils) et texte coupé (« … plus » en fin de ligne : 96 Expériences, 89 Infos ;
  seuls 14 profils sur 128 non vides n'ont aucune troncature). **Ordre décidé le 10/11 : aller
  d'abord au bout (étapes 8 et 9) sur le texte déjà lu.** Le verdict est calculé sur la partie lue
  et accompagné d'un indicateur **« lecture incomplète »** : un critère négatif lu → « mauvais »
  (sûr) ; « bon » ou « excellent » sur lecture incomplète → **provisoire**. Vides et quasi vides →
  « indéterminé » ;
* aperçu en mémoire sur les 131 : répartition des verdicts, lus en entier / en partie. La
  comparaison avec le client est l'étape 9 (même session si l'étape 8 est validée) ; « afficher la
  suite » (étape 7 bis, run réel) vient **après la mesure** ;
* tests unitaires sur texte synthétique (aucun texte réel dans les tests) ;
* verdict et indicateurs **calculés, non stockés** (D3) ; `config/scoring_rules.json` inchangé.

La branche attendue est `master` (330 tests).

## Périmètre autorisé

* `source/backend/core/parcours.py` (signaux, lecteur de postes, verdict) — ou un module pur voisin
  dans `core/` si le plan le justifie
* `tests/unit/test_parcours.py`
* lecture seule du magasin (`mode=ro`) pour un aperçu en mémoire des verdicts sur les 131, script
  dans le scratchpad, jamais de texte brut recopié dans un fichier versionné

Hors périmètre :
* mesure contre les annotations et réglage (étape 9, évaluateur `run_poc014_evaluation`) ;
* `config/scoring_rules.json`, exports, POC-018 ;
* toute écriture du magasin (dont `commentaire_client` et l'effacement de dates de lecture) ;
* tout run LinkedIn réel. Une relecture des 3 vides ou une visite de la page de détail des postes
  ne se décide **qu'en proposition**, avec plan et sauvegarde, pour une session ultérieure ;
* pas de refactoring global, pas de renommage de module, pas de suppression de fichier, pas de
  modification de secrets.

## Documents à lire en premier

Lis uniquement ces fichiers au démarrage :

1. `CLAUDE.md`
2. `document/claude_code/AGENTS.md`
3. `document/claude_code/handoff.md` — section 23 (« Points de vigilance », « Run 6 » et « Bilan de
   l'étape 7 »)
4. `document/Backlog.md` — uniquement la section `## POC-016`
5. `document/claude_code/task_list.md` — ligne POC-016
6. `document/prompts_plans/plan_POC-016.md` — « Actualisation du 05/11/2026 » (décisions, grille)

Puis (OBLIGATOIRE avant d'écrire une ligne) :
* `source/backend/core/parcours.py` et ses appelants ;
* `tests/unit/test_parcours.py`.

Ne lis pas tout le repo.

## État vérifié au 10/11/2026

* Tests : **330 passed**.
* Magasin : 131 profils, **131 lus**, 0 opposé, 131 commentaires, `user_version` 3, empreinte
  `7dbf676c090080275011b0870900b03b`. `journal_collecte.csv` : `d3bf1938fafdc22ac82f7a6e6b0c969d`.
  Si l'empreinte a changé, s'arrêter et le signaler.
* Vides des deux rubriques : Charlotte Levêque, Aleth Merquiol, Michael HALO. Quasi vide : Gabriel
  De Almeida (108 car.). Colonnes : `texte_experience`, `texte_infos`, `date_lecture_parcours`.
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

Étape 2 — Plan court : résumé (5 lignes max), fichiers, risque principal, tests prévus, plan en 3
à 5 étapes, questions bloquantes (notamment les listes d'employeurs publics et associatifs, à
valider par l'utilisateur). Attends ma validation, puis sauvegarde le plan dans
`plan_POC-016.md` (section « Étape 8 ») et commit `docs: POC-016 plan — étape 8 …`.

Étape 3 — Implémentation contrôlée : petit diff, tests ciblés.

Étape 4 — Vérification :

```powershell
uv run pytest tests/unit/test_parcours.py -v
uv run pytest tests/ -q
```

Étape 5 — Fin de session (OBLIGATOIRE) : `Backlog.md` (section POC-016), `task_list.md` (avec nb
tests), `handoff.md`, `CLAUDE.md` (« État actuel », deux lignes) ; prompt du suivant dans
`document/prompts_plans/prompt_POC-016-etape9.md` (ou suite de l'étape 8) ; commit
`docs: POC-016 étape 8 — description courte`.

## Contraintes de style

* Réponses en français, commentaires de code en anglais.
* Affirmations taguées [Code] / [Documentation] / [Inférence].
* Ne corrige jamais silencieusement une donnée métier sensible.

## Première réponse attendue

Ne modifie aucun fichier. Vérifie la branche, l'état Git, la suite de tests (330) et l'empreinte du
magasin ; lis les fichiers listés ; résume l'étape 8 ; propose le plan court ; attends ma
validation.
