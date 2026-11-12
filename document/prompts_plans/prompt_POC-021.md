Tu travailles dans le repo ProspectionLinkedIn avec Claude Code dans VS Code.

Je viens de faire un /clear pour réduire le contexte. Tu dois reprendre proprement à partir de la
documentation projet, mais sans relire tout le repository.

## Ticket à traiter

Ticket : POC-021
Titre : Lot suivant de profils — collecte, lecture, mise à jour du magasin et export Excel
Objectif : collecter un nouveau lot de profils jamais vus, renseigner dans la même passe LinkedIn
toutes les colonnes que l'outil sait remplir (titre, score, catégorie, justification, lecture
« Expérience » / « Infos », complément), puis régénérer `profils_magasin.xlsx`.

État de départ [Documentation : `handoff.md` section 33, `Backlog.md` POC-021] :
* magasin v5, 181 profils (131 annotés), 181 lus et figés, texte encore présent ; empreintes
  magasin `c627a943ebb8b880aa03d0f5975cea1f`, journal `1004381645d669d476880667fee75e85` ;
  454 tests ;
* `france_historique` épuisée ; 7 régions actives jamais lancées ;
* POC-016 étape 11 (suppression du texte) en attente, au plus tard le 08/12/2026.

**Prérequis, à vérifier avec moi avant toute chose** : la date (le lot doit être collecté avant
la suppression du texte de POC-016, sinon nouvelle suppression à prévoir), la taille du lot et
l'Excel envoyé le 12/11 (à copier avant que `run_poc015` l'écrase).

Critère d'acceptation :
* N profils nouveaux en base, disjoints des 181 ; 131 `commentaire_client` intacts ; aucune autre
  ligne existante modifiée (contrôle `mode=ro` contre la sauvegarde après chaque palier) ;
* chacun scoré, lu dans la passe qui l'a collecté, complété si la liste est tronquée ; arrêt
  propre au premier blocage, reprise sans recherche (`run_poc019 --reprise`) ;
* sauvegarde datée du magasin et du journal avant chaque run réel (MD5 notés) ;
* aucun doublon d'adresse (contrôle `identifiant_url` + nom normalisé ; fusion `run_poc020` si
  besoin, sur décision de l'utilisateur) ;
* export `run_poc015` : 181 + N lignes, 26 colonnes, `proposition_contact` renseignée pour les
  profils lus, aucun texte brut ;
* `run_poc016_suppression --figer` relancé à la fin (fige les seuls nouveaux), `--controler` :
  0 écart ;
* runs LinkedIn **lancés par l'utilisateur** (l'agent donne les commandes, ne les lance pas).

La branche attendue est `master` (454+ tests).

## Périmètre autorisé

* `config/requetes_recherche.json` (ordre, plafonds, drapeaux `active`), si retenu au plan ;
* `source/backend/adapters/scraping/run_poc019.py` seulement si le plan l'exige (ex. `LOT_DEBUT`) ;
* `tests/unit/test_run_poc019.py` en conséquence ;
* exécution de `run_poc015`, `run_poc016_suppression --figer` / `--controler`, scripts de contrôle
  en lecture seule dans le scratchpad.

Hors périmètre :
* pas de refactoring global ;
* pas de changement d'architecture ;
* pas de renommage de module ;
* pas de suppression de fichier ;
* pas de modification de secrets ou fichiers sensibles ;
* aucune règle de verdict ni `config/scoring_rules.json` modifié ; pas de suppression du texte
  (POC-016 étape 11, ticket à part).

## Documents à lire en premier

Lis uniquement ces fichiers au démarrage :

1. `CLAUDE.md`
2. `document/claude_code/AGENTS.md`
3. `document/claude_code/handoff.md` — sections 31, 32 et 33
4. `document/Backlog.md` — sections `## POC-021` et `## POC-019`
5. `document/claude_code/task_list.md` — lignes POC-021, POC-019, POC-016

Puis (OBLIGATOIRE avant d'écrire une ligne) :
`run_poc019.py` (`main`, `collecter_lot`, `lire_et_completer`, `LOT_DEBUT`, `lire_plafond`),
`config/requetes_recherche.json`, `document/prompts_plans/plan_POC-019.md`,
`run_poc015.py`, `run_poc016_suppression.py` (`--figer`, `--controler`).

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
* identifie les appels entrants/sortants des fonctions concernées ;
* vérifie les empreintes (`c627a943…`, `10043816…`) ; ne modifie aucun fichier.

Étape 2 — Plan court :
Réponds d'abord avec :
1. résumé du ticket en 5 lignes maximum ;
2. fichiers à lire ou modifier ;
3. risque principal ;
4. tests prévus ;
5. plan en 3 à 5 étapes (taille du lot, paliers, régions, contrôles, export) ;
6. questions bloquantes éventuelles (enrichissement web `run_poc004` inclus ou non, ordre avec
   POC-016 étape 11).

Attends ma validation avant toute modification.

Étape 3 — Implémentation contrôlée :
Après validation :
* applique uniquement l'étape validée ;
* fais un petit diff ;
* évite toute modification opportuniste ;
* explique le diff ;
* lance uniquement les tests ciblés ;
* pour chaque palier : sauvegarde datée, commande donnée à l'utilisateur, contrôle `mode=ro`.

Étape 4 — Vérification :
```powershell
uv run pytest tests/unit/test_run_poc019.py -q
uv run pytest tests/ -q
```

```powershell
pytest tests/ --collect-only -q
```

Étape 5 — Fin de session (OBLIGATOIRE) :
* `document/Backlog.md` — section POC-021 : ajouter ou compléter les specs ;
* `document/claude_code/task_list.md` : POC-021 → DONE avec métriques ;
* `document/claude_code/handoff.md` : nouvelle section (ce qui a été fait, fichiers modifiés, prochain ticket) ;
* `CLAUDE.md` — section « État actuel » : dernière session (ID + date) et prochain ticket actif, **deux lignes, aucune métrique** ;
* mettre à jour `document/prompts_plans/prompt_POC-016-etape11-suppression.md` (nombre de profils, empreintes) ;
* sauvegarder le prompt du prochain ticket dans `document/prompts_plans/prompt_[NEXT_TICKET].md` ;
* commit : `git commit -m "docs: POC-021 DONE — description courte"`.

## Contraintes de style

* Réponses en français.
* Commentaires de code en anglais.
* Toute affirmation importante taguée [Code] / [Documentation] / [Inférence].
* Ne corrige jamais silencieusement une donnée métier sensible.

## Première réponse attendue

Ne modifie aucun fichier.

Commence par :
1. vérifier la branche et l'état Git ;
2. me demander la date prévue, la taille du lot et si l'Excel du 12/11 est copié ;
3. lire les fichiers listés → résumer le ticket ;
4. proposer un plan court ;
5. attendre ma validation.
