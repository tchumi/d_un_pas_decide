Tu travailles dans le repo ProspectionLinkedIn avec Claude Code dans VS Code.

Je viens de faire un /clear pour réduire le contexte. Tu dois reprendre proprement à partir de la
documentation projet, mais sans relire tout le repository.

## Ticket à traiter

Ticket : POC-019 (reprise après pause du 12/11/2026)
Titre : Lot de 50 nouveaux profils, collectés et lus dans la même passe — palier 3
Objectif : faire le palier 3 (21 profils, lancé par l'utilisateur), contrôler, puis enchaîner
POC-020 (fusion du doublon Charlotte Levêque) et l'export final à 181 lignes, avant de clore
POC-019.

État à la pause [Documentation : `handoff.md` section 31] :
* `run_poc019` livré (commit `66976ee`), 426 tests ; 7 régions activées dans
  `config/requetes_recherche.json` (8 requêtes actives) ;
* palier 1 (10) et palier 2 (20) faits le 12/11, sans blocage : magasin 131 → 161, 30 profils du
  lot collectés et lus (5 complétés), 0 écart sur les existants ; tout est venu de
  `france_historique` (4 puis 7 pages sur 10 annoncées) ;
* doublon : Charlotte Levêque (identifiant `6158a15`) sous deux URL → fusion dans **POC-020**
  (décision de l'utilisateur, option 2) ; palier 3 porté à **21** ;
* empreintes à la pause : magasin `8241b12e01480e569e4b3d42f00a4b07`, journal
  `3c5285649b4f3b3a10c367f1601e63aa`.

Critère d'acceptation (inchangé, 50 personnes distinctes) :
* 51 lignes nouvelles dont 1 doublon fusionné par POC-020 → 181 lignes ; 131
  `commentaire_client` intacts ;
* chaque profil lu dans la passe qui l'a collecté, complément compris ; arrêt au premier
  blocage ; reprise par `run_poc019 --reprise` (sans recherche, limitée au lot) ;
* sauvegarde datée avant chaque run réel (MD5 notés) ;
* export `run_poc015` : 181 lignes, 26 colonnes, `proposition_contact` renseignée pour les lus ;
* runs LinkedIn **lancés par l'utilisateur** : l'agent donne la commande, il ne la lance pas.

## Documents à lire en premier

Lis uniquement :
1. `CLAUDE.md`
2. `document/claude_code/handoff.md` — section 31 seulement
3. `document/Backlog.md` — sections `## POC-019` (décisions) et `## POC-020`
4. `document/claude_code/task_list.md` — lignes POC-019, POC-020
5. `document/prompts_plans/plan_POC-019.md`

Puis, seulement si nécessaire : `source/backend/adapters/scraping/run_poc019.py`.
Script de contrôle du palier (lecture seule, à recréer s'il a disparu du scratchpad) : compare
le magasin à sa sauvegarde en `mode=ro` — `user_version`, `integrity_check`, colonnes, URL
avant / après, 0 écart sur les lignes existantes, `commentaire_client` identiques, nouveaux avec
score / dates de collecte, lecture, complément. Ajouter la recherche de doublons : fin d'adresse
(identifiant) ou nom normalisé, nouveaux contre anciens.

## Branche et sécurité Git

```powershell
git status --short
git branch --show-current
```

Branche attendue : `master`. Ne fais jamais : git reset --hard, checkout destructif, suppression
de fichiers, amend, modification de fichiers non liés au ticket.

## Méthode

Étape 1 — Vérification (aucune modification) : branche, état Git, empreintes du magasin et du
journal comparées à celles de la pause ; nombre de lancements LinkedIn déjà faits ce jour
(2 au plus).

Étape 2 — Palier 3 : donner à l'utilisateur les commandes (sauvegarde suffixe `palier3`, MD5,
puis `uv run python -m source.backend.adapters.scraping.run_poc019 --profils 21`) ; après le run,
contrôle en lecture seule et recherche de doublons. Blocage → arrêt, Ray ID et heure, reprise
décidée ensemble.

Étape 3 — POC-020 (ticket séparé, plan d'abord, sauvegarde, aucun run LinkedIn) : fusion du
doublon ; points à trancher listés dans `Backlog.md`.

Étape 4 — Export : `run_poc015` (lecture seule, l'agent peut le lancer) ; contrôle 181 lignes,
26 colonnes, décomptes `proposition_contact`, aucun texte brut.

Étape 5 — Vérification et fin de session :
```powershell
uv run pytest tests/ -q
```
Mettre à jour `task_list.md` (POC-019 → DONE avec métriques), `handoff.md`, `Backlog.md`,
`CLAUDE.md` (« État actuel », deux lignes) ; proposer la mise à jour du mail
(`document/compte_rendu/`, gitignoré : 131 → 181, date de suppression, paragraphe sur le lot,
cas Levêque) — c'est l'utilisateur qui l'envoie ; POC-010 → DECIDED (absorbé) ; prompt du
ticket suivant (POC-016 étape 11, après envoi du mail) ; commit
`docs: POC-019 DONE — description courte`.

## Contraintes de style

* Réponses en français ; commentaires de code en anglais.
* Affirmations importantes taguées [Code] / [Documentation] / [Inférence].
* Ne corrige jamais silencieusement une donnée métier sensible.

## Première réponse attendue

Ne modifie aucun fichier. Vérifie branche, état Git et empreintes, résume où en est le ticket
en 5 lignes, puis donne les commandes du palier 3.
