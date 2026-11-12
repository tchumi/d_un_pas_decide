Tu travailles dans le repo ProspectionLinkedIn avec Claude Code dans VS Code.

> **Mise à jour du 12/11/2026** : étape décalée après POC-019 (lot de 50 nouveaux profils, envoyé
> avec le mail). Partout ci-dessous, lire **181 profils** au lieu de 131, et recalculer la date
> limite depuis la date d'envoi du mail (30 jours, durée décidée par l'utilisateur). L'export a
> **26 colonnes** et 9 colonnes calculées (`proposition_contact`, `verdict_experience`… :
> `Backlog.md`, POC-018, suite du 12/11) ; empreintes à relever, celles ci-dessous auront changé.

> **Mail envoyé le 12/11/2026** (version courte, Excel 181 lignes joint) : suppression du texte
> annoncée au client **au plus tard le 12/12/2026**. Le prérequis ci-dessous est rempli.
>
> **Mise à jour du 12/11/2026, soir** : POC-019 et POC-020 sont DONE. Le magasin compte **181
> profils** (texte à supprimer pour les 181, pas seulement les 131 — corriger le critère « vidés
> pour les 131 » ci-dessous en conséquence) ; empreintes de départ : magasin
> `1012be4c0e13e290908791f358fc8f87`, journal `1004381645d669d476880667fee75e85` ; **436 tests**.
> Lire aussi `handoff.md` sections 31 et 32 (sauvegardes avec texte brut ajoutées à l'inventaire).
> Mail : brouillon du 12/11 (`document/compte_rendu/2026 11 12 - …lot de 50 profils…`) ; date
> limite = date d'envoi + 30 jours.

Je viens de faire un /clear pour réduire le contexte. Tu dois reprendre proprement à partir de la
documentation projet, mais sans relire tout le repository.

**Prérequis, à vérifier avec moi avant toute chose** : le mail de présentation (étape 10) est
parti avec `profils_magasin.xlsx` (POC-018). Aucune confirmation écrite du client n'est attendue :
la suppression est décidée par l'utilisateur et annoncée dans le mail (12/11/2026) ; date limite =
date d'envoi + 30 jours. Mail non parti → s'arrêter au diagnostic.

## Ticket à traiter

Ticket : POC-016 (étape 11)
Titre : Suppression du texte brut du parcours, indicateurs figés auparavant
Objectif : honorer l'engagement de minimisation pris auprès du client (texte supprimé au plus tard
30 jours après la présentation) sans perdre ce que le fichier Excel montre : les indicateurs de
POC-018 doivent survivre à la suppression du texte.

Critère d'acceptation :
* indicateurs figés en base **avant** toute suppression : les **9 colonnes calculées** de
  l'export (`proposition_contact`, `verdict_experience`, motif et indicateurs de POC-018 ; ou les
  signaux dont elles dérivent, à trancher au plan), pour les **181 profils**, par une migration v5
  avec plan validé et sauvegarde datée (base + journal, MD5 vérifiés) ; le figeage a lieu à
  l'étape 11 et pas avant (décision D3 : les règles peuvent encore changer après le retour du
  client sur le mail) ;
* **verrou dans le code** (ajouté le 12/11/2026, décision de l'utilisateur) : la fonction de
  suppression **refuse** de vider le texte d'un profil lu dont les colonnes figées sont vides —
  aucune perte possible par erreur de manipulation ; prouvé par test ;
* export : `colonnes_parcours` lit les indicateurs figés quand le texte n'existe plus ; **contrôle
  avant suppression** : l'export régénéré depuis les valeurs figées est identique, cellule par
  cellule, à l'export calculé sur le texte (181 lignes, 26 colonnes) — sinon pas de suppression ;
  même contrôle après la suppression ;
* texte supprimé : `texte_experience`, `texte_infos`, `texte_experience_complet`,
  `texte_infos_complet` vidés pour les 131 profils ; dates de lecture conservées (à confirmer au
  plan) ; `commentaire_client` identiques (131) ; `integrity_check` ok ; `VACUUM` pour que le texte
  ne reste pas dans les pages libres du fichier SQLite ;
* sauvegardes contenant du texte brut (liste tenue depuis l'étape 7, dont celles de
  `D:\Documents\Dev\_backup_prospection\` et les copies du scratchpad) : inventaire présenté à
  l'utilisateur ; leur suppression est **son** geste, l'agent ne supprime aucun fichier ;
* `run_poc016_evaluation` : comportement documenté une fois le texte supprimé (mesure non
  rejouable sur le texte, ou rejouée sur les indicateurs figés : à trancher) ;
* nouvelle empreinte du magasin notée.

La branche attendue est `master` (411+ tests).

## Périmètre autorisé

* `source/backend/adapters/storage/profile_store.py` (migration v5, figeage, suppression)
* `source/backend/adapters/storage/csv_export.py` (lecture des indicateurs figés)
* un script ponctuel `run_poc016_suppression.py` si retenu au plan
* `tests/unit/test_profile_store.py`, `tests/unit/test_csv_export.py`, `tests/unit/test_xlsx_export.py`

Hors périmètre :
* pas de refactoring global ;
* pas de changement d'architecture ;
* pas de renommage de module ;
* pas de suppression de fichier (les sauvegardes sont supprimées par l'utilisateur) ;
* pas de modification de secrets ou fichiers sensibles ;
* aucune règle de verdict ni `config/scoring_rules.json` modifié ; aucun run LinkedIn ; pas de
  changement de la note (décision du client attendue sur le mail).

## Documents à lire en premier

Lis uniquement ces fichiers au démarrage :

1. `CLAUDE.md`
2. `document/claude_code/AGENTS.md`
3. `document/claude_code/handoff.md` — sections 28 et 29
4. `document/Backlog.md` — sections `## POC-016` et `## POC-018`
5. `document/claude_code/task_list.md` — lignes POC-016 et POC-018

Puis (OBLIGATOIRE avant d'écrire une ligne) :
`profile_store.py` (`PARCOURS_COLUMNS`, `COMPLEMENT_COLUMNS`, `migrer_schema`, `_MIGRATIONS`),
`csv_export.py` (`colonnes_parcours`), `run_poc015.py`, `core/parcours.py` (`SignauxParcours`,
`estimer_verdict`, `textes_du_parcours`), `document/prompts_plans/plan_POC-016.md` (étape 11 et
liste des sauvegardes contenant du texte).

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
* vérifie les empreintes (`98e9e4ddaaa449be9b1fa6cf657c17bb`, journal
  `d3bf1938fafdc22ac82f7a6e6b0c969d`) ; ne modifie aucun fichier.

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
uv run pytest tests/unit/test_profile_store.py tests/unit/test_csv_export.py tests/unit/test_xlsx_export.py -q
uv run pytest tests/ -q
```

```powershell
pytest tests/ --collect-only -q
```

Étape 5 — Fin de session (OBLIGATOIRE) :
* `document/Backlog.md` — section POC-016 : ajouter ou compléter les specs ;
* `document/claude_code/task_list.md` : POC-016 → DONE avec métriques ;
* `document/claude_code/handoff.md` : nouvelle section (ce qui a été fait, fichiers modifiés, prochain ticket) ;
* `CLAUDE.md` — section « État actuel » : dernière session (ID + date) et prochain ticket actif, **deux lignes, aucune métrique** ;
* sauvegarder le prompt du prochain ticket dans `document/prompts_plans/prompt_[NEXT_TICKET].md` ;
* commit : `git commit -m "docs: POC-016 DONE — description courte"`.

## Contraintes de style

* Réponses en français.
* Commentaires de code en anglais.
* Toute affirmation importante taguée [Code] / [Documentation] / [Inférence].
* Ne corrige jamais silencieusement une donnée métier sensible.

## Première réponse attendue

Ne modifie aucun fichier.

Commence par :
1. vérifier la branche et l'état Git ;
2. me demander si le mail est parti, et à quelle date ;
3. lire les fichiers listés → résumer le ticket ;
4. proposer un plan court ;
5. attendre ma validation.
