Tu travailles dans le repo ProspectionLinkedIn avec Claude Code dans VS Code.

Je viens de faire un /clear pour réduire le contexte. Tu dois reprendre proprement à partir de la
documentation projet, mais sans relire tout le repository.

## Ticket à traiter

Ticket : POC-018
Titre : Verdict estimé et variables intermédiaires dans le fichier Excel
Objectif : produire l'Excel à jour (131 profils, 131 annotations) avec le verdict estimé de
POC-016 et les indicateurs qui l'expliquent, pour qu'il soit joint au mail de présentation déjà
rédigé (`document/compte_rendu/2026 11 11 - brouillon mail Michel - resultat du verdict estime (a coller dans Outlook).txt`).

Critère d'acceptation :
* colonnes calculées à l'export, après `commentaire_client`, liste à valider au plan (proposition
  dans `document/Backlog.md`, section POC-018) : `verdict_estime`, `motif_verdict`,
  `coach_business_en_cours`, `anciennete_coach`, `activite_parallele`, `fonction_publique`,
  `ancien_dirigeant_prive`, `lecture` ;
* verdict calculé comme la mesure (`textes_du_parcours`, complément compris) : sur les 131, mêmes
  verdicts que `run_poc016_evaluation --controle` (test ou contrôle) ;
* aucun texte brut du parcours dans le CSV ni le classeur (testé) ;
* ré-import : un classeur avec les nouvelles colonnes est accepté, les colonnes calculées sont
  **ignorées** (jamais écrites en base), l'ancien classeur à 17 colonnes et celui à 16 restent
  acceptés ; `commentaire_client` seul repris, comme aujourd'hui ;
* aucune migration (D3 : verdict non stocké) ; magasin inchangé (empreinte
  `98e9e4ddaaa449be9b1fa6cf657c17bb`, journal `d3bf1938fafdc22ac82f7a6e6b0c969d`) ;
* export régénéré par l'utilisateur ou l'agent via la commande existante (`run_poc015`), contrôlé
  (131 lignes, 131 annotations, Edouard Pierre « bon profil (corrigé…) ») ;
* mail relu : les colonnes qu'il annonce correspondent au fichier.

La branche attendue est `master` (396+ tests).

## Périmètre autorisé

* `source/backend/adapters/storage/csv_export.py`, `xlsx_export.py`, `run_poc015.py`
* le chemin de ré-import dans `profile_store.py` (lecture du classeur client) — lire avant de toucher
* `source/backend/core/parcours.py` en lecture (aucune règle modifiée)
* `tests/unit/test_csv_export.py`, `tests/unit/test_xlsx_export.py`, tests du ré-import
* le brouillon de mail (ajustement des colonnes annoncées seulement)

Hors périmètre :
* pas de refactoring global ;
* pas de changement d'architecture ;
* pas de renommage de module ;
* pas de suppression de fichier ;
* pas de modification de secrets ou fichiers sensibles ;
* aucune règle de verdict ni `config/scoring_rules.json` modifié ; aucun run LinkedIn ; aucune
  écriture du magasin ; étape 11 (suppression du texte) ; envoi au client (fait par l'utilisateur).

## Documents à lire en premier

Lis uniquement ces fichiers au démarrage :

1. `CLAUDE.md`
2. `document/claude_code/AGENTS.md`
3. `document/claude_code/handoff.md` — section 28
4. `document/Backlog.md` — sections `## POC-018`, `## POC-013`, `## POC-015`
5. `document/claude_code/task_list.md` — lignes POC-018 et POC-016

Puis (OBLIGATOIRE avant d'écrire une ligne) :
`csv_export.py`, `xlsx_export.py`, `run_poc015.py`, le ré-import dans `profile_store.py` et ses
appelants, `run_poc016_evaluation.py` (`textes_du_parcours`, `mesurer_profils`), `core/parcours.py`
(`SignauxParcours`, `VerdictEstime`, `estimer_verdict`), le brouillon de mail.

Ne lis pas tout le repo.

## Branche et sécurité Git

```powershell
git status --short
git branch --show-current
```

La branche attendue est `master`. Ne change pas de branche sans validation humaine.

Ne fais jamais :
* git reset --hard ;
* checkout destructif ;
* suppression de fichiers ;
* amend de commit ;
* modification de fichiers non liés au ticket.

## Méthode obligatoire

Étape 1 — Lecture et diagnostic :
* lis les fichiers de documentation listés ;
* lis ensuite uniquement les fichiers de code nécessaires au ticket ;
* identifie les appels entrants/sortants des fonctions concernées (`core/` ne doit pas dépendre
  d'un module `run_*` : où placer `textes_du_parcours` ?) ;
* vérifie les empreintes ; ne modifie aucun fichier.

Étape 2 — Plan court :
Réponds d'abord avec :
1. résumé du ticket en 5 lignes maximum ;
2. fichiers à lire ou modifier ;
3. risque principal ;
4. tests prévus ;
5. plan en 3 à 5 étapes ;
6. questions bloquantes éventuelles.

Attends ma validation avant toute modification.

Étape 3 — Implémentation contrôlée :
Après validation :
* applique uniquement l'étape validée ;
* fais un petit diff ;
* évite toute modification opportuniste ;
* explique le diff ;
* lance uniquement les tests ciblés.

Étape 4 — Vérification :
```powershell
uv run pytest tests/unit/test_csv_export.py tests/unit/test_xlsx_export.py -q
uv run pytest tests/ -q
```

```powershell
pytest tests/ --collect-only -q
```

Étape 5 — Fin de session (OBLIGATOIRE) :
* `document/Backlog.md` — section POC-018 : ajouter ou compléter les specs ;
* `document/claude_code/task_list.md` : POC-018 → DONE avec métriques ;
* `document/claude_code/handoff.md` : nouvelle section (ce qui a été fait, fichiers modifiés, prochain ticket) ;
* `CLAUDE.md` — section « État actuel » : dernière session (ID + date) et prochain ticket actif, **deux lignes, aucune métrique** ;
* sauvegarder le prompt du prochain ticket dans `document/prompts_plans/prompt_[NEXT_TICKET].md`
  (vraisemblablement POC-016 étape 11, après l'envoi et la confirmation du client) ;
* commit : `git commit -m "docs: POC-018 DONE — description courte"`.

## Contraintes de style

* Réponses en français.
* Commentaires de code en anglais.
* Toute affirmation importante taguée [Code] / [Documentation] / [Inférence].
* Ne corrige jamais silencieusement une donnée métier sensible.

## Première réponse attendue

Ne modifie aucun fichier.

Commence par :
1. vérifier la branche et l'état Git ;
2. lire les fichiers listés → résumer le ticket ;
3. proposer un plan court ;
4. attendre ma validation.
