Tu travailles dans le repo ProspectionLinkedIn avec Claude Code dans VS Code.

Je viens de faire un /clear pour réduire le contexte. Tu dois reprendre proprement à partir de la
documentation projet, mais sans relire tout le repository.

## Ticket à traiter

Ticket : POC-019
Titre : Lot de 50 nouveaux profils, collectés et lus dans la même passe
Objectif : collecter 50 profils nouveaux et, dans la même passe LinkedIn, lire pour chacun le
titre (carte de résultat) et la rubrique « Expérience » de sa page (avec « Infos »), complète s'il
le faut (page de détail quand la liste des postes est tronquée). Le lot part avec le mail de
présentation de POC-016, dans l'Excel à jour.

Critère d'acceptation (proposé, à confirmer au plan) :
* 50 profils nouveaux en base, disjoints des 131 ; les 131 `commentaire_client` intacts ;
* chaque profil lu dans la passe qui l'a collecté (date de lecture posée) ; liste tronquée →
  complément lu dans la même passe ; arrêt propre au premier blocage, et reprise sans recherche
  (`run_poc002`, `--complement`) des profils collectés non lus ;
* sauvegarde datée du magasin et du journal avant chaque run réel (MD5 notés) ;
* export régénéré (`run_poc015`) : 181 lignes, 26 colonnes, `proposition_contact` renseignée pour
  les profils lus (donc score calculé) ;
* runs LinkedIn **lancés par l'utilisateur** : l'agent donne la commande, il ne la lance pas.

La branche attendue est `master` (417+ tests).

## Périmètre autorisé

* `source/backend/adapters/scraping/run_poc001.py` et/ou un nouveau script d'orchestration (à
  trancher au plan), réutilisant `search_and_extract`, `urls_connues`, `enregistrer_profils`
* `source/backend/adapters/scraping/run_poc002.py` (réutilisation des lecteurs et garde-fous ;
  extraction de fonctions si nécessaire, sans changer leur comportement)
* `source/backend/adapters/scraping/profile_search.py` seulement si besoin
* `tests/unit/` : tests de l'orchestration (navigateur simulé, comme les tests existants de
  `run_poc002`)

Hors périmètre :
* pas de refactoring global ;
* pas de changement d'architecture ;
* pas de renommage de module ;
* pas de suppression de fichier ;
* pas de modification de secrets ou fichiers sensibles (session Playwright, identifiants) ;
* aucune règle de verdict ni `config/scoring_rules.json` modifié ; pas de migration de schéma ;
* pas de fenêtre « Coordonnées » ni d'email (abandonnés le 05/11/2026).

## Documents à lire en premier

Lis uniquement ces fichiers au démarrage :

1. `CLAUDE.md`
2. `document/claude_code/AGENTS.md`
3. `document/claude_code/handoff.md` — sections 25 à 30 (lecture du parcours, complément, POC-018)
4. `document/Backlog.md` — sections `## POC-019`, `## POC-010` (design « une session »), et dans
   `## POC-016` les décisions du 05/11 (blocage, rythme) et de l'étape 7 / 7 bis
5. `document/claude_code/task_list.md` — lignes POC-010, POC-016, POC-019

Puis (OBLIGATOIRE avant d'écrire une ligne) :
`run_poc001.py` (`main`, plafonds), `run_poc002.py` (`lire_lot`, `_lecteur_playwright`,
`urls_a_completer`, `_lecteur_complement`, `page_bloquee`, `main`, `main_complement`),
`profile_search.py` (`search_and_extract`), `config/requetes_recherche.json` (requêtes actives,
`max_profils_par_run`), `profile_store.py` (`enregistrer_profils`, écriture de la lecture et du
complément).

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
* relève les empreintes du magasin et du journal (`98e9e4ddaaa449be9b1fa6cf657c17bb`,
  `d3bf1938fafdc22ac82f7a6e6b0c969d` au 12/11/2026) ;
* ne modifie aucun fichier.

Étape 2 — Plan court :
Réponds d'abord avec :
1. résumé du ticket en 5 lignes maximum ;
2. fichiers à lire ou modifier ;
3. risque principal (compte LinkedIn : nombre de pages chargées par passe) ;
4. tests prévus ;
5. plan en 3 à 5 étapes, avec les paliers de runs réels (proposition : 10, puis 20, puis 20 ;
   2 lancements par jour au plus, arrêt au premier blocage) ;
6. questions à trancher : ordre dans la passe (résultats puis visites, ou profil par profil) ;
   score calculé dans la passe ou par `run_poc003` après ; titre de la carte seul ou aussi celui
   de la page ; sort de POC-010.

Attends ma validation avant toute modification.

Étape 3 — Implémentation contrôlée :
Après validation :
* applique uniquement l'étape validée ;
* fais un petit diff ;
* évite toute modification opportuniste ;
* explique le diff ;
* lance uniquement les tests ciblés ;
* pour chaque run réel : sauvegarde datée d'abord, puis commande donnée à l'utilisateur.

Étape 4 — Vérification :
```powershell
uv run pytest tests/unit/ -q -k "poc001 or poc002 or profile_search or profile_store"
uv run pytest tests/ -q
```

```powershell
pytest tests/ --collect-only -q
```

Étape 5 — Fin de session (OBLIGATOIRE) :
* `document/Backlog.md` — section POC-019 : ajouter ou compléter les specs ;
* `document/claude_code/task_list.md` : POC-019 → DONE avec métriques ;
* `document/claude_code/handoff.md` : nouvelle section (ce qui a été fait, fichiers modifiés, prochain ticket) ;
* `CLAUDE.md` — section « État actuel » : dernière session (ID + date) et prochain ticket actif, **deux lignes, aucune métrique** ;
* mail de présentation (`document/compte_rendu/`, gitignoré) : 131 → 181, date de suppression,
  paragraphe sur le lot — proposé à l'utilisateur, c'est lui qui l'envoie ;
* sauvegarder le prompt du prochain ticket dans `document/prompts_plans/prompt_[NEXT_TICKET].md` ;
* commit : `git commit -m "docs: POC-019 DONE — description courte"`.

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
