"""POC-020: merging a profile collected again under a new LinkedIn address."""

import pytest

from source.backend.adapters.storage.profile_store import (
    FUSION_ANNOTEE_DEJA_LUE,
    FUSION_FAITE,
    FUSION_IDENTIFIANTS_DIFFERENTS,
    FUSION_MEME_URL,
    FUSION_NOUVELLE_ANNOTEE,
    FUSION_URL_INCONNUE,
    enregistrer_lecture_parcours,
    enregistrer_profils,
    fusionner_profil,
    identifiant_url,
    ouvrir_magasin,
)
from source.backend.adapters.storage.run_poc020 import URL_ANNOTEE, URL_NOUVELLE

ANCIENNE = "https://www.linkedin.com/in/jeanne-dupont%F0%9F%94%A5coach-6158a15/"
NOUVELLE = "https://www.linkedin.com/in/jeanne-dupont-coach-professionnelle-6158a15/"
AUTRE = "https://www.linkedin.com/in/paul-martin-9a8b7c6/"


@pytest.fixture
def conn():
    conn = ouvrir_magasin(":memory:")
    enregistrer_profils(
        conn,
        [
            {"url": ANCIENNE, "nom": "Jeanne Dupont🔥", "titre": "Ancien titre", "score": "65",
             "commentaire_client": "bon profil"},
            {"url": AUTRE, "nom": "Paul Martin", "titre": "Coach", "score": "40",
             "commentaire_client": "mauvais"},
        ],
        date_collecte="2026-08-26",
    )
    # The old address gave an empty page: read, nothing found.
    enregistrer_lecture_parcours(conn, ANCIENNE, "", "", date_lecture="2026-11-09")
    enregistrer_profils(
        conn,
        [{"url": NOUVELLE, "nom": "Jeanne Dupont-Coach", "titre": "Nouveau titre", "score": "60"}],
        date_collecte="2026-11-12",
    )
    enregistrer_lecture_parcours(conn, NOUVELLE, "Coach depuis 2015", "Infos", "2026-11-12")
    yield conn
    conn.close()


def _lignes(conn):
    return {row["url"]: dict(row) for row in conn.execute("SELECT * FROM profils")}


def test_identifiant_url():
    assert identifiant_url(ANCIENNE) == identifiant_url(NOUVELLE) == "6158a15"
    assert identifiant_url(URL_ANNOTEE) == identifiant_url(URL_NOUVELLE) == "6158a15"
    # A plain last name is not an identifier.
    assert identifiant_url("https://www.linkedin.com/in/christophe-piton/") == ""


def test_fusion_reprend_url_et_lecture_garde_le_reste(conn):
    autre_avant = _lignes(conn)[AUTRE]
    rapport = fusionner_profil(conn, ANCIENNE, NOUVELLE, appliquer=True)

    assert rapport.statut == FUSION_FAITE
    lignes = _lignes(conn)
    assert set(lignes) == {NOUVELLE, AUTRE}
    fusion = lignes[NOUVELLE]
    assert fusion["commentaire_client"] == "bon profil"
    assert fusion["date_collecte"] == "2026-08-26"
    assert (fusion["nom"], fusion["titre"], fusion["score"]) == ("Jeanne Dupont🔥", "Ancien titre", "65")
    assert (fusion["texte_experience"], fusion["texte_infos"]) == ("Coach depuis 2015", "Infos")
    assert fusion["date_lecture_parcours"] == "2026-11-12"
    assert lignes[AUTRE] == autre_avant
    assert {c for c, _, _ in rapport.colonnes_reprises} == {
        "url", "texte_experience", "texte_infos", "date_lecture_parcours"
    }


def test_apercu_sans_ecriture(conn):
    avant = _lignes(conn)
    rapport = fusionner_profil(conn, ANCIENNE, NOUVELLE)
    assert rapport.statut == FUSION_FAITE
    assert rapport.colonnes_reprises
    assert _lignes(conn) == avant


@pytest.mark.parametrize(
    ("annotee", "nouvelle", "statut"),
    [
        (ANCIENNE, "https://www.linkedin.com/in/inconnue-6158a15/", FUSION_URL_INCONNUE),
        ("https://www.linkedin.com/in/absente-6158a15/", NOUVELLE, FUSION_URL_INCONNUE),
        (ANCIENNE, ANCIENNE, FUSION_MEME_URL),
        (AUTRE, NOUVELLE, FUSION_IDENTIFIANTS_DIFFERENTS),
    ],
)
def test_refus_sans_ecriture(conn, annotee, nouvelle, statut):
    avant = _lignes(conn)
    assert fusionner_profil(conn, annotee, nouvelle, appliquer=True).statut == statut
    assert _lignes(conn) == avant


def test_refus_si_nouvelle_annotee(conn):
    conn.execute("UPDATE profils SET commentaire_client = 'excellent' WHERE url = ?", (NOUVELLE,))
    avant = _lignes(conn)
    assert fusionner_profil(conn, ANCIENNE, NOUVELLE, appliquer=True).statut == FUSION_NOUVELLE_ANNOTEE
    assert _lignes(conn) == avant


def test_refus_si_annotee_deja_lue(conn):
    conn.execute("UPDATE profils SET texte_experience = 'deja lu' WHERE url = ?", (ANCIENNE,))
    avant = _lignes(conn)
    assert fusionner_profil(conn, ANCIENNE, NOUVELLE, appliquer=True).statut == FUSION_ANNOTEE_DEJA_LUE
    assert _lignes(conn) == avant


def test_script_apercu_puis_application(tmp_path, capsys):
    from source.backend.adapters.storage import run_poc020

    db = tmp_path / "profils.db"
    conn = ouvrir_magasin(db)
    enregistrer_profils(conn, [{"url": URL_ANNOTEE, "commentaire_client": "bon profil"}], "2026-08-26")
    enregistrer_profils(conn, [{"url": URL_NOUVELLE}], "2026-11-12")
    enregistrer_lecture_parcours(conn, URL_NOUVELLE, "texte prive", "", "2026-11-12")
    conn.close()

    assert run_poc020.main([], db_path=db) == 0
    assert "rien n'a ete ecrit" in capsys.readouterr().out
    assert run_poc020.main(["--appliquer"], db_path=db) == 0
    sortie = capsys.readouterr().out
    assert "2 -> 1 profils" in sortie
    assert "texte prive" not in sortie
    conn = ouvrir_magasin(db)
    assert [r["commentaire_client"] for r in conn.execute("SELECT * FROM profils")] == ["bon profil"]
    conn.close()
