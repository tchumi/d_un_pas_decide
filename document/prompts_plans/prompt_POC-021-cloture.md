Tu travailles dans le repo ProspectionLinkedIn avec Claude Code dans VS Code.

Je viens de faire un /clear pour réduire le contexte. Tu dois reprendre proprement à partir de la
documentation projet, mais sans relire tout le repository.

## Ticket à traiter

Ticket : POC-021 (lancement 4 et clôture), puis POC-016 étape 11 (suppression du texte)
Titre : Fin du lot accéléré, export, figeage, puis suppression du texte brut
Objectif : finir le lot de 100, régénérer l'Excel, figer les nouveaux, et supprimer le texte brut
des 181 + N profils **au plus tard le 11/12/2026** (échéance annoncée au client : 12/12).

État au 08/12/2026 au soir [Documentation : `handoff.md` section 34] :
* 75/100 collectés et lus (3 lancements de 25, aucun blocage), magasin 256 profils,
  131 `commentaire_client` intacts ; empreintes magasin `4dc864ba5a6180b64dfd5479aafea96a`,
  journal `862be1f4afbca63d46376dc85ad4853c` ; 454 tests ;
* régions actives : Corse (page 3), Normandie, Nouvelle-Aquitaine, Pays de la Loire, PACA ;
* sauvegarde d'avant le lancement 4 **déjà prise**
  (`_backup_prospection/*_avant_poc021_lancement4_2026-12-08.*`, = état actuel) ;
* Excel envoyé le 12/11 déjà copié (`profils_magasin_envoye_client_2026-11-12.*`).

**Règle ferme** : la suppression du texte a lieu le 11/12 au plus tard, même si le lot n'est pas
complet (un profil collecté non lu n'a pas de texte). Pas de réponse du client attendue.

Critères d'acceptation :
* lancement 4 (par l'utilisateur) : `uv run python -m source.backend.adapters.scraping.run_poc019 --profils 25` ;
  contrôle `mode=ro` contre la sauvegarde : 0 écart sur les existants, 131 commentaires
  identiques, nouveaux scorés et lus, 0 doublon ; région épuisée sur ses 3 pages désactivée ;
* `run_poc015` : 181 + N lignes, 26 colonnes, `proposition_contact` renseignée, aucun texte brut ;
* `run_poc016_suppression --figer` (nouveaux seuls), `--controler` : 0 cellule divergente ;
* POC-021 → DONE ; puis POC-016 étape 11 selon `prompt_POC-016-etape11-suppression.md`
  (nouvelle sauvegarde avant, aperçu, `--supprimer --appliquer` après accord explicite,
  contrôles, sauvegarde sans texte, inventaire des fichiers à texte brut complété des
  sauvegardes POC-021 ; l'utilisateur supprime lui-même les fichiers).

## Périmètre autorisé

* `config/requetes_recherche.json` (drapeaux `active` des régions épuisées) ;
* exécution de `run_poc015`, `run_poc016_suppression` ; scripts de contrôle en lecture seule
  dans le scratchpad (à recréer : voir `handoff.md` section 34, « Contrôle après chaque
  lancement »).

Hors périmètre : refactoring, règles de verdict ou de score, enrichissement web, suppression de
fichier, secrets. Runs LinkedIn **lancés par l'utilisateur** (l'agent donne la commande).

## Documents à lire en premier

1. `CLAUDE.md`
2. `document/claude_code/handoff.md` — sections 33 et 34
3. `document/claude_code/task_list.md` — lignes POC-021, POC-016
4. `document/prompts_plans/plan_POC-021.md`
5. `document/prompts_plans/prompt_POC-016-etape11-suppression.md`

Puis : `run_poc016_suppression.py` (`--figer`, `--controler`, `--supprimer`). Ne lis pas tout le repo.

## Méthode

1. Diagnostic : `git status --short`, branche `master`, empreintes (`4dc864ba…`, `862be1f4…`).
2. Commande du lancement 4 à l'utilisateur ; contrôle.
3. Clôture POC-021 (export, figeage, contrôle), fin de session POC-021, commit
   `docs: POC-021 DONE — description courte`.
4. Suppression (POC-016 étape 11) après accord explicite ; fin de session, commit
   `docs: POC-016 DONE — texte brut supprimé`.

Réponses en français ; commentaires de code en anglais ; affirmations taguées [Code] /
[Documentation] / [Inférence].
