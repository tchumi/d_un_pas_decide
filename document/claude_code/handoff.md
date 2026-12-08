# handoff.md — État du sprint en cours

<!--
Format de chaque section :
## [N]. [ID_TICKET] — [Titre court] ([date JJ/MM/AAAA])
- Ce qui a été fait
- Fichiers modifiés
- Tests lancés / résultats
- Points de vigilance
- Prochain ticket recommandé
-->

## 1. Initialisation projet (02/07/2026)

- Squelette de gouvernance Claude créé depuis `claude-project-template`, adapté au projet ProspectionLinkedIn (POC prospection coachs business sur LinkedIn pour D'un Pas Décidé).
- Fichiers initiaux : `CLAUDE.md`, `AGENTS.md`, `task_list.md`, `handoff.md`, `prompt_générique.md`, `Backlog.md`, `ARCHITECTURE.md`.
- Stack retenue : Streamlit (UI) + Playwright (scraping) + SQLite + pandas, avec isolation stricte frontend/backend (zéro import Streamlit dans `core/`/`adapters/`) pour permettre une UI desktop en remplacement futur.
- Identifiants LinkedIn (`LINKEDIN_EMAIL`/`LINKEDIN_PASSWORD`) prévus dans `.env.local` (non commité).
- Prochain ticket : POC-001 — Script de recherche + extraction basique de profils LinkedIn

## 2. POC-001 — Script de recherche + extraction basique de profils LinkedIn (03/07/2026)

- Squelette du module scraping/storage créé : `pyproject.toml` (deps playwright, pandas, streamlit, pytest) + arborescence `source/backend/adapters/{scraping,storage}/`.
- Sélecteurs CSS LinkedIn centralisés dans `source/backend/adapters/scraping/selectors.py` (repris et isolés depuis `document/spec/linkedin_search_poc.py`, avec commentaires sur les points fragiles : sélecteur du nom, bouton de pagination dépendant de la langue du compte).
- Login manuel (bloquant via `input()`, pas d'auto-remplissage) isolé dans `browser_session.py` (`ensure_logged_in`) pour faciliter un futur remplacement non bloquant sans toucher au reste.
- Recherche + extraction + pagination dans `profile_search.py`, logique pure (`build_search_url`, `clean_profile_url`) séparée de la partie Playwright pour rester testable sans navigateur.
- Export CSV (nom, url, localisation, titre — sans email) dans `storage/csv_export.py`.
- Script exécutable d'assemblage : `source/backend/adapters/scraping/run_poc001.py` (requête booléenne de la spec, `MAX_PROFILES=5` pour la première phase de debug — décision explicite utilisateur, à remonter à 20-25 une fois un run validé sans blocage de compte).
- `.env.local` créé avec placeholders `LINKEDIN_EMAIL`/`LINKEDIN_PASSWORD` (non lus par le code, non commité).
- `.gitignore` : ajout de `browser_profile/` (dossier de session Playwright, cookies LinkedIn) et `profils_extraits.csv` (validé explicitement par l'utilisateur, hors périmètre initial du ticket).
- Zéro import Streamlit dans les modules créés (vérifié).
- Fichiers créés : `pyproject.toml`, `source/backend/**/__init__.py`, `source/backend/adapters/scraping/{selectors,browser_session,profile_search,run_poc001}.py`, `source/backend/adapters/storage/csv_export.py`, `tests/unit/{__init__,test_csv_export,test_profile_search}.py`, `.env.local` (non commité).
- Fichiers modifiés : `.gitignore`, `document/claude_code/task_list.md`, `document/claude_code/handoff.md`.
- Tests lancés : `pytest tests/unit/ -v` → 7 passed ; `pytest tests/ --collect-only -q` → 7 tests collectés. Import de tous les modules (y compris Playwright) vérifié sans erreur.
- **Bugs corrigés en cours de test live** (voir commits `fix: POC-001 ...`) :
  1. `is_logged_in` traitait la page d'accueil non connectée comme déjà authentifiée (absence de marqueur "login"/"authwall" dans l'URL) → fenêtre fermée avant la saisie du login. Corrigé : seule la redirection vers `/feed/` compte comme connecté.
  2. Course entre la confirmation du login (`input()`) et la navigation suivante, qui interrompait la navigation vers la recherche (`interrupted by another navigation to /login/fr`). Corrigé : attente explicite de `/feed/` avec plusieurs tentatives avant d'abandonner avec un message clair.
  3. Sélecteurs CSS obsolètes (`reusable-search__*`, `entity-result__*`) : LinkedIn utilise désormais des classes hashées régénérées à chaque déploiement → 0 profils extraits malgré des résultats visibles. Diagnostiqué via un dump HTML d'une vraie page de résultats (session utilisateur, une seule requête ponctuelle). Corrigé avec des attributs structurels stables : `role="listitem"`/`role="list"` pour les cartes, ancre imbriquée dans un `<p>` pour le nom, traversal XPath pour titre/localisation, `data-testid="pagination-controls-next-button-visible"` pour la pagination (remplace l'ancien `aria-label` dépendant de la langue).
- **Run réel validé** (03/07/2026, `MAX_PROFILES=5`) : 5 profils cohérents extraits (noms, URLs, localisations, titres de coachs conformes à la requête), aucun blocage/restriction de compte constaté.
- `MAX_PROFILES` remonté à **25** dans `run_poc001.py` pour le test final du critère d'acceptation.
- Points de vigilance restants : les sélecteurs XPath pour titre/localisation supposent une structure à 3 `<p>` fixe (nom, titre, localisation) dans le bloc info de la carte — un profil qui n'affiche pas l'un de ces champs peut décaler l'extraction des champs suivants (dégrade vers `""`, ne fait pas planter le run).
- Lancement de l'app **non nécessaire** : aucun fichier `frontend_streamlit/` touché.
- **Run final validé (04/07/2026, `MAX_PROFILES=25`)** : 25 profils cohérents extraits (noms, URLs, localisations, titres tous liés au coaching professionnel), export CSV vérifié par script (4 colonnes attendues, aucun nom/URL vide, aucune URL avec résidu de query string, aucune colonne email). Aucun blocage/restriction de compte constaté ; l'utilisateur a enregistré ce run (OBS) comme démo pour Henri-Pierre Michaud et Christophe Hoffsteter (client D'un Pas Décidé).
- **POC-001 → DONE.** Tous les critères d'acceptation sont remplis.
- Prochain ticket : **POC-002** — Extraction de l'email depuis la page profil individuelle (hors scope POC-001, décision du 02/07/2026 dans Backlog.md). Prompt préparé dans `document/prompts_plans/prompt_POC-002.md`.

## 3. POC-002 — Extraction de l'email depuis la page profil individuelle (07/07/2026)

- Plan validé par l'utilisateur (5 profils, script `run_poc002.py` dédié plutôt que d'étendre `run_poc001.py`) et sauvegardé dans `document/prompts_plans/plan_POC-002.md`.
- Sélecteurs de la page profil ajoutés dans `source/backend/adapters/scraping/selectors.py` (`LinkedInProfileSelectors`) : lien "Coordonnées" matché par son texte visible (XPath) car sans id/data-testid/href stable sur le DOM réel — l'hypothèse initiale d'une route overlay dédiée (`overlay/contact-info`) était fausse (l'href pointe juste vers l'URL du profil suivie de `#`) ; corrigée après un dump HTML réel (même méthode que pour les sélecteurs POC-001). La fenêtre elle-même (`dialog[data-testid="dialog"]`) et le lien email (`a[href^="mailto:"]`) sont en revanche stables et vérifiés sur un dump réel.
- Nouveau module `source/backend/adapters/scraping/profile_email.py` : `clean_email` (logique pure, testable sans navigateur), `extract_email_from_profile_page`/`visit_profile_and_extract_email`/`enrich_profiles_with_email` (Playwright, dégradent toujours vers `""` au lieu de lever une exception).
- Nouveau script `source/backend/adapters/scraping/run_poc002.py` : recherche (réutilise `search_and_extract` de POC-001) puis enrichissement email profil par profil, `MAX_PROFILES=5`, export vers `profils_extraits_email.csv` (fichier distinct de la démo POC-001, ajouté au `.gitignore` — contient des emails).
- `source/backend/adapters/storage/csv_export.py` étendu avec la colonne `email` (`restval=""` pour ne jamais planter si un profil ne l'a pas encore).
- Tests ajoutés : `tests/unit/test_profile_email.py` (4 tests, validation/nettoyage d'email) ; `tests/unit/test_csv_export.py` mis à jour (colonne email, valeur par défaut si absente).
- Aparté hors ticket, à la demande de l'utilisateur : correction de `.claude/settings.local.json` — `"Bash(*)"`/`"PowerShell(*)"`/`"Read(**)"` ne sont pas des motifs blanket-allow valides (matchent un préfixe littéral `*`, jamais une vraie commande) ; remplacés par les noms d'outils seuls (`"Bash"`, `"PowerShell"`, `"Read"`).
- **Run réel validé** (07/07/2026, `MAX_PROFILES=5`) : recherche + visite individuelle des 5 pages profil, fenêtre "Coordonnées" ouverte avec succès pour les 5, aucun blocage/restriction de compte constaté. CSV exporté avec la colonne email (`profils_extraits_email.csv`, non commité).
- **Aucun des 5 profils testés n'affichait son email publiquement** (champ vide pour les 5) — comportement LinkedIn attendu (l'email de contact n'est visible par défaut qu'au propriétaire du profil). Le mécanisme d'extraction a été vérifié structurellement (même structure de fenêtre confirmée avec un vrai lien `mailto:` sur le propre profil LinkedIn de l'utilisateur), mais l'extraction positive sur un profil tiers n'a pas pu être observée dans ce lot précis.
- Fichiers créés : `source/backend/adapters/scraping/{profile_email,run_poc002}.py`, `tests/unit/test_profile_email.py`, `document/prompts_plans/plan_POC-002.md`.
- Fichiers modifiés : `source/backend/adapters/scraping/selectors.py`, `source/backend/adapters/storage/csv_export.py`, `tests/unit/test_csv_export.py`, `.gitignore`, `.claude/settings.local.json`, `document/Backlog.md`, `document/claude_code/task_list.md`.
- Tests lancés : `pytest tests/unit/ -v` → 12 passed, 0 failed ; `pytest tests/ --collect-only -q` → 12 tests collectés.
- **Run remonté à 25 profils** (07/07/2026, `MAX_PROFILES=25` dans `run_poc002.py`, même progression que POC-001) : aucun blocage/restriction de compte constaté, export CSV complet (25 lignes). **0 profil sur 25 n'affichait son email publiquement** (confirmé visuellement par l'utilisateur pendant l'exécution) — confirme sur un échantillon plus large le constat du lot de 5 initial (0/5 puis 0/25, soit 0/30 au total). Le mécanisme reste validé structurellement mais n'a jamais été déclenché positivement sur un profil tiers réel.
- **POC-002 → DONE**, avec la réserve documentée ci-dessus (email jamais observé positivement sur un tiers, sur 30 profils testés au total). Point ouvert non cadré : demande client d'un "autre moyen de contact direct" si l'email est indisponible (Backlog.md POC-002) — décision business en attente, d'autant plus pertinente vu ce taux de 0/30, aucun développement prévu.
- Lancement de l'app **non nécessaire** : aucun fichier `frontend_streamlit/` touché.
- Prochain ticket : **POC-003** — Scoring et catégorisation des profils (Phase 2), toujours **BLOCKED** en attente des exemples de calibration du client (2 reçus sur 5-10+2-3 attendus). Prompt de cadrage préparé dans `document/prompts_plans/prompt_POC-003.md` en anticipation, mais le ticket ne peut pas démarrer réellement tant que le complément n'est pas reçu.

## 4. POC-005 — Test de faisabilité d'envoi d'une invitation LinkedIn avec note (08/07/2026)

- Plan validé par l'utilisateur (liste blanche 2 URLs au départ, sauvegardé dans `document/prompts_plans/plan_POC-005.md`), puis étendue à 3 URLs en cours de session (ajout de Wanda Kleck, fille de l'utilisateur, décision utilisateur documentée dans `Backlog.md`).
- Sélecteurs ajoutés dans `selectors.py` (`LinkedInInviteSelectors`), identifiés via inspection DOM en direct avec l'utilisateur (menu du navigateur + dumps HTML ponctuels), même méthode que POC-001/POC-002. Deux difficultés inattendues, résolues et documentées dans `Backlog.md` : (1) le menu déroulant "..." nécessite d'essayer chaque élément correspondant individuellement plutôt que de dépendre du filtre `:visible` de Playwright, qui échouait alors que le bouton était visible à l'écran ; (2) la fenêtre "Ajouter une note à votre invitation ?" s'est révélée être un composant à part (probablement Shadow DOM, invisible à `page.content()`/XPath malgré un rendu visuel confirmé), résolu avec des sélecteurs CSS `:has-text()` de Playwright (qui traverse le Shadow DOM) plutôt que du XPath.
- Nouveau module `source/backend/adapters/scraping/internal_invite_test.py` : liste blanche en dur (`WHITELISTED_PROFILE_URLS`, 3 URLs), `is_url_whitelisted`/`validate_note_length` (logique pure), `send_invitation_with_note` qui refuse structurellement (lève une exception) toute URL hors liste avant toute navigation, et renvoie un statut explicite parmi `sent`/`already_connected`/`failed` (pas juste succès/échec binaire) pour distinguer un profil déjà connecté en 1er degré (sans objet) d'un vrai échec technique.
- Nouveau script `source/backend/adapters/scraping/run_poc005.py` : exécution unique et manuelle sur les 3 profils, notes statiques validées par l'utilisateur.
- Tests ajoutés : `tests/unit/test_internal_invite_test.py` (7 tests : refus de toute URL hors liste blanche avec variantes proches, acceptation des 3 URLs whitelistées, longueur de note aux limites).
- **Run réel exécuté (08/07/2026)** : Henri-Pierre → `already_connected` confirmé (déjà 1er degré, pas d'option "Se connecter"). Christophe → invitation avec note envoyée et **confirmée réellement reçue** par l'utilisateur (statut "En attente" sur son profil + présente dans la liste "Envoyées" du compte de test). Wanda → le script a rapporté `sent`, mais vérification sur son profil : bouton "Se connecter" resté actif, **l'invitation n'a en réalité jamais été reçue**. Décision utilisateur : pas de nouvelle tentative (risque de quota/blocage), le ticket se clôt sur ce résultat mixte plutôt que de forcer un 2e essai.
- **Limite importante découverte et documentée dans le code** (`internal_invite_test.py`, commentaire sur le retour `SENT`) : le statut `sent` signifie seulement que le clic sur "Envoyer" n'a pas levé d'erreur côté script — ce n'est pas une confirmation que LinkedIn a traité l'invitation côté serveur. Le cas Wanda le prouve concrètement. Toute réutilisation future de ce mécanisme devrait ajouter une vérification post-envoi avant de faire confiance à ce statut.
- Aucun blocage/restriction du compte LinkedIn constaté. Quota LinkedIn réellement consommé : 1 invitation personnalisée sur 3 pour le mois en cours (Christophe uniquement).
- Fichiers créés : `source/backend/adapters/scraping/{internal_invite_test,run_poc005}.py`, `tests/unit/test_internal_invite_test.py`, `document/prompts_plans/plan_POC-005.md`.
- Fichiers modifiés : `source/backend/adapters/scraping/selectors.py` (ajout `LinkedInInviteSelectors`), `.gitignore` (ajout `debug_poc005/`, captures de diagnostic), `document/Backlog.md`, `document/claude_code/task_list.md`.
- Fichiers temporaires de diagnostic (non commités, gitignorés) : `debug_poc005/` (captures d'écran + dumps HTML des étapes en échec pendant le débogage en direct) — peuvent être supprimés localement, aucune information sensible au-delà du contenu de pages LinkedIn déjà publiques.
- Tests lancés : `pytest tests/unit/ -v` → 19 passed, 0 failed ; `pytest tests/ --collect-only -q` → 19 tests collectés.
- **POC-005 → DONE**, avec les deux réserves documentées ci-dessus (résultat mixte 1 envoi réel/1 sans objet/1 échec réel malgré statut erroné ; fiabilité du statut `sent` à améliorer avant toute réutilisation au-delà d'un test de faisabilité).
- Lancement de l'app **non nécessaire** : aucun fichier `frontend_streamlit/` touché.
- Prochain ticket recommandé : **POC-004** — Enrichissement web des profils (coordonnées alternatives), toujours **TODO**, pas encore cadré en détail (garde-fous RGPD déjà posés dans `Backlog.md`, base légale à valider par un professionnel du droit avant tout développement au-delà du POC). POC-003 reste **BLOCKED** en attente des exemples de calibration du client. Prompt préparé dans `document/prompts_plans/prompt_POC-004.md`.

## 5. POC-004 — Enrichissement web des profils, pipeline v1 déterministe (10/07/2026)

- Plan validé par l'utilisateur (liste noire de base ajustable, run initial à 5 profils par prudence, requête `"Nom Prénom" + titre + localisation`). Décision technique complémentaire prise en cours de session : chargement de `BRAVE_SEARCH_API_KEY` depuis `.env.local` via `python-dotenv` (aucun mécanisme de lecture d'env var n'existait encore dans le code — `LINKEDIN_EMAIL`/`LINKEDIN_PASSWORD` sont des placeholders jamais lus, le login restant manuel).
- Nouveau module `source/backend/adapters/enrichment/` :
  - `email_site_extractor.py` — liste noire de domaines (logique pure), `filter_candidate_urls`, extraction regex `extract_email_from_html` (lien `mailto:` puis pattern texte) et `extract_site_root`.
  - `web_search.py` — client Brave Search API : `build_search_query`, `get_brave_api_key` (lecture `.env.local`), `search_candidate_urls` (dégrade vers `[]` sur toute erreur réseau/parsing, jamais d'exception bloquante).
  - `run_poc004.py` — script d'assemblage : lit le CSV POC-002, enrichit chaque profil (recherche → filtrage → visite HTTP simple de la page candidate restante → extraction), exporte vers `profils_extraits_enrichis.csv`. `MAX_PROFILES` remonté à **25** en cours de session (décision utilisateur, après un premier lot de 5 jugé trop petit pour juger du taux de pertinence).
- `source/backend/adapters/storage/csv_export.py` étendu avec les colonnes `email_web`/`site_web` (`restval=""`, même pattern que `email` en POC-002).
- `pyproject.toml` : ajout de `requests` (HTTP) et `python-dotenv` (lecture `.env.local`).
- `.gitignore` : ajout de `profils_extraits_enrichis.csv` (contient des emails, même logique que les CSV précédents).
- **Deux bugs trouvés et corrigés en conditions réelles** (même méthode que POC-001/002 : diagnostic sur cas réel, jamais de correction silencieuse) :
  1. L'API Brave Search rejette les requêtes de plus de 50 mots (HTTP 422 `too_long`) ; un titre LinkedIn réel faisait 69 mots à lui seul. `build_search_query` tronque désormais le titre en priorité (nom + localisation conservés intégralement, décision utilisateur).
  2. Le regex de validation d'email (`EMAIL_VALIDATION_PATTERN`) était trop permissif sur le TLD, laissant passer un caractère résiduel (`\`) issu d'un contenu HTML/JS avec guillemet échappé (observé sur une page réelle, email `avecsens@gmail.com\`). TLD restreint à `[A-Za-z]{2,}`.
- **Liste noire étendue de 4 domaines** (`noomii.com`, `journaldunet.com`, `spotify.com`, `amazon.co.uk`) suite aux faux positifs confirmés sur le run réel (voir ci-dessous).
- **Run réel validé (10/07/2026, `MAX_PROFILES=25`, CSV issu de POC-002)** : 11/25 profils avec un candidat passant le filtre de domaines. Après relecture humaine avec l'utilisateur :
  - 1 vrai positif confirmé (Manuel BOSSU, site + email personnels).
  - 1 positif partiel (Sylvie WEILER : site professionnel pertinent, mais email générique/partagé d'un cabinet à plusieurs coachs — limite non anticipée, documentée dans `Backlog.md`).
  - 7 faux positifs confirmés (annuaires, plateformes grand public, site d'agence tierce, page institutionnelle générique non nominative).
  - 2 candidats non vérifiés individuellement, 14/25 sans aucun candidat retenu.
  - **Taux de pertinence observé : 1/25 (4%) exploitable tel quel, 2/25 (8%) en comptant le partiel** — donnée à trancher avec le client pour juger de l'utilité du Palier 1 (vérification LLM, non activé dans ce ticket). Détail complet dans `document/Backlog.md` (section POC-004, décisions du 10/07/2026).
- Fichiers créés : `source/backend/adapters/enrichment/{__init__,email_site_extractor,web_search,run_poc004}.py`, `tests/unit/{test_email_site_extractor,test_web_search}.py`.
- Fichiers modifiés : `source/backend/adapters/storage/csv_export.py`, `tests/unit/test_csv_export.py`, `pyproject.toml`, `.gitignore`, `document/Backlog.md`, `document/claude_code/task_list.md`.
- Tests lancés : `pytest tests/unit/ -v` → 35 passed, 0 failed ; `pytest tests/ --collect-only -q` → 35 tests collectés.
- **POC-004 → DONE**, avec la réserve documentée ci-dessus (taux de pertinence faible sur ce lot de 25, mécanisme technique et garde-fous RGPD validés — la relecture humaine a bien intercepté tous les faux positifs avant tout contact). `profils_extraits_email.csv` (entrée) et `profils_extraits_enrichis.csv` (sortie) non commités (gitignorés, contiennent des données personnelles).
- Lancement de l'app **non nécessaire** : aucun fichier `frontend_streamlit/` touché.
- Prochain ticket recommandé : **POC-003** — Scoring et catégorisation des profils (Phase 2), toujours **BLOCKED** en attente des exemples de calibration du client (2 reçus sur 5-10+2-3 attendus). Prompt déjà préparé dans `document/prompts_plans/prompt_POC-003.md` (depuis POC-002), toujours valide, aucune mise à jour nécessaire tant que le ticket reste bloqué. Aucun autre ticket prêt à démarrer dans l'immédiat ; la décision sur le Palier 1 (LLM) pour POC-004 reste à prendre avec le client avant de cadrer un éventuel ticket de suite.

## 6. POC-003 — Scoring et catégorisation des profils, moteur de règles déterministe (26/08/2026)

- Plan validé par l'utilisateur puis sauvegardé dans `document/prompts_plans/plan_POC-003.md` (commit `20471d7`). Ticket **débloqué** au démarrage (requalifié le 25/08/2026 après relecture des mails client des 08 et 13/07/2026) : la calibration bon/mauvais était en réalité couverte, seule la granularité débutant/expérimenté manquait — laissée **hors scope**.
- **Aucune nouvelle extraction LinkedIn, aucun appel LLM, aucune nouvelle dépendance** : l'entrée est le CSV existant `profils_extraits.csv` (25 profils, lot POC-001). Le `titre` LinkedIn est le seul signal textuel exploitable.
- Choix d'architecture confirmé : **moteur de règles 100 % déterministe**, parce que le client demande une colonne `justification` à côté du score (04/07/2026) — un moteur de règles la produit par construction et elle est vérifiable, un LLM la génère sans qu'elle le soit.
- Nouveau module `source/backend/core/profile_scoring.py` (**premier module de `core/`**, le dossier n'existait pas) : logique pure, zéro import Streamlit/Playwright, zéro réseau. `normaliser` (casse, accents, ponctuation), `scorer_titre`, `scorer_profils`, `selectionner_profils_interessants`, `charger_regles`/`sauvegarder_regles`.
- Nouveau fichier de configuration `config/scoring_rules.json` : les 6 règles, les catégories et le seuil y sont encodés et **éditables**. Les mots-clés s'y écrivent naturellement (accents/casse/ponctuation normalisés au matching). `DEFAULT_RULES_PATH` est résolu depuis `__file__`, pas depuis le cwd.
- **Règle d'agrégation déclarée explicitement dans le JSON** (bloc `agregation`, à la demande de l'utilisateur en cours de session) et **réellement lue par le moteur** : somme algébrique des poids (bonus positifs additionnés, malus négatifs soustraits), bornée dans `[score_min, score_max]`, exclusion en court-circuit. Le drapeau `regle_appliquee_une_seule_fois` est un vrai levier (à `false`, le poids compte une fois par mot-clé trouvé) et un `mode` inconnu lève une `ValueError` au chargement au lieu d'être ignoré silencieusement.
- Nouveau script d'assemblage `source/backend/adapters/storage/run_poc003.py` (CSV → scoring → CSV, trié par score décroissant). Placé dans `adapters/storage/` et non dans `core/` : `core/` ne doit pas importer d'adapter (AGENTS.md §4).
- `source/backend/adapters/storage/csv_export.py` étendu de 4 colonnes (`restval=""`, même pattern que `email` en POC-002) : `categorie`, `score`, `justification`, et **`commentaire_client`** — exportée vide, destinée au retour du client sur la pertinence du critère/score (demande utilisateur du 26/08/2026). `scorer_profils` **n'écrase jamais** un `commentaire_client` déjà rempli.
- **Run réel validé (26/08/2026, 25 profils réels)** : **24 conservés, 1 exclu, médiane des conservés = 75**, 21 profils au-dessus du seuil « intéressant » (60). Les 3 critères d'acceptation client passent sur profils réels nommés — Cécile Pollin **exclue** (score 0), Anne-Laure F. **conservée sous la médiane** (score 10 vs 75, dernière du classement), **23 autres conservés** (85 ×9, 75 ×5, 70 ×5, 60 ×2, 45, 20) — et **sans aucune règle ad hoc nommant un profil**.
- **Relecture du classement faite avec l'utilisateur et validée**, avec trois arbitrages signalés et acceptés en l'état : Gabriel Abadie (45) et Manuel BOSSU (20) passent **sous le seuil** donc hors sélection POC-004 — à noter, Manuel BOSSU était le **seul vrai positif confirmé du run POC-004** ; Jérémy Azoulay et Elsa Dogliotti sont **pile à 60**, donc dans la sélection (un seuil à 65 les en sortirait).
- **Deux réserves documentées** : (1) les règles sont calibrées sur les 25 profils qui servent aussi de jeu de référence — sur-mesure sur un échantillon minuscule, mitigé par 6 règles génériques et lisibles, **à revalider sur un lot frais** (ce que POC-006 rendra possible) ; (2) **aucun profil outdoor dans le lot** — la catégorie et ses 5 mots-clés client sont couverts par des tests unitaires mais n'ont jamais été observés sur données réelles.
- **Point d'architecture POC-004 intégré sans coder POC-004** : décision client du 13/07/2026, l'enrichissement web devient conditionnel après le scoring. `selectionner_profils_interessants()` est ce point de sélection ; **POC-004 n'a pas été touché**, le branchement effectif des deux étapes reste à faire.
- **À prévoir dans un menu configuration** (hors périmètre, `source/frontend_streamlit/` n'existe pas encore) : réglage du seuil « profil intéressant » et **édition/sauvegarde des règles** — `charger_regles`/`sauvegarder_regles` sont livrées et l'aller-retour est testé.
- Décision utilisateur en cours de session : **`coach de vie` / `life coach` → exclusion** (et non malus). Aucun profil du lot concerné, critère d'acceptation non affecté. Risque documenté (un titre mixte « business coach et life coach » serait exclu à tort) ; repasser en malus = déplacer la règle dans le JSON.
- Fichiers créés : `config/scoring_rules.json`, `source/backend/core/{__init__,profile_scoring}.py`, `source/backend/adapters/storage/run_poc003.py`, `tests/unit/test_profile_scoring.py`, `document/prompts_plans/plan_POC-003.md`.
- Fichiers modifiés : `source/backend/adapters/storage/csv_export.py`, `tests/unit/test_csv_export.py`, `.gitignore` (ajout de `profils_extraits_scores.csv`, contient des données personnelles), `document/Backlog.md`, `document/claude_code/task_list.md`.
- Tests lancés : `pytest tests/unit/ -v` → **67 passed, 0 failed** ; `pytest tests/ --collect-only -q` → 67 tests collectés. Aucun navigateur, aucun appel réseau.
- **POC-003 → DONE**, avec les deux réserves ci-dessus.
- Lancement de l'app **non nécessaire** : aucun fichier `frontend_streamlit/` touché (le dossier n'existe pas encore).
- Prochain ticket : **POC-006** — Renouvellement du gisement de profils (mémoire des profils déjà vus), passé **P1**. Il conditionne la revalidation des règles de scoring sur un lot frais et touche `csv_export.py` comme POC-003. Prompt préparé dans `document/prompts_plans/prompt_POC-006.md`.
- **Reprise de contact client à préparer** (silence depuis le 13/07/2026) : le CSV scoré en est le support. Trois questions ouvertes listées dans `Backlog.md` (POC-003) — la nuance débutant/expérimenté adressée à Henri-Pierre Michaud, l'arbitrage sur l'extraction de la durée d'expérience, et la validation du seuil à 60 avec les trois arbitrages de classement.

## 7. POC-006 — Renouvellement du gisement de profils, magasin SQLite persistant (26/08/2026)

- Plan validé par l'utilisateur puis sauvegardé dans `document/prompts_plans/plan_POC-006.md` (commit `fbbcb4f`). Les deux points du constat ont été **revérifiés dans le code au démarrage** avant tout plan : `search_and_extract` repartait de la page 1 et retenait les `max_profiles` premières cartes ; `export_profiles_to_csv` ouvrait en mode `"w"`.
- **Nouveau module `source/backend/adapters/storage/profile_store.py`** — premier usage réel de SQLite, annoncé dans la stack depuis l'initialisation mais jamais introduit. Clé primaire = URL normalisée par `clean_profile_url`, **importée depuis `profile_search` et jamais redupliquée** : une seconde règle de normalisation dans `storage/` aurait été le vrai défaut. Schéma en `PRAGMA user_version = 1`, créé et jamais migré (règle CLAUDE.md n°5).
- **Trois données qui ne survivaient pas à un CSV écrasé vivent maintenant dans le magasin** : `commentaire_client`, `date_collecte` (figée à la première insertion, conservation limitée) et `ne_plus_traiter` (droit d'opposition). Choix structurant : `urls_connues` **inclut** les profils opposés — le droit d'opposition passe par le mécanisme même de déduplication, donc un profil opposé n'est jamais réextrait, tandis que `lister_profils` l'exclut de l'export.
- `enregistrer_profils` complète champ par champ via `COALESCE(NULLIF(...))` : **une valeur entrante vide ne blanchit jamais une colonne remplie**. C'est ce qui garantit le critère 3.
- **`profile_search.py` découpé en cœur pur / coquille** : `collecter_profils_inconnus` est une boucle pure à deux callables injectés (`extraire_page`, `page_suivante`), donc toute la logique d'arrêt est testable sans navigateur ; `search_and_extract` n'en est plus que le câblage Playwright et renvoie un `ResultatRecherche(profils, raison_arret, pages_visitees)`. Deux gardes rendent la boucle infinie impossible : absence de page suivante **et** plafond `MAX_PAGES = 10`.
- Nouveau script `run_poc006.py` : amorçage d'un magasin depuis un CSV existant **et** ré-import d'un CSV annoté par le même chemin de code. Un argument optionnel `date_collecte` a été ajouté en cours de session — dater « aujourd'hui » un CSV antérieur à POC-006 aurait sous-estimé son ancienneté au regard de la règle de conservation.
- `run_poc003` **lit et réécrit désormais le magasin** au lieu de `profils_extraits.csv` : c'est ce qui rend le critère 4 atteignable et fait cesser d'être du code mort la protection de `scorer_profils` livrée par POC-003. `run_poc002` a été adapté au changement de type de retour (son périmètre est inchangé).
- `csv_export.py` : `date_collecte` et `ne_plus_traiter` ajoutées après les 11 colonnes existantes, **toutes conservées**. Décision utilisateur : ces deux colonnes sont **visibles pour le client**, ce qui lui permet d'exprimer une opposition directement dans le CSV. Un `0` ou un blanc ne lève jamais un marquage existant.
- **Règle de conflit sur `commentaire_client` (validée par l'utilisateur)** : le retour client prime sur une valeur stockée, mais **la substitution est listée dans le rapport**, jamais appliquée silencieusement ; un blanc n'efface jamais un commentaire ; une URL absente du magasin n'est pas créée.
- **Validation hors-ligne sur les 25 profils réels** (CSV scoré sauvegardé au préalable) : amorçage daté du 03/07/2026, re-scoring depuis le magasin → **24 conservés, 1 exclu, 21 intéressants, 0 ligne de scoring modifiée** vs POC-003. Puis **aller-retour complet du retour client sur données réelles** : deux profils annotés, ré-import, nouveau run de scoring → les deux commentaires intacts à côté de scores recalculés. C'est exactement ce que POC-003 ne pouvait pas vérifier.
- **Deux runs LinkedIn réels validés (26/08/2026, `MAX_PROFILES = 25`)** : run 1 → `25 profils deja connus`, **25 nouveaux en 5 pages** ; run 2 → `50 profils deja connus`, **25 nouveaux en 8 pages**. État final : **75 profils, 75 URLs distinctes**, 0 nom vide, 0 titre vide. Les trois lots sont deux à deux disjoints — **critère d'acceptation 1 vérifié sur données réelles**, et non seulement sur des tests synthétiques.
- **Gisement mesuré** : ~10 profils par page, **page 8 atteinte sur un plafond estimé à 10** → [Inférence] environ **un run d'avance restant** sur cette requête booléenne. Chiffre qui justifie POC-008 et qui n'était jusqu'ici qu'une estimation.
- Fichiers créés : `source/backend/adapters/storage/profile_store.py`, `source/backend/adapters/storage/run_poc006.py`, `tests/unit/test_profile_store.py`, `document/prompts_plans/plan_POC-006.md`.
- Fichiers modifiés : `source/backend/adapters/scraping/profile_search.py`, `source/backend/adapters/scraping/run_poc001.py`, `source/backend/adapters/scraping/run_poc002.py`, `source/backend/adapters/storage/csv_export.py`, `source/backend/adapters/storage/run_poc003.py`, `tests/unit/test_profile_search.py`, `tests/unit/test_csv_export.py`, `document/Backlog.md`, `document/claude_code/task_list.md`, `CLAUDE.md`.
- Tests lancés : `pytest tests/unit/ -v` → **102 passed, 0 failed, 0 skipped** (67 avant) ; `pytest tests/ --collect-only -q` → 102 collectés. Aucun navigateur, aucun appel réseau dans la suite.
- **POC-006 → DONE**, les 6 critères d'acceptation vérifiés.
- Lancement de l'app **non nécessaire** : `source/frontend_streamlit/` n'existe toujours pas. Les scripts `run_pocNNN` se lancent en ligne de commande.
- **Point de vigilance — données de test dans le magasin** : deux `commentaire_client` fictifs ont été écrits pendant la vérification de l'aller-retour (Alain MASSON, Cécile Pollin). Ce sont des mots de l'agent, **pas du client**. À vider avant tout échange client — la suppression n'a pas été faite d'office, effacer un retour client en silence étant précisément ce que le ticket interdit. **→ Fait le 27/08/2026, sur validation explicite de l'utilisateur** : les deux `commentaire_client` remis à vide, sauvegarde du magasin prise au préalable hors du dépôt (le `.db` est gitignoré et n'a aucune autre copie). Vérifié après coup : 75 lignes, 75 scores, `date_collecte` et `ne_plus_traiter` inchangés, 0 commentaire restant. Le magasin est propre pour un envoi client.
- **Point de vigilance — `profils.db` est local et gitignoré** : il n'existe que sur la machine de l'utilisateur et contient des données personnelles. Il n'y a pas de sauvegarde ; `run_poc006.py` permet de le reconstruire depuis un CSV si nécessaire.
- Prochain ticket : **POC-007** — Revalidation des règles de scoring POC-003 sur le lot frais. Les 50 profils frais sont en base et **déjà scorés** : c'est le jeu de contrôle qui manquait à POC-003, et le ticket porte donc sur l'**analyse** des distributions, pas sur la production d'un lot. *(Correction du 27/08/2026 : cette ligne affirmait « non scorés (`score = ''`) » — vérification faite dans `profils.db`, les 75 profils portent un score. Le prompt POC-007 avait déjà été corrigé au commit `0b02bf8`, pas ce handoff.)* Prompt préparé dans `document/prompts_plans/prompt_POC-007.md`. Puis **POC-008** — diversification des requêtes, rendu urgent par la mesure du gisement ci-dessus.
- **Renumérotation à signaler** : `plan_POC-006.md` désigne la diversification comme « POC-007 ». À la clôture, la revalidation a pris ce numéro et la diversification est devenue POC-008. Le plan n'a pas été récrit — c'est un document daté.
- **Ticket ouvert juste après la clôture, à la demande de l'utilisateur : POC-009** — `run_poc002` et `run_poc004` n'ont pas été raccordés au magasin (hors périmètre POC-006), d'où **0 email / 0 email_web / 0 site_web sur les 75 profils en base**. Contrainte posée dès l'ouverture : `run_poc002` ne doit plus refaire la recherche de `run_poc001`. Piège identifié et consigné : rapatrier `profils_extraits_enrichis.csv` tel quel injecterait **7 faux positifs confirmés** dans le magasin comme s'ils étaient des faits.
- **Toujours en attente, sans lien avec ce ticket** : branchement conditionnel de POC-004 après le scoring (décision client du 13/07/2026), menu configuration Streamlit (seuil + édition des règles), et reprise de contact client (silence depuis le 13/07/2026, trois questions ouvertes dans `Backlog.md` section POC-003).

## 8. POC-007 — Revalidation des règles de scoring sur le lot frais (27/08/2026)

- **Ticket d'analyse : aucun fichier de code, de configuration ou de test modifié.** Seule la
  documentation a bougé. `git status` était propre au démarrage, la branche était `master`.
- **Rien n'a été re-scoré et rien n'a été extrait** : le lot était déjà en base. Vérifié dans
  `profils.db` avant toute analyse — 75 profils porteurs d'un score, 25 datés du 03/07/2026
  (lot de calibration POC-001/POC-003) et 50 du 26/08/2026 (lot frais POC-006).
- **Verdict : le sur-apprentissage n'est pas confirmé — la réserve n°1 de POC-003 est levée.**
  Médiane des conservés **identique** (75 vs 75), taux d'exclusion identique (4 % vs 4 %),
  écart-type comparable (19,4 vs 17,5), moyenne 70,2 → 67,1, profils au-dessus du seuil 60 :
  84 % (21/25) contre 78 % (39/50). Les 6 règles tiennent sur 50 profils qu'elles n'avaient
  jamais vus.
- **Défaut découvert à la place, invisible sur le lot de calibration : la perte de pouvoir
  discriminant.** 24 profils sur 50 (**48 % du lot frais**) sont à **75 pile**, et Q2 = Q3 = 75.
  Cause mesurée en recomptant les règles déclenchées depuis la colonne `justification` du
  magasin : `cible_business` (+10) passe de **60 % à 26 %** de déclenchement, alors que c'est
  lui qui séparait 85 de 75 en juillet. Le lot d'août est un bloc homogène de « Coach
  professionnel certifié par Coaching Ways France Level 2 ICF » → 20 + 40 + 15 = 75.
  [Inférence] Effet de l'homogénéité de la requête, pas défaut de règle.
- **Deux règles toujours jamais observées positivement sur données réelles, pas une seule** :
  `coach_outdoor` **0/75** — conforme à l'attendu, à lire comme une **non-observation et non
  une validation** — et `exclusion_hors_metier` (`coach de vie` / `life coach`) **0/75**
  également, ce que POC-003 n'avait pas anticipé.
- **Quatre anomalies relevées à la relecture, sur profils réels nommés** (détail complet dans
  `document/Backlog.md`, section POC-007) :
  - **A** — Elise Rousseau, **score 85**, « Certified Life & Business Coach » : **échappe** à
    l'exclusion. Vérifié en exécutant `normaliser` — le titre donne `certified life business
    coach`, la sous-chaîne `life coach` n'y est pas, l'esperluette a séparé les deux mots.
    POC-003 avait documenté le risque inverse ; la règle est fragile **dans les deux sens**.
  - **B** — `mcc` capte `EMCC` par sous-chaîne sur 4 profils d'août. Bonne réponse (l'EMCC est
    un vrai organisme d'accréditation), mauvaise raison. Le mot-clé `mcc` reste justifié en
    soi : Denise Sin Blima est une vraie MCC ICF.
  - **C** — Le malus `scolaire` (−25) fait passer Marc Michaud et Stéphanie GOYON de 75 à 50,
    donc **sous le seuil**, alors que leur ancrage business est explicite (ICF, « coach
    professionnel »). Même schéma qu'Anne-Laure F. en juillet, mais sur des profils moins
    ambigus.
  - **D** — 5 profils pile à 60 en août contre 2 en juillet, dont Christine Fabayre (retraitée,
    animatrice d'ateliers philo pour enfants, bénévole) et Vincent LEROUX (directeur d'agence
    plomberie). Sensibilité du seuil mesurée : 60 → 21/25 et 39/50 ; 65 ou 70 → 19/25 et
    34/50 ; 75 → 14/25 et 31/50.
- **Décision utilisateur : ne rien modifier avant retour client.** `config/scoring_rules.json`
  reste inchangé. Motif retenu — la revalidation est concluante, et ajuster des poids sur
  quatre profils repérés à l'œil rouvrirait exactement le sur-mesure sur petit échantillon que
  ce ticket venait de refermer. Les quatre anomalies sont donc devenues des **questions
  client**, ajoutées en 4 à 7 de la liste de reprise de contact (`Backlog.md`, section POC-003),
  aux côtés d'une cinquième question issue du constat de pouvoir discriminant.
- **Aucun `plan_POC-007.md` produit** : le plan proposé n'a pas été exécuté, la décision étant
  de ne rien modifier. Les résultats consignés dans `Backlog.md` tiennent lieu de livrable.
- **Avertissement transmis à POC-008** : le mot-clé outdoor « coach qui marche » se réduit à la
  sous-chaîne `marche` après normalisation, déjà présente dans **3 titres du lot frais** via
  « Analyste **Marché** en ophtalmologie » et « expert du **marché** allemand ». À traiter avant
  d'écrire les mots-clés de la requête outdoor, sous peine de faux positifs dès le premier run.
- Fichiers modifiés : `document/Backlog.md`, `document/claude_code/task_list.md`,
  `document/claude_code/handoff.md`, `CLAUDE.md`. **Aucun fichier de `source/`, `config/` ou
  `tests/`.**
- Tests lancés : `uv run --extra test pytest tests/ -q` → **102 passed, 0 failed** — inchangé
  par rapport à POC-006, ce qui est le résultat attendu puisque aucun code n'a été touché.
- **POC-007 → DONE.**
- Lancement de l'app **non nécessaire** : aucun module modifié, `source/frontend_streamlit/`
  n'existe toujours pas.
- Prochain ticket : **POC-008** — Diversification des requêtes, **passé P2 → P1**. Il gagne un
  troisième argument avec ce ticket : au-delà du gisement à ~1 run d'avance et de la catégorie
  outdoor jamais observée, c'est l'homogénéité de la requête actuelle qui écrase le pouvoir
  discriminant du scoring. Alternative si tu préfères rester hors-ligne : **POC-009**
  (raccordement de POC-002/POC-004 au magasin), qui ne demande aucun run LinkedIn alors que
  POC-008 en **exige** — les sélecteurs de facettes doivent être vérifiés sur un DOM réel.
- **Toujours en attente, inchangé** : branchement conditionnel de POC-004 après le scoring
  (décision client du 13/07/2026), menu configuration Streamlit (seuil + édition des règles),
  et la reprise de contact client — dont la liste de questions compte désormais **7 entrées**
  au lieu de 3.

## 9. POC-009 — Raccordement de POC-002 et POC-004 au magasin (28/08/2026)

- Plan validé par l'utilisateur puis sauvegardé dans `document/prompts_plans/plan_POC-009.md` (commit `1d7de4e`). Six arbitrages lui ont été soumis argumentés et non tranchés ; il les a validés d'un bloc, en abandonnant explicitement le sous-point (a-bis).
- **`run_poc002` ne cherche plus sur LinkedIn.** Son entrée est le reliquat du magasin. Constat aggravant relevé au diagnostic et non documenté jusque-là : [Code] il appelait `search_and_extract` **sans passer `urls_connues`** (4ᵉ paramètre, que `run_poc001` renseigne), donc repaginait depuis la page 1 pour ramener des profils **déjà en base** avant de les visiter.
- **`run_poc004` lit et écrit le magasin**, et son entrée est `selectionner_profils_interessants` appliqué au magasin — la décision client du 13/07/2026 cesse d'être une intention pour devenir du code.
- **Schéma `user_version` 1 → 2** par `migrer_schema`, idempotente, purement additive, gardée par `PRAGMA table_info` : `date_visite_email`, `date_enrichissement_web`, `statut_coordonnees`, toutes `TEXT DEFAULT ''`. **Défaut corrigé au passage** : [Code] `ouvrir_magasin` posait `PRAGMA user_version` **inconditionnellement** et aurait marqué une base v1 comme v2 sans y ajouter une seule colonne.
- **Procédure de backup respectée à la lettre** : plan de migration validé, copie hors dépôt confirmée à l'utilisateur, migration seulement ensuite. Cinq sauvegardes prises dans `D:\Documents\Dev\_backup_prospection\` au fil de la session, avant chaque écriture structurante. Migration **vérifiée ligne à ligne contre le backup : 0 colonne v1 modifiée sur 75 lignes**.
- **Le marqueur est écrit même quand rien n'est trouvé.** C'est le cœur du ticket : une colonne vide signifiait à la fois « pas encore traité », « traité sans résultat » et « trouvé mais non relu ». Les trouvailles web entrent en `candidat`, **jamais** comme un fait ; seul un humain écrit `valide`/`rejete` par le CSV ré-importé, et aucun run ne rétrograde cette décision.
- **Conséquence de (b) qu'il a fallu implémenter pour qu'elle ne reste pas inerte** : `importer_commentaires_csv` ne lisait que `commentaire_client` et `ne_plus_traiter`. Étendue au `statut_coordonnees`, elle n'accepte que `valide` et `rejete` — `candidat` est le mot de la machine — un blanc ne lève jamais une décision, et une valeur non reconnue est **signalée** (`statuts_refuses`) au lieu d'être ignorée.
- **Runs réels, un par un, reliquat nominatif montré avant chaque lancement.** `run_poc002` sur 5 profils : aucune pagination, 5 pages profil et 0 page de résultats, **0 email public** — conforme au 0/30 du 07/07/2026, le résultat utile étant le marqueur. `run_poc004` en 4 runs (5+25+25+6) : **56 profils enrichis, 14 candidats (25 %)**, et **14 profils sous le seuil ou exclus jamais interrogés**.
- **Découverte majeure, non anticipée par le cadrage** : [Code, vérifié] **6 des 25 profils du lot POC-002/POC-004 de juillet n'étaient jamais entrés dans le magasin** (recouvrement 19/25 ; vérifié que ce n'est pas un défaut d'appariement d'URL). En juillet `run_poc002` faisait **sa propre recherche**, et deux recherches sur la même requête booléenne à deux moments différents n'ont pas ramené le même lot. **La redondance supprimée par ce ticket ne coûtait pas que du quota : elle produisait deux jeux de données divergents.** Les 6 profils ont été ajoutés (datés du 07/07/2026) puis scorés — **0 profil préexistant modifié**. Magasin 75 → 81.
- **Relecture humaine faite avec l'utilisateur** sur les 25 candidats (14 du jour, 11 rapatriés de juillet). **État final : 7 `valide`, 11 `rejete`, 2 `candidat`.** Les 7 validés : Elise Rousseau, Isabelle Zelmat, Emmanuel Poilane, Julie Leger, Sylvie DUCHENE, Alexandre Schuers, Manuel BOSSU. **Taux 7/56 (12,5 %)** contre 1/25 (4 %) en juillet — [Inférence] amélioration réelle mais **non attribuable**, liste noire élargie et lot différent sont confondus.
- **Modification explicite signalée, jamais silencieuse** : pour Alexandre Schuers, `site_web` (`intch.org`, une plateforme) effacé et l'email `sophro-theatre@schuers.fr` conservé — le pipeline avait retenu deux choses d'origines différentes sur la même ligne.
- **Bug trouvé sur données réelles et corrigé** (même méthode que POC-001/002/004) : deux profils du magasin portent un **emoji dans leur nom**. L'affichage nominatif du lot, ajouté par ce ticket, levait `UnicodeEncodeError` sur console Windows cp1252 et tuait le run **avant le premier appel Brave** — rien n'avait été écrit en base. `run_poc002` portait la même faiblesse sans l'avoir révélée. Corrigé dans les deux, avec un test de non-régression sur le chemin des données.
- **Export unifié** : constante `EXPORT_CSV` (`profils_magasin.csv`) dans `csv_export.py`, importée par les quatre scripts, ajoutée au `.gitignore` (données personnelles). Les anciens fichiers restent sur disque et cessent d'être écrits (règle CLAUDE.md n°3). Élargissement de périmètre assumé et validé : `run_poc001.py` et `run_poc003.py` touchés d'une ligne chacun.
- Fichiers créés : `document/prompts_plans/plan_POC-009.md`, `document/prompts_plans/prompt_POC-010.md`.
- Fichiers modifiés : `source/backend/adapters/storage/profile_store.py`, `source/backend/adapters/storage/csv_export.py`, `source/backend/adapters/scraping/run_poc002.py`, `source/backend/adapters/enrichment/run_poc004.py`, `source/backend/adapters/scraping/run_poc001.py`, `source/backend/adapters/storage/run_poc003.py`, `tests/unit/test_profile_store.py`, `tests/unit/test_csv_export.py`, `.gitignore`, `document/Backlog.md`, `document/claude_code/task_list.md`, `document/prompts_plans/prompt_POC-008.md`, `CLAUDE.md`.
- Tests : **123 passed, 0 failed, 0 skipped** (102 avant). Aucun navigateur, aucun appel réseau dans la suite.
- **POC-009 → DONE.**
- Lancement de l'app **non nécessaire** : `source/frontend_streamlit/` n'existe toujours pas.

### Points de vigilance légués

- **Titre divergent d'Erwan Jorand, non tranché** : le CSV du 07/07 porte `certifié RNCP N6 et ICF Level 2`, le magasin `certifié ICF Level 2`. Les 19 profils déjà en base n'ont **pas** été réimportés, pour ne pas écraser un titre sur lequel un score a été calculé. L'un des deux est périmé et on ne sait pas lequel.
- **5ᵉ anomalie de scoring** (après les quatre de POC-007) : **Manon Dumartin, score 0 mais catégorie `coach_business_indifferencie`**, donc conservée et non exclue — `base_coach +20 | hors_cible -25`, soit **−5 borné à 0**. Le bornage rend un signal net négatif indistinguable d'une absence de signal, alors que Cécile Pollin est à 0 *et* exclue. Non corrigée : POC-007 a décidé de ne rien ajuster avant retour client.
- **14 profils n'ont jamais eu de recherche web** (11 sous le seuil, 3 exclus). C'est voulu. Si le seuil passait de 60 à 50, Marc Michaud et Stéphanie GOYON entreraient dans la sélection et **le marqueur les reprendrait automatiquement**, sans rien refaire — c'est exactement ce que le reliquat daté permet.
- **`rejete` n'est pas complètement réversible** : mesuré, `rejete` → `valide` fonctionne par le CSV, mais `rejete` → vide ou `candidat` est refusé. On ne peut pas remettre un profil dans la file sans `UPDATE` manuel. **Consigné dans POC-011.**
- **Fichier de travail à supprimer** : `.scores_avant.json` à la racine, créé par l'agent pour comparer les scores avant/après complétion du magasin. La suppression a été refusée par les permissions ; il est sans valeur et peut être effacé.
- **`profils.db` reste local, gitignoré et sans sauvegarde automatique.** Cinq copies datées existent dans `D:\Documents\Dev\_backup_prospection\` — hors du dépôt, donc hors de toute synchronisation Git.

### Tickets ouverts par cette session

- **POC-010** — collecte, scoring et extraction d'email en une seule session LinkedIn. Né d'une proposition de l'utilisateur, amendée : la fusion naïve rendrait systématique l'étape la plus risquée du pipeline pour un rendement mesuré à 0 email sur 30. Rendu possible par un fait vérifié ce jour : [Code] `scorer_titre` ne lit **que le `titre`**, disponible dès la carte de résultat.
- **POC-011** — liste noire de domaines éditable. Asymétrie relevée : les règles de scoring sont dans `config/scoring_rules.json` éditable, la liste noire est un `frozenset` Python. Alimenté par les faux positifs du jour : `emccfrance.org`, `ehesp.fr`, `allocine.fr`, et la faiblesse `amazon.co.uk` qui n'attrape pas `amazon.com`.
- **POC-012** — annuaires de coachs comme source de prospects. Idée de l'utilisateur, sur un retournement : les domaines que POC-004 doit écarter comme candidats sont précisément ceux qui listent des coachs. Point dur identifié : la clé primaire du magasin est l'URL LinkedIn, un prospect d'annuaire n'en a pas.

- Prochain ticket : **POC-008** — diversification des requêtes, seul P1, gisement mesuré à ~1 run d'avance. Prompt mis à jour dans `document/prompts_plans/prompt_POC-008.md` avec ce que POC-009 a changé (plus de `SEARCH_QUERY` dupliquée, export unifié, schéma v2, 81 profils, 123 tests).
- **Toujours en attente** : reprise de contact client, silence depuis le 13/07/2026 — **huit** questions ouvertes désormais (`Backlog.md` POC-003), la huitième étant produite par ce ticket : qui valide les coordonnées, nous ou le client, sachant que `statut_coordonnees` est exporté dans le CSV.

## 10. Onboarding itinérance et prise en compte du call client du 04/09/2026 (08/09/2026)

- **Session de suivi de projet, pas de ticket** : menée depuis le **laptop en itinérance** via
  `document/claude_code/prompt_onboarding_travel.md`. **Aucun fichier de `source/`, `config/` ou
  `tests/` modifié. Aucune écriture dans le magasin** — la base n'a été lue qu'en SQL direct,
  jamais via `ouvrir_magasin`.
- **Vérification d'environnement** : dépôt propre sur `master`, **123 passed, 0 failed**
  (conforme à POC-009 ; `uv sync` a créé le `.venv` de cette machine, 53 paquets). `.env.local`
  recréé à la main avec `BRAVE_SEARCH_API_KEY` renseignée, identifiants LinkedIn vides comme
  prévu. **Navigateur Playwright absent** sur cette machine — sans conséquence, aucun ticket
  hors-ligne n'en a besoin. `browser_profile/` absent, ce qui est le comportement voulu.
- **Magasin vérifié conforme au départ** : **81 profils**, dernière collecte **2026-08-26**,
  **20 statuts relus** (7 `valide`, 11 `rejete`, 2 `candidat`), `user_version = 2`.
- **Piège du transport, relevé et corrigé** : les fichiers de données étaient rangés dans un
  dossier `output/` à la racine, alors que [Code] `DEFAULT_DB_PATH = Path("./profils.db")` et
  `EXPORT_CSV = Path("./profils_magasin.csv")` sont relatifs au répertoire courant. Un
  `run_pocNNN.py` n'aurait levé **aucune erreur** : `executescript(_SCHEMA)` aurait créé un
  magasin vide à la racine, à côté du vrai. C'est la variante « la copie n'est pas là où le code
  regarde » du scénario dangereux documenté dans le prompt travel. Les 7 fichiers ont été
  **remontés à la racine**, empreintes MD5 vérifiées identiques avant/après ; `output/` est
  laissé vide en place (règle CLAUDE.md n°3). Vérifié aussi que les 7 fichiers sont bien tous
  ignorés par `.gitignore` — aucun risque de committer des données personnelles.
- **Le poste principal est éteint pour toute la durée du déplacement** (décision utilisateur du
  08/09/2026). Conséquence : **la base du laptop est la seule copie qui vit**, et il n'y a aucun
  risque de divergence. Comme il n'y a pas de `D:\...\_backup_prospection\` ici, une sauvegarde
  a été prise dans `C:\Users\HP\Documents\_backup_prospection\` (base + CSV, datés, empreinte
  vérifiée).
- **Fait majeur de la session : le silence client, ouvert le 13/07/2026, a pris fin le
  04/09/2026** par un call de suivi (CR reçu dans `document/compte_rendu/`). Le brouillon de
  reprise de contact du 28/08/2026 est **caduc** et n'a pas été envoyé. Les **8 questions
  ouvertes** n'ont pas été posées telles quelles : Christophe a tranché en pratique — *« même
  sans scoring sophistiqué, le tableau Excel représente déjà une avancée considérable »* — ce qui
  répond en creux à la question 7 sur le pouvoir discriminant et fait descendre les autres en
  priorité, le retour d'usage devant les trancher sur pièces.
- **Le call produit le premier engagement daté du projet** : livrer un **tableau Excel** de plus
  d'une dizaine de profils, colonnes de scoring et colonne `commentaire_client`, **pour la fin de
  la semaine du 08/09/2026**. A ouvert **POC-013**.
- **Le call mandate POC-008** : le ciblage géographique passe d'axe technique à besoin métier
  explicite (Vosges/Remiremont, Grand Est ; Bordeaux cité comme contre-exemple), l'objectif étant
  de réunir sur une zone le quota nécessaire au lancement d'un bootcamp. Christophe et
  Henri-Pierre doivent fournir un brainstorming de requêtes ciblées — **dépendance externe**.
  Sales Navigator et le passage du scrapping sur serveur sont explicitement mis en veille.
- **Mesure faite à l'appui, en lecture seule sur les 81 profils** : **5 profils en Grand Est**
  (Labry 85, Colmar 75, Saint-Avold 75, Strasbourg 70, Haguenau 45 — donc 4 au-dessus du seuil)
  contre **21 en Île-de-France** et 2 à Bordeaux. Le gisement constitué est presque orthogonal au
  besoin exprimé par le client. C'est l'argument chiffré le plus direct en faveur de POC-008.
- **Deux imprécisions du CR relevées, sans conséquence** (c'est une synthèse de réunion, pas une
  spec) : le scoring y est résumé en « +10 si présent, −10 sinon » alors que [Code] le moteur est
  une somme bornée de 6 règles pondérées ; et le « 90 % des mêmes profils d'une semaine à
  l'autre » est un constat antérieur à POC-006, dont la déduplication persistante a produit deux
  lots **strictement disjoints** — la vraie limite est l'épuisement du gisement, page 8 sur ~10.
- Fichiers créés : `document/prompts_plans/prompt_POC-013.md`,
  `document/claude_code/prompt_reconciliation_retour.md`.
- Fichiers modifiés : `document/Backlog.md` (sous-section « Call client du 04/09/2026 »,
  sous-section « Mandat client du 04/09/2026 » dans POC-008, nouvelle section POC-013),
  `document/claude_code/task_list.md` (ligne POC-013, ligne POC-008 complétée),
  `document/claude_code/handoff.md`, `CLAUDE.md`.
- Tests : **123 passed, 0 failed** — inchangé, résultat attendu puisque aucun code n'a été touché.
- Lancement de l'app **non nécessaire** : `source/frontend_streamlit/` n'existe toujours pas.

### Points de vigilance légués

- **Le retour d'itinérance est une opération de données, pas une reprise ordinaire.** La
  procédure est écrite dans `document/claude_code/prompt_reconciliation_retour.md` : comparer les
  deux bases avant tout, sauvegarder celle du poste principal **avant** de la remplacer, vérifier
  que le remplacement a pris, et n'effacer les copies du laptop qu'ensuite. Le fichier porte un
  tableau « ce qui a été écrit sur le laptop » **à compléter par chaque session qui écrit dans le
  magasin** — c'est lui qui rendra la réconciliation vérifiable.
- **Empreinte de référence** : `profils.db` au départ vaut `df1a7427c0db5aae23353ac0ad5a467f`.
  Si elle est inchangée au retour, rien n'a été écrit et il n'y a rien à réconcilier.
- **POC-013 porte une échéance ferme** — fin de semaine du 08/09/2026 — et c'est le seul du
  projet dans ce cas.
- Les points de vigilance de POC-009 restent tous ouverts : titre divergent d'Erwan Jorand,
  5ᵉ anomalie de scoring (Manon Dumartin, score 0 mais conservée), `rejete` non complètement
  réversible, 14 profils jamais enrichis par choix, `.scores_avant.json` à supprimer.

### Tickets ouverts par cette session

- **POC-013** — livrable Excel client et boucle de retour au format xlsx. Périmètre minimal
  décidé par l'utilisateur : convertir le CSV **sans le modifier**, et savoir relire un `.xlsx`.

- Prochain ticket : **POC-013**, à traiter en itinérance — il est le seul avec une échéance, il
  ne demande aucun run LinkedIn, et il débloque le retour d'usage client (point d'action n°5) dont
  dépendent les arbitrages de scoring encore ouverts. Prompt prêt dans
  `document/prompts_plans/prompt_POC-013.md`. **POC-008**, désormais mandaté par le client, reste
  le prochain P1 après lui, mais son volet décisif exige un run LinkedIn réel : il attend le
  retour sur le poste principal.

## 11. POC-013 — Livrable Excel client et boucle de retour au format xlsx (08/09/2026)

- **Ticket à échéance ferme, tenu** : point d'action n°1 du call du 04/09/2026, livrable attendu
  pour la fin de la semaine du 08/09/2026. Session menée depuis le **laptop en itinérance**, sans
  aucun run LinkedIn ni accès réseau. Dépôt propre sur `master` au départ, **123 passed**.
- **Livrable produit** : `profils_magasin.xlsx`, **81 profils**, les 16 colonnes de
  `PROFILE_CSV_FIELDS` **inchangées en contenu et en ordre**. Le CSV est livré **intégral**, sans
  filtre de seuil (décision utilisateur) : le client a dit vouloir trier et filtrer lui-même,
  l'arbitrage du seuil lui revient.
- **Périmètre minimal tenu** : ni `csv_export.py` ni `profile_store.py` n'ont été touchés. Nouveau
  module `xlsx_export.py`, nouveau script `run_poc013.py`, aiguillage par extension dans
  `run_poc006.py`, `openpyxl>=3.1` en dépendance.
- **La parade au risque principal est en deux temps, et c'est le vrai enseignement du ticket.** À
  l'aller, chaque cellule est écrite **en texte** (format Excel arobase), ce qui empêche Excel de
  réinterpréter une date ou un score **à l'ouverture** ; au retour, tout est ramené en `str` et
  une cellule vide vaut la chaîne vide. Le premier temps est ce qui fait que le second n'a presque
  rien à rattraper. Un ticket qui n'aurait traité que la lecture aurait « marché » en test
  unitaire et laissé le vrai Excel abîmer les données.
- **Détail vérifié à l'écriture** : [Code] openpyxl type une chaîne commençant par un signe égal
  comme une **formule**. Un `commentaire_client` commençant ainsi serait devenu une formule
  Excel ; les cellules sont forcées en type texte.
- **L'aller-retour a été fait dans le vrai Excel** (16.0 piloté par COM), pas simulé — c'est ce
  que demandait le critère, et c'est la seule façon de mesurer « ce qu'Excel fait aux données en
  chemin ». **Résultat : après ouverture et enregistrement par Excel, exactement 5 cellules
  divergentes sur 81 × 16, les 5 annotées à la main.** Aucune date reformatée, aucun score en
  flottant, **aucun des 6 noms à emoji abîmé**. Puis ré-import et comparaison ligne à ligne contre
  une sauvegarde datée : **14 colonnes sur 16 intactes**, seules `commentaire_client` et
  `statut_coordonnees` ont bougé. **Le piège documenté — `enregistrer_profils` appelé avant
  `importer_commentaires_csv` — n'a rien abîmé** : aucun second « cas Erwan Jorand » créé.
- **Bascule par option A** (décision utilisateur) : `run_poc006` convertit le classeur en CSV
  voisin puis déroule son chemin actuel. `profile_store.py`, seul module portant les règles de
  conflit de POC-006 et POC-009, n'est pas touché. Le CSV intermédiaire est en prime une **trace
  inspectable** de ce qu'Excel a rendu — sur un fichier non annoté il est **identique octet pour
  octet** au CSV d'origine, ce qui est vérifié par un test.
- **Trou de POC-009 découvert par le run réel et corrigé** (décision utilisateur) : [Code]
  `_afficher_rapport` de `run_poc006` n'imprimait **ni `statuts_tranches` ni `statuts_refuses`**.
  Les deux champs existent dans `RapportReimport` depuis POC-009 et `_importer_statut_coordonnees`
  les remplit, mais aucun script ne les affichait — un statut entrait en base **sans trace**, et
  surtout une valeur **non reconnue** (« Validé » accentué, « OK ») était **écartée en silence**,
  ce que la règle de POC-009 interdit explicitement. Le run de contrôle affiche désormais les
  **19 statuts tranchés et 0 refusé**. Ce défaut ne se voyait dans aucun test : il fallait le run.
- **Angle mort RGPD refermé** : `.gitignore` listait les CSV de profils **un par un**.
  `profils_magasin.xlsx` et `profils_magasin.reimport.csv`, tous deux créés par ce ticket,
  n'étaient couverts par **aucune** règle — deux fichiers de données personnelles de 81 personnes
  réelles à un `git add .` d'être versionnés. Les motifs correspondants ont été ajoutés.
- **Données de test retirées du magasin** (décision utilisateur) : les 4 `commentaire_client` et
  le `statut_coordonnees` inventés pour la vérification auraient livré au client de faux
  commentaires **à son nom**, et mis un verdict humain factice dans une colonne qui depuis
  POC-009 ne doit contenir que des décisions humaines réelles. Base restaurée depuis
  `profils_avant_POC013_20260908_090426.db` ; **empreinte de départ
  `df1a7427c0db5aae23353ac0ad5a467f` retrouvée**. L'état d'après-test est conservé comme preuve
  dans `profils_apres_test_POC013_*.db`.
- **Magasin vérifié après restauration** : 81 profils, dernière collecte 2026-08-26, 20 statuts
  relus (7 `valide`, 11 `rejete`, 2 `candidat`), 0 commentaire client. Identique au départ.
- **Le bug cp1252 de POC-009 s'est reproduit** — dans un script d'analyse jetable de la session,
  pas dans le code du projet, qui a tenu. Au passage : le magasin contient **6 profils à emoji**,
  pas 2 ; les 2 du handoff précédent sont ceux qui avaient fait planter le run, pas la population
  à risque.
- Fichiers créés : `source/backend/adapters/storage/xlsx_export.py`,
  `source/backend/adapters/storage/run_poc013.py`, `tests/unit/test_xlsx_export.py`,
  `document/prompts_plans/plan_POC-013.md`.
- Fichiers modifiés : `source/backend/adapters/storage/run_poc006.py`, `pyproject.toml`,
  `uv.lock`, `.gitignore`, `document/Backlog.md`, `document/claude_code/task_list.md`,
  `document/claude_code/handoff.md`, `document/claude_code/prompt_reconciliation_retour.md`,
  `CLAUDE.md`.
- Tests : **143 passed, 0 failed, 0 skipped** (123 avant), dont 20 nouveaux.
- Lancement de l'app **non nécessaire** : `source/frontend_streamlit/` n'existe toujours pas, et
  aucun chemin UI n'est concerné.

### Points de vigilance légués

- **Le livrable est produit, il n'est pas envoyé.** L'envoi à Christophe et Henri-Pierre est un
  geste humain, hors outil, et c'est lui qui tient l'échéance. Le fichier est
  `profils_magasin.xlsx` à la racine ; il se régénère par
  `python -m source.backend.adapters.storage.run_poc013`.
- **Le retour client se ré-injecte par**
  `python -m source.backend.adapters.storage.run_poc006 profils_magasin.xlsx`.
  **Prendre une sauvegarde datée avant.** Lire la sortie : les blocs « statuts REFUSES » et
  « commentaires REMPLACES » sont les seuls endroits où une décision client peut se perdre, et ils
  sont désormais visibles.
- **Le ré-import est bruyant mais sûr** : chaque passage ré-écrit les statuts déjà tranchés avec
  la même valeur et les liste. Rien n'est perdu ; laissé en l'état, hors périmètre.
- **La réconciliation au retour est simplifiée** : `profils.db` porte de nouveau l'empreinte de
  départ, donc **il n'y a rien à réconcilier côté données**. Seuls le code et la documentation ont
  changé, et ils circulent par Git. Le tableau de
  `document/claude_code/prompt_reconciliation_retour.md` est à jour.
- Les points de vigilance de POC-009 restent tous ouverts : titre divergent d'Erwan Jorand,
  5ᵉ anomalie de scoring (Manon Dumartin), `rejete` non complètement réversible, 14 profils jamais
  enrichis par choix, `.scores_avant.json` à supprimer.

### Prochain ticket

- **POC-008** — diversification des requêtes, **mandaté par le client** au call du 04/09/2026
  (ciblage géographique Vosges/Grand Est). Il se scinde : le volet « plusieurs requêtes
  configurables » est de la configuration et reste **faisable en itinérance** ; le volet facettes
  natives / filtre géographique réel exige un **run LinkedIn** et attend le retour sur le poste
  principal. **Dépendance externe** : le brainstorming de requêtes dû par Christophe et
  Henri-Pierre (point d'action n°3).

## 12. Retour client du 11/09/2026 — analyse, ré-import et itération (16/09/2026)

- **Session de suivi de projet, pas de ticket**, depuis le laptop en itinérance. **Aucun fichier
  de `source/`, `config/` ou `tests/` modifié.** Consigne utilisateur pour l'analyse : « ne code
  pas ».
- **Le mail de livraison de POC-013 a été envoyé le 09/09/2026** ; Christophe a répondu le
  **11/09/2026** (Henri-Pierre en copie) avec le classeur annoté. Pièces dans
  `document/compte_rendu/` : « 2026 09 11 - mail Christophe.pdf » et
  `profils_magasin_2026_09_11.xlsx`.
- **Retour exploitable sans retouche** : 81 commentaires sur 81, aucune autre colonne modifiée,
  en-tête intact, aucune URL inconnue — vérifié en lecture seule avant tout import. **La boucle de
  POC-013 a tenu sur un vrai retour client.**
- **Contenu du retour** : une **grille de profilage à 4 niveaux** définie par le client (excellent :
  ancien dirigeant, coach de dirigeants et CODIR ; bon : carrière privée, coach business ; mauvais :
  fonction publique, coach de vie, multicarte ; rien à voir : pas coach). Répartition : **6
  excellents, 20 bons, 46 mauvais, 9 rien à voir**. **Géographie déclarée critère accessoire** —
  contredit la lecture du call du 04/09. **Suggestion : une colonne département.** Et une phrase
  qui commande la suite : ils ont jugé en lisant « Expérience » et « Infos », pas seulement le titre.
- **Mesure du score v1 contre le verdict client** : au seuil 60, **zéro faux négatif** (les 26 bons
  ou excellents sont tous au-dessus) mais **précision 40 %** au-dessus du seuil, pour un taux de
  base de 32 % ; au score maximal de 85, 8 mauvais pour 10 bons ou excellents. Par règle :
  `certification` 35 % (aucun signal), `focus_business` 39 %, `cible_business` 45 % ; exclusions
  et malus jamais en erreur. **Les bonus sont pondérés à l'envers de leur pouvoir discriminant.**
- **Correction faite en cours d'analyse** : j'avais d'abord parlé de « baisser le poids de Coaching
  Ways ». [Code] Il n'existe pas de règle Coaching Ways dans `config/scoring_rules.json` : la
  certification déclenche `focus_business` (« coach professionnel », +40) **et** `certification`
  (+15). Les tickets sont rédigés sur les règles réelles.
- **Questions ouvertes tranchées** : Q4 (Elise Rousseau « Life & Business Coach » → mauvais, raté
  confirmé), Q5 (malus scolaire → juste), Q6 (Fabayre, Leroux → à sortir), Q7 (4 niveaux), 5ᵉ
  anomalie (Manon Dumartin → mauvais), Q1 répondue de biais (carrière d'avant, pas ancienneté de
  coach), seuil 60 validé par la mesure.
- **Coordonnées mal ciblées** : sur les 7 profils à coordonnées validées, **5 sont jugés mauvais**.
- **Ré-import réalisé** (étape 0 validée par l'utilisateur) : sauvegarde
  `profils_avant_retour_client_20260916_180620.db`, puis
  `run_poc006` sur le classeur. Comparaison cellule par cellule contre la sauvegarde : **exactement
  81 cellules modifiées, toutes dans `commentaire_client`**, `user_version` 2 inchangé, aucun profil
  ajouté. Le rapport liste 18 « statuts tranchés » : ce sont les valeurs déjà en base, ré-écrites à
  l'identique (comportement bruyant connu de POC-013) — vérifié, aucun statut n'a changé.
  **Nouvelle empreinte de `profils.db` : `47b767d5acca659a29511933dfa8352f`.**
- **Ordre imposé et respecté** : le ré-import a été fait **avant** toute évolution des colonnes de
  l'export, faute de quoi le contrôle d'en-tête de POC-013 aurait refusé le classeur du client.
- **`profils_magasin.csv` régénéré** depuis la base (81 lignes, 81 commentaires), par les fonctions
  existantes `lister_profils` et `export_profiles_to_csv` ; empreinte de la base vérifiée inchangée
  après l'export.
- **Itération validée par l'utilisateur**, quatre tickets ouverts (voir ci-dessous). POC-008 passe
  **P1 → P2** ; la prémisse de POC-010 est notée fragilisée.
- Fichiers créés : `document/prompts_plans/prompt_POC-014.md`.
- Fichiers modifiés : `document/Backlog.md` (sous-section « Retour client du 11/09/2026 » dans
  POC-003, compléments POC-008 et POC-010, sections POC-014 à POC-017),
  `document/claude_code/task_list.md`, `document/claude_code/handoff.md`,
  `document/claude_code/prompt_reconciliation_retour.md`, `CLAUDE.md`.
- Tests : **143 passed, 0 failed** — inchangé, aucun code touché.
- Lancement de l'app **non nécessaire**.

### Points de vigilance légués

- **La base du laptop n'est plus identique à celle du poste principal.** Elle porte 81 verdicts
  client qui n'existent nulle part ailleurs (hors le classeur dans `compte_rendu/`). Le prompt de
  réconciliation est à jour : au retour, le laptop doit afficher 81 commentaires et le poste 0.
- **Les commentaires client sont la vérité terrain de POC-014.** Aucun re-scoring ni ré-import ne
  doit les écraser ; la règle de conflit de POC-006 le garantit (un blanc n'efface rien), mais un
  classeur d'une autre version pourrait remplacer un verdict — le rapport le signalerait.
- **Sur-apprentissage** : 81 profils, dont 6 excellents. Toute règle de POC-014 doit dériver de la
  définition du client, et être revalidée sur le lot annoté suivant.
- **Brainstorming de requêtes client** (point d'action n°3 du 04/09) : toujours pas reçu.
- Points de vigilance antérieurs toujours ouverts : titre divergent d'Erwan Jorand (jugé
  **excellent**, ce qui rend la question du bon titre plus importante), `rejete` non complètement
  réversible, `.scores_avant.json` à supprimer.

### Tickets ouverts par cette session

- **POC-014** (P1) — scoring v2 sur le titre, mesuré contre la grille client. Hors-ligne.
- **POC-015** (P2) — colonne département. Hors-ligne.
- **POC-016** (P1) — extraction « Expérience » et « Infos ». Run LinkedIn et migration : au retour.
- **POC-017** (P2) — recherche de coordonnées déclenchée par le verdict. Dépend de POC-014.

### Prochain ticket

- **POC-014**, en itinérance. Prompt prêt dans `document/prompts_plans/prompt_POC-014.md`.

## 13. Réponse au retour client du 11/09/2026 et découpage géographique (19/09/2026)

- **Session de suivi, pas de ticket.** Aucun fichier de `source/`, `config/` ou `tests/` modifié ;
  **aucune écriture dans le magasin** (empreinte `47b767d5acca659a29511933dfa8352f` inchangée).
- **Angles de réponse proposés puis arbitrés par l'utilisateur** : remerciement et restitution
  simple (retenu), avec l'extraction « Expérience » / « Infos » posée comme **point ouvert à trancher
  par le client** (ajout de l'utilisateur) ; relance sur l'usage réel (retenue) ; brainstorming de
  requêtes **en attente**, non relancé ; **aucune date** de livraison.
- **Brouillon rédigé**, prêt à coller dans Outlook :
  `document/compte_rendu/2026 09 19 - brouillon mail Michel - reponse retour du 11-09 (a coller dans
  Outlook).txt`. **Non envoyé** à la fin de la session. Points à relire : la phrase « plusieurs
  profils que vous jugez mauvais ont la meilleure note » (exacte : 8 sur 18 à 85) est le seul endroit
  qui nuance leur « pertinent » ; « de l'ordre d'une centaine » est une estimation, pas une mesure.
- **Question de l'utilisateur : peut-on se passer du filtre géographique ?** Non — instruit dans
  `Backlog.md`, section POC-008 : le client écarte la géographie comme critère de sélection, pas
  comme moyen de **découper** la recherche. Une requête plafonne à ~10 pages [Inférence] ; un
  découpage par région, toutes balayées, donne des tranches disjointes, exhaustives et peu profondes,
  sans biais géographique. Le passage de POC-008 en P2 (16/09) n'est donc qu'à moitié fondé ;
  **priorité à réexaminer au retour**, le ticket exigeant de toute façon un run LinkedIn.
- Fichiers modifiés : `document/Backlog.md` (POC-008, décision du 19/09 dans le retour client de
  POC-003), `document/claude_code/task_list.md` (ligne POC-008), `document/claude_code/handoff.md`,
  `document/claude_code/prompt_reconciliation_retour.md`, `CLAUDE.md`.
- Tests : **143 passed** — inchangé, aucun code touché.
- Lancement de l'app **non nécessaire**.

### Points de vigilance légués

- **Le mail n'est pas envoyé.** Il promet trois choses à tenir : la colonne département (POC-015) dans
  le prochain fichier, les chiffres du « titre seul » (POC-014) au rendez-vous, et un découpage
  régional des recherches (POC-008).
- **Le prochain lot annoté sera la validation hors échantillon de POC-014** : ne pas l'utiliser pour
  ajuster les règles avant de l'avoir mesuré.

### Prochain ticket

- **POC-014**, inchangé. Prompt dans `document/prompts_plans/prompt_POC-014.md`.

## 14. Réconciliation au retour d'itinérance — du laptop vers le poste principal (05/10/2026)

- **Opération de données, pas de ticket.** Procédure `prompt_reconciliation_retour.md` déroulée sur
  le **poste principal**. Aucun fichier de `source/`, `config/` ou `tests/` modifié.
- **Étape 1** : `git pull` déjà à jour (`8d69a6e`), arbre propre. `uv sync --extra test` a installé
  `openpyxl` 3.1.5 et `et-xmlfile`. Tests : **143 passed**.
- **Hypothèse « poste éteint » vérifiée, pas supposée** : avant toute écriture, la base du poste
  portait l'empreinte de départ `df1a7427c0db5aae23353ac0ad5a467f` et **0 commentaire client**.
- **Lot de transfert** reçu par le drive, dans
  `C:\Users\miche\Downloads\d_un_pas_decide-20260829T165329Z-1-001\d_un_pas_decide\`. La base du lot
  portait l'empreinte attendue `47b767d5acca659a29511933dfa8352f`.
- **Comparaison avant remplacement (lecture seule)** : poste et lot identiques sur toutes les mesures
  (81 profils, collecte 2026-08-26, 20 statuts, 0 opposition, `user_version` 2) sauf
  `commentaire_client` (0 contre 81). Diff cellule par cellule : même schéma, mêmes 81 URLs,
  **exactement 81 cellules différentes, toutes dans `commentaire_client`**.
- **Sauvegarde puis remplacement** : `profils_AVANT_retour_20261005.db` et
  `profils_magasin_AVANT_retour_20261005.csv` dans `D:\Documents\Dev\_backup_prospection\`, puis
  `profils.db` remplacé. **Vérifié après coup** : empreinte `47b767d5…`, 81 commentaires, toutes les
  autres mesures inchangées.
- **Rapatriés et vérifiés par empreinte source/destination** : `profils_magasin.csv` (`78377abe…`),
  `profils_magasin.xlsx` (`f84325f9…`), `profils_magasin.reimport.csv` à la racine ; les **8 pièces
  nouvelles** dans `document/compte_rendu/` (les 4 pièces antérieures au départ, identiques dans le
  lot, n'ont pas été touchées) ; les 2 fichiers `profils_*avant_retour_client_20260916_180620.*` dans
  `_backup_prospection\`.
- **Non copié, volontairement** : `.env.local` du lot (empreinte identique à celle du poste, donc
  rien à gagner) et les `profils_extraits*.csv`, déjà présents.
- Fichiers modifiés (suivis par Git) : `document/claude_code/handoff.md`,
  `document/claude_code/task_list.md`, `document/claude_code/prompt_reconciliation_retour.md`,
  `CLAUDE.md`. `Backlog.md` inchangé : aucun ticket créé, aucune décision de périmètre.
- Lancement de l'app **non nécessaire**.

### Points de vigilance légués

- **Étape 6 non faite — elle revient à l'utilisateur.** Des copies de données personnelles et de la
  clé Brave subsistent hors du poste principal : le lot dans `C:\Users\miche\Downloads\…` (il
  contient `.env.local`), sa copie sur le **drive**, et sur le **laptop** la base, les exports,
  `C:\Users\HP\Documents\_backup_prospection\` et le dossier de comptes rendus. La copie du poste
  principal étant vérifiée, ce ménage peut être fait.
- **Le mail du 19/09/2026 a été envoyé le jour même (09:39)** — correction de la section 13 et du
  prompt de réconciliation, qui le donnaient non envoyé. Le PDF du mail envoyé est dans
  `document/compte_rendu/` (`2026 09 19 - mail MK - RE_ Prospection LinkedIn…pdf`), à côté du brouillon.
- **Engagement daté, dépassé** : le texte envoyé promet le prochain lot **« au plus tard fin
  septembre »** (le brouillon disait « à mon retour », d'où le « aucune date » de la section 13). Ce
  lot doit porter la colonne département (POC-015), et les chiffres du « titre seul » (POC-014) sont
  attendus au rendez-vous de fin septembre ou début octobre. Au 05/10/2026, rien de cela n'est livré.
- **Arbitré le 05/10/2026 avec l'utilisateur** : client **non prévenu** du décalage, sans pression de
  sa part — pas de mail dédié, le décalage se dira dans le message qui fixera le rendez-vous, une
  fois POC-014 mesuré. **Ordre des tickets : POC-014 → POC-015 → POC-008 (repassé P1) → envoi du lot
  → POC-016 (après le rendez-vous) → POC-017.** Motifs dans `Backlog.md`, section POC-008.
- Les tickets à run LinkedIn réel (**POC-016**, **POC-008**, **POC-010**) redeviennent possibles ;
  `browser_profile/` n'a pas bougé.

### Prochain ticket

- **POC-014**, inchangé. Prompt dans `document/prompts_plans/prompt_POC-014.md`.

## 15. POC-014 — Scoring v2 sur le titre, mesuré contre la grille du client (05/10/2026)

- **Le chiffre attendu** : sur les 81 profils annotés, la précision au seuil 60 passe de **40 % à
  43 %**, rappel **100 % inchangé** (65 → 60 retenus, les 26 bons ou excellents conservés). Le gain
  est dans le classement : tranche haute v1 (score 85) 18 profils, 56 % de bons, 3 excellents sur 6 ;
  tranche haute v2 (score ≥ 80) **21 profils, 76 % de bons, 6 excellents sur 6**.
- **La limite du titre** : 28 profils sur 81 à 65 pile (titre générique « Coach professionnel
  certifié Coaching Ways / Level 2 ICF » : 8 bons, 16 mauvais, 4 rien à voir), indépartageables par
  le titre. **POC-016 est indispensable, pas seulement utile.**
- **Évaluateur en lecture seule** `run_poc014_evaluation` : SQLite `mode=ro`, rescoring en mémoire
  d'un ou plusieurs fichiers de règles, matrice score × verdict, précision, rappel, pouvoir
  discriminant par règle ; commentaire hors grille signalé, jamais deviné. Mesure v1 reproduite
  (40 % / 100 %) et committée **avant** toute règle.
- **Règles v2** (`config/scoring_rules.json`, version 2), mesurées une à une : exclusion « life &
  business coach », exclusion `exclusion_en_formation`, bonus `profil_dirigeant` +20, malus
  `autre_pratique` −10, `certification` +15 → +5, `cible_business` +10 → +15 sans `executive`.
  Rattachement à la grille et mesures dans `Backlog.md`, section POC-014.
- **Non retenus** : malus fonction publique (1/3, au taux de base ; le mot figure dans le titre d'un
  bon profil) ; catégorie à 4 niveaux (score seul, décision utilisateur) ; seuil inchangé à 60.
- **Écarts au prompt, validés** : sauvegarde dans `D:\Documents\Dev\_backup_prospection\` (poste
  principal) ; empreinte consignée ici et dans `task_list.md`, `prompt_reconciliation_retour.md` non
  touché (procédure close).
- **Magasin re-scoré** après sauvegarde `profils_avant_POC-014_20261005_173237.db` (et le CSV
  correspondant). Contrôle cellule par cellule : seules `score` (70), `justification` (72) et
  `categorie` (3) ont bougé ; **81 `commentaire_client` identiques** ; schéma et `user_version`
  inchangés. **Empreinte : `47b767d5…` → `7bf1cbb0fa4d015ade51ab9a942e4f41`.**
  `profils_magasin.csv` régénéré par `run_poc003`.
- Fichiers créés : `source/backend/adapters/storage/run_poc014_evaluation.py`,
  `tests/unit/test_scoring_evaluation.py`, `document/prompts_plans/plan_POC-014.md`,
  `document/prompts_plans/prompt_POC-015.md`.
- Fichiers modifiés : `config/scoring_rules.json`, `tests/unit/test_profile_scoring.py`,
  `document/Backlog.md`, `document/claude_code/task_list.md`, `document/claude_code/handoff.md`,
  `CLAUDE.md`. `profile_scoring.py` et `profile_store.py` **non touchés**.
- Tests : **172 passed, 0 failed** (143 avant ; 21 pour l'évaluateur, 8 pour les règles).
- Lancement de l'app **non nécessaire** (pas d'UI) ; le comportement de `run_poc003` et de la
  sélection de `run_poc004` change avec les règles, vérifié par le re-scoring réel.

### Points de vigilance légués

- **La v2 n'est pas validée.** Règles réglées et mesurées sur les mêmes 81 profils, issus d'une
  seule requête ; `profil_dirigeant` repose sur 18 déclenchements. Au prochain lot annoté : lancer
  `run_poc014_evaluation` **avant** toute retouche des règles.
- **`profils_magasin.xlsx` n'est pas régénéré** : il porte encore les scores v1. À refaire par
  `run_poc013` avant tout envoi — POC-015 le fera de toute façon en ajoutant la colonne.
- **Test d'acceptation de POC-003 modifié** : les 2 titres « en formation », validés en bloc le
  08/07/2026 puis jugés mauvais le 11/09/2026, sont passés de « conservés » à « exclus ».
- **Chiffres à porter au rendez-vous client** : 40 % → 43 % au seuil, tranche haute à 76 % avec les
  6 excellents, et le bloc de 28 profils que seul le parcours départage — c'est l'argument pour la
  décision « Expérience » / « Infos » qui leur a été soumise le 19/09.
- **Sélection de l'enrichissement web** : 60 profils au-dessus du seuil au lieu de 65 ; POC-017
  pourra s'appuyer sur la tranche ≥ 80 plutôt que sur le seuil.
- Points antérieurs toujours ouverts : ménage des copies hors poste principal (étape 6 de la
  réconciliation), engagement « fin septembre » dépassé.

### Prochain ticket

- **POC-015** — colonne département dans l'export. Prompt dans
  `document/prompts_plans/prompt_POC-015.md`.

## 16. POC-015 — Colonne département dans l'export (05/10/2026)

- **Livré** : l'export (CSV et classeur) porte une 17ᵉ colonne `departement`, juste après
  `localisation`, au format « 67 - Bas-Rhin ». Elle est **dérivée à l'export, jamais stockée** :
  aucune migration, `profile_store.py` non touché, **magasin non écrit** (empreinte
  `7bf1cbb0fa4d015ade51ab9a942e4f41` avant et après).
- **Dérivation** : fonction pure `deriver_departement` dans `source/backend/core/departement.py`,
  sur deux tables statiques réduites du Code officiel géographique INSEE **2025**
  (`config/departements.csv`, `config/communes_departements.csv`). Téléchargement fait une fois
  pendant le développement, **aucun appel réseau à l'exécution**. Seule la forme « Commune, Région,
  France » est dérivable, et seulement si un seul département de la région porte ce nom de commune.
- **Couverture mesurée sur les 81 profils : 50 rattachés (32 départements), 31 vides** — 20 « X et
  périphérie », 8 pays seuls, 1 région seule, 2 homonymes réels (Floirac en Nouvelle-Aquitaine,
  Vougy en Auvergne-Rhône-Alpes). Prévision du plan retrouvée à l'unité.
- **Boucle de POC-013 tenue.** Un classeur annoté dont le client a aussi retapé la cellule
  département ne modifie que `commentaire_client` et `statut_coordonnees` (test). **L'ancien classeur
  à 16 colonnes est accepté au ré-import et annoncé** par `run_poc006` ; tout autre écart d'en-tête
  reste bloquant, et l'export CSV → xlsx reste strict.
- **Aller-retour dans le vrai Excel** (16.0, par COM) sur une copie : ouverture, **tri sur la
  colonne département**, enregistrement, relecture — **0 cellule divergente sur 81 × 17**. Le tri
  place « 14 - Calvados » en tête et les cellules vides en fin.
- **Régénération** par le nouveau `run_poc015`, en lecture seule (`mode=ro`) : `profils_magasin.csv`
  et `profils_magasin.xlsx` réécrits dans l'ordre de `run_poc003` (score décroissant). Contrôle
  contre le CSV d'avant, apparié sur l'URL : **0 cellule divergente hors la nouvelle colonne**, même
  ordre de lignes. **Le classeur porte désormais les scores v2** — le point de vigilance de la
  section 15 est levé.
- **Sauvegardes** (exports seulement, le magasin n'étant pas écrit) :
  `profils_magasin_avant_POC-015_20261005_175749.csv` et `.xlsx` dans
  `D:\Documents\Dev\_backup_prospection\`.
- **Écarts au prompt, validés au plan** : `tests/unit/test_profile_store.py` modifié (le garde-fou
  `PROFILE_COLUMNS == PROFILE_CSV_FIELDS` devient « égal hors colonnes dérivées ») ;
  `run_poc015.py` créé ; `run_poc006.py` touché de 8 lignes pour annoncer l'ancien format.
- Fichiers créés : `source/backend/core/departement.py`,
  `source/backend/adapters/storage/run_poc015.py`, `config/departements.csv`,
  `config/communes_departements.csv`, `tests/unit/test_departement.py`,
  `document/prompts_plans/plan_POC-015.md`, `document/prompts_plans/prompt_POC-008.md`.
- Fichiers modifiés : `source/backend/adapters/storage/csv_export.py`,
  `source/backend/adapters/storage/xlsx_export.py`, `source/backend/adapters/storage/run_poc006.py`,
  `tests/unit/test_csv_export.py`, `tests/unit/test_xlsx_export.py`,
  `tests/unit/test_profile_store.py`, `document/Backlog.md`, `document/claude_code/task_list.md`,
  `document/claude_code/handoff.md`, `CLAUDE.md`.
- Tests : **214 passed, 0 failed** (172 avant ; 33 pour la dérivation, 3 pour l'export CSV, 6 pour
  l'aller-retour xlsx).
- Lancement de l'app **non nécessaire** (pas d'UI). Des modules existants ont changé de
  comportement — `export_profiles_to_csv`, appelé par `run_poc001` à `run_poc004`, écrit désormais
  17 colonnes — et c'est vérifié par la régénération réelle, pas seulement par les tests.

### Points de vigilance légués

- **Tout CSV ou classeur exporté avant ce ticket est à 16 colonnes.** Au ré-import il passe (et
  c'est annoncé) ; en revanche `run_poc013` **refuse** de convertir un `profils_magasin.csv` périmé.
  En cas de refus : relancer `run_poc015` (ou `run_poc003`) pour régénérer le CSV.
- **`run_poc015` et `run_poc003` écrivent le même CSV.** Le premier ne touche pas au magasin, le
  second réécrit le scoring. Pour seulement régénérer le livrable, préférer `run_poc015`.
- **Une correction du département saisie par le client est ignorée sans message** au ré-import : la
  colonne est dérivée. Si le client s'en sert pour corriger, il faudra le lui dire ou le signaler.
- **Référentiel 2025** : une commune nouvelle ou renommée depuis donne une cellule vide, jamais une
  valeur fausse. La liste des localisations vides imprimée par `run_poc015` est à relire à chaque
  nouveau lot — POC-008 en apportera un, avec d'autres communes.
- **38 % du lot sans département**, surtout des aires urbaines (« Paris et périphérie » : 12). À
  dire au client à l'envoi, pour qu'une cellule vide ne soit pas lue comme un oubli.
- **Le livrable est régénéré, il n'est pas envoyé** : l'ordre retenu place l'envoi après POC-008.
- `document/ARCHITECTURE.md` n'a pas été mis à jour (hors des quatre fichiers de fin de session).
- Points antérieurs toujours ouverts : v2 du scoring non validée hors échantillon, ménage des copies
  hors poste principal, engagement « fin septembre » dépassé.

### Prochain ticket

- **POC-008** — diversification des requêtes par découpage géographique. **Run LinkedIn réel
  requis.** Prompt dans `document/prompts_plans/prompt_POC-008.md`.

## 17. POC-008 — Diversification des requêtes, point d'étape (06/10/2026)

**Ticket en cours, non terminé.** Session interrompue après le run de vérification, avant tout run
de production. Aucun profil n'a encore été collecté.

- Plan validé puis sauvegardé dans `document/prompts_plans/plan_POC-008.md` (commit `858075d`).
  Décisions A à E prises « selon les recommandations » : vocabulaire actuel découpé par région
  (13 régions métropolitaines, sans `AND (France)`), journal à part plutôt qu'une colonne, lot visé
  de 50 profils nouveaux.
- **Volet hors-ligne livré** (commit `8e8b1b8`) :
  - `config/requetes_recherche.json` : requête historique en première entrée, reprise caractère
    pour caractère (test) ; plafond du run `max_profils_par_run` (25).
  - `source/backend/core/requetes_recherche.py` : `charger_requetes` lève `ConfigRequetesInvalide`
    (fichier absent, JSON malformé, liste vide, `id` en double, champ vide, lieu sans identifiant
    numérique, plafond invalide, aucune requête active).
  - `profile_search.py` : `build_search_url(requete, geo_urns)` — sans facette, URL strictement
    inchangée (test) ; `parcourir_requetes`, boucle pure à recherche injectée, qui enrichit les URL
    exclues d'une requête à la suivante et partage le plafond du run.
  - `run_poc001.py` : charge la configuration avant d'ouvrir le navigateur, bilan par requête,
    pause de 8 à 15 s entre deux recherches, écriture du journal.
  - `adapters/storage/journal_collecte.py` : `journal_collecte.csv` (gitignoré), ajout seul, une
    ligne par profil réellement ajouté au magasin (date, URL, identifiant et libellé de requête).
- **Run réel de vérification du 06/10/2026** par `run_poc008_facette.py` (Grand Est, 1 page,
  10 profils, **aucune écriture**), lancé par l'utilisateur dans son terminal :
  - LinkedIn écrit `geoUrn=["101735443"]` pour Grand Est, la forme exacte que produit
    `build_search_url` ; l'URL construite par le code est conservée après navigation.
  - **10 localisations sur 10 en Grand Est** (Strasbourg et périphérie 7, Altkirch, Mulhouse,
    Molsheim). La requête nationale n'en avait ramené que 5 sur 81.
  - Barre de pagination : boutons `data-testid="pagination-indicator-0"` à `-9`, soit **10 pages
    annoncées pour le seul Grand Est**. Sélecteur ajouté à `selectors.py` ; `run_poc001` imprime le
    nombre de pages annoncées par requête. La page n'affiche **aucun total de résultats**.
- Suite du run (commit `6d6d5ed`) : commentaires `[Inférence]` de la facette remplacés par le
  constat, entrée `region_grand_est` ajoutée au fichier de requêtes, **désactivée**.
- Fichiers créés : `config/requetes_recherche.json`, `source/backend/core/requetes_recherche.py`,
  `source/backend/adapters/storage/journal_collecte.py`,
  `source/backend/adapters/scraping/run_poc008_facette.py`, `tests/unit/test_requetes_recherche.py`,
  `tests/unit/test_journal_collecte.py`, `document/prompts_plans/plan_POC-008.md`.
- Fichiers modifiés : `source/backend/adapters/scraping/profile_search.py`,
  `source/backend/adapters/scraping/run_poc001.py`, `source/backend/adapters/scraping/selectors.py`,
  `tests/unit/test_profile_search.py`, `.gitignore`.
- Tests : **268 passed, 0 failed** (214 avant).
- Magasin **non écrit** : 81 profils, 81 commentaires, empreinte
  `7bf1cbb0fa4d015ade51ab9a942e4f41`. Sauvegarde prise :
  `D:\Documents\Dev\_backup_prospection\profils_avant_POC-008_20261006_184213.db`.
- Lancement de l'app **non nécessaire** (pas d'UI). `run_poc001` a changé de comportement et n'a
  **pas encore été relancé en réel** depuis : son premier run réel sera le run de production n° 1.

### Points de vigilance

- **Une région ne passe pas sous le plafond** avec ce vocabulaire : Grand Est annonce déjà 10 pages.
  Le découpage multiplie le gisement accessible, mais on ne verra pas l'épuisement d'une région
  comme la section POC-008 du Backlog l'espérait.
- **Le plafond exact reste non mesuré** : il n'a pas été observé si la barre glisse au-delà de la
  page 10.
- **Écarts au plan** : le journal ne porte pas le numéro de page ; deux champs de requête ajoutés
  (`active`, `max_pages`) ; `run_poc008_facette.py` créé.
- **La session LinkedIn avait expiré** : un script qui demande la connexion manuelle ne peut pas
  être lancé par l'agent (il attend « Entrée » dans la console). Reconnectée le 06/10/2026.
- Les 10 profils lus par le run de vérification ne sont pas en base : ils restent « nouveaux ».
- La requête « executive coach / coach de dirigeants » n'est **pas** ajoutée : option à confirmer.

### Reprise

Deux validations étaient demandées à l'utilisateur et restent **sans réponse** :

1. **Run de production n° 1, Grand Est seul** : activer `region_grand_est`, désactiver
   `france_historique` pour ce run ; 1 requête, 3 pages, 25 profils nouveaux au plus. Écrit le
   magasin et le journal. Vérifier d'abord que l'empreinte du magasin est toujours celle de la
   sauvegarde, sinon en reprendre une.
2. **Identifiants des 12 autres régions** : mode « relevé » à ajouter à `run_poc008_facette.py`
   (l'utilisateur applique le filtre région après région, le script note chaque `geoUrn` sans rien
   enregistrer), ou 12 lancements du script actuel.

Puis : runs de production (au plus 5 requêtes, 3 pages par requête et 50 profils par session),
`run_poc003`, `run_poc015`, comptages par requête, région et tranche de score, contrôle des 81
commentaires contre la sauvegarde, fin de session complète et prompt POC-016.

## 18. POC-008 — Diversification des requêtes, clôture (07/10/2026)

Suite de la section 17 (point d'étape du 06/10/2026). **POC-008 → DONE.**

- **Mode relevé** ajouté à `run_poc008_facette.py` (`--releve`, commit `7860b41`) : l'utilisateur
  applique le filtre « Lieux » région après région, le script note chaque `geoUrn` et la région
  majoritaire lue sur les cartes, sans rien enregistrer. **12 identifiants relevés**, chacun
  confirmé par les cartes (de 5/9 à 10/10).
- **Les 13 régions métropolitaines sont dans `config/requetes_recherche.json`**, étiquetées
  `provisoire`, **désactivées** ; la requête historique est la seule active par défaut.
- **Champ `max_profils` par requête** ajouté (commit `e8d5671`) : sans lui la première requête d'un
  run consomme seule tout le plafond du run — constaté au run n° 1.
- **Run de production n° 1** (Grand Est seul, 3 pages, plafond 25) : **25 nouveaux en 3 pages**.
  18 des 25 sont à Strasbourg ou dans sa périphérie.
- **Run de production n° 2** (Auvergne-Rhône-Alpes, Bretagne, Hauts-de-France, Île-de-France,
  Occitanie ; 5 profils et 2 pages au plus chacune) : **5 nouveaux par région, en 1 page chacune**.
- **10 pages annoncées dans chacune des 6 régions interrogées.**
- **Magasin : 81 → 131 profils.** Journal `journal_collecte.csv` : 50 lignes, mêmes URL que les 50
  nouveaux, chacune rattachée à sa requête.
- **Scoring** par `run_poc003`, règles v2 inchangées (`config/scoring_rules.json` non modifié),
  puis `run_poc015` : `profils_magasin.csv` et `.xlsx` à 131 lignes et 17 colonnes.

| Requête | Nouveaux | 80 et plus | 60 à 79 | 1 à 59 | Exclus |
|---|---|---|---|---|---|
| Grand Est | 25 | 5 | 15 | 4 | 1 |
| Auvergne-Rhône-Alpes | 5 | 2 | 3 | 0 | 0 |
| Bretagne | 5 | 0 | 3 | 1 | 1 |
| Hauts-de-France | 5 | 0 | 5 | 0 | 0 |
| Île-de-France | 5 | 0 | 4 | 1 | 0 |
| Occitanie | 5 | 0 | 4 | 1 | 0 |
| **Total** | **50** | **7** | **34** | **7** | **2** |

  Chaque requête étant une région, le décompte par requête est aussi le décompte par région.
  **41 profils sur 50 au seuil 60 ou plus.** Département renseigné pour 36 des 50.
- **Contrôle contre la sauvegarde d'avant run** (`profils_avant_POC-008_20261006_184213.db`),
  après chaque run puis après le scoring : 0 profil disparu, **0 cellule divergente sur les 81
  profils d'avant**, **81 `commentaire_client` identiques**.
- Sauvegardes dans `D:\Documents\Dev\_backup_prospection\` : `profils_avant_POC-008_…184213.db`,
  `profils_apres_POC-008_run1_20261007_090606.db`, `profils_apres_POC-008_run2_20261007_092251.db`,
  `profils_apres_POC-008_score_20261007_092330.db`, et le journal après chaque run.
- Empreinte finale du magasin : `8b1498e84e30c87b2964a84471a1fa38`.
- Fichiers modifiés depuis la section 17 : `config/requetes_recherche.json`,
  `source/backend/core/requetes_recherche.py`, `source/backend/adapters/scraping/profile_search.py`,
  `source/backend/adapters/scraping/run_poc008_facette.py`, `tests/unit/test_profile_search.py`,
  `tests/unit/test_requetes_recherche.py`, les quatre fichiers de fin de session ; créé :
  `document/prompts_plans/prompt_POC-016.md`.
- Tests : **277 passed, 0 failed** (214 avant POC-008).
- Lancement de l'app **non nécessaire** (pas d'UI). `run_poc001` a changé de comportement et a été
  vérifié par deux runs réels.

### Points de vigilance légués

- **Les runs LinkedIn réels sont lancés par l'utilisateur dans son terminal** (décision du
  07/10/2026). `ensure_logged_in` a redemandé la connexion à chacun des quatre lancements ;
  [Inférence] soit la session ne persiste pas d'un lancement à l'autre, soit le test de l'URL
  arrive avant la redirection vers `/feed/`. Non instruit, `browser_session.py` non touché.
- **Le lot n'apporte pas la variété attendue pour éprouver le scoring v2** : même vocabulaire,
  donc mêmes titres — **29 des 50 nouveaux sont à 60 ou 65 pile**. Le découpage régional règle le
  volume, pas l'homogénéité ; cela renforce POC-016.
- **Une région ne passe pas sous le plafond** : 10 pages annoncées partout. On prend la tête de
  liste de LinkedIn (Strasbourg pour Grand Est), pas un échantillon de la région. Le plafond exact
  et le glissement de la barre au-delà de la page 10 ne sont toujours pas mesurés.
- **7 régions n'ont pas été interrogées** (Bourgogne-Franche-Comté, Centre-Val de Loire, Corse,
  Normandie, Nouvelle-Aquitaine, Pays de la Loire, Provence-Alpes-Côte d'Azur) : leurs requêtes
  sont prêtes, désactivées. Le lot est très inégal : 25 en Grand Est, 5 dans cinq autres régions.
- **Le journal vit hors du magasin** : le sauvegarder avec lui. Il ne porte pas le numéro de page.
- **2 nouveaux profils exclus par `exclusion_non_coach`** (titres sans le mot « coach ») ; aucun
  n'est un profil outdoor, le cas redouté par le prompt ne s'est pas présenté.
- **Localisations sans département à relire** (liste imprimée par `run_poc015`) : nouveau cas
  d'homonymie « Bailleul, Hauts-de-France », et toujours les aires urbaines.
- Requête « dirigeants » et vocabulaire outdoor : **non lancés**, brainstorming client toujours
  non reçu.
- **Le classeur est régénéré, il n'est pas envoyé.** Engagement « fin septembre » dépassé.
- `document/ARCHITECTURE.md` n'a pas été mis à jour.

### Prochain ticket

- **Envoi du lot au client** (hors ticket), puis **POC-016** après le rendez-vous client. Prompt
  dans `document/prompts_plans/prompt_POC-016.md`.

## 19. Retour client du 22/10/2026 — import et mesure hors échantillon (29/10/2026)

**Session de suivi, pas de ticket.** Aucun fichier de `source/`, `config/` ou `tests/` modifié.

- **Retour d'Henri-Pierre du 22/10/2026** (`document/compte_rendu/2026 10 22 - échange mail - …pdf`) :
  les 50 nouveaux profils annotés ; constat « coach certifié mais ne pratique pas », détecté en
  lisant « Expérience », annoté « mauvais profil, multi fonction » ; un titre qui empile plusieurs
  fonctions est mauvais signe ; **mots-clés de recherche fournis** ; call proposé.
- **Classeur contrôlé avant import** : 131 lignes, 17 colonnes, seules 50 cellules de
  `commentaire_client` modifiées, 50 verdicts sur 50 reconnus par `parser_verdict`.
- **Import par `run_poc006`** après sauvegarde
  `profils_avant_reimport_2026_10_22_20261029_104503.db` : **50 commentaires ajoutés, 81
  inchangés, 0 écrasé** ; contrôle contre la sauvegarde : 50 cellules modifiées, toutes dans
  `commentaire_client`. Les 18 statuts de coordonnées listés par le rapport sont des valeurs déjà
  en base (0 cellule `statut_coordonnees` modifiée). Empreinte : `8b1498e8…` →
  `189e64e0f6c1aa234851422686103ff5`. Trace de conversion :
  `document/compte_rendu/profils_magasin_2026_10_22.reimport.csv` (gitignoré).
- **Mesure hors échantillon des règles v2** (en mémoire, notes du 07/10 contre verdicts du 22/10) :

| | 81 de réglage | 50 nouveaux |
|---|---|---|
| Taux de base (bons + excellents) | 32 % | 38 % |
| Rappel au seuil 60 | 100 % (26/26) | **100 % (19/19)** |
| Précision au seuil 60 | 43 % | 46 % |
| Tranche 80 et plus | 21 profils, 76 % de bons, 6/6 excellents | **7 profils, 29 % de bons, 0/3 excellent** |

  **Le seuil tient, le classement ne tient pas.** `profil_dirigeant` : 12/18 positifs au réglage,
  **1/6** hors échantillon. Le « multi-fonction » n'est pas lisible dans le titre (détection
  simple : 14/16 « multi fonction » mais aussi 33/45 positifs signalés).
- **Call client fixé au 05/11/2026, après-midi.**
- `document/prompts_plans/prompt_POC-016.md` mis à jour : session préparatoire avant le call,
  nouveaux faits, aucune migration ni règle modifiée avant la décision.
- Tests : **277 passed** — inchangé.
- Lancement de l'app **non nécessaire**.

### Points de vigilance

- **Règles v2 non modifiées malgré la mesure** : le sort de `profil_dirigeant` se tranche dans le
  plan de POC-016.
- Les mots-clés du client ne sont **pas encore** dans `config/requetes_recherche.json` : à ajouter
  pour le prochain lot, après le call.
- Le client n'a pas répondu à la question sur les contacts déjà pris.

### Prochain ticket

- **POC-016**, en session préparatoire avant le call du 05/11 (diagnostic et plan avec options) ;
  implémentation après la décision du client. Prompt dans `document/prompts_plans/prompt_POC-016.md`.

## 20. POC-016 — Séance préparatoire, relevé de DOM et mesure (29-31/10/2026)

**Ticket non terminé**, en attente de la décision du client au call du **05/11/2026 après-midi**
(confirmé). Reprise : `document/prompts_plans/prompt_POC-016-reprise.md`.

- **Fait et committé** : `run_poc002` restreint au seuil (`selectionner_reliquat`) ; signaux de parcours
  (`core/parcours.py`, placement confirmé par l'utilisateur) ; lecture des rubriques ; mode `--releve`
  sans écriture en base ; sélecteurs vérifiés sur DOM réel ; arrêt du relevé sur page de blocage.
- **Relevé du 30/10** : 7 visites sur 5 profils annotés, postes comparés à la main. Signal le plus net :
  pas de poste de coach en cours. Illustration sur des profils choisis, lecture ajustée en les
  regardant : **pas une preuve**.
- **Incident du 30/10** (heures locales) : page Cloudflare sur la page d'accueil, avant toute visite,
  signalée à 10:10 ; `CONNECTE` à 10:23 ; première modification de code du jour à 10:27 ;
  `browser_session.py` inchangé depuis le 03/07. **Le code est écarté.** Clé Wi-Fi changée avant le
  lancement et conservée, donc présente au blocage comme au retour de l'accès. Ray ID non noté.
  **Cause inconnue.** Pas de contournement : si le blocage revient, arrêt et décision du client.
- **Mesure du 31/10**, recalculée en lecture seule, règles v2 : chiffres de la section 19 confirmés.
  `profil_dirigeant` neutralisé en mémoire : excellents à 80 ou plus de 6/6 à 2/6 sur les 81, 0/3
  inchangé sur les 50. Note pour le call, privée, à partager par l'utilisateur :
  https://claude.ai/artifact/EJA5ZEqaYND76Z95aHpdYz
- **Mail au client rédigé, non envoyé** (`document/compte_rendu/2026 10 30 - brouillon mail…`, hors
  suivi Git). Il propose de lire les 131 profils et de construire la note avec « Expérience ».
- **Correction** : 16 « multi fonction » sur le lot du 07/10, et non 13 (`Backlog.md`,
  `prompt_POC-016.md`).
- **Fichiers modifiés** : `core/parcours.py`, `run_poc002.py`, `profile_email.py`, `selectors.py`, leurs
  tests, `plan_POC-016.md`, `prompt_POC-016.md`, `prompt_POC-016-reprise.md`, `Backlog.md`, `task_list.md`,
  `CLAUDE.md`.
- **État vérifié** : tests **306 passed** (277 au départ) ; magasin inchangé (131 profils, 131
  commentaires, `user_version` 2, empreinte `189e64e0f6c1aa234851422686103ff5`) ; `config/` inchangé.
- Lancement de l'app **non nécessaire** : `source/main.py` n'existe pas encore. **Aucun run réel à
  lancer** avant la décision du client.

### Points de vigilance

- **Non commencé** : capture en production, migration v3, évaluateur étendu, mesure de l'apport. Le
  scoring reste fondé sur le seul titre.
- **La proposition du mail change le périmètre** si elle est acceptée : 131 visites et non 97, dont 30
  sous le seuil, tous jugés mauvais ou « rien à voir ». Option plus prudente : 101 au seuil.
- **Engagements nouveaux du mail** à respecter dans le code : texte brut absent des fichiers envoyés,
  supprimé au plus tard 3 mois après la lecture. Aucune analyse juridique dans le projet.
- Limites connues : intitulés des postes groupés mal lus ; « Afficher les N expériences » jamais observé.
- Points antérieurs toujours ouverts : mots-clés du client à ajouter pour le prochain lot, question sur
  les contacts déjà pris sans réponse.

### Prochain ticket

- **POC-016**, reprise après le call du 05/11. POC-017 ensuite.

---

## 21. POC-016 — Accord du client, call du 05/11 et plan actualisé (05/11/2026)

**Ticket non terminé.** Le client accepte le ticket ; session de documentation seulement, aucun code
touché. Reprise : `document/prompts_plans/prompt_POC-016-reprise.md` (réécrit pour l'implémentation).

- **Mail du 31/10 parti**, dans une version plus courte que le brouillon : la durée « au plus tard
  3 mois » n'y figure pas. **Réponse de Christophe du 03/11** (`document/compte_rendu/2026 11 04 - mail
  Christophe…pdf`) : accord sur « POUR CONTINUER », grille mise à jour, Patrick Sisco mauvais à cause
  du statut de fonctionnaire.
- **Call du 05/11**, préparé avec une note pour Geremy (`2026 11 05 - preparation call Geremy…txt`) ;
  compte rendu Geremy : `2026_11_05_-_CR_Call_d_un_pas_decide_2026-11-05.pdf`. Définitions de la grille
  précisées ; Edouard Pierre : erreur d'annotation reconnue par le client (« bon ») ; Cécile Belot :
  direction associative, reste bonne ; demande de variables intermédiaires dans l'Excel.
- **Décisions de l'utilisateur du 05/11** (D1 à D8 de `plan_POC-016.md`) : 131 profils, lot 1 d'abord ;
  plus de fenêtre « Coordonnées » ; migration v3 texte + date ; indicateurs et verdict estimé calculés,
  figés à la suppression du texte ; reprise après blocage décidée entre l'utilisateur et l'agent ;
  2 lancements par jour au plus ; annotations non reclassées, verdict estimé en colonne distincte ;
  Excel dans un ticket à part (**POC-018**, créé).
- **Brouillon du mail de confirmation** au client (`2026 11 05 - brouillon mail Michel - suite du
  call…txt`, hors suivi Git), **non envoyé** : durée de conservation (30 jours après la présentation
  de la note), correction d'Edouard Pierre, annotations non reclassées.
- **Fichiers modifiés** : `plan_POC-016.md`, `Backlog.md` (POC-016, POC-018), `task_list.md`,
  `handoff.md`, `CLAUDE.md`, `prompt_POC-016-reprise.md`. Commits `fd386aa` et celui de clôture.
- **État vérifié** : tests **306 passed** ; magasin inchangé (131 profils, 131 commentaires,
  `user_version` 2, empreinte `189e64e0f6c1aa234851422686103ff5`).
- Lancement de l'app **non nécessaire** : documentation seulement. **Aucun run réel à lancer** avant
  la migration v3.

### Points de vigilance

- **Rythme** : le call du 04/09 jugeait jouables 25 à 30 profils par semaine ; 131 lectures en quelques
  jours en sont 4 à 5 fois plus, juste après le blocage du 30/10. Volume à rediscuter.
- **Durée de conservation non confirmée par écrit.** Ne bloque pas le stockage, accepté le 03/11 ; elle
  fixe la date de suppression. Le mail de confirmation partira **après le ticket** (décision de
  l'utilisateur du 05/11) : à réécrire alors au passé, avec le résultat de la mesure.
- **Associatif et fonction publique par nom d'employeur** : listes à proposer à l'utilisateur, faux
  positifs à compter sur le lot 1 (un EHPAD seul ne suffit pas).
- **`commentaire_client` jamais modifié** : la correction d'Edouard Pierre revient par le fichier du
  client.

### Prochain ticket

- **POC-016**, étape 6 : migration v3, écrite et testée sur base temporaire, puis appliquée après
  sauvegarde datée et accord de l'utilisateur. POC-018 et POC-017 ensuite.

## 22. POC-016 — Étape 6, migration v3 (09/11/2026)

**Ticket non terminé.** Étape 6 faite ; reprise à l'étape 7 :
`document/prompts_plans/prompt_POC-016-etape7.md`.

- Plan détaillé de l'étape 6 validé et ajouté à `plan_POC-016.md` (commit `9b25340`).
- **Code** (`profile_store.py`, commit `d7e3f11`) : `SCHEMA_VERSION = 3` ; `texte_experience`,
  `texte_infos`, `date_lecture_parcours`, `TEXT NOT NULL DEFAULT ''`, dans le schéma et
  `_MIGRATIONS[3]` ; `migrer_schema` inchangée. [Code] Les colonnes sont dans une liste distincte,
  `PARCOURS_COLUMNS`, **hors `PROFILE_COLUMNS`** (qui alimente le CSV et le xlsx) et hors
  `_CHAMPS_COMPLETABLES` : le texte ne peut pas partir chez le client ni être écrit par une collecte.
- **Tests** : 6 ajoutés (v2 → v3 exact, colonnes v2 intactes, idempotence, migration partielle à la
  main, absence des exports et de `lister_profils`, collecte sans écriture du texte) ; le test v1
  attend désormais 6 colonnes. **312 passed, 0 failed** (306 avant).
- **Sauvegarde** dans `D:\Documents\Dev\_backup_prospection\` :
  `profils_v2_avant_migration_v3_2026-11-09.db` (MD5 `189e64e0f6c1aa234851422686103ff5`) et
  `journal_collecte_avant_migration_v3_2026-11-09.csv` (MD5 `d3bf1938fafdc22ac82f7a6e6b0c969d`),
  identiques aux originaux.
- **Migration appliquée avec l'accord de l'utilisateur**, par `ouvrir_magasin` en commande ponctuelle.
  Contrôle ligne à ligne contre la sauvegarde (lecture seule) : 131 URL, **2096 valeurs v2, 0 écart**,
  **131 `commentaire_client` identiques**, colonnes v3 vides, `user_version` 3, `integrity_check` ok.
  Nouvelle empreinte : `54179a0bd97e5f269b31e44fb5c79b1d`. `journal_collecte.csv` inchangé.
- Fichiers modifiés : `profile_store.py`, `test_profile_store.py`, `plan_POC-016.md`, `Backlog.md`,
  `task_list.md`, `handoff.md`, `CLAUDE.md` ; créé : `prompt_POC-016-etape7.md`.
- Lancement de l'app **non nécessaire** (pas d'UI) ; aucun run réel lancé.

### Points de vigilance

- **`ouvrir_magasin` migre à l'ouverture** : sans objet désormais pour la vraie base, mais toute
  copie v2 (sauvegardes) ouverte par un script serait migrée. Les ouvrir en `mode=ro`.
- **Sauvegardes à venir** : celles de l'étape 7 contiendront le texte brut ; la suppression de
  l'étape 11 devra les couvrir.
- `lire_profils_lecture_seule` fait `SELECT *` : il renvoie maintenant le texte, ce que l'évaluateur
  de l'étape 9 voudra ; à ne pas réutiliser pour un export.

### Prochain ticket

- **POC-016**, étape 7 : écriture du texte et de la date (`enregistrer_lecture_parcours`), sélection
  « non lus, non opposés, lot 1 d'abord », `run_poc002` sans fenêtre « Coordonnées », arrêt sur
  page de blocage ; puis premier run réel de 5 profils, lancé par l'utilisateur.

## 23. POC-016 — Étape 7, lecture du parcours et premier run (09/11/2026)

**Ticket non terminé.** Étape 7 en cours : code fait, run 1 passé. Reprise :
`document/prompts_plans/prompt_POC-016-etape7-suite.md`.

- Plan détaillé validé, ajouté à `plan_POC-016.md` (commit `35d25cb`).
- **Code** (commit `0ef1287`) :
  - `profile_store.py` : `profils_a_lire` (non opposés, `date_lecture_parcours` vide,
    `ORDER BY date_collecte, nom` → lot 1 d'abord, sans seuil) ; `enregistrer_lecture_parcours`
    (un profil, un commit ; seules les 3 colonnes v3 ; date posée même sur vide ; refuse
    `deja_lu`, `oppose`, `inconnu` ; URL normalisée).
  - `run_poc002.py` : mode normal = lecture. Boucle testable `lire_lot(lot, lire_profil, ecrire)` ;
    blocage → arrêt immédiat ; page non chargée → non marquée ; **2 profils vides consécutifs →
    arrêt** (`MAX_VIDES_CONSECUTIFS`). Plus de fenêtre « Coordonnées » ; export CSV de fin de run
    retiré ; bilan en longueurs, jamais le texte. `selectionner_reliquat` gardé sans appelant ;
    `--releve` inchangé. `profile_email.py` non modifié.
- **Tests** : +17 (10 magasin, 7 boucle). **329 passed, 0 failed** (312 avant).
- **Sauvegarde avant run 1** (`D:\Documents\Dev\_backup_prospection\`) :
  `profils_avant_lecture_run1_2026-11-09.db` (MD5 `54179a0b…1d`) et
  `journal_collecte_avant_lecture_run1_2026-11-09.csv` (MD5 `d3bf1938…6d`), identiques aux originaux.
- **1er lancement** : page Cloudflare « Sorry, you have been blocked » **sur l'accueil, avant toute
  visite** (2e fois après le 30/10). Magasin vérifié intact. Ray ID non noté. **Relance le même jour
  par décision de l'utilisateur** (contre la recommandation d'attendre) : passée sans blocage.
- **Run 1** (5 profils du lot 1, collecte 07-03) : 5 lus, 0 vide, 0 échec. Alain MASSON
  1916/2037 car., Anne-Laure F 164/0, Arnaud Helard 1882/1326, Carole FLEURY 1173/586, Christian
  Boucheny 1945/2200. Extraits relus : texte conforme aux rubriques (Anne-Laure F : « Education
  nationale · Fonctionnaire » bien capté). Accents illisibles **à l'affichage console seulement**
  (cp1252), stockage UTF-8.
- **Contrôle** (lecture seule, contre la sauvegarde) : 131 URL, 0 écart hors colonnes du parcours,
  **131 `commentaire_client` identiques**, 5 profils lus datés, `user_version` 3, `integrity_check`
  ok. Empreinte : `0c7d96bbcd130f9c01d83d33b81b504c`. `journal_collecte.csv` inchangé.
- Lancements du 09/11 : **3** (le bloqué compte ; le 3e, run 2, au-delà de D6 par décision de l'utilisateur).
- Fichiers modifiés : `profile_store.py`, `run_poc002.py`, `test_profile_store.py`,
  `test_run_poc002.py`, `plan_POC-016.md`, `Backlog.md`, `task_list.md`, `handoff.md`, `CLAUDE.md` ;
  créé : `prompt_POC-016-etape7-suite.md`.
- Lancement de l'app **non nécessaire** (pas d'UI) ; `run_poc002` modifié et déjà exercé en réel.

### Points de vigilance

- **Deux blocages Cloudflare à l'accueil** (30/10, 09/11), tous deux avant toute visite : [Inférence]
  réputation IP ou empreinte du navigateur automatisé plutôt que volume. Au prochain : noter le Ray
  ID et l'heure, tester l'accès depuis le Chrome habituel, **ne pas relancer** dans la foulée.
- **Sauvegardes contenant du texte brut** (à couvrir par la suppression de l'étape 11) :
  `profils_avant_lecture_run2_2026-11-09.db`.
- Script de contrôle : à recréer depuis la procédure (comparaison ligne à ligne en `mode=ro`).
- **Aperçu des signaux sur les 5 profils lus** (en mémoire, `deriver_signaux`, rien écrit ; grille
  appliquée à la main, [Inférence]) : 4 sur 5 dans le sens du client. Christian Boucheny (bon),
  Carole FLEURY (mauvais) et Arnaud Helard (rien à voir), tous trois à 65 sur le même titre, sont
  départagés par le parcours. **Indication, pas une mesure.** Trois défauts du lecteur de postes
  (`lire_postes`, `core/parcours.py`) **à corriger à l'étape 8** :
  1. **poste sans dates ignoré** : Anne-Laure F, « Enseignante, Education nationale · Fonctionnaire »
     sans dates, est perdu → lue « bon » au lieu de « mauvais » (fonction publique, activité en
     parallèle). Garder le poste ; repérer « Fonctionnaire » dans tout le texte ;
  2. **postes regroupés sous un employeur** mal découpés (Christian Boucheny, EDF) : « 16 ans 11 mois »,
     « … plus », « Project Management » pris pour des intitulés ;
  3. « **Chef d'entreprise** » non reconnu comme direction (sans effet pour Alain MASSON, « Fondateur »
     l'étant).

### Run 2, palier 10 (09/11/2026, même session)

- `MAX_PROFILES = 10` (commit `70c1d12`), 329 passed. Sauvegarde avant run :
  `profils_avant_lecture_run2_2026-11-09.db` (MD5 `0c7d96bb…4c`, **1re sauvegarde contenant du texte
  brut** : 5 profils) et `journal_collecte_avant_lecture_run2_2026-11-09.csv` (`d3bf1938…6d`).
- **3e lancement du jour, au-delà de D6 (2/jour), par décision de l'utilisateur** contre la
  recommandation d'attendre le 10/11. Pas de blocage.
- 10 lus (lot 1, collecte 07-03), 0 vide, 0 échec. Contrôle contre la sauvegarde : 131 URL, 0 écart
  hors parcours, **131 `commentaire_client` identiques**, les 5 déjà lus inchangés, 10 nouveaux datés,
  `integrity_check` ok. Empreinte : `46644c96b91abcc0cd7099645f3afe63`. **Lus : 15/131.**
- Textes : tous commencent par « Expérience » ; les mots « Compétences » relevés sont les lignes de
  compétences propres à chaque poste, pas un débordement sur d'autres rubriques. Cécile Pollin
  (11 105 car.) et Elsa Dogliotti finissent par « Tout afficher » : **liste de postes tronquée**
  par LinkedIn, à traiter à l'étape 8 (`total_annonce`), la page de détail n'étant pas visitée.

### Run 3, palier 30 (09/11/2026, nouvelle session)

- Décision de l'utilisateur : `MAX_PROFILES = 30`, pause de 15 à 45 s entre deux profils (commit
  `bc45786`). **330 passed**.
- Sauvegarde avant run : `profils_avant_lecture_run3_2026-11-09.db` (MD5 `46644c96…63`, texte brut
  de 15 profils) et `journal_collecte_avant_lecture_run3_2026-11-09.csv` (`d3bf1938…6d`), MD5
  identiques au magasin juste avant le run.
- **4e lancement du jour, au-delà de D6, par décision de l'utilisateur.** Pas de blocage.
- 30 lus (lot 1 : 10 du 03/07, 6 du 07/07, 14 du 26/08), **1 vide**, 0 échec ; garde-fou non
  déclenché (un seul vide).
- Contrôle (`mode=ro`, script recréé dans le scratchpad) : 131 URL, 0 écart hors parcours, **131
  `commentaire_client` identiques**, les 15 déjà lus inchangés, 30 nouveaux datés au 09/11, aucun
  texte sans date, `user_version` 3, `integrity_check` ok, journal inchangé. Empreinte :
  `f88b86a3b0735026c4b19b01bf6f9f41`. **Lus : 45/131 (51/81 du lot 1).**
- Constats :
  - **Charlotte Levêque** : 0/0 car., datée donc **plus reprise** par `profils_a_lire`. Cause
    inconnue [Inférence] ; pas l'emoji de l'URL (Angélique LAUMOND en a un et est passée).
    Relecture ciblée (effacer la date = écriture du magasin, plan requis) ou vide réel : étape 8.
  - **« Tout afficher » en fin d'Expérience pour 10 sur 30** (12/45 en tout) : liste tronquée,
    fréquente, à traiter à l'étape 8.
  - Infos vide : Samir Mourid, Séverine GRAVOT, Alex Ashofteh, Christine Fabayre (rubrique
    facultative [Inférence]). Tous les textes non vides commencent par « Expérience ».
- **Sauvegardes contenant du texte brut** (étape 11) : `profils_avant_lecture_run2_2026-11-09.db`
  (5 profils), `profils_avant_lecture_run3_2026-11-09.db` (15 profils).
- Fichiers modifiés : `Backlog.md`, `plan_POC-016.md`, `task_list.md`, `handoff.md`, `CLAUDE.md`,
  `prompt_POC-016-etape7-suite.md`. Aucun code modifié dans cette session.
- Lancement de l'app **non nécessaire** (pas d'UI, aucun code modifié).

### Run 4, palier 30 (09/11/2026, nouvelle session)

- État vérifié avant : 330 passed, empreinte `f88b86a3…41`, journal `d3bf1938…6d`. **Correction** :
  il restait **36** profils au lot 1, pas 30 (45/81 lus, et non 51/81 comme noté au run 3).
- **Lancé par l'utilisateur sans la sauvegarde d'avant run** (proposée, pas encore prise), et
  **5e lancement du 09/11**, au-delà de D6, contre la recommandation d'attendre le 10/11. Pas de blocage.
- 30 lus (lot 1, collecte 26/08), 0 vide, 0 échec.
- Contrôle (`mode=ro`, contre `profils_avant_lecture_run3_2026-11-09.db`, la plus récente) :
  131 URL, 0 écart hors parcours, **131 `commentaire_client` identiques**, les 15 lus avant le run 3
  inchangés, les 30 du lot datés au 09/11 avec les longueurs de la sortie, aucun texte sans date,
  `user_version` 3, `integrity_check` ok, journal inchangé. **Limite** : le texte des 30 lus au
  run 3 n'a pas de référence (aucune sauvegarde entre run 3 et run 4) ; une réécriture est refusée
  par le code (`deja_lu`) [Code]. Empreinte : `261d3570fcb770ba0f5936a27f22a012`.
  **Lus : 75/131 (75/81 du lot 1).**
- Sauvegarde **après** run (base de contrôle du run 5) : `profils_apres_lecture_run4_2026-11-09.db`
  et `journal_collecte_apres_lecture_run4_2026-11-09.csv`, MD5 identiques aux originaux.
- Constats :
  - **« Tout afficher » : 17/30 sur ce run, 35/75 au total.** Recomptage (fin du texte
    d'Expérience) : les relevés précédents étaient sous-estimés (8/15 dès les runs 1-2, 18/45 avant
    ce run, contre 2 et 12 notés). Liste tronquée pour près d'un profil sur deux : étape 8.
  - Infos vide : Justine Fontaine, MARTINE DELBARRE, Gabriel De Almeida, Renaud PORCHER, Patricia
    Sartoretti, Raphaëlle Hennebelle, Nathalie RINGENBACH ✨, Sophie Volatier.
  - **Gabriel De Almeida : 108 car. d'Expérience**, quasi vide ; à regarder avec Charlotte Levêque.
  - Tous les textes non vides commencent par « Expérience ».
- **Sauvegardes contenant du texte brut** (étape 11) : `profils_avant_lecture_run2_2026-11-09.db`
  (5), `profils_avant_lecture_run3_2026-11-09.db` (15), `profils_apres_lecture_run4_2026-11-09.db` (75).
- Scripts de contrôle dans le scratchpad de session (non versionnés) : à recréer.
- Fichiers modifiés : `Backlog.md`, `task_list.md`, `handoff.md`, `CLAUDE.md`,
  `prompt_POC-016-etape7-suite.md`. Aucun code modifié.
- Lancement de l'app **non nécessaire** (pas d'UI, aucun code modifié).

### Run 5, palier 30 (10/11/2026, nouvelle session)

- État vérifié avant : `master` propre, 330 passed, empreinte `261d3570…12` (= sauvegarde après
  run 4), journal `d3bf1938…6d`.
- Sauvegarde **avant** run : `profils_avant_lecture_run5_2026-11-10.db` (MD5 `261d3570…12`, texte
  brut de 75 profils) et `journal_collecte_avant_lecture_run5_2026-11-10.csv` (`d3bf1938…6d`), MD5
  identiques aux originaux.
- **1er lancement du 10/11**, dans la limite de D6. Pas de blocage.
- 30 lus : les 6 derniers du lot 1 (26/08) et les 24 premiers du lot 2 (07/10), **1 vide**
  (Aleth Merquiol, 0/0), 0 échec ; garde-fou non déclenché.
- Contrôle (`mode=ro`, contre la sauvegarde du jour, script recréé dans le scratchpad) : 131 URL,
  0 écart hors parcours, **131 `commentaire_client` identiques**, les **75 déjà lus inchangés, texte
  compris**, 30 nouveaux datés au 10/11, ensemble et longueurs identiques à la sortie, aucun texte
  sans date, `user_version` 3, `integrity_check` ok, journal inchangé. Empreinte :
  `57fa73ee26fa1c5fd1b00deed69bb278`. **Lus : 105/131 (81/81 du lot 1, 24/50 du lot 2).**
- Constats :
  - **Aleth Merquiol** vide des deux rubriques, datée donc plus reprise : à traiter avec Charlotte
    Levêque à l'étape 8. Les 2 vides ne sont pas consécutifs.
  - « Tout afficher » en fin d'Expérience : **14/30 sur ce run, 49/105 au total**.
  - Infos vide : Valérie-Anne LECCIA, Cécile BELOT, Delphine TIBAUDO, Johanna Pereira, Didier RAAS,
    Alexandra Lechner, André Pons (et Aleth Merquiol).
  - Expériences courtes mais réelles : André Pons (405), Aparté Cent Trente et Un (427, coach
    indépendant « Aparté 131 », donc un vrai profil malgré son nom), Alexandra Lechner (673,
    formatrice IRA de Lille et CNFPT : signal fonction publique).
  - Tous les textes non vides commencent par « Expérience ».
- **Sauvegardes contenant du texte brut** (étape 11) : `profils_avant_lecture_run2_2026-11-09.db`
  (5), `profils_avant_lecture_run3_2026-11-09.db` (15), `profils_apres_lecture_run4_2026-11-09.db`
  (75), `profils_avant_lecture_run5_2026-11-10.db` (75).
- Fichiers modifiés : `Backlog.md`, `task_list.md`, `handoff.md`, `CLAUDE.md`,
  `prompt_POC-016-etape7-suite.md`. Aucun code modifié.
- Lancement de l'app **non nécessaire** (pas d'UI, aucun code modifié).

### Run 6, palier 30, fin de l'étape 7 (10/11/2026, nouvelle session)

- État vérifié avant : `master` propre, 330 passed, empreinte `57fa73ee…78`, journal `d3bf1938…6d`.
- Sauvegarde **avant** run : `profils_avant_lecture_run6_2026-11-10.db` (MD5 `57fa73ee…78`, texte
  brut de 105 profils) et `journal_collecte_avant_lecture_run6_2026-11-10.csv` (`d3bf1938…6d`), MD5
  identiques aux originaux.
- **2e lancement du 10/11**, dans la limite de D6. Pas de blocage.
- 26 lus (les 26 derniers du lot 2, 07/10), **1 vide** (Michael HALO, 0/0), 0 échec ; garde-fou non
  déclenché.
- Contrôle (`mode=ro`, contre la sauvegarde du jour) : colonnes identiques, 131 URL, 0 écart hors
  parcours, **131 `commentaire_client` identiques**, les **105 déjà lus inchangés, texte compris**,
  26 nouveaux datés au 10/11, ensemble et longueurs identiques à la sortie, aucun texte sans date,
  `user_version` 3, `integrity_check` ok, journal inchangé, **`profils_a_lire` → 0**. Empreinte :
  `7dbf676c090080275011b0870900b03b`. **Lus : 131/131.**
- Constats du run : « Tout afficher » 5/26 ; Infos vide pour 9 (dont Michael HALO) ; Expériences
  courtes mais réelles (un ou deux postes relus) : Tatiana Lienhard (166), Killian ETHEVE (172,
  McDonald's, responsable de centre de profit : pas coach), Mathieu Destrez Coaching (190, 1er poste
  **sans dates** : défaut 1 du lecteur de postes), Vincent Fruscione (199, bénévolat en parallèle),
  Magali LAFAYE (243, monitrice éducatrice en IME : pas coach). Tous les textes non vides
  commencent par « Expérience ».

### Bilan de l'étape 7 (131 profils)

- 6 runs (5, 10, 30, 30, 30, 26), **131 lus, 0 échec, 0 blocage pendant un run** (1 blocage
  Cloudflare à l'accueil avant le run 1). Contrôle conforme après chaque run, 131
  `commentaire_client` identiques à chaque fois. Seule entorse : run 4 lancé sans sauvegarde
  d'avant run (contrôle contre la précédente).
- **3 vides des deux rubriques** (Charlotte Levêque, Aleth Merquiol, Michael HALO), jamais
  consécutifs ; datés, donc plus repris : relecture ciblée ou vide réel, **à trancher à l'étape 8**
  (effacer une date = écriture du magasin, plan et sauvegarde requis).
- Expérience non vide : 128 (médiane 1 764 car., max 11 105). Infos non vide : 99 (médiane 1 048,
  max 2 594) ; 29 profils ont une Expérience sans Infos. Aucune Expérience vide avec Infos remplie.
- **« Tout afficher » en fin d'Expérience : 54/131** (liste de postes tronquée) : point central de
  l'étape 8.
- Expériences de moins de 300 car. : Gabriel De Almeida (108, quasi vide, à regarder avec les 3
  vides), Anne-Laure F (164), Tatiana Lienhard, Killian ETHEVE, Mathieu Destrez Coaching, Vincent
  Fruscione, Magali LAFAYE, Jérémy Azoulay (294).
- Lancements : 09/11 → 5 (dont 1 bloqué ; 3 au-delà de D6 par décision de l'utilisateur) ;
  10/11 → 2.
- **Sauvegardes contenant du texte brut** (à couvrir par la suppression de l'étape 11) :
  `profils_avant_lecture_run2_2026-11-09.db` (5), `profils_avant_lecture_run3_2026-11-09.db` (15),
  `profils_apres_lecture_run4_2026-11-09.db` (75), `profils_avant_lecture_run5_2026-11-10.db` (75),
  `profils_avant_lecture_run6_2026-11-10.db` (105), plus le magasin lui-même (131).
- Fichiers modifiés : `Backlog.md`, `task_list.md`, `handoff.md`, `CLAUDE.md` ; créé :
  `prompt_POC-016-etape8.md`. Aucun code modifié. Tests : 330 passed.
- Lancement de l'app **non nécessaire** (pas d'UI, aucun code modifié).

### Prochain ticket

- **POC-016**, étape 8 (hors ligne) : signaux de parcours et verdict estimé selon la grille,
  fonctions pures dans `core/`, les 3 défauts du lecteur de postes, les listes tronquées et le sort
  des 3 vides. Prompt : `document/prompts_plans/prompt_POC-016-etape8.md`.

## 24. POC-016 — Étape 8, signaux de parcours et verdict estimé (10/11/2026)

**Ticket non terminé.** Étape 8 faite (hors ligne) ; prochaine : étape 9, mesure. Reprise :
`document/prompts_plans/prompt_POC-016-etape9.md`.

- État vérifié avant : `master` propre, 330 passed, empreinte `7dbf676c…3b`, journal `d3bf1938…6d`.
- Plan validé tel que proposé (listes d'employeurs publics et associatifs, termes « coach de vie »,
  poste sans dates en tête = en cours, « rien à voir » provisoire sur lecture incomplète), ajouté à
  `plan_POC-016.md`, section « Étape 8 » (commit `baecef4`).
- **Code** (`core/parcours.py`, commit `87af792`) :
  - lecteur de postes : titre = ligne juste au-dessus des dates (ou celle d'avant si elle porte
    « Employeur · contrat ») ; **postes regroupés** (« Employeur » + durée seule, ou « contrat ·
    durée », tiret final toléré ; sous-postes « Titre / CDI / dates » ; le groupe se ferme quand sa
    durée est épuisée [Inférence]) ; **postes sans dates** (« X · contrat » non suivi de dates, ou
    lignes au-dessus du premier poste ; en cours s'ils sont en tête) ; « Chef d'entreprise » ;
    « Formation au… » / « Certification… » non comptés comme coach ; chaque `Poste` porte
    `employeur`, `contrat`, `date_connue`, `public`, `associatif`, `coach_de_vie` ;
  - signaux : `coach_business_en_cours`, `coach_de_vie`, `activite_parallele` (pas chez le même
    employeur nommé que le coaching ; « Indépendant » n'est pas un employeur commun),
    `ancien_dirigeant_prive`, `fonction_publique` (contrat « Fonctionnaire » partout dans le texte,
    ou employeur public), `associatif`, `coach_recent` (< 24 mois, non cumulé) ; `liste_tronquee`,
    `experience_coupee`, `infos_coupee`, `lecture_incomplete` ;
  - `estimer_verdict` → `VerdictEstime(verdict, provisoire, lecture_incomplete, motifs)`.
    Champs existants conservés : `run_poc002 --releve` (`_afficher_signaux`) inchangé.
- **Tests** : +31 sur texte synthétique. **361 passed, 0 failed.**
- **Aperçu en mémoire** (`mode=ro`, scripts dans le scratchpad, rien écrit) : excellent 7, bon 36,
  mauvais 53, rien à voir 32, indéterminé 3. Lus en entier 17 (14 + les 3 vides), en partie 114 :
  33 « bon » et 6 « excellent » sont donc **provisoires**. Motifs : activité en parallèle 48,
  fonction publique 22, pas coach en activité 32, coach récent 17 (indicateur). Anne-Laure F et
  Mathieu Destrez → mauvais (défaut 1 corrigé) ; Christian Boucheny → bon provisoire (EDF lu en
  groupe) ; Gabriel De Almeida → rien à voir (un poste de relation client) ; les 3 vides →
  indéterminé. Empreintes du magasin et du journal inchangées.
- Défauts trouvés pendant l'aperçu et corrigés dans la session : groupe en tête de liste pris pour
  un poste sans dates (Sanofi, Nestlé), contrat seul sur sa ligne pris pour un intitulé (Mersen,
  Secours Catholique), « Formation et coaching » pris pour une formation suivie.
- Fichiers modifiés : `parcours.py`, `test_parcours.py`, `plan_POC-016.md`, `Backlog.md`,
  `task_list.md`, `handoff.md`, `CLAUDE.md` ; créé : `prompt_POC-016-etape9.md`.
- Lancement de l'app **non nécessaire** : pas d'UI ; `parcours.py` n'a pour appelant que l'affichage
  du mode `--releve`, aucun run réel requis.

### Points de vigilance

- **« Coach de vie » : 0 détection** sur les 131 (lu dans le titre et l'employeur des postes de
  coach en cours seulement). À vérifier à la mesure : le terme est peut-être dans Infos ou dans les
  descriptions.
- **Activité en parallèle : 76 profils** (48 motifs de « mauvais » une fois les « rien à voir » et
  la fonction publique comptés). Formateur, consultant, enseignant vacataire en sont l'essentiel :
  c'est le « multicarte » du client, mais la mesure dira si la règle est trop large.
- Fonction publique : « Pompes funèbres publiques », « Météo France », « DDETS », « Hospices civils
  de Lyon », « SDIS » ne sont pas dans les motifs (Météo France l'est par son contrat
  « Fonctionnaire »). Ajout éventuel après la mesure, à valider par l'utilisateur.
- Les 3 vides restent indéterminés ; relecture ciblée = écriture du magasin, plan et sauvegarde
  requis (étape 7 bis).

### Prochain ticket

- **POC-016**, étape 9 (hors ligne) : mesure du verdict estimé contre les annotations du client
  (réglage sur le lot 1, contrôle sur le lot 2, lus en entier / en partie). Prompt :
  `document/prompts_plans/prompt_POC-016-etape9.md`.

## 25. POC-016 — Étape 9, mesure du verdict estimé (10/11/2026)

**Ticket non terminé.** Étape 9 faite (hors ligne) ; prochaine : étape 7 bis, lecture
complémentaire (runs réels lancés par l'utilisateur), puis étape 10, présentation. Reprise :
`document/prompts_plans/prompt_POC-016-etape7bis.md`.

- État vérifié avant : `master` propre, 361 passed, empreinte `7dbf676c…3b`, journal `d3bf1938…6d`.
- Plan validé (commit `2c4464f`) : indéterminé à part, provisoires comptés à contacter, v2 = score
  ≥ 60 (excellent ≥ 80), lot 2 affiché sur option `--controle` seulement.
- **Écriture du magasin, décidée par l'utilisateur** : note d'Edouard Pierre corrigée en « bon profil
  (corrigé le 10/11/2026 : … reconnu par le client au call du 05/11/2026) ». Sauvegarde
  `_backup_prospection/profils_avant_correction_edouard_2026-11-10.db` +
  `journal_collecte_avant_correction_edouard_2026-11-10.csv` (MD5 vérifiés) ; contrôle : 131 URL,
  seul écart ce commentaire, `user_version` 3, `integrity_check` ok, journal inchangé. **Nouvelle
  empreinte : `d8796b3e161ed2d8fb767437c18aaec7`.**
- **Code** (commit `e0e3c4f`) : `adapters/storage/run_poc016_evaluation.py` (nouveau, lecture seule,
  réutilise `lire_profils_lecture_seule` et `parser_verdict` ; matrice 5 × 4, à contacter / à
  écarter, excellents, lus en entier / en partie, cas 7 bis, motifs × verdict client, désaccords en
  console sans texte brut) ; `core/parcours.py` : un stage chez un employeur public n'est pas la
  fonction publique. `run_poc014_evaluation` inchangé.
- **Tests** : +10 (`test_parcours_evaluation.py`), +2 (`test_parcours.py`). **373 passed, 0 failed.**
- **Résultats** (détail dans `Backlog.md`) : lot 1 : estimé 54 % de bons parmi 26 contactés (rappel
  14/26), v2 43 % (rappel 100 %), compromis 75 % (15 bons sur 26) ; lot 2 : estimé 72 % (rappel
  13/19), v2 46 %, compromis 74 % (14 sur 19). Cas « client mauvais, estimé à contacter, lecture
  incomplète » : 7 + 3. 18 bons perdus, dont 12 exceptions du client à sa grille.
- Lancement de l'app **non nécessaire** : pas d'UI ; `parcours.py` modifié, mais son seul autre
  appelant (`run_poc002 --releve`) ne fait qu'afficher les signaux.

### Points de vigilance

- Le lot 2 a servi à trouver la règle du stage : il n'est plus un contrôle propre pour elle.
- Une re-mesure après l'étape 7 bis compare sur les mêmes lots : le lot 2 aura été vu deux fois.
- Les 12 exceptions (Jorand, Baranes, Schuers, Weiler, Zaari, Grangis, Ringenbach, Gaag ; Aparté
  Cent Trente et Un, Lafforgue, Jambart, Destrez) sont des questions pour la présentation.
- « Coach de vie » toujours détecté 0 fois ; employeurs publics non listés (HCL, SDIS…) sans effet
  sur les décisions mesurées.
- Ré-import d'un Excel client : il pourrait rétablir l'ancienne note d'Edouard Pierre.

### Prochain ticket

- **POC-016**, étape 7 bis : lecture complémentaire des profils lus en partie (relevé sans écriture,
  puis runs réels lancés par l'utilisateur, plan et sauvegarde). Prompt :
  `document/prompts_plans/prompt_POC-016-etape7bis.md`.

## 26. POC-016 — Étape 7 bis, lecture complémentaire : code et migration v4 (10/11/2026)

**Ticket non terminé.** Code de l'étape 7 bis fait hors ligne, migration v4 appliquée ; aucun run
LinkedIn. Reprise : `document/prompts_plans/prompt_POC-016-etape7bis-suite.md`.

- État vérifié avant : `master` propre, 373 passed, empreinte `d8796b3e…c7`, journal `d3bf1938…6d`.
- Constats (lecture seule) : des 114 profils lus en partie, **47 « mauvais »** (critère négatif
  lu, verdict sûr, non relus) et **67 provisoires** (25 avec liste tronquée, 42 avec seulement des
  « … plus »). « … plus » est toujours une ligne à part (396 fois) : [Inférence] simple coupure CSS
  possible, `inner_text` ayant alors déjà tout le texte. Les 10 cas sont parmi les 67.
- Plan validé (commit `389fb9d`) : périmètre 67 + 3 vides, réduit aux listes tronquées si
  « … plus » est une coupure CSS ; **complément** (migration v4), pas de remplacement ; ajout dans
  `profile_email.py` et modification de `run_poc016_evaluation.py` acceptés hors liste.
- **Code** (commit `b228269`) :
  - `profile_store.py` : `SCHEMA_VERSION = 4`, `COMPLEMENT_COLUMNS` (dans `PARCOURS_COLUMNS`, donc
    hors exports) ; `profils_a_completer(conn, urls)` (lu, non complété, non opposé, dans l'ordre de
    la liste) ; `enregistrer_lecture_complementaire` (n'écrit que les 3 colonnes v4, refuse
    `non_lu`, `deja_complete`, `oppose`, `inconnu`, garde répétée dans le `WHERE`, un commit).
  - `run_poc016_evaluation.py` : `textes_du_parcours` (complément rubrique par rubrique, première
    lecture si le complément est vide) ; option `--avant` ; nombre de profils complétés affiché.
  - `selectors.py` : `SHOW_MORE_XPATH`, `DETAILS_EXPERIENCE_LINK`, `DETAILS_EXPERIENCE_PATH`,
    `DETAILS_EXPERIENCE_SECTION_XPATH`, `DETAILS_MAIN` — **non vérifiés sur DOM réel**.
  - `profile_email.py` (ajout seul) : `url_details_experience`, `lien_details_experience`,
    `ouvrir_textes_coupes` (borné à 30 clics par section, ne lève jamais).
  - `run_poc002.py --releve` : après la lecture, clics sur les « … plus », longueurs avant / après,
    requêtes xhr/fetch pendant les clics, visite de `/details/experience/` (postes lus contre
    annoncés), dumps `_avant`, `_apres_clics`, `_detail` dans `tests/temp/` ; arrêt sur blocage.
    **Le mode `--complement` n'est pas encore écrit** : il dépend du relevé.
- **Tests** : +17 (8 magasin, 4 évaluation, 4 `profile_email`, 1 `run_poc002`) ; 3 tests de
  migration v3 adaptés (la v3 n'est plus la dernière version). **390 passed, 0 failed.**
- **Migration v4 appliquée** : sauvegarde `_backup_prospection/profils_avant_migration_v4_2026-11-10.db`
  (`d8796b3e…c7`) et `journal_collecte_avant_migration_v4_2026-11-10.csv` (`d3bf1938…6d`), MD5
  vérifiés ; contrôle `mode=ro` : `user_version` 4, `integrity_check` ok, 3 colonnes ajoutées en
  fin, ordre conservé, 131 URL, **0 écart sur les colonnes existantes, 131 `commentaire_client`
  identiques**, colonnes v4 vides, journal inchangé. **Empreinte : `fce8560d732355f0ee4d3d43631d51b3`.**
- `run_poc016_evaluation --controle` après le code : chiffres de l'étape 9 inchangés (lot 1 14/26,
  lot 2 13/18, cas 7 + 3), « lecture complementaire : 0 profil(s) ».
- Lancements LinkedIn du 10/11 : 2 (runs 5 et 6) — **relevé le 11/11 au plus tôt** (D6).
- Fichiers modifiés : `profile_store.py`, `run_poc016_evaluation.py`, `selectors.py`,
  `profile_email.py`, `run_poc002.py`, `test_profile_store.py`, `test_parcours_evaluation.py`,
  `test_profile_email.py`, `test_run_poc002.py`, `plan_POC-016.md`, `Backlog.md`, `task_list.md`,
  `handoff.md`, `CLAUDE.md` ; créé : `prompt_POC-016-etape7bis-suite.md`.
- Lancement de l'app **non nécessaire** (pas d'UI). En revanche `run_poc002 --releve` a changé de
  comportement : c'est le relevé ci-dessous qui l'exerce.

### Relevé (10/11/2026, même session)

- **3e lancement du 10/11, au-delà de D6, par décision de l'utilisateur** (recommandation : attendre
  le 11/11). 4 profils, 8 pages, **pas de blocage**, rien écrit ; dumps dans `tests/temp/`
  (`poc016_releve_[1-4]_{avant,apres_clics,detail}.html`, données personnelles, **à supprimer par
  l'utilisateur** après usage).
- **« … plus » = coupure d'affichage** : 5 clics (Marc Michaud 1, Myriam Korchi 3, Jérémy Azoulay
  1 en Infos), chaque fois −7 car. (l'étiquette seule). Le texte des paragraphes était déjà entier
  dans le magasin. Requêtes xhr/fetch pendant les clics (6, 23, 27) : activité de fond [Inférence].
- **Page de détail** : pas de titre « Expérience » ; bloc `div[data-testid^="profile_ExperienceDetailsSection"]`
  (stable). `<main>` est à proscrire (« Plus de profils pour vous »). Lu hors ligne dans les dumps :
  Marc Michaud 6 → 10 postes → **mauvais (fonction publique)**, comme le client ; Myriam Korchi 5 →
  10 → **excellent** (ancien dirigeant privé ; client : mauvais, multi fonction) ; Jérémy Azoulay
  2 → 2. Pas de bouton de pagination ; 10 postes pour les deux : à surveiller [Inférence].
- **Charlotte Levêque** : « Il y a un problème » sur la page profil comme sur le détail : vide côté
  LinkedIn. Elle reste dans le périmètre (échec non marqué attendu).
- Décisions de l'utilisateur : « … plus » ne rend plus la lecture incomplète ; **« En formation
  chez … » est une formation** (Jérémy Azoulay → rien à voir ; effet aussi sur Sarah SALLIOU, lot 2,
  mauvais → rien à voir, décision inchangée) ; périmètre **28 profils** (19 lot 1, 9 lot 2) ; run le
  11/11.
- **Code** (commits `3e6bcca` plan, `aa9db12`) : `parcours.py` (`lecture_incomplete`,
  `_TITRE_FORMATION`) ; `selectors.py` (`DETAILS_EXPERIENCE_SECTION`, hypothèses retirées) ;
  `profile_email.py` (`extract_details_experience`) ; `run_poc002.py` (`--complement`,
  `urls_a_completer`, `_lecteur_complement`, garde-fou **2 échecs consécutifs → arrêt** dans
  `lire_lot`, relevé sur le bloc vérifié). Tests : +6. **396 passed, 0 failed.**
- **Nouvelle base « avant »** (core corrigé, aucun complément) : lot 1 25 contactés dont 14 (56 %),
  rappel 54 %, lus en entier 43, cas 4 (Alejandra DROUILLARD, Magali Cattan-Rochat, Marc Michaud,
  Stéphanie GOYON) ; lot 2 18 dont 13 (72 %), lus en entier 34, cas 1 (Myriam Korchi). Les chiffres
  de l'étape 9 ne sont plus la référence : `--avant` la recalcule sur le même code.
- Magasin inchangé depuis la migration : `fce8560d…b3`.

### Commandes du 11/11 (lancées par l'utilisateur)

```powershell
# 1. Sauvegarde datee (magasin + journal), puis empreintes a comparer
$j = Get-Date -Format yyyy-MM-dd
$b = "D:\Documents\Dev\_backup_prospection"
Copy-Item profils.db "$b\profils_avant_complement_run1_$j.db"
Copy-Item journal_collecte.csv "$b\journal_collecte_avant_complement_run1_$j.csv"
Get-FileHash profils.db, "$b\profils_avant_complement_run1_$j.db", journal_collecte.csv, "$b\journal_collecte_avant_complement_run1_$j.csv" -Algorithm MD5 | Format-Table Hash, Path

# 2. Run de lecture complementaire (28 profils, environ 15 a 30 minutes)
uv run python -m source.backend.adapters.scraping.run_poc002 --complement
```

Comparer les empreintes (magasin = sa sauvegarde, `fce8560d…b3` attendu ; journal `d3bf1938…6d`).
Blocage → arrêt immédiat, noter Ray ID et heure, ne pas relancer.

### Points de vigilance

- `--complement` ouvre le magasin en écriture, mais n'écrit que les 3 colonnes v4
  (`enregistrer_lecture_complementaire`).
- Myriam Korchi : la liste complète la fait passer à « excellent » contre l'avis du client — la
  lecture complète peut aussi créer des désaccords. Question pour la présentation.
- Le « compromis » de l'étape 9 n'est pas affiché par l'évaluateur : à recalculer à la re-mesure.
- Sauvegardes contenant du texte brut (étape 11) : s'ajoute `profils_avant_migration_v4_2026-11-10.db`.

### Prochain ticket

- **POC-016**, suite de l'étape 7 bis : contrôle après le run `--complement`, re-mesure avant /
  après, puis étape 10. Prompt : `document/prompts_plans/prompt_POC-016-etape7bis-suite.md`.

## 27. POC-016 — Étape 7 bis, run `--complement` et re-mesure (11/11/2026)

**Étape 7 bis faite. Ticket non terminé** : reste l'étape 10 (présentation), puis l'étape 11.

- État vérifié avant : `master` propre, 396 passed, empreinte `fce8560d…b3`, journal `d3bf1938…6d`.
- Sauvegarde prise par l'utilisateur : `_backup_prospection/profils_avant_complement_run1_2026-11-11.db`
  et `journal_collecte_avant_complement_run1_2026-11-11.csv`, MD5 identiques aux originaux.
- **Run `run_poc002 --complement`** (lancé par l'utilisateur, 1er lancement du 11/11) : 28
  profils, **25 lus et écrits**, 0 vide, **3 échecs non marqués** (« bloc du detail absent ») :
  Charlotte Levêque, Aleth Merquiol, Michael HALO — les 3 profils vides de l'étape 7, page profil
  relue aussi. Non consécutifs, pas d'arrêt, pas de blocage.
- [Code] Seule l'Expérience est lue sur la page de détail : `texte_infos_complet` vide pour les 25,
  `textes_du_parcours` garde l'Infos de la première lecture (voulu).
- **Contrôle `mode=ro`** contre la sauvegarde (script dans le scratchpad) : `user_version` 4,
  `integrity_check` ok, 22 colonnes dans le même ordre, 131 URL, **0 écart hors des 3 colonnes
  v4**, **131 `commentaire_client` identiques**, 25 profils complétés = les 25 de la sortie, datés
  2026-11-11, aucun complété avant, journal inchangé. **Empreinte : `98e9e4ddaaa449be9b1fa6cf657c17bb`.**
- **Re-mesure** (`run_poc016_evaluation --controle --avant` contre `--controle`) :

  | | Lot 1, avant → après | Lot 2, avant → après |
  |---|---|---|
  | Verdict estimé : contactés, dont bons ou exc. | 25 / 14 (56 %) → 22 / 13 (59 %) | 18 / 13 (72 %) inchangé |
  | Rappel | 54 % → 50 % | 68 % inchangé |
  | Compromis v2 ≥ 60 moins mauvais / rien à voir estimés | 15/20 (75 %) → 14/19 (74 %) | 14/19 (74 %) inchangé |
  | Lus en entier / en partie | 43 / 38 → 61 / 20 | 34 / 16 → 41 / 9 |
  | Excellents estimés annoncés (justes) | 4 (2) → 5 (2) | 3 (0) → 4 (0) |
  | Cas « client mauvais, estimé à contacter, lecture incomplète » | 4 → 0 | 1 → 0 |

  Plus aucun profil lu en partie n'est « à contacter » : les restants sont des « mauvais » sûrs
  ou les 3 échecs (« indéterminé »).
- Les 5 cas : Marc Michaud et Magali Cattan-Rochat → **mauvais, comme le client** (fonction
  publique, 14/14 au lot 1) ; Alejandra DROUILLARD et Stéphanie GOYON restent **bon** sur lecture
  entière, Myriam Korchi passe **excellent** (ancien dirigeant privé) : 3 désaccords réels avec le
  client, à présenter.
- Autres effets : **Manuela Marquis** (client bon) bon → **mauvais** (activité en parallèle dans
  la liste complète) — seul bon perdu, sort aussi du compromis ; Elsa Dogliotti (client bon) bon →
  excellent, même décision ; Nathalie RINGENBACH (client bon) « rien à voir » confirmé ; Fabien
  BECKER (client rien à voir) « bon » confirmé.
- [Inférence] La lecture complète tranche les cas ouverts sans améliorer les chiffres globaux :
  +3 points de précision et −4 de rappel au lot 1, lot 2 inchangé, compromis stable à 74-75 %.
- Rappels : le lot 2 a déjà été vu (réglage du stage, étape 9) et « En formation » a été trouvé
  sur le lot 1 — aucun des deux n'est une mesure hors échantillon stricte.
- Aucun réglage, aucun correctif, aucun 2e run (les 3 échecs sont des pages vides ; [Inférence]
  pour Aleth Merquiol et Michael HALO, non vérifié sur dump). `config/scoring_rules.json`
  inchangé ; verdict non stocké (D3).
- Tests : **396 passed, 0 failed** (inchangé, aucun code modifié).
- Fichiers modifiés : `plan_POC-016.md`, `Backlog.md`, `task_list.md`, `handoff.md`, `CLAUDE.md` ;
  créé : `prompt_POC-016-etape10.md`.
- Lancement de l'app **non nécessaire** (aucun code modifié, pas d'UI).
- Sauvegardes contenant du texte brut (étape 11) : s'ajoute `profils_avant_complement_run1_2026-11-11.db`.
  Dumps du relevé toujours dans `tests/temp/` (à supprimer par l'utilisateur).

### Prochain ticket

- **POC-016**, étape 10 : présentation au client. Prompt : `document/prompts_plans/prompt_POC-016-etape10.md`.

## 28. POC-016 — Étape 10, brouillon de présentation au client (11/11/2026)

**Ticket non terminé.** Brouillon rédigé, **non envoyé** : décision de l'utilisateur, le mail part
avec l'Excel à jour, donc après POC-018. Restent : envoi (par l'utilisateur), puis étape 11.

- État vérifié avant : `master` propre, 396 passed, empreinte `98e9e4dd…7bb`, journal `d3bf1938…6d`.
- Plan validé et commité (`bfab3b2`, section « Étape 10 » de `plan_POC-016.md`).
- `run_poc016_evaluation --controle` et `--controle --avant` relancés en lecture seule ; compromis
  recalculé par un script du scratchpad : avant 15/20 et 14/19, après 14/19 (rappel 54 %) et
  14/19 (rappel 74 %). Conforme à l'étape 7 bis.
- **Brouillon** : `document/compte_rendu/2026 11 11 - brouillon mail Michel - resultat du verdict
  estime (a coller dans Outlook).txt` (dossier **gitignoré** : hors commit). Format texte des
  mails du 30/10 et du 05/11. Contenu : ce qui a été fait ; trois méthodes par lot (titre seul,
  verdict de l'outil, combinaison) ; apport de la lecture complète ; ce qui marche / ne marche pas ;
  réserves ; décisions (note à adopter, combinaison recommandée ; exceptions nommées ; Ringenbach
  et Gaag à part ; désaccords Drouillard, Goyon, Korchi décrits par indicateurs ; Excel ;
  conservation au plus tard le 11/12/2026 si ce mail vaut présentation). Aucun texte de profil.
  La correction d'Edouard Pierre dans le magasin est dite au client.
- **Le mail annonce déjà l'Excel joint et ses colonnes** (paragraphe d'ouverture et question 4) :
  à relire si POC-018 retient d'autres colonnes.
- Points à relire par l'utilisateur avant envoi : « 21 sur 22 » = écartés pour motif fonction
  publique ; les 4 erreurs ou douteux (Zelmat, Fruscione, Mollier, Larivière-Lucas) non relus,
  formulation générale ; paliers à 30 et lancements au-delà de 2 par jour non détaillés ; date du
  11/12/2026 à ajuster selon la date d'envoi.
- **Constat** : `profils_magasin.csv` / `.xlsx` de la racine datent du 07/10 : 81 annotations sur
  131 (les 50 du 22/10 et la correction d'Edouard Pierre manquent). Périmés, ni à envoyer ni à
  ré-importer.
- Colonnes Excel proposées pour POC-018 : `document/Backlog.md`, section POC-018 (passé P1).
- Magasin inchangé, `config/scoring_rules.json` inchangé, aucun code modifié.
- Tests : **396 passed, 0 failed** (inchangé).
- Fichiers modifiés : `plan_POC-016.md`, `Backlog.md`, `task_list.md`, `handoff.md`, `CLAUDE.md` ;
  créés : le brouillon (gitignoré), `prompt_POC-018.md`.
- Lancement de l'app **non nécessaire** (documentation seule).

### Prochain ticket

- **POC-018** : verdict estimé et indicateurs dans l'Excel, puis envoi du mail par l'utilisateur.
  Prompt : `document/prompts_plans/prompt_POC-018.md`.

## 29. POC-018 — Verdict estimé et indicateurs dans l'Excel (11/11/2026)

**Ticket terminé.** L'Excel à jour est prêt à joindre au brouillon de mail de l'étape 10 de POC-016.

- État vérifié avant : `master` propre, 396 passed, empreinte `98e9e4dd…7bb`, journal `d3bf1938…6d`.
- Plan validé et commité (`eae1163`, `document/prompts_plans/plan_POC-018.md`).
- **Code** (`8a9002d`) :
  - `csv_export.py` : 8 colonnes calculées après `commentaire_client` (`COLONNES_PARCOURS`, dans
    `DERIVED_CSV_FIELDS`) ; `colonnes_parcours(profil)` les calcule depuis le texte transmis,
    complément compris ; lignes construites sur `PROFILE_CSV_FIELDS` seules (le texte ne peut pas
    sortir) ; cellules vides pour un profil non lu ou transmis sans texte.
  - `core/parcours.py` : `textes_du_parcours` déplacé **sans changement** depuis
    `run_poc016_evaluation` (qui le ré-importe) ; aucune règle modifiée.
  - `xlsx_export.py` : en-têtes historiques acceptés au retour, chacun exact (17 et 16 colonnes) ;
    export strict.
  - `run_poc015.py` : jointure du parcours par URL en `mode=ro` sur `lister_profils` (exclusion
    `ne_plus_traiter` conservée) ; décompte des verdicts publié.
  - `profile_store.py` **non modifié**.
  - Le message de commit dit « 7 indicateurs » : il y en a 6 (+ verdict et motif = 8 colonnes).
- **Tests** : 411 passed, 0 failed (396 avant, +15) — en-tête, valeurs, complément, page vide,
  non lu, recalcul, absence de texte brut (CSV et classeur), équivalence avec `mesurer_profils`,
  ré-import 25 / 17 / 16 colonnes, colonnes retapées jamais écrites, en-tête amputé refusé, export
  strict. 3 tests existants ajustés au nouvel en-tête (17 → 25, ligne positionnelle, en-tête à 16).
- **Régénération** par `run_poc015` (lancée par l'agent, lecture seule, aucun LinkedIn) ; anciens
  `profils_magasin.csv` / `.xlsx` (07/10) copiés avant dans le scratchpad de la session.
  Contrôle (script du scratchpad, décomptes seulement) : 131 lignes, 25 colonnes, CSV = classeur,
  131 annotations, Edouard Pierre « bon profil (corrigé…) » → `bon`, **0 verdict divergent sur 131**.
  Excellent 9, bon 31, mauvais 54, rien à voir 34, indéterminé 3. Texte brut : 44 lignes sur 4 689
  retrouvées, toutes dans des colonnes antérieures issues de la collecte (`localisation`,
  `titre`, `email_web`, `site_web`), aucune dans les colonnes calculées.
- Magasin et journal **inchangés** après régénération (`98e9e4dd…7bb`, `d3bf1938…6d`).
- **Mail** relu : colonnes annoncées dans le même ordre, chiffres cohérents (9 excellents, 34
  rien à voir, 3 pages vides) ; non retouché.
- **Point pour l'étape 11** : les colonnes sont calculées depuis le texte ; supprimer le texte les
  viderait. Les indicateurs doivent être figés en base avant (migration, plan, sauvegarde), puis
  l'export lu sur eux. Les sauvegardes contenant du texte brut sont aussi à couvrir.
- Fichiers modifiés : `csv_export.py`, `xlsx_export.py`, `run_poc015.py`,
  `run_poc016_evaluation.py`, `core/parcours.py`, `test_csv_export.py`, `test_xlsx_export.py`,
  `Backlog.md`, `task_list.md`, `handoff.md`, `CLAUDE.md` ; créés : `plan_POC-018.md`,
  `prompt_POC-016-etape11.md`. Régénérés (gitignorés) : `profils_magasin.csv`, `profils_magasin.xlsx`.
- Lancement de l'app : **oui au sens de la règle** (modules existants modifiés) ; il n'y a pas
  d'UI, le script concerné (`run_poc015`) a déjà été exécuté et contrôlé.

### Prochain ticket

- **Envoi du mail** par l'utilisateur, avec `profils_magasin.xlsx` joint (ajuster la date du
  11/12/2026 selon la date d'envoi).
- Puis **POC-016 étape 11** (suppression du texte), après confirmation écrite du client sur la
  durée de conservation. Prompt : `document/prompts_plans/prompt_POC-016-etape11.md`.

## 30. POC-018 suite — `proposition_contact`, noms de colonnes ; POC-019 créé (12/11/2026)

**Session ouverte sur POC-016 étape 11, arrêtée au diagnostic** : mail non envoyé ; l'utilisateur
veut l'envoyer avec un lot de 50 nouveaux profils (non chiffré dans le compte rendu du 05/11,
qui parle seulement de « reproduire un lot ») ; durée de conservation : 30 jours, décidée par
l'utilisateur sur la proposition du client au call. Travail fait à la place : suite de POC-018.

- État vérifié avant : `master` propre, empreintes `98e9e4dd…7bb` / `d3bf1938…6d`.
- **Constat** [Code] : le verdict ne lit que l'« Expérience » ; « Infos » n'entre dans aucune
  règle. La combinaison recommandée dans le mail n'existait pas dans le code (script du scratchpad
  de l'étape 10).
- **Plan** validé et commité (`7b73242`, `plan_POC-018.md`, « Suite du 12/11/2026 »).
- **Code** (`a651f63`) :
  - `core/parcours.py` : `proposer_contact(retenu_par_titre, verdict)`, pure ; constantes
    `A_CONTACTER`, `ECARTE_PAR_LE_TITRE`, `ECARTE_PAR_L_EXPERIENCE`.
  - `csv_export.py` : `proposition_contact` en tête des colonnes calculées (titre via
    `selectionner_profils_interessants`, règles chargées une fois, seulement si un profil est lu ;
    vide si non lu ou sans score) ; `verdict_estime` → `verdict_experience` ; `score` exporté en
    `score_titre` via `CHAMPS_RENOMMES` (repli sur le nom exporté pour des lignes déjà exportées).
  - `xlsx_export.py` : en-têtes historiques (16, 17) gardent `score`, relus sous `score_titre`.
  - `run_poc015.py` : décompte des propositions publié.
  - Champ interne `verdict_estime` de `run_poc016_evaluation` **non renommé** (pas une colonne).
- **Tests** : 417 passed, 0 failed (411 avant, +6) ; tests existants ajustés aux noms (export,
  classeur, alignement magasin/export, aller-retour client).
- **Régénération** `run_poc015` (lecture seule) : 131 lignes, 26 colonnes ; 38 à contacter, 30
  écartés par le titre, 63 par l'expérience ; **19 contactés dont 14 bons sur chaque lot**, comme
  le mail. Aucun texte brut. Magasin et journal inchangés.
- **Mail** (gitignoré) corrigé : `score_titre`, `proposition_contact` (ouverture, résultat,
  question 1), verdict sur l'Expérience seule. Restent : 131 → 181, date de suppression,
  paragraphe sur le lot de 50, après POC-019.
- **POC-019 créé** (Backlog, task_list) : 50 profils collectés et lus dans la même passe (titre,
  Expérience complète si tronquée). Étape 11 de POC-016 décalée, étendue à 181 profils.
- Fichiers modifiés : `parcours.py`, `csv_export.py`, `xlsx_export.py`, `run_poc015.py`, trois
  fichiers de tests, `plan_POC-018.md`, `Backlog.md`, `task_list.md`, `handoff.md`, `CLAUDE.md`,
  `prompt_POC-016-etape11.md` (note) ; créé : `prompt_POC-019.md`. Régénérés (gitignorés) :
  `profils_magasin.csv`, `profils_magasin.xlsx`.
- Lancement de l'app : **oui au sens de la règle** (modules modifiés) ; pas d'UI, `run_poc015`
  déjà exécuté et contrôlé.

### Prochain ticket

- **POC-019** : lot de 50 profils, collecte et lecture dans la même passe. **Runs LinkedIn réels,
  lancés par l'utilisateur.** Prompt : `document/prompts_plans/prompt_POC-019.md`.
- Puis envoi du mail (181 profils), puis POC-016 étape 11.

## 31. POC-019 — `run_poc019`, paliers 1 et 2 ; doublon Levêque, POC-020 créé (12/11/2026)

**Ticket non terminé (pause).** Reste : palier 3 (21 profils, le 13/11), POC-020, export final.
Reprise : `document/prompts_plans/prompt_POC-019-reprise.md`.

- État vérifié avant : `master` propre, 417 passed, empreintes `98e9e4dd…7bb` / `d3bf1938…6d`.
- Plan validé et commité (`55d38ee`, `plan_POC-019.md`) : recherche → lecture → complément dans
  une session ; 7 régions jamais lancées activées ; score du titre dans la passe ; titre de la
  carte seul ; POC-010 absorbé ; reprise par `run_poc019 --reprise`, limitée au lot.
- **Code** (`66976ee`) : `adapters/scraping/run_poc019.py` (nouveau) — `collecter_lot`
  (`parcourir_requetes`, contrôle `page_bloquee` après chaque recherche, `scorer_profils`,
  `enregistrer_profils`, journal), `lire_et_completer` (`lire_lot` + lecteurs de `run_poc002`,
  complément seulement si la lecture ne s'est pas arrêtée, profils vides exclus), `--profils N`
  (≤ `max_profils_par_run`), `--reprise` (`LOT_DEBUT = 2026-11-12`). `config/requetes_recherche.json` :
  7 drapeaux `active`. `run_poc001`, `run_poc002`, `profile_search`, `profile_store` non modifiés.
- **Tests** : +9 (`test_run_poc019.py`). **426 passed, 0 failed.**
- **Palier 1** (10, 1er lancement du 12/11) : 4 pages de résultats, 10 lus, 2 complétés, sans
  blocage ; magasin 131 → 141, 0 écart, 131 commentaires identiques ; `75bf3a6a…f5` / `c30313d8…77`.
- **Palier 2** (20, 2e lancement) : 7 pages, 20 lus, 3 complétés, sans blocage ; 141 → 161, 0 écart ;
  4 exclus au titre, 5 sous 60. **Empreintes : magasin `8241b12e01480e569e4b3d42f00a4b07`,
  journal `3c5285649b4f3b3a10c367f1601e63aa`.** Sauvegardes `_backup_prospection/*_avant_poc019_palier{1,2}_2026-11-12.*`
  (MD5 vérifiés par l'utilisateur ; contiennent du texte brut : à couvrir à l'étape 11).
- Gisement : tout vient de `france_historique` (10 pages annoncées, 7 parcourues) ; les régions
  n'ont pas encore servi.
- **Doublon** : Charlotte Levêque, identifiant `6158a15`, ancienne URL (emoji, lot 1, page vide,
  annotée) et nouvelle URL (lue). Seul cas sur 30. Décision : fusion (**POC-020**), palier 3 à 21.
- **POC-016 étape 11 complétée** (`8f9e6df`) : 9 colonnes figées pour 181 profils, verrou de
  suppression testé, contrôle cellule à cellule avant suppression.
- Fichiers modifiés : `run_poc019.py` et `test_run_poc019.py` (créés), `requetes_recherche.json`,
  `plan_POC-019.md` (créé), `prompt_POC-016-etape11.md`, `Backlog.md`, `task_list.md`,
  `handoff.md`, `CLAUDE.md` ; créé : `prompt_POC-019-reprise.md`.
- Lancement de l'app : **non nécessaire** (pas d'UI ; script nouveau, déjà exercé par deux runs
  réels).

### Prochain ticket

- **POC-019**, palier 3 (21 profils, 1er lancement du 13/11), puis **POC-020**, puis export
  `run_poc015` (181 lignes). Prompt : `document/prompts_plans/prompt_POC-019-reprise.md`.

## 32. POC-019 palier 3, POC-020 fusion Levêque, export 181 — POC-019 DONE (12/11/2026)

- État vérifié avant : `master` propre, empreintes `8241b12e…4b07` / `3c528564…63aa` (= pause).
- **Palier 3** (21, **3e lancement du 12/11, au-delà de la limite de 2, décision de
  l'utilisateur**) ; sauvegarde `profils_avant_poc019_palier3_2026-11-13.db` + journal (suffixe
  `13` prévu pour le lendemain, MD5 vérifiés) : 21 collectés et lus, 4 complétés, 0 vide, sans
  blocage ; `france_historique` **épuisée** (10 pages sur 10), régions non lancées (plafond atteint).
  Contrôle `mode=ro` : 161 → 182, 0 écart, 131 `commentaire_client` identiques, aucun doublon
  (fin d'adresse ou nom normalisé, 21 contre 161). Script : scratchpad `controle_palier3.py`.
- **POC-020** : plan `340e12d` ; code `3fc41fb` — `profile_store.identifiant_url`,
  `fusionner_profil` (aperçu par défaut, refus sans écriture : ligne absente, même URL,
  identifiants différents, nouvelle ligne annotée, ligne annotée déjà lue), `RapportFusion`,
  `adapters/storage/run_poc020.py` (`--appliquer`) ; `tests/unit/test_fusion_profil.py` (+10).
  Sauvegarde `profils_avant_poc020_fusion_2026-11-12.db` + journal (MD5 vérifiés par
  l'utilisateur) ; fusion appliquée par l'agent (aucun navigateur) : 182 → 181 ; ligne conforme au
  plan, 0 écart sur les 180 autres, 131 commentaires identiques, `integrity_check` ok, journal
  inchangé. POC-016 lot 1 : verdict estimé 22/13 (59 %) → 23/14 (61 %), combinaison inchangée.
- **Export** `run_poc015` : 181 lignes, 26 colonnes, `proposition_contact` toujours renseignée
  (47 / 44 / 90 ; lot de 50 : 9 à contacter, 14 titre, 27 expérience), aucun texte brut ;
  magasin inchangé par l'export. **Empreintes : magasin `1012be4c0e13e290908791f358fc8f87`,
  journal `1004381645d669d476880667fee75e85`.**
- **Mail** : nouveau brouillon `document/compte_rendu/2026 11 12 - brouillon mail Michel - verdict
  estime et lot de 50 profils (a coller dans Outlook).txt` (gitignoré) : 181 profils, cas Levêque,
  lot 1 à 61 %, section « 50 nouveaux profils », bons écartés 18, date de suppression `[JJ]` à
  remplir à l'envoi (envoi + 30 jours). Envoi par l'utilisateur.
- POC-010 → DECIDED (absorbé par POC-019).
- Tests : **436 passed, 0 failed**.
- Fichiers modifiés : `profile_store.py`, `Backlog.md`, `task_list.md`, `handoff.md`, `CLAUDE.md`,
  `prompt_POC-016-etape11.md` ; créés : `run_poc020.py`, `test_fusion_profil.py`,
  `plan_POC-020.md`.
- Sauvegardes avec texte brut à couvrir à l'étape 11 : `*_avant_poc019_palier3_2026-11-13.*`,
  `*_avant_poc020_fusion_2026-11-12.*` ; copie scratchpad `copie.db` (session `e1b5138b…`).
- Lancement de l'app : **non nécessaire** (pas d'UI ; `profile_store` gagne une fonction sans
  autre appelant que `run_poc020`).

### Prochain ticket

- **POC-016 étape 11**, après envoi du mail et confirmation écrite du client sur la durée de
  conservation. Prompt : `document/prompts_plans/prompt_POC-016-etape11.md`.

### Complément du 12/11/2026 (soir)

- Mail : version courte rédigée (`… lot de 50 profils - version courte (a coller dans Outlook).txt`,
  gitignorée) ; point « durée de conservation » sorti des décisions, question finale retirée.
- **Suppression du texte décidée par l'utilisateur** : annoncée dans le mail, sans confirmation
  écrite du client (remplace la décision du 05/11). Prérequis de l'étape 11 : mail parti ; date
  limite = date d'envoi + 30 jours. `prompt_POC-016-etape11.md`, `Backlog.md`, `task_list.md`,
  `CLAUDE.md` mis à jour.
- Export trié par date de collecte généré à la demande (`profils_magasin_par_date.xlsx`, lecture
  seule, code inchangé) ; le `.csv` intermédiaire n'est pas couvert par `.gitignore`.
- **Mail envoyé le 12/11/2026** par l'utilisateur (version courte, Excel 181 lignes) ; étape 10
  de POC-016 faite. **Suppression du texte annoncée au plus tard le 12/12/2026.** Prochain :
  POC-016 étape 11 (`prompt_POC-016-etape11.md`), avant cette date. Réponses du client (3
  décisions, annotation des 50) : ticket séparé, l'étape 11 n'en dépend pas.

## 33. POC-016 — Étape 11 préparée : migration v5, indicateurs figés ; suppression en attente (12/11/2026)

**Ticket non terminé.** Tout est prêt pour supprimer le texte ; la suppression est **différée par
l'utilisateur** jusqu'à la réponse du client au mail (règles susceptibles de changer, D3), au plus
tard le **08/12/2026** (échéance annoncée au client : 12/12/2026).

- État vérifié avant : `master`, 436 tests, empreintes `1012be4c…7f87` / `10043816…5e85`, mail
  parti le 12/11 (documenté).
- Plan validé et commité (`c79e9ec`, `plan_POC-016.md`, étape 11). Décisions : 8 colonnes figées,
  `proposition_contact` **recalculée** (score + verdict figé) ; périmètre étendu à `run_poc015`
  et `run_poc016_evaluation` ; dates de lecture conservées.
- **Code** (`0f591f7`) :
  - `profile_store.py` : `SCHEMA_VERSION = 5`, `INDICATEURS_FIGES`, `INDICATEURS_FIGES_COLUMNS`
    (`fige_*` ×8, `date_figeage`, `date_suppression_texte`), `TEXTE_PARCOURS_COLUMNS` ;
    `figer_indicateurs` (une seule fois, profil lu, verdict non vide) ;
    `supprimer_texte_parcours` (aperçu par défaut, verrou tout ou rien, une transaction,
    `RapportSuppression`).
  - `csv_export.py` : `indicateurs_du_texte`, `colonnes_parcours(…, depuis_figes)` (valeurs figées
    après suppression, `IndicateursIndisponibles` sinon), paramètre passé par
    `export_profiles_to_csv`.
  - `run_poc015.py` : jointure des colonnes figées. `run_poc016_evaluation.py` : refus explicite
    de mesurer sur texte supprimé (`textes_supprimes`).
  - `run_poc016_suppression.py` (nouveau) : `--figer`, `--controler`, `--supprimer [--appliquer]`.
- **Tests** : 454 passed, 0 failed (+18 : migration v5, figeage, verrou, suppression, export
  figé = export texte, erreur sans valeurs figées, script de bout en bout avec VACUUM et
  recherche d'octets, classeur après suppression). 5 tests de migration ajustés à v5.
- **Appliqué au magasin** (par l'agent, aucun navigateur) : sauvegarde
  `_backup_prospection/profils_avant_poc016_suppression_2026-11-12.db` + journal (MD5 =
  originaux) ; `--figer` : 181 figés ; `--controler` : **0 cellule divergente, 181 × 26** ;
  `mode=ro` contre la sauvegarde : 0 écart hors v5, 131 commentaires identiques, `user_version`
  5, `integrity_check` ok ; journal inchangé. Export régénéré dans le scratchpad : identique à
  `profils_magasin.csv` envoyé. `--supprimer` (aperçu) : 181 à vider, 0 refus.
  **Empreinte : `c627a943ebb8b880aa03d0f5975cea1f`** (texte toujours présent).
- **Inventaire des fichiers contenant du texte brut** (suppression par l'utilisateur, après la
  suppression en base) : 13 bases de `_backup_prospection` (`*_lecture_run2…6`,
  `*_migration_v4`, `*_correction_edouard`, `*_complement_run1`, `*_poc019_palier1…3`,
  `*_poc020_fusion`, `*_poc016_suppression`) ; `copie.db` (scratchpad session `e1b5138b…`) ;
  `tests/temp/poc016_releve_*.html` (12 dumps). Vérifiés sans texte : journaux, CSV des
  sauvegardes, sorties du scratchpad, comptes rendus, historique git. Hors ticket, signalés :
  `debug_poc005/` (2 pages LinkedIn HTML du 08/07), `browser_profile/` (non inspecté).
- Fichiers modifiés : `profile_store.py`, `csv_export.py`, `run_poc015.py`,
  `run_poc016_evaluation.py`, `test_profile_store.py`, `test_csv_export.py`, `plan_POC-016.md`,
  `Backlog.md`, `task_list.md`, `handoff.md`, `CLAUDE.md` ; créés : `run_poc016_suppression.py`,
  `test_run_poc016_suppression.py`, `prompt_POC-016-etape11-suppression.md`.
- Lancement de l'app : **oui au sens de la règle** (modules modifiés, schéma v5) ; pas d'UI,
  `run_poc015` exécuté sur le magasin v5 (export identique à celui envoyé).

### Prochain ticket

- **POC-016 étape 11, suppression** : après la réponse du client, au plus tard le 08/12/2026.
  Prompt : `document/prompts_plans/prompt_POC-016-etape11-suppression.md`.
- Réponses du client (3 décisions, annotation des 50) : ticket séparé ; si elles changent les
  règles, les traiter **avant** la suppression et re-figer.

## 34. POC-021 — Lot accéléré avant la suppression du texte : 75/100 (08/12/2026)

**Ticket non terminé.** Reste le lancement 4, puis la clôture et la suppression du texte
(POC-016 étape 11) **au plus tard le 11/12/2026** (échéance annoncée au client : 12/12).

- **Point du 08/12** : pas de réponse du client au mail du 12/11. État vérifié avant tout :
  `master`, empreintes inchangées (`c627a943…` / `10043816…`), `--controler` 0 écart sur
  181 × 26. Le prompt de POC-016 prévoyait la suppression ce jour ; l'utilisateur choisit de
  faire POC-021 **avant** (un seul passage figeage / contrôle / suppression), en accélérant.
  [Code] Une seconde suppression après coup demanderait d'adapter `controler` : il force
  l'export depuis le texte et lève `IndicateursIndisponibles` sur un profil déjà vidé.
- **Plan** (`9a54076`, `plan_POC-021.md`) : 100 profils, lancements de 25, jusqu'à 3 par jour,
  sans enrichissement web ; collecte close le 10/12 au soir au plus tard, suppression le 11/12
  quel que soit l'état du lot.
- **Code** : `f3b3b9f` — `france_historique` désactivée (épuisée, 10 pages chargées pour rien à
  chaque lancement), `LOT_DEBUT` = `2026-12-08` (`--reprise` ne touche plus les 181 figés) ;
  `bef2e94` et `3692473` — Bourgogne-Franche-Comté et Centre-Val de Loire désactivées (épuisées
  sur leurs 3 pages). Actives : Corse, Normandie, Nouvelle-Aquitaine, Pays de la Loire, PACA.
- **Excel envoyé le 12/11 copié** : `_backup_prospection/profils_magasin_envoye_client_2026-11-12.xlsx`
  (`567862ee…7cc4`) et `.csv` (`d60dd56c…56d2`).
- **Lancements** (08/12, lancés par l'utilisateur, aucun blocage) :
  - 1 : Bourgogne-Franche-Comté 25 (3 pages) ; 25 lus, 1 complété. → `6b40694c…` / `858b2115…`
  - 2 : Bourgogne-Franche-Comté 2 (3 pages, épuisée), Centre-Val de Loire 23 ; 25 lus,
    8 complétés. → `c7655092…` / `42a5f7f3…`
  - 3 : Centre-Val de Loire 6 (épuisée), Corse 19 (2 pages sur 3, 7 annoncées) ; 25 lus,
    4 complétés. → **`4dc864ba5a6180b64dfd5479aafea96a` / `862be1f4afbca63d46376dc85ad4853c`**
- **Contrôle après chaque lancement** (`mode=ro` contre la sauvegarde d'avant) : 0 ligne
  disparue, 0 cellule modifiée sur les existants, 131 `commentaire_client` identiques,
  `user_version` 5, `integrity_check` ok ; nouveaux : datés du 08/12, scorés, lus, 0 vide,
  0 figé, 0 nom ou titre vide ; doublons (`identifiant_url` + nom normalisé) : 0. Noms abrégés
  (Bertrand D., Céline F., Laure L.) : aucun jumeau prénom + initiale. Script :
  `controle_poc021.py` dans le scratchpad de la session (à recréer si perdu : les contrôles
  ci-dessus, contre la sauvegarde passée en argument).
- **Magasin : 256 profils** (181 + 75), 75 lus, 13 complétés.
- Observations : dans la sortie, un nom listé deux fois sous « -> » = sa seconde visite pour le
  complément (1 ↔ 1, 8 ↔ 8, 4 ↔ 4), pas un doublon [Inférence]. Philippe Rimassa : Expérience
  36 caractères (lecture très courte, verdict probablement indéterminé) [Inférence].
- **Sauvegardes** (toutes avec texte brut, à ajouter à l'inventaire de l'étape 11) :
  `_backup_prospection/{profils,journal_collecte}_avant_poc021_lancement{1,2,3,4}_2026-12-08.*` ;
  celle du lancement 4 est déjà prise (= état actuel).
- Tests : 454 passed, 0 failed (inchangé ; `test_requetes_recherche` relancé après chaque
  désactivation).
- Lancement de l'app : **non nécessaire** (pas d'UI ; une constante et la configuration).

### Prochain ticket

- **POC-021, lancement 4 et clôture** : `run_poc019 --profils 25` (Corse page 3, puis
  Normandie), contrôle ; puis `run_poc015` (256 + N lignes), `run_poc016_suppression --figer`
  (nouveaux seuls), `--controler` 0 écart ; POC-021 DONE.
- **Puis POC-016 étape 11, suppression du texte**, au plus tard le **11/12/2026**.
  Prompt : `document/prompts_plans/prompt_POC-021-cloture.md`.
