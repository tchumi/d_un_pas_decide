Tu travailles dans le repo ProspectionLinkedIn avec Claude Code dans VS Code.

Je viens de faire un /clear pour réduire le contexte. Tu dois reprendre proprement à partir de la
documentation projet, mais sans relire tout le repository.

## Ticket à traiter

Ticket : POC-016 (étape 11, suppression)
Titre : Suppression du texte brut du parcours — indicateurs déjà figés
Objectif : honorer l'engagement annoncé au client (texte supprimé au plus tard le 12/12/2026),
**au plus tard le 08/12/2026**, sans perdre ce que l'Excel montre.

État au 12/11/2026 [Documentation : `handoff.md` section 33] :
* migration v5 appliquée, 181 profils figés (`fige_*`, `date_figeage` = 2026-11-12), contrôle
  export texte / figé : 0 écart sur 181 × 26 ; `proposition_contact` recalculée (non figée) ;
* texte **toujours en base** ; empreintes magasin `c627a943ebb8b880aa03d0f5975cea1f`, journal
  `1004381645d669d476880667fee75e85` ; 454 tests ;
* sauvegarde `_backup_prospection/profils_avant_poc016_suppression_2026-11-12.db` + journal.

**Prérequis, à vérifier avec moi avant toute chose** : le client a-t-il répondu au mail du
12/11 ? Ses réponses changent-elles des règles du verdict (exceptions, désaccords) ?
* si oui : les règles sont traitées d'abord (ticket séparé), puis **re-figeage** explicite (à
  ajouter : `figer_indicateurs` refuse de réécrire), puis contrôle ;
* si non, ou pas de réponse à l'approche du 08/12 : suppression sur les valeurs figées du 12/11.

Critère d'acceptation :
* `--controler` : 0 cellule divergente (181 lignes, 26 colonnes) juste avant ;
* `run_poc016_suppression --supprimer --appliquer` (accord explicite de l'utilisateur) : 4
  colonnes `texte_*` vides pour tous les profils lus, dates de lecture conservées,
  `date_suppression_texte` posée ; VACUUM ; 0 extrait retrouvé dans le fichier ;
  `integrity_check` ok ; contrôle après : export identique ;
* `mode=ro` contre la sauvegarde : seuls `texte_*` et `date_suppression_texte` changent ;
  131 `commentaire_client` identiques ; journal inchangé ;
* nouvelle empreinte notée ; **sauvegarde sans texte** prise (MD5) ; `run_poc015` régénère
  l'Excel (identique à l'envoyé si les règles n'ont pas changé) ;
* inventaire des fichiers avec texte brut (`handoff.md` section 33) re-présenté ; l'utilisateur
  les supprime lui-même ; l'agent ne supprime aucun fichier ;
* POC-016 → DONE.

## Périmètre autorisé

* exécution de `source/backend/adapters/storage/run_poc016_suppression.py` ;
* si re-figeage nécessaire : `profile_store.py` (fonction de re-figeage explicite) et
  `tests/unit/test_profile_store.py`, plan validé d'abord.

Hors périmètre : pas de refactoring, pas de changement de règle dans ce ticket, aucun run
LinkedIn, pas de suppression de fichier, pas de modification de secrets.

## Documents à lire en premier

1. `CLAUDE.md`
2. `document/claude_code/AGENTS.md`
3. `document/claude_code/handoff.md` — section 33
4. `document/Backlog.md` — section `## POC-016`, décisions du 12/11/2026
5. `document/claude_code/task_list.md` — ligne POC-016
6. `document/prompts_plans/plan_POC-016.md` — étape 11

Puis : `run_poc016_suppression.py`, `profile_store.py` (`figer_indicateurs`,
`supprimer_texte_parcours`). Ne lis pas tout le repo.

## Branche et sécurité Git

```powershell
git status --short
git branch --show-current
```

Branche attendue : `master`. Jamais de reset --hard, de checkout destructif, de suppression de
fichiers, d'amend.

## Méthode

1. Diagnostic : branche, empreintes (`c627a943…`, `10043816…`), `--controler`, réponse du client.
2. Plan court (5 lignes, risque, étapes, questions) ; attendre ma validation.
3. Suppression après mon accord explicite ; contrôles ; sauvegarde sans texte.
4. Vérification : `uv run pytest tests/ -q`.
5. Fin de session : `Backlog.md`, `task_list.md` (POC-016 DONE, métriques), `handoff.md`,
   `CLAUDE.md` (deux lignes), prompt du prochain ticket, commit
   `docs: POC-016 DONE — texte brut supprimé`.

Réponses en français ; commentaires de code en anglais ; affirmations taguées [Code] /
[Documentation] / [Inférence].
