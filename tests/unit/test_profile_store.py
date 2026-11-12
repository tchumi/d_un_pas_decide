import csv
import sqlite3

import pytest

from source.backend.adapters.storage.csv_export import (
    CHAMPS_RENOMMES,
    DERIVED_CSV_FIELDS,
    PROFILE_CSV_FIELDS,
    export_profiles_to_csv,
)
from source.backend.adapters.storage.profile_store import (
    COMPLEMENT_COLUMNS,
    INDICATEURS_FIGES_COLUMNS,
    LECTURE_DEJA_COMPLETEE,
    LECTURE_DEJA_LUE,
    LECTURE_ECRITE,
    LECTURE_NON_LUE,
    LECTURE_OPPOSE,
    LECTURE_URL_INCONNUE,
    PARCOURS_COLUMNS,
    PROFILE_COLUMNS,
    SCHEMA_VERSION,
    STATUT_CANDIDAT,
    STATUT_REJETE,
    STATUT_VALIDE,
    enregistrer_coordonnees_web,
    enregistrer_email_linkedin,
    enregistrer_lecture_complementaire,
    enregistrer_lecture_parcours,
    enregistrer_profils,
    importer_commentaires_csv,
    lister_profils,
    marquer_ne_plus_traiter,
    mettre_a_jour_scoring,
    migrer_schema,
    ouvrir_magasin,
    profils_a_completer,
    profils_a_enrichir,
    profils_a_lire,
    profils_a_visiter,
    urls_connues,
)
from source.backend.core.profile_scoring import charger_regles, scorer_profils

URL_MARIE = "https://www.linkedin.com/in/marie-dupont"
URL_JEAN = "https://www.linkedin.com/in/jean-martin"


@pytest.fixture
def conn(tmp_path):
    connexion = ouvrir_magasin(tmp_path / "profils.db")
    yield connexion
    connexion.close()


def profil(nom="Marie Dupont", url=URL_MARIE, **extra):
    base = {
        "nom": nom,
        "url": url,
        "localisation": "Paris",
        "titre": "Coach business certifiee ICF",
    }
    base.update(extra)
    return base


def lire_csv(chemin):
    with open(chemin, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_colonnes_du_magasin_alignees_sur_l_export_csv():
    # The CSV is a view of the store: a column added on one side without the
    # other would silently drop data at export time. The derived columns
    # (POC-015) are computed at export and deliberately absent from the store.
    # A column exported under another name (score -> score_titre) maps back
    # through CHAMPS_RENOMMES.
    stockees = [
        CHAMPS_RENOMMES.get(c, c) for c in PROFILE_CSV_FIELDS if c not in DERIVED_CSV_FIELDS
    ]
    assert PROFILE_COLUMNS == stockees


def test_ouvrir_magasin_est_idempotent(tmp_path):
    chemin = tmp_path / "profils.db"

    premiere = ouvrir_magasin(chemin)
    enregistrer_profils(premiere, [profil()])
    premiere.close()

    seconde = ouvrir_magasin(chemin)
    try:
        assert urls_connues(seconde) == {URL_MARIE}
    finally:
        seconde.close()


def test_enregistrer_profils_insere_les_nouveaux(conn):
    resultat = enregistrer_profils(conn, [profil(), profil(nom="Jean Martin", url=URL_JEAN)])

    assert resultat.nouveaux == [URL_MARIE, URL_JEAN]
    assert urls_connues(conn) == {URL_MARIE, URL_JEAN}


def test_enregistrer_profils_ne_duplique_pas_une_url_deja_connue(conn):
    enregistrer_profils(conn, [profil()])

    resultat = enregistrer_profils(conn, [profil()])

    assert resultat.nouveaux == []
    assert resultat.deja_connus == [URL_MARIE]
    assert len(lister_profils(conn)) == 1


def test_enregistrer_profils_normalise_l_url_comme_cle(conn):
    enregistrer_profils(conn, [profil()])

    resultat = enregistrer_profils(conn, [profil(url=f"{URL_MARIE}?miniProfileUrn=abc&trk=x")])

    assert resultat.nouveaux == []
    assert len(lister_profils(conn)) == 1


def test_enregistrer_profils_ignore_une_ligne_sans_url(conn):
    resultat = enregistrer_profils(conn, [profil(url="")])

    assert resultat.sans_url == 1
    assert lister_profils(conn) == []


def test_enregistrer_profils_ne_remplace_jamais_un_champ_rempli_par_du_vide(conn):
    enregistrer_profils(conn, [profil(email="marie@example.com")])

    enregistrer_profils(conn, [profil(email="")])

    assert lister_profils(conn)[0]["email"] == "marie@example.com"


def test_enregistrer_profils_complete_un_champ_reste_vide(conn):
    enregistrer_profils(conn, [profil()])

    enregistrer_profils(conn, [profil(email="marie@example.com")])

    assert lister_profils(conn)[0]["email"] == "marie@example.com"


def test_enregistrer_profils_fige_la_date_de_collecte(conn):
    enregistrer_profils(conn, [profil()], date_collecte="2026-08-01")

    enregistrer_profils(conn, [profil()], date_collecte="2026-08-26")

    assert lister_profils(conn)[0]["date_collecte"] == "2026-08-01"


def test_un_nouveau_run_ne_perd_aucun_profil_deja_collecte(conn):
    enregistrer_profils(conn, [profil()])

    enregistrer_profils(conn, [profil(nom="Jean Martin", url=URL_JEAN)])

    assert {p["url"] for p in lister_profils(conn)} == {URL_MARIE, URL_JEAN}


def test_marquer_ne_plus_traiter_garde_l_url_dans_les_urls_connues(conn):
    # RGPD right to object: the profile stays known so it is never re-extracted.
    enregistrer_profils(conn, [profil()])

    assert marquer_ne_plus_traiter(conn, URL_MARIE) is True
    assert URL_MARIE in urls_connues(conn)


def test_marquer_ne_plus_traiter_exclut_le_profil_de_l_export(conn):
    enregistrer_profils(conn, [profil(), profil(nom="Jean Martin", url=URL_JEAN)])

    marquer_ne_plus_traiter(conn, URL_MARIE)

    assert [p["url"] for p in lister_profils(conn)] == [URL_JEAN]
    assert len(lister_profils(conn, inclure_ne_plus_traiter=True)) == 2


def test_marquer_ne_plus_traiter_signale_une_url_inconnue(conn):
    assert marquer_ne_plus_traiter(conn, URL_MARIE) is False


def test_mettre_a_jour_scoring_ecrit_les_colonnes_de_score(conn):
    enregistrer_profils(conn, [profil()])

    mis_a_jour = mettre_a_jour_scoring(
        conn,
        [{"url": URL_MARIE, "categorie": "coach_business", "score": "85", "justification": "ok"}],
    )

    stocke = lister_profils(conn)[0]
    assert mis_a_jour == 1
    assert (stocke["categorie"], stocke["score"], stocke["justification"]) == (
        "coach_business",
        "85",
        "ok",
    )


def test_mettre_a_jour_scoring_ne_touche_pas_au_commentaire_client(conn):
    enregistrer_profils(conn, [profil(commentaire_client="profil pertinent")])

    mettre_a_jour_scoring(conn, [{"url": URL_MARIE, "categorie": "x", "score": "0"}])

    assert lister_profils(conn)[0]["commentaire_client"] == "profil pertinent"


def ecrire_csv_annote(chemin, lignes):
    """Write a CSV the way the client hands it back to us."""
    export_profiles_to_csv(lignes, chemin)
    return chemin


def test_importer_commentaires_ajoute_le_retour_client(conn, tmp_path):
    enregistrer_profils(conn, [profil()])
    chemin = ecrire_csv_annote(
        tmp_path / "annote.csv", [profil(commentaire_client="tres pertinent")]
    )

    rapport = importer_commentaires_csv(conn, chemin)

    assert rapport.commentaires_ajoutes == [URL_MARIE]
    assert lister_profils(conn)[0]["commentaire_client"] == "tres pertinent"


def test_importer_commentaires_ne_vide_jamais_un_commentaire_stocke(conn, tmp_path):
    enregistrer_profils(conn, [profil(commentaire_client="tres pertinent")])
    chemin = ecrire_csv_annote(tmp_path / "annote.csv", [profil(commentaire_client="")])

    importer_commentaires_csv(conn, chemin)

    assert lister_profils(conn)[0]["commentaire_client"] == "tres pertinent"


def test_importer_commentaires_le_retour_client_prime_et_la_substitution_est_signalee(
    conn, tmp_path
):
    enregistrer_profils(conn, [profil(commentaire_client="ancien avis")])
    chemin = ecrire_csv_annote(tmp_path / "annote.csv", [profil(commentaire_client="nouvel avis")])

    rapport = importer_commentaires_csv(conn, chemin)

    assert rapport.commentaires_remplaces == [(URL_MARIE, "ancien avis", "nouvel avis")]
    assert lister_profils(conn)[0]["commentaire_client"] == "nouvel avis"


def test_importer_commentaires_ne_cree_pas_un_profil_inconnu(conn, tmp_path):
    chemin = ecrire_csv_annote(tmp_path / "annote.csv", [profil(commentaire_client="avis")])

    rapport = importer_commentaires_csv(conn, chemin)

    assert rapport.urls_inconnues == [URL_MARIE]
    assert lister_profils(conn) == []


def test_importer_enregistre_une_opposition_exprimee_dans_le_csv(conn, tmp_path):
    enregistrer_profils(conn, [profil()])
    chemin = ecrire_csv_annote(tmp_path / "annote.csv", [profil(ne_plus_traiter="1")])

    rapport = importer_commentaires_csv(conn, chemin)

    assert rapport.oppositions_ajoutees == [URL_MARIE]
    assert lister_profils(conn) == []
    assert URL_MARIE in urls_connues(conn)


def test_importer_ne_leve_jamais_une_opposition_existante(conn, tmp_path):
    enregistrer_profils(conn, [profil()])
    marquer_ne_plus_traiter(conn, URL_MARIE)
    chemin = ecrire_csv_annote(tmp_path / "annote.csv", [profil(ne_plus_traiter="0")])

    importer_commentaires_csv(conn, chemin)

    assert lister_profils(conn) == []


def test_aller_retour_complet_du_retour_client(conn, tmp_path):
    """Critere d'acceptation 4 : export -> annotation -> re-import -> nouveau scoring.

    C'est exactement ce que POC-003 ne pouvait pas verifier : la protection de
    scorer_profils y etait testee sur un dictionnaire construit a la main, sur
    un chemin de donnees qui n'existait pas.
    """
    regles = charger_regles()
    enregistrer_profils(conn, [profil(), profil(nom="Jean Martin", url=URL_JEAN)])
    export = tmp_path / "profils_scores.csv"

    # 1. Premier run de scoring, exporte pour le client.
    premier = scorer_profils(lister_profils(conn), regles)
    mettre_a_jour_scoring(conn, premier)
    export_profiles_to_csv(premier, export)
    assert all(ligne["commentaire_client"] == "" for ligne in lire_csv(export))

    # 2. Le client annote le CSV et nous le renvoie.
    annote = lire_csv(export)
    for ligne in annote:
        if ligne["url"] == URL_MARIE:
            ligne["commentaire_client"] = "exactement le profil recherche"
    export_profiles_to_csv(annote, export)

    # 3. Re-import du retour client dans le magasin.
    importer_commentaires_csv(conn, export)

    # 4. Nouveau run de scoring complet, puis re-export.
    second = scorer_profils(lister_profils(conn), regles)
    mettre_a_jour_scoring(conn, second)
    export_profiles_to_csv(second, export)

    final = {ligne["url"]: ligne for ligne in lire_csv(export)}
    assert final[URL_MARIE]["commentaire_client"] == "exactement le profil recherche"
    assert final[URL_JEAN]["commentaire_client"] == ""
    assert final[URL_MARIE]["score_titre"] != ""


# --- POC-009 : migration de schema, marqueurs de reliquat, statut de validation ---

# The store exactly as POC-006 left it: 13 columns, PRAGMA user_version = 1.
# Written out in full on purpose - a migration test that builds its "before"
# state from the current code tests nothing.
_SCHEMA_V1 = """
CREATE TABLE profils (
    url                TEXT PRIMARY KEY,
    nom                TEXT NOT NULL DEFAULT '',
    localisation       TEXT NOT NULL DEFAULT '',
    titre              TEXT NOT NULL DEFAULT '',
    email              TEXT NOT NULL DEFAULT '',
    email_web          TEXT NOT NULL DEFAULT '',
    site_web           TEXT NOT NULL DEFAULT '',
    categorie          TEXT NOT NULL DEFAULT '',
    score              TEXT NOT NULL DEFAULT '',
    justification      TEXT NOT NULL DEFAULT '',
    commentaire_client TEXT NOT NULL DEFAULT '',
    date_collecte      TEXT NOT NULL,
    ne_plus_traiter    INTEGER NOT NULL DEFAULT 0
);
"""


def creer_magasin_v1(chemin):
    """Build a pre-POC-009 store holding one fully filled profile."""
    connexion = sqlite3.connect(chemin)
    connexion.executescript(_SCHEMA_V1)
    connexion.execute("PRAGMA user_version = 1")
    connexion.execute(
        "INSERT INTO profils (url, nom, titre, score, commentaire_client, date_collecte) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (URL_MARIE, "Marie Dupont", "Coach business", "75", "retour client", "2026-07-03"),
    )
    connexion.commit()
    connexion.close()
    return chemin


def test_migration_ajoute_les_colonnes_poc009_a_un_magasin_v1(tmp_path):
    chemin = creer_magasin_v1(tmp_path / "profils.db")

    connexion = ouvrir_magasin(chemin)
    try:
        colonnes = {row["name"] for row in connexion.execute("PRAGMA table_info(profils)")}
        assert {
            "date_visite_email",
            "date_enrichissement_web",
            "statut_coordonnees",
        } <= colonnes
        assert connexion.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    finally:
        connexion.close()


def test_migration_ne_touche_a_aucune_donnee_existante(tmp_path):
    chemin = creer_magasin_v1(tmp_path / "profils.db")

    connexion = ouvrir_magasin(chemin)
    try:
        stocke = lister_profils(connexion)[0]
    finally:
        connexion.close()

    assert stocke["nom"] == "Marie Dupont"
    assert stocke["score"] == "75"
    assert stocke["commentaire_client"] == "retour client"
    assert stocke["date_collecte"] == "2026-07-03"
    # On the rows already there, "empty" reads as "never attempted" - which is
    # exactly true, and is the whole point of the new columns.
    assert stocke["date_visite_email"] == ""
    assert stocke["date_enrichissement_web"] == ""
    assert stocke["statut_coordonnees"] == ""


def test_migration_signale_les_colonnes_ajoutees_puis_est_idempotente(tmp_path):
    chemin = creer_magasin_v1(tmp_path / "profils.db")
    connexion = sqlite3.connect(chemin)
    connexion.row_factory = sqlite3.Row

    try:
        # A v1 store goes through every later version in one call, in order.
        assert migrer_schema(connexion) == [
            "date_visite_email",
            "date_enrichissement_web",
            "statut_coordonnees",
            *PARCOURS_COLUMNS,
            *INDICATEURS_FIGES_COLUMNS,
        ]
        # Re-running must be a no-op, not a duplicate-column error.
        assert migrer_schema(connexion) == []
    finally:
        connexion.close()


def test_magasin_neuf_est_deja_en_derniere_version(conn):
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    assert migrer_schema(conn) == []


# --- POC-016 : migration v3, texte du parcours hors export ---

# The store exactly as POC-009 left it: 16 columns, PRAGMA user_version = 2.
# Written out in full, same reason as _SCHEMA_V1.
_SCHEMA_V2 = """
CREATE TABLE profils (
    url                     TEXT PRIMARY KEY,
    nom                     TEXT NOT NULL DEFAULT '',
    localisation            TEXT NOT NULL DEFAULT '',
    titre                   TEXT NOT NULL DEFAULT '',
    email                   TEXT NOT NULL DEFAULT '',
    email_web               TEXT NOT NULL DEFAULT '',
    site_web                TEXT NOT NULL DEFAULT '',
    categorie               TEXT NOT NULL DEFAULT '',
    score                   TEXT NOT NULL DEFAULT '',
    justification           TEXT NOT NULL DEFAULT '',
    commentaire_client      TEXT NOT NULL DEFAULT '',
    date_collecte           TEXT NOT NULL,
    ne_plus_traiter         INTEGER NOT NULL DEFAULT 0,
    date_visite_email       TEXT NOT NULL DEFAULT '',
    date_enrichissement_web TEXT NOT NULL DEFAULT '',
    statut_coordonnees      TEXT NOT NULL DEFAULT ''
);
"""

_LIGNE_V2 = {
    "url": URL_MARIE,
    "nom": "Marie Dupont",
    "localisation": "Lyon",
    "titre": "Coach business",
    "email": "marie@exemple.fr",
    "email_web": "contact@exemple.fr",
    "site_web": "https://exemple.fr",
    "categorie": "coach_business",
    "score": "75",
    "justification": "base_coach +20",
    "commentaire_client": "Excellent profil, ancien DG",
    "date_collecte": "2026-08-26",
    "ne_plus_traiter": 0,
    "date_visite_email": "2026-08-28",
    "date_enrichissement_web": "2026-08-28",
    "statut_coordonnees": "valide",
}


def creer_magasin_v2(chemin, colonnes_en_plus=()):
    """Build a POC-009 store holding one profile with every v2 column filled."""
    connexion = sqlite3.connect(chemin)
    connexion.executescript(_SCHEMA_V2)
    for declaration in colonnes_en_plus:
        connexion.execute(f"ALTER TABLE profils ADD COLUMN {declaration}")
    connexion.execute("PRAGMA user_version = 2")
    colonnes = list(_LIGNE_V2)
    connexion.execute(
        f"INSERT INTO profils ({', '.join(colonnes)}) "
        f"VALUES ({', '.join(':' + c for c in colonnes)})",
        _LIGNE_V2,
    )
    connexion.commit()
    connexion.close()
    return chemin


def _connexion(chemin):
    connexion = sqlite3.connect(chemin)
    connexion.row_factory = sqlite3.Row
    return connexion


def test_migration_v3_ajoute_exactement_les_colonnes_du_parcours(tmp_path):
    connexion = _connexion(creer_magasin_v2(tmp_path / "profils.db"))
    try:
        assert migrer_schema(connexion) == PARCOURS_COLUMNS + INDICATEURS_FIGES_COLUMNS
        assert connexion.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
        colonnes = [row["name"] for row in connexion.execute("PRAGMA table_info(profils)")]
        assert colonnes == list(_LIGNE_V2) + PARCOURS_COLUMNS + INDICATEURS_FIGES_COLUMNS
    finally:
        connexion.close()


def test_migration_v3_ne_touche_a_aucune_colonne_v2(tmp_path):
    chemin = creer_magasin_v2(tmp_path / "profils.db")

    connexion = ouvrir_magasin(chemin)
    try:
        ligne = dict(connexion.execute("SELECT * FROM profils").fetchone())
    finally:
        connexion.close()

    assert {c: ligne[c] for c in _LIGNE_V2} == _LIGNE_V2
    # On the rows already there, "empty" reads as "not read yet": exactly true.
    assert {c: ligne[c] for c in PARCOURS_COLUMNS} == dict.fromkeys(PARCOURS_COLUMNS, "")


def test_migration_v3_est_idempotente(tmp_path):
    connexion = _connexion(creer_magasin_v2(tmp_path / "profils.db"))
    try:
        assert migrer_schema(connexion) == PARCOURS_COLUMNS + INDICATEURS_FIGES_COLUMNS
        assert migrer_schema(connexion) == []
        assert connexion.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
    finally:
        connexion.close()


def test_migration_v3_complete_un_magasin_migre_en_partie_a_la_main(tmp_path):
    chemin = creer_magasin_v2(
        tmp_path / "profils.db",
        colonnes_en_plus=["texte_experience TEXT NOT NULL DEFAULT ''"],
    )
    connexion = _connexion(chemin)
    try:
        assert migrer_schema(connexion) == [
            "texte_infos",
            "date_lecture_parcours",
            *COMPLEMENT_COLUMNS,
            *INDICATEURS_FIGES_COLUMNS,
        ]
    finally:
        connexion.close()


def test_texte_du_parcours_absent_des_exports(conn):
    # The raw text stays in the local store: it must never reach the CSV or
    # the xlsx sent to the client (client decision, 03/11/2026).
    assert not set(PARCOURS_COLUMNS) & set(PROFILE_CSV_FIELDS)
    assert not set(PARCOURS_COLUMNS) & set(PROFILE_COLUMNS)

    enregistrer_profils(conn, [profil()])
    conn.execute(
        "UPDATE profils SET texte_experience = 'Coach depuis 2015', "
        "date_lecture_parcours = '2026-11-09'"
    )
    assert not set(PARCOURS_COLUMNS) & set(lister_profils(conn)[0])


def test_collecte_n_ecrit_jamais_le_texte_du_parcours(conn):
    enregistrer_profils(conn, [profil()])
    conn.execute("UPDATE profils SET texte_experience = 'Coach depuis 2015'")

    enregistrer_profils(conn, [profil(texte_experience="", texte_infos="injecte")])

    ligne = conn.execute("SELECT texte_experience, texte_infos FROM profils").fetchone()
    assert (ligne["texte_experience"], ligne["texte_infos"]) == ("Coach depuis 2015", "")


def test_visite_sans_email_marque_quand_meme_le_profil(conn):
    enregistrer_profils(conn, [profil()])

    rapport = enregistrer_email_linkedin(
        conn, [{"url": URL_MARIE, "email": ""}], date_visite="2026-08-28"
    )

    stocke = lister_profils(conn)[0]
    assert stocke["email"] == ""
    assert stocke["date_visite_email"] == "2026-08-28"
    assert rapport.profils_traites == [URL_MARIE]
    assert rapport.coordonnees_trouvees == []
    # Marking a fruitless visit is what makes the backlog shrink: before
    # POC-009 an empty email meant "not visited" and "no public email" alike.
    assert profils_a_visiter(lister_profils(conn)) == []


def test_visite_avec_email_ecrit_l_email_sans_statut_de_validation(conn):
    enregistrer_profils(conn, [profil()])

    enregistrer_email_linkedin(
        conn, [{"url": URL_MARIE, "email": "marie@example.com"}], date_visite="2026-08-28"
    )

    stocke = lister_profils(conn)[0]
    assert stocke["email"] == "marie@example.com"
    assert stocke["date_visite_email"] == "2026-08-28"
    # The person published that address on their own profile: it is a fact,
    # not a candidate awaiting review.
    assert stocke["statut_coordonnees"] == ""


def test_enrichissement_web_enregistre_une_trouvaille_comme_candidate(conn):
    enregistrer_profils(conn, [profil()])

    rapport = enregistrer_coordonnees_web(
        conn,
        [{"url": URL_MARIE, "email_web": "marie@mycoach.fr", "site_web": "mycoach.fr"}],
        date_enrichissement="2026-08-28",
    )

    stocke = lister_profils(conn)[0]
    assert stocke["email_web"] == "marie@mycoach.fr"
    assert stocke["site_web"] == "mycoach.fr"
    # Never valide: the measured relevance rate is 1 true positive out of 25.
    assert stocke["statut_coordonnees"] == STATUT_CANDIDAT
    assert stocke["date_enrichissement_web"] == "2026-08-28"
    assert rapport.coordonnees_trouvees == [URL_MARIE]


def test_enrichissement_sans_resultat_marque_sans_donner_de_statut(conn):
    enregistrer_profils(conn, [profil()])

    enregistrer_coordonnees_web(
        conn,
        [{"url": URL_MARIE, "email_web": "", "site_web": ""}],
        date_enrichissement="2026-08-28",
    )

    stocke = lister_profils(conn)[0]
    assert stocke["statut_coordonnees"] == ""
    assert stocke["date_enrichissement_web"] == "2026-08-28"
    # One Brave Search call already spent on this profile: never spend a
    # second one on the same result.
    assert profils_a_enrichir(lister_profils(conn)) == []


def test_un_run_ne_retrograde_jamais_un_statut_tranche_par_un_humain(conn, tmp_path):
    enregistrer_profils(conn, [profil()])
    enregistrer_coordonnees_web(
        conn,
        [{"url": URL_MARIE, "email_web": "vrai@mycoach.fr", "site_web": "mycoach.fr"}],
        date_enrichissement="2026-07-10",
    )
    chemin = ecrire_csv_annote(
        tmp_path / "relu.csv", [{"url": URL_MARIE, "statut_coordonnees": "valide"}]
    )
    importer_commentaires_csv(conn, chemin)

    rapport = enregistrer_coordonnees_web(
        conn,
        [{"url": URL_MARIE, "email_web": "faux@agence.fr", "site_web": "agence.fr"}],
        date_enrichissement="2026-08-28",
    )

    stocke = lister_profils(conn)[0]
    assert stocke["statut_coordonnees"] == STATUT_VALIDE
    assert stocke["email_web"] == "vrai@mycoach.fr"
    assert stocke["site_web"] == "mycoach.fr"
    assert rapport.figes_par_statut == [URL_MARIE]
    # Still stamped, so a reviewed profile leaves the backlog for good.
    assert stocke["date_enrichissement_web"] == "2026-08-28"


def test_un_profil_rejete_n_est_jamais_repropose_par_un_run(conn, tmp_path):
    enregistrer_profils(conn, [profil()])
    enregistrer_coordonnees_web(
        conn, [{"url": URL_MARIE, "email_web": "urgent@lafrenchcom.fr", "site_web": ""}]
    )
    chemin = ecrire_csv_annote(
        tmp_path / "relu.csv", [{"url": URL_MARIE, "statut_coordonnees": "rejete"}]
    )
    importer_commentaires_csv(conn, chemin)

    enregistrer_coordonnees_web(
        conn, [{"url": URL_MARIE, "email_web": "urgent@lafrenchcom.fr", "site_web": ""}]
    )

    assert lister_profils(conn)[0]["statut_coordonnees"] == STATUT_REJETE


def test_valeur_entrante_vide_ne_blanchit_pas_une_coordonnee_stockee(conn):
    enregistrer_profils(conn, [profil()])
    enregistrer_coordonnees_web(
        conn, [{"url": URL_MARIE, "email_web": "marie@mycoach.fr", "site_web": "mycoach.fr"}]
    )

    enregistrer_coordonnees_web(conn, [{"url": URL_MARIE, "email_web": "", "site_web": ""}])

    stocke = lister_profils(conn)[0]
    assert stocke["email_web"] == "marie@mycoach.fr"
    assert stocke["site_web"] == "mycoach.fr"


def test_une_valeur_remplacee_est_signalee_et_jamais_silencieuse(conn):
    enregistrer_profils(conn, [profil()])
    enregistrer_email_linkedin(conn, [{"url": URL_MARIE, "email": "ancien@example.com"}])

    rapport = enregistrer_email_linkedin(
        conn, [{"url": URL_MARIE, "email": "nouveau@example.com"}]
    )

    assert rapport.valeurs_remplacees == [
        (URL_MARIE, "email", "ancien@example.com", "nouveau@example.com")
    ]
    assert lister_profils(conn)[0]["email"] == "nouveau@example.com"


def test_une_url_inconnue_n_est_pas_creee_par_une_ecriture_de_coordonnees(conn):
    rapport = enregistrer_email_linkedin(conn, [{"url": URL_JEAN, "email": "jean@example.com"}])

    assert rapport.urls_inconnues == [URL_JEAN]
    assert lister_profils(conn) == []


def test_profils_a_visiter_ne_garde_que_les_profils_jamais_visites():
    # Pure function over listed rows: no database, no browser, no network.
    profils = [
        {"url": URL_MARIE, "date_visite_email": ""},
        {"url": URL_JEAN, "date_visite_email": "2026-08-28"},
    ]

    assert [p["url"] for p in profils_a_visiter(profils)] == [URL_MARIE]


def test_profils_a_enrichir_ne_garde_que_les_profils_jamais_enrichis():
    profils = [
        {"url": URL_MARIE, "date_enrichissement_web": ""},
        {"url": URL_JEAN, "date_enrichissement_web": "2026-08-28"},
    ]

    assert [p["url"] for p in profils_a_enrichir(profils)] == [URL_MARIE]


def test_un_statut_non_reconnu_est_refuse_et_signale(conn, tmp_path):
    enregistrer_profils(conn, [profil()])
    chemin = ecrire_csv_annote(
        tmp_path / "relu.csv", [{"url": URL_MARIE, "statut_coordonnees": "peut-etre"}]
    )

    rapport = importer_commentaires_csv(conn, chemin)

    assert rapport.statuts_refuses == [(URL_MARIE, "peut-etre")]
    assert lister_profils(conn)[0]["statut_coordonnees"] == ""


def test_un_statut_vide_dans_le_csv_ne_leve_pas_une_decision_existante(conn, tmp_path):
    enregistrer_profils(conn, [profil()])
    valide = ecrire_csv_annote(
        tmp_path / "valide.csv", [{"url": URL_MARIE, "statut_coordonnees": "valide"}]
    )
    importer_commentaires_csv(conn, valide)

    vide = ecrire_csv_annote(tmp_path / "vide.csv", [{"url": URL_MARIE}])
    rapport = importer_commentaires_csv(conn, vide)

    assert lister_profils(conn)[0]["statut_coordonnees"] == STATUT_VALIDE
    assert rapport.statuts_tranches == []


# --- POC-016 step 7: career-path reading -------------------------------------

URL_PAUL = "https://www.linkedin.com/in/paul-durand"


def _colonnes_hors_parcours(conn, url):
    ligne = conn.execute("SELECT * FROM profils WHERE url = :url", {"url": url}).fetchone()
    return {k: ligne[k] for k in ligne.keys() if k not in PARCOURS_COLUMNS}


def test_profils_a_lire_ecarte_les_opposes_et_les_deja_lus(conn):
    enregistrer_profils(conn, [profil(), profil(nom="Jean Martin", url=URL_JEAN)])
    enregistrer_profils(conn, [profil(nom="Paul Durand", url=URL_PAUL)])
    marquer_ne_plus_traiter(conn, URL_JEAN)
    enregistrer_lecture_parcours(conn, URL_PAUL, "Coach", "", date_lecture="2026-11-10")

    assert [p["url"] for p in profils_a_lire(conn)] == [URL_MARIE]


def test_profils_a_lire_sans_seuil_et_lot_1_d_abord(conn):
    # No score threshold (decision D1): a profile scored 0 is read too.
    enregistrer_profils(conn, [profil(score="0")], date_collecte="2026-10-07")
    enregistrer_profils(
        conn, [profil(nom="Zoe Petit", url=URL_JEAN, score="100")], date_collecte="2026-07-03"
    )

    a_lire = profils_a_lire(conn)

    assert [p["url"] for p in a_lire] == [URL_JEAN, URL_MARIE]
    assert set(a_lire[0]) == {"url", "nom", "titre", "score", "date_collecte"}


def test_lecture_ecrit_le_texte_et_la_date(conn):
    enregistrer_profils(conn, [profil()])

    statut = enregistrer_lecture_parcours(
        conn, URL_MARIE, " Coach depuis 2015 ", "J'accompagne", date_lecture="2026-11-10"
    )

    ligne = conn.execute(
        "SELECT texte_experience, texte_infos, date_lecture_parcours FROM profils"
    ).fetchone()
    assert statut == LECTURE_ECRITE
    assert tuple(ligne) == ("Coach depuis 2015", "J'accompagne", "2026-11-10")


def test_lecture_vide_pose_quand_meme_la_date(conn):
    # "Read, nothing found" is not "not read yet": the profile leaves the backlog.
    enregistrer_profils(conn, [profil()])

    statut = enregistrer_lecture_parcours(conn, URL_MARIE, "", "", date_lecture="2026-11-10")

    assert statut == LECTURE_ECRITE
    assert conn.execute("SELECT date_lecture_parcours FROM profils").fetchone()[0] == "2026-11-10"
    assert profils_a_lire(conn) == []


def test_lecture_ne_touche_aucune_autre_colonne(conn, tmp_path):
    enregistrer_profils(conn, [profil(score="65", categorie="coach_business_indifferencie")])
    chemin = tmp_path / "retour.csv"
    ecrire_csv_annote(chemin, [{"url": URL_MARIE, "commentaire_client": "bon"}])
    importer_commentaires_csv(conn, chemin)
    enregistrer_email_linkedin(conn, [{"url": URL_MARIE, "email": ""}], date_visite="2026-08-28")
    avant = _colonnes_hors_parcours(conn, URL_MARIE)

    enregistrer_lecture_parcours(conn, URL_MARIE, "Coach", "Infos", date_lecture="2026-11-10")

    apres = _colonnes_hors_parcours(conn, URL_MARIE)
    assert apres == avant
    assert apres["commentaire_client"] == "bon"


def test_lecture_ne_reecrit_jamais_un_profil_deja_lu(conn):
    enregistrer_profils(conn, [profil()])
    enregistrer_lecture_parcours(conn, URL_MARIE, "Premier", "", date_lecture="2026-11-10")

    statut = enregistrer_lecture_parcours(conn, URL_MARIE, "Second", "x", date_lecture="2026-11-11")

    ligne = conn.execute(
        "SELECT texte_experience, texte_infos, date_lecture_parcours FROM profils"
    ).fetchone()
    assert statut == LECTURE_DEJA_LUE
    assert tuple(ligne) == ("Premier", "", "2026-11-10")


def test_lecture_n_ecrit_jamais_un_profil_oppose(conn):
    enregistrer_profils(conn, [profil()])
    marquer_ne_plus_traiter(conn, URL_MARIE)

    statut = enregistrer_lecture_parcours(conn, URL_MARIE, "Coach", "", date_lecture="2026-11-10")

    ligne = conn.execute("SELECT texte_experience, date_lecture_parcours FROM profils").fetchone()
    assert statut == LECTURE_OPPOSE
    assert tuple(ligne) == ("", "")


def test_lecture_d_une_url_inconnue_ne_cree_rien(conn):
    statut = enregistrer_lecture_parcours(conn, URL_MARIE, "Coach", "")

    assert statut == LECTURE_URL_INCONNUE
    assert conn.execute("SELECT COUNT(*) FROM profils").fetchone()[0] == 0


def test_lecture_normalise_l_url(conn):
    enregistrer_profils(conn, [profil()])

    statut = enregistrer_lecture_parcours(
        conn, URL_MARIE + "?miniProfileUrn=x#top", "Coach", "", date_lecture="2026-11-10"
    )

    assert statut == LECTURE_ECRITE
    assert profils_a_lire(conn) == []


def test_lecture_est_commitee_profil_par_profil(tmp_path):
    # A run stopped midway must keep what it already read: every write commits.
    chemin = tmp_path / "profils.db"
    conn = ouvrir_magasin(chemin)
    enregistrer_profils(conn, [profil()])
    enregistrer_lecture_parcours(conn, URL_MARIE, "Coach", "", date_lecture="2026-11-10")

    autre = sqlite3.connect(chemin)
    try:
        assert autre.execute("SELECT date_lecture_parcours FROM profils").fetchone()[0] == (
            "2026-11-10"
        )
    finally:
        autre.close()
        conn.close()


# --- POC-016 step 7 bis: migration v4, complementary reading -----------------

_V3_EN_PLUS = (
    "texte_experience TEXT NOT NULL DEFAULT ''",
    "texte_infos TEXT NOT NULL DEFAULT ''",
    "date_lecture_parcours TEXT NOT NULL DEFAULT ''",
)


def creer_magasin_v3(chemin):
    """A v3 store holding one profile already read (first reading filled)."""
    creer_magasin_v2(chemin, colonnes_en_plus=_V3_EN_PLUS)
    connexion = sqlite3.connect(chemin)
    connexion.execute(
        "UPDATE profils SET texte_experience = 'Coach', texte_infos = 'Infos', "
        "date_lecture_parcours = '2026-11-09'"
    )
    connexion.execute("PRAGMA user_version = 3")
    connexion.commit()
    connexion.close()
    return chemin


def test_migration_v4_ajoute_les_colonnes_du_complement_sans_toucher_au_reste(tmp_path):
    connexion = _connexion(creer_magasin_v3(tmp_path / "profils.db"))
    try:
        avant = dict(connexion.execute("SELECT * FROM profils").fetchone())
        assert migrer_schema(connexion) == COMPLEMENT_COLUMNS + INDICATEURS_FIGES_COLUMNS
        assert migrer_schema(connexion) == []
        assert connexion.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
        apres = dict(connexion.execute("SELECT * FROM profils").fetchone())
    finally:
        connexion.close()

    assert {c: apres[c] for c in avant} == avant
    assert {c: apres[c] for c in COMPLEMENT_COLUMNS} == dict.fromkeys(COMPLEMENT_COLUMNS, "")


def test_texte_du_complement_absent_des_exports(conn):
    assert not set(COMPLEMENT_COLUMNS) & set(PROFILE_CSV_FIELDS)
    assert set(COMPLEMENT_COLUMNS) <= set(PARCOURS_COLUMNS)
    enregistrer_profils(conn, [profil()])
    enregistrer_lecture_parcours(conn, URL_MARIE, "Coach", "", date_lecture="2026-11-09")
    enregistrer_lecture_complementaire(conn, URL_MARIE, "Coach complet", "", "2026-11-11")
    assert not set(COMPLEMENT_COLUMNS) & set(lister_profils(conn)[0])


def _premiere_lecture(conn, url=URL_MARIE):
    return tuple(
        conn.execute(
            "SELECT texte_experience, texte_infos, date_lecture_parcours FROM profils "
            "WHERE url = :url",
            {"url": url},
        ).fetchone()
    )


def _complement(conn, url=URL_MARIE):
    return tuple(
        conn.execute(
            f"SELECT {', '.join(COMPLEMENT_COLUMNS)} FROM profils WHERE url = :url",
            {"url": url},
        ).fetchone()
    )


def test_complement_ecrit_a_cote_sans_toucher_la_premiere_lecture(conn):
    enregistrer_profils(conn, [profil()])
    enregistrer_lecture_parcours(conn, URL_MARIE, "Premier", "Infos", date_lecture="2026-11-09")
    avant = _colonnes_hors_parcours(conn, URL_MARIE)

    statut = enregistrer_lecture_complementaire(
        conn, URL_MARIE + "?x=1", " Complet ", "Infos completes", date_lecture="2026-11-11"
    )

    assert statut == LECTURE_ECRITE
    assert _premiere_lecture(conn) == ("Premier", "Infos", "2026-11-09")
    assert _complement(conn) == ("Complet", "Infos completes", "2026-11-11")
    assert _colonnes_hors_parcours(conn, URL_MARIE) == avant


def test_complement_vide_pose_quand_meme_la_date(conn):
    enregistrer_profils(conn, [profil()])
    enregistrer_lecture_parcours(conn, URL_MARIE, "", "", date_lecture="2026-11-09")

    assert enregistrer_lecture_complementaire(conn, URL_MARIE, "", "", "2026-11-11") == (
        LECTURE_ECRITE
    )
    assert _complement(conn) == ("", "", "2026-11-11")
    assert profils_a_completer(conn, [URL_MARIE]) == []


def test_complement_refuse_un_profil_jamais_lu(conn):
    enregistrer_profils(conn, [profil()])

    assert enregistrer_lecture_complementaire(conn, URL_MARIE, "x", "", "2026-11-11") == (
        LECTURE_NON_LUE
    )
    assert _complement(conn) == ("", "", "")


def test_complement_n_est_jamais_reecrit(conn):
    enregistrer_profils(conn, [profil()])
    enregistrer_lecture_parcours(conn, URL_MARIE, "Premier", "", date_lecture="2026-11-09")
    enregistrer_lecture_complementaire(conn, URL_MARIE, "Complet", "", "2026-11-11")

    statut = enregistrer_lecture_complementaire(conn, URL_MARIE, "Autre", "x", "2026-11-12")

    assert statut == LECTURE_DEJA_COMPLETEE
    assert _complement(conn) == ("Complet", "", "2026-11-11")


def test_complement_refuse_un_oppose_et_une_url_inconnue(conn):
    enregistrer_profils(conn, [profil()])
    enregistrer_lecture_parcours(conn, URL_MARIE, "Premier", "", date_lecture="2026-11-09")
    marquer_ne_plus_traiter(conn, URL_MARIE)

    assert enregistrer_lecture_complementaire(conn, URL_MARIE, "x", "", "2026-11-11") == (
        LECTURE_OPPOSE
    )
    assert enregistrer_lecture_complementaire(conn, URL_JEAN, "x", "", "2026-11-11") == (
        LECTURE_URL_INCONNUE
    )
    assert _complement(conn) == ("", "", "")


def test_profils_a_completer_suit_la_liste_et_ecarte_les_non_dus(conn):
    enregistrer_profils(conn, [profil(), profil(nom="Jean Martin", url=URL_JEAN)])
    enregistrer_profils(conn, [profil(nom="Paul Durand", url=URL_PAUL)])
    for url in (URL_MARIE, URL_JEAN):
        enregistrer_lecture_parcours(conn, url, "Coach", "", date_lecture="2026-11-09")
    enregistrer_lecture_complementaire(conn, URL_MARIE, "Complet", "", "2026-11-11")
    # Paul never read: not due. Marie already completed: not due.

    a_completer = profils_a_completer(
        conn, [URL_PAUL, URL_JEAN + "?x", URL_MARIE, "https://www.linkedin.com/in/inconnu"]
    )

    assert [p["url"] for p in a_completer] == [URL_JEAN]
    assert set(a_completer[0]) == {"url", "nom", "titre", "score", "date_collecte"}


# --- POC-016 step 11: migration v5, frozen indicators, text deletion ---------

from source.backend.adapters.storage.profile_store import (  # noqa: E402
    FIGEAGE_DEJA_FIGE,
    FIGEAGE_ECRIT,
    FIGEAGE_NON_LU,
    FIGEAGE_URL_INCONNUE,
    INDICATEURS_FIGES,
    SUPPRESSION_A_FAIRE,
    SUPPRESSION_DEJA_FAITE,
    SUPPRESSION_NON_FIGE,
    SUPPRESSION_NON_LU,
    SUPPRESSION_URL_INCONNUE,
    TEXTE_PARCOURS_COLUMNS,
    figer_indicateurs,
    supprimer_texte_parcours,
)

_VALEURS = {
    "verdict_experience": "excellent",
    "motif_verdict": "ancien dirigeant privé",
    "coach_business_en_cours": "oui",
    "anciennete_coach": "5,8",
    "activite_parallele": "non",
    "fonction_publique": "non",
    "ancien_dirigeant_prive": "oui",
    "lecture": "entière",
}


def creer_magasin_v4(chemin):
    """A v4 store holding one profile read and completed."""
    creer_magasin_v3(chemin)
    connexion = sqlite3.connect(chemin)
    for colonne in COMPLEMENT_COLUMNS:
        connexion.execute(f"ALTER TABLE profils ADD COLUMN {colonne} TEXT NOT NULL DEFAULT ''")
    connexion.execute(
        "UPDATE profils SET texte_experience_complet = 'Coach complet', "
        "date_lecture_complementaire = '2026-11-11'"
    )
    connexion.execute("PRAGMA user_version = 4")
    connexion.commit()
    connexion.close()
    return chemin


def _ligne(conn, url=URL_MARIE):
    return dict(conn.execute("SELECT * FROM profils WHERE url = :url", {"url": url}).fetchone())


def _lu(conn, url=URL_MARIE, nom="Marie Dupont"):
    enregistrer_profils(conn, [profil(nom=nom, url=url, commentaire_client="bon profil")])
    enregistrer_lecture_parcours(conn, url, "Coach", "Infos", date_lecture="2026-11-09")
    enregistrer_lecture_complementaire(conn, url, "Coach complet", "Infos completes", "2026-11-11")


def test_migration_v5_ajoute_les_indicateurs_figes_sans_toucher_au_reste(tmp_path):
    connexion = _connexion(creer_magasin_v4(tmp_path / "profils.db"))
    try:
        avant = dict(connexion.execute("SELECT * FROM profils").fetchone())
        assert migrer_schema(connexion) == INDICATEURS_FIGES_COLUMNS
        assert migrer_schema(connexion) == []
        assert connexion.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION == 5
        apres = dict(connexion.execute("SELECT * FROM profils").fetchone())
    finally:
        connexion.close()

    assert {c: apres[c] for c in avant} == avant
    assert {c: apres[c] for c in INDICATEURS_FIGES_COLUMNS} == dict.fromkeys(
        INDICATEURS_FIGES_COLUMNS, ""
    )


def test_indicateurs_figes_hors_exports_et_hors_lister_profils(conn):
    assert not set(INDICATEURS_FIGES_COLUMNS) & set(PROFILE_CSV_FIELDS)
    assert not set(INDICATEURS_FIGES_COLUMNS) & set(PROFILE_COLUMNS)
    _lu(conn)
    figer_indicateurs(conn, URL_MARIE, _VALEURS, "2026-11-12")
    assert not set(INDICATEURS_FIGES_COLUMNS) & set(lister_profils(conn)[0])


def test_figer_ecrit_une_seule_fois_et_rien_d_autre(conn):
    _lu(conn)
    avant = _ligne(conn)

    assert figer_indicateurs(conn, URL_MARIE + "?x=1", _VALEURS, "2026-11-12") == FIGEAGE_ECRIT
    apres = _ligne(conn)
    assert {c: apres["fige_" + c] for c in INDICATEURS_FIGES} == _VALEURS
    assert apres["date_figeage"] == "2026-11-12"
    hors_v5 = [c for c in avant if c not in INDICATEURS_FIGES_COLUMNS]
    assert {c: apres[c] for c in hors_v5} == {c: avant[c] for c in hors_v5}

    autres = dict(_VALEURS, verdict_experience="mauvais")
    assert figer_indicateurs(conn, URL_MARIE, autres, "2026-11-13") == FIGEAGE_DEJA_FIGE
    assert _ligne(conn) == apres


def test_figer_refuse_un_non_lu_une_url_inconnue_et_des_valeurs_incompletes(conn):
    enregistrer_profils(conn, [profil()])
    assert figer_indicateurs(conn, URL_MARIE, _VALEURS) == FIGEAGE_NON_LU
    assert figer_indicateurs(conn, URL_JEAN, _VALEURS) == FIGEAGE_URL_INCONNUE
    with pytest.raises(ValueError):
        figer_indicateurs(conn, URL_MARIE, {"verdict_experience": "bon"})
    with pytest.raises(ValueError):
        figer_indicateurs(conn, URL_MARIE, dict(_VALEURS, verdict_experience=""))
    assert _ligne(conn)["date_figeage"] == ""


def test_verrou_refuse_de_vider_un_profil_lu_non_fige_et_n_ecrit_rien(conn):
    """User decision of 12/11/2026: no loss possible through a handling mistake."""
    _lu(conn)
    _lu(conn, URL_JEAN, "Jean Martin")
    figer_indicateurs(conn, URL_MARIE, _VALEURS, "2026-11-12")
    avant = {u: _ligne(conn, u) for u in (URL_MARIE, URL_JEAN)}

    rapport = supprimer_texte_parcours(conn, [URL_MARIE, URL_JEAN], appliquer=True)

    assert rapport.statuts == {URL_MARIE: SUPPRESSION_A_FAIRE, URL_JEAN: SUPPRESSION_NON_FIGE}
    assert rapport.refus == {URL_JEAN: SUPPRESSION_NON_FIGE}
    assert not rapport.appliquee
    assert {u: _ligne(conn, u) for u in avant} == avant  # Marie untouched as well


def test_verrou_refuse_aussi_une_url_inconnue(conn):
    _lu(conn)
    figer_indicateurs(conn, URL_MARIE, _VALEURS, "2026-11-12")
    rapport = supprimer_texte_parcours(conn, [URL_MARIE, URL_PAUL], appliquer=True)
    assert rapport.refus == {URL_PAUL: SUPPRESSION_URL_INCONNUE}
    assert _ligne(conn)["texte_experience"] == "Coach"


def test_verrou_refuse_un_fige_sans_verdict(conn):
    """A date_figeage set by hand with no verdict is not a frozen profile."""
    _lu(conn)
    conn.execute("UPDATE profils SET date_figeage = '2026-11-12'")
    conn.commit()
    rapport = supprimer_texte_parcours(conn, [URL_MARIE], appliquer=True)
    assert rapport.refus == {URL_MARIE: SUPPRESSION_NON_FIGE}


def test_suppression_vide_les_quatre_textes_et_garde_dates_figes_et_commentaire(conn):
    _lu(conn)
    enregistrer_profils(conn, [profil(nom="Paul Durand", url=URL_PAUL)])  # never read
    figer_indicateurs(conn, URL_MARIE, _VALEURS, "2026-11-12")
    avant = _ligne(conn)

    apercu = supprimer_texte_parcours(conn, [URL_MARIE, URL_PAUL])
    assert not apercu.appliquee and _ligne(conn) == avant

    rapport = supprimer_texte_parcours(conn, [URL_MARIE, URL_PAUL], True, "2026-11-13")
    apres = _ligne(conn)

    assert rapport.appliquee
    assert rapport.statuts == {URL_MARIE: SUPPRESSION_A_FAIRE, URL_PAUL: SUPPRESSION_NON_LU}
    assert {c: apres[c] for c in TEXTE_PARCOURS_COLUMNS} == dict.fromkeys(
        TEXTE_PARCOURS_COLUMNS, ""
    )
    assert apres["date_suppression_texte"] == "2026-11-13"
    assert {c for c in avant if avant[c] != apres[c]} == {
        *TEXTE_PARCOURS_COLUMNS,
        "date_suppression_texte",
    }
    assert apres["date_lecture_parcours"] == "2026-11-09"
    assert apres["date_lecture_complementaire"] == "2026-11-11"
    assert apres["commentaire_client"] == "bon profil"
    # The reading dates keep it out of both reading queues: never read again.
    assert [p["url"] for p in profils_a_lire(conn)] == [URL_PAUL]
    assert profils_a_completer(conn, [URL_MARIE]) == []

    deuxieme = supprimer_texte_parcours(conn, [URL_MARIE], appliquer=True)
    assert deuxieme.statuts == {URL_MARIE: SUPPRESSION_DEJA_FAITE}
    assert _ligne(conn) == apres
