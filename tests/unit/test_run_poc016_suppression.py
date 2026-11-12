"""POC-016 step 11: freeze, check, delete - end to end on a temporary store."""

import csv

from source.backend.adapters.storage import run_poc015, run_poc016_suppression
from source.backend.adapters.storage.profile_store import (
    TEXTE_PARCOURS_COLUMNS,
    enregistrer_lecture_complementaire,
    enregistrer_lecture_parcours,
    enregistrer_profils,
    ouvrir_magasin,
)
from source.backend.adapters.storage.run_poc016_evaluation import textes_supprimes

# Distinctive phrases, all longer than LONGUEUR_EXTRAIT: none may survive in the file.
_DIRIGEANT = (
    "Expérience\nCoach professionnel\nCabinet Zorglub · Indépendant\n"
    "janv. 2019 - aujourd'hui · 5 ans 10 mois\nDirecteur commercial\n"
    "Société Industrie Xyzzy et Compagnie des Grandes Machines · CDI\n2010 - 2018 · 8 ans"
)
_FONCTIONNAIRE = (
    "Expérience\nCoach professionnel\nCabinet Zorglub · Indépendant\n"
    "janv. 2024 - aujourd'hui · 1 an 6 mois\nProfesseur\n"
    "Education nationale · Fonctionnaire\n2000 - 2019 · 19 ans\nTout afficher"
)
_COACH = (
    "Expérience\nCoach professionnel\nCabinet Zorglub · Indépendant\n"
    "janv. 2019 - aujourd'hui · 5 ans 10 mois"
)
_INFOS = "Infos secrètes Plugh : vingt ans de carrière dans le conseil aux dirigeants"
_INTERDITS = ("Zorglub", "Xyzzy", "Plugh", "Education nationale")


def _url(nom):
    return f"https://www.linkedin.com/in/{nom}"


def _magasin(tmp_path):
    chemin = tmp_path / "profils.db"
    conn = ouvrir_magasin(chemin)
    profils = [
        {"nom": n, "url": _url(n), "titre": "Coach", "score": s, "commentaire_client": c}
        for n, s, c in [
            ("a", "60", "excellent profil"),
            ("b", "65", "mauvais profil"),
            ("c", "75", ""),
            ("d", "60", "rien à voir"),
            ("e", "40", ""),
        ]
    ]
    enregistrer_profils(conn, profils, date_collecte="2026-11-01")
    enregistrer_lecture_parcours(conn, _url("a"), _DIRIGEANT, _INFOS, "2026-11-09")
    enregistrer_lecture_parcours(conn, _url("b"), _FONCTIONNAIRE, "", "2026-11-09")
    enregistrer_lecture_complementaire(conn, _url("b"), _COACH, "", "2026-11-11")
    enregistrer_lecture_parcours(conn, _url("c"), _COACH, _INFOS, "2026-11-09")
    enregistrer_lecture_parcours(conn, _url("d"), "", "", "2026-11-09")  # empty page
    # "e" never read.
    conn.close()
    return chemin


def _textes(chemin):
    conn = ouvrir_magasin(chemin)
    try:
        return [
            tuple(r) for r in conn.execute(f"SELECT {', '.join(TEXTE_PARCOURS_COLUMNS)} FROM profils")
        ]
    finally:
        conn.close()


def test_figer_controler_supprimer_garde_l_export_et_efface_le_texte(tmp_path):
    chemin = _magasin(tmp_path)
    avant = run_poc016_suppression.exporter(run_poc015.lister_profils_lecture_seule(chemin), None)

    assert run_poc016_suppression.main(["--figer"], chemin) == 0
    assert run_poc016_suppression.main(["--controler"], chemin) == 0
    textes_avant = _textes(chemin)
    assert run_poc016_suppression.main(["--supprimer"], chemin) == 0  # preview only
    assert _textes(chemin) == textes_avant

    assert run_poc016_suppression.main(["--supprimer", "--appliquer"], chemin) == 0

    assert all(t == ("", "", "", "") for t in _textes(chemin))
    contenu = chemin.read_bytes()
    for interdit in _INTERDITS:
        assert interdit.encode("utf-8") not in contenu  # VACUUM left nothing behind
    apres = run_poc016_suppression.exporter(run_poc015.lister_profils_lecture_seule(chemin), None)
    assert sorted(apres, key=lambda l: l["url"]) == sorted(avant, key=lambda l: l["url"])
    verdicts = {l["url"]: l["verdict_experience"] for l in apres}
    assert verdicts == {
        _url("a"): "excellent",
        _url("b"): "bon",
        _url("c"): "bon",
        _url("d"): "indéterminé",
        _url("e"): "",
    }
    # run_poc016_evaluation sees the deletion and refuses to measure (main).
    from source.backend.adapters.storage.run_poc014_evaluation import lire_profils_lecture_seule

    assert textes_supprimes(lire_profils_lecture_seule(chemin)) == 4


def test_le_classeur_regenere_apres_suppression_garde_les_indicateurs(tmp_path):
    chemin = _magasin(tmp_path)
    run_poc016_suppression.main(["--figer"], chemin)
    run_poc016_suppression.main(["--supprimer", "--appliquer"], chemin)

    csv_path, xlsx_path = tmp_path / "export.csv", tmp_path / "export.xlsx"
    run_poc015.main(chemin, csv_path, xlsx_path)

    with open(csv_path, newline="", encoding="utf-8") as f:
        lignes = {l["url"]: l for l in csv.DictReader(f)}
    assert lignes[_url("a")]["ancien_dirigeant_prive"] == "oui"
    assert lignes[_url("a")]["proposition_contact"] == "à contacter"
    assert lignes[_url("d")]["lecture"] == "page vide"
    from openpyxl import load_workbook

    valeurs = " ".join(
        str(c.value) for ligne in load_workbook(xlsx_path).active.iter_rows() for c in ligne
    )
    assert "excellent" in valeurs
    for interdit in _INTERDITS:
        assert interdit not in valeurs


def test_suppression_refusee_si_un_profil_lu_n_est_pas_fige(tmp_path):
    """The lock seen from the script: the check fails first, nothing is deleted."""
    chemin = _magasin(tmp_path)
    run_poc016_suppression.main(["--figer"], chemin)
    conn = ouvrir_magasin(chemin)
    enregistrer_profils(conn, [{"nom": "f", "url": _url("f"), "score": "60"}], "2026-11-12")
    enregistrer_lecture_parcours(conn, _url("f"), _COACH, "", "2026-11-12")  # read after
    conn.close()
    textes_avant = _textes(chemin)

    assert run_poc016_suppression.main(["--controler"], chemin) == 1
    assert run_poc016_suppression.main(["--supprimer", "--appliquer"], chemin) == 1
    assert _textes(chemin) == textes_avant


def test_comparer_signale_chaque_cellule_divergente():
    avant = [{"url": "u1", "a": "1", "b": "2"}, {"url": "u2", "a": "1", "b": "2"}]
    apres = [{"url": "u1", "a": "1", "b": "3"}, {"url": "u2", "a": "0", "b": "2"}]
    controle = run_poc016_suppression.comparer(avant, apres)
    assert controle.ecarts == [("u1", "b"), ("u2", "a")]
    assert not controle.conforme
    assert run_poc016_suppression.comparer(avant, avant[::-1]).erreur
