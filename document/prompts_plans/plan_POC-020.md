# Plan POC-020 — Fusion d'un profil dont l'adresse LinkedIn a changé

Validé par l'utilisateur le 12/11/2026 (« go »), suppression de la seconde ligne comprise.

## État au départ

- `master` propre ; palier 3 de POC-019 fait (182 lignes) ; magasin
  `cce4e99bdb523ebf2c7f5c0966a7a988`, journal `1004381645d669d476880667fee75e85`.
- [Code] Charlotte Levêque, identifiant `6158a15`, deux lignes :
  - ancienne URL (emoji) : lot 1, collecte 26/08, `commentaire_client` « bon profil », score 65,
    enrichissement web 28/08, lecture vide datée 09/11, pas de complément ;
  - nouvelle URL : collecte 12/11, sans annotation, score 60, lue le 12/11 (Expérience 4129 car.,
    Infos 2074 car.), pas de complément.
- [Code] `url` est la clé primaire ; le journal n'a qu'une ligne (12/11, nouvelle URL), non réécrit.
- Aleth Merquiol, Michael HALO : aucune correspondance (fin d'adresse ou nom) parmi les 51 nouveaux.

## Décisions

1. **Une ligne, la ligne annotée, sous la nouvelle URL** ; la seconde ligne est supprimée, en une
   seule transaction (suppression validée explicitement par l'utilisateur). L'ancienne URL quitte
   le magasin [Inférence : elle mène à une page vide, LinkedIn ne la propose plus].
2. **Repris de la nouvelle ligne** : `url`, `texte_experience`, `texte_infos`,
   `date_lecture_parcours`, colonnes du complément (vides).
3. **Gardé de la ligne annotée** : `commentaire_client`, `date_collecte`, `nom`, `titre`, `score`,
   `categorie`, `justification`, `ne_plus_traiter`, coordonnées et leurs dates — le client a
   annoté sur ce titre et ce score, le lot 1 sert de réglage.
4. Mesure POC-016 (`run_poc016_evaluation`, lecture seule) avant / après, écart noté.

## Code

- `profile_store.fusionner_profil(conn, url_annotee, url_nouvelle)` : refus (aucune écriture) si
  une ligne manque, si les identifiants de fin d'adresse diffèrent, si la nouvelle ligne porte une
  annotation du client, si la ligne annotée a déjà du texte lu ; rapport de ce qui est fait.
- `adapters/storage/run_poc020.py` : aperçu sans écriture par défaut, `--appliquer` pour écrire.
  Aucun navigateur.

## Tests (`tests/unit/test_fusion_profil.py`)

Fusion réussie (une ligne, annotation et date de collecte intactes, lecture reprise, autres lignes
intactes) ; les quatre refus, magasin inchangé.

## Run

Sauvegarde datée magasin + journal (MD5) par l'utilisateur ; aperçu ; `--appliquer` ; contrôle
`mode=ro` : 181 lignes, une seule pour `6158a15`, 0 écart ailleurs, 131 `commentaire_client`
identiques, `integrity_check` ok, journal inchangé. Puis export `run_poc015` (POC-019).
