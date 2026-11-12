# Plan POC-019 — Lot de 50 nouveaux profils, collectés et lus dans la même passe

Validé par l'utilisateur le 12/11/2026 (« OK pour les recommandations »).

## État au départ

- `master` propre ; magasin `98e9e4ddaaa449be9b1fa6cf657c17bb`, journal `d3bf1938fafdc22ac82f7a6e6b0c969d`.
- [Code] Une seule requête active (`france_historique`, mesurée à la page 8 sur ~10 le 26/08) ;
  7 régions jamais lancées (Bourgogne-Franche-Comté, Centre-Val de Loire, Corse, Normandie,
  Nouvelle-Aquitaine, Pays de la Loire, PACA), `max_pages` 3 chacune.
- [Code] `search_and_extract` ne détecte pas une page de blocage (0 carte → « gisement épuisé »).

## Décisions

1. **Requêtes** : les 7 régions jamais lancées sont activées, après `france_historique`,
   `max_pages` 3 inchangé, pas de `max_profils` par région. Seuls les drapeaux `active` changent.
2. **Ordre** : toutes les recherches d'abord (aucune visite pendant la pagination), puis les
   visites de profil, puis le complément.
3. **Complément** : phase en fin de la même session, sur les profils du lot dont la liste est
   tronquée et le verdict provisoire (critère de `urls_a_completer`, profils vides exclus : une
   relecture immédiate n'apporterait rien). Seule la page de détail est chargée.
4. **Score** : calculé dans la passe (`scorer_profils`, titre de la carte) et écrit avec le profil
   par `enregistrer_profils` (`score` ∈ `_CHAMPS_COMPLETABLES`).
5. **Titre** : celui de la carte seul.
6. **POC-010** : DECIDED, absorbé par POC-019 (email abandonné le 05/11, l'idée « une session,
   une passe » est reprise ici).
7. **Reprise** : `run_poc019 --reprise`, sans recherche, limitée au lot (profils collectés à
   partir du 12/11/2026) : lit les non lus, puis complète les dus. `run_poc002` n'est pas utilisé
   pour la reprise (il revisiterait les 3 pages vides des 131 en `--complement`).

## Code

- Nouveau `source/backend/adapters/scraping/run_poc019.py` :
  - `collecter_lot` : `parcourir_requetes` avec contrôle `page_bloquee` après chaque recherche
    (arrêt net, requêtes suivantes non lancées), `scorer_profils`, `enregistrer_profils`, journal ;
  - `lire_et_completer` : `lire_lot` + `enregistrer_lecture_parcours` sur les profils du lot non
    lus, puis, sans blocage, `lire_lot` + `enregistrer_lecture_complementaire` sur les dus ;
  - `main` : `--profils N` (1 ≤ N ≤ `max_profils_par_run`), `--reprise`.
- Réutilisés sans modification : `run_poc001.lignes_journal` / `afficher_bilan`,
  `run_poc002.lire_lot` / `_lecteur_playwright` / `_lecteur_complement` / `urls_a_completer` /
  `page_bloquee` / `_afficher_bilan`, `profils_a_lire`, `profils_a_completer`.
- `run_poc001.py`, `run_poc002.py`, `profile_search.py`, `profile_store.py` : non modifiés.
- `config/requetes_recherche.json` : 7 drapeaux `active` passés à `true`.

## Tests (`tests/unit/test_run_poc019.py`, navigateur simulé, magasin temporaire)

Passe complète (insertion avec score, lecture, complément ciblé, journal) ; blocage en recherche
(rien visité, collectés gardés, requêtes suivantes non lancées) ; blocage en visite (pas de
complément, reprise des non lus) ; blocage au complément (première lecture gardée) ; profils déjà
en base intacts et jamais revisités ; plafond `--profils` ; reprise limitée au lot.

## Runs réels (lancés par l'utilisateur)

Paliers 10, 20, 20 ; sauvegarde datée du magasin et du journal avant chacun (MD5 notés) ;
2 lancements par jour au plus ; arrêt au premier blocage, reprise décidée ensemble. Contrôle
après chaque palier en `mode=ro` : nouvelles URL, 131 `commentaire_client` identiques,
`user_version` 4, `integrity_check`. Puis `run_poc015` : 181 lignes, 26 colonnes.
