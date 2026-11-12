"""POC-019: collection, reading and complement in one pass - simulated browser."""

import csv

import pytest

from source.backend.adapters.scraping.profile_search import (
    RAISON_QUOTA_ATTEINT,
    ResultatRecherche,
)
from source.backend.adapters.scraping.run_poc002 import (
    ARRET_BLOCAGE,
    VISITE_BLOQUEE,
    VISITE_ECHEC,
    VISITE_LUE,
)
from source.backend.adapters.scraping.run_poc019 import (
    LOT_DEBUT,
    collecter_lot,
    lire_et_completer,
    lire_plafond,
)
from source.backend.adapters.storage.profile_store import (
    enregistrer_lecture_parcours,
    enregistrer_profils,
    ouvrir_magasin,
)
from source.backend.core.profile_scoring import charger_regles
from source.backend.core.requetes_recherche import Requete

_COACH = "Coach\nCabinet · Indépendant\n2015 - aujourd’hui · 11 ans"
_FORMATEUR = "\nFormateur\nÉcole · CDI\n2018 - aujourd’hui · 7 ans"
_ANCIEN = "https://www.linkedin.com/in/ancien"


def _url(nom):
    return f"https://www.linkedin.com/in/{nom}"


def _carte(nom, titre="Coach business"):
    return {"nom": nom, "titre": titre, "localisation": "Lyon", "url": _url(nom) + "?mini=x"}


def _requete(ident):
    return Requete(id=ident, libelle=ident, mots_cles="coach")


@pytest.fixture
def magasin(tmp_path):
    """A store already holding one annotated, read profile - the 131 stand-in."""
    chemin = tmp_path / "profils.db"
    conn = ouvrir_magasin(chemin)
    enregistrer_profils(
        conn,
        [{"url": _ANCIEN, "nom": "Ancien", "titre": "Coach", "commentaire_client": "bon profil"}],
        "2026-07-03",
    )
    enregistrer_lecture_parcours(conn, _ANCIEN, _COACH + "\nTout afficher", "", "2026-11-09")
    yield conn, chemin, tmp_path / "journal.csv"
    conn.close()


def _rechercher(resultats, appels):
    def rechercher(requete, quota, exclues):
        appels.append((requete.id, quota, exclues))
        cartes = [c for c in resultats[requete.id] if c["url"].split("?")[0] not in exclues]
        return ResultatRecherche(cartes[:quota], RAISON_QUOTA_ATTEINT, 1)

    return rechercher


def _lecteur(resultats, visites):
    def lire(profil):
        visites.append(profil["url"])
        return resultats[profil["url"]]

    return lire


def _ligne(conn, url):
    return dict(conn.execute("SELECT * FROM profils WHERE url = ?", (url,)).fetchone())


# --- search phase -------------------------------------------------------------


def test_collecte_ecrit_les_nouveaux_avec_score_et_journal(magasin):
    conn, _, journal = magasin
    appels = []
    rechercher = _rechercher({"r1": [_carte("ancien"), _carte("a"), _carte("b")]}, appels)

    bilan = collecter_lot(
        conn, (_requete("r1"),), 10, rechercher, lambda: "", charger_regles(), "2026-11-12", journal
    )

    assert bilan.nouveaux == [_url("a"), _url("b")]
    assert _ANCIEN in appels[0][2]  # the store's URLs are excluded from the search
    ligne = _ligne(conn, _url("a"))
    assert ligne["score"] != "" and ligne["date_collecte"] == "2026-11-12"
    assert ligne["date_lecture_parcours"] == ""
    with open(journal, encoding="utf-8") as f:
        assert [r["url"] for r in csv.DictReader(f)] == [_url("a"), _url("b")]
    ancien = _ligne(conn, _ANCIEN)
    assert ancien["commentaire_client"] == "bon profil" and ancien["date_collecte"] == "2026-07-03"


def test_blocage_en_recherche_arrete_les_requetes_suivantes_et_garde_les_collectes(magasin):
    conn, _, journal = magasin
    appels = []
    cartes = {"r1": [_carte("a")], "r2": [_carte("b")], "r3": [_carte("c")]}
    rechercher = _rechercher(cartes, appels)
    titres = iter(["", "Attention Required! | Cloudflare"])

    bilan = collecter_lot(
        conn,
        (_requete("r1"), _requete("r2"), _requete("r3")),
        10,
        rechercher,
        lambda: next(titres),
        charger_regles(),
        "2026-11-12",
        journal,
    )

    assert [a[0] for a in appels] == ["r1", "r2"]
    assert bilan.blocage == "Attention Required! | Cloudflare"
    assert [b.requete.id for b in bilan.bilans] == ["r1", "r2"]
    assert bilan.nouveaux == [_url("a"), _url("b")]


def test_plafond_de_la_passe_limite_la_collecte(magasin):
    conn, _, journal = magasin
    rechercher = _rechercher({"r1": [_carte(n) for n in "abcde"]}, [])

    bilan = collecter_lot(
        conn, (_requete("r1"),), 3, rechercher, lambda: "", charger_regles(), "2026-11-12", journal
    )

    assert len(bilan.nouveaux) == 3


def test_lire_plafond_refuse_hors_bornes():
    assert lire_plafond(["--profils", "10"], 25) == 10
    assert lire_plafond(["--profils", "26"], 25) is None
    assert lire_plafond(["--profils", "0"], 25) is None
    assert lire_plafond(["--profils"], 25) is None
    assert lire_plafond([], 25) is None


# --- reading and complement phases ---------------------------------------------


def _collecter(conn, journal, *noms):
    rechercher = _rechercher({"r1": [_carte(n) for n in noms]}, [])
    return collecter_lot(
        conn, (_requete("r1"),), 10, rechercher, lambda: "", charger_regles(), LOT_DEBUT, journal
    )


def test_passe_lit_le_lot_puis_complete_les_seules_listes_tronquees_provisoires(magasin):
    conn, chemin, journal = magasin
    collecte = _collecter(conn, journal, "tronque", "entier", "mauvais", "vide")
    visites, details = [], []
    lire = _lecteur(
        {
            _url("tronque"): (VISITE_LUE, {"experience": _COACH + "\nTout afficher", "infos": "x"}),
            _url("entier"): (VISITE_LUE, {"experience": _COACH, "infos": ""}),
            _url("mauvais"): (
                VISITE_LUE,
                {"experience": _COACH + _FORMATEUR + "\nTout afficher", "infos": ""},
            ),
            _url("vide"): (VISITE_LUE, {"experience": "", "infos": ""}),
        },
        visites,
    )
    complet = {"experience": "complet", "infos": ""}
    detail = _lecteur({_url("tronque"): (VISITE_LUE, complet)}, details)

    suite = lire_et_completer(conn, chemin, set(collecte.nouveaux), lire, detail)

    assert sorted(visites) == sorted(collecte.nouveaux)
    assert _ANCIEN not in visites  # the earlier, still-due profile is never revisited
    assert details == [_url("tronque")]
    assert len(suite.lecture.lus) == 4 and len(suite.complement.lus) == 1
    ligne = _ligne(conn, _url("tronque"))
    assert ligne["texte_experience_complet"] == "complet"
    assert ligne["texte_experience"].startswith("Coach")  # first reading kept
    assert _ligne(conn, _ANCIEN)["date_lecture_complementaire"] == ""


def test_blocage_en_lecture_arrete_sans_complement_et_la_reprise_finit_le_lot(magasin):
    conn, chemin, journal = magasin
    collecte = _collecter(conn, journal, "a", "b")
    lot = set(collecte.nouveaux)
    premier, second = sorted(lot)
    tronque = {"experience": _COACH + "\nTout afficher", "infos": ""}
    details = []
    detail = _lecteur(
        {premier: (VISITE_LUE, {"experience": "c1", "infos": ""}),
         second: (VISITE_LUE, {"experience": "c2", "infos": ""})},
        details,
    )

    suite = lire_et_completer(
        conn,
        chemin,
        lot,
        _lecteur({premier: (VISITE_LUE, tronque), second: (VISITE_BLOQUEE, "Cloudflare")}, []),
        detail,
    )

    assert suite.bloque and suite.lecture.arret == ARRET_BLOCAGE
    assert suite.complement is None and details == []
    assert _ligne(conn, second)["date_lecture_parcours"] == ""

    # Resumption: only the unread one is read, then both truncated ones are completed.
    visites = []
    reprise = lire_et_completer(
        conn, chemin, lot, _lecteur({second: (VISITE_LUE, tronque)}, visites), detail
    )

    assert visites == [second]
    assert sorted(details) == sorted(lot)
    assert not reprise.bloque and len(reprise.complement.lus) == 2


def test_blocage_au_complement_garde_la_premiere_lecture(magasin):
    conn, chemin, journal = magasin
    collecte = _collecter(conn, journal, "a")
    url = collecte.nouveaux[0]
    tronque = {"experience": _COACH + "\nTout afficher", "infos": "i"}

    suite = lire_et_completer(
        conn,
        chemin,
        {url},
        _lecteur({url: (VISITE_LUE, tronque)}, []),
        _lecteur({url: (VISITE_BLOQUEE, "Cloudflare")}, []),
    )

    assert suite.bloque and suite.complement.arret == ARRET_BLOCAGE
    ligne = _ligne(conn, url)
    assert ligne["date_lecture_parcours"] != "" and ligne["date_lecture_complementaire"] == ""


def test_arret_de_garde_en_lecture_empeche_le_complement(magasin):
    conn, chemin, journal = magasin
    collecte = _collecter(conn, journal, "a", "b", "c")
    details = []

    suite = lire_et_completer(
        conn,
        chemin,
        set(collecte.nouveaux),
        lambda profil: (VISITE_ECHEC, None),
        _lecteur({}, details),
    )

    assert suite.lecture.arret != "" and suite.complement is None and details == []


def test_lot_vide_ne_charge_aucune_page(magasin):
    conn, chemin, _ = magasin
    visites, pauses = [], []

    suite = lire_et_completer(
        conn, chemin, set(), _lecteur({}, visites), _lecteur({}, visites), lambda: pauses.append(1)
    )

    assert suite.lecture is None and suite.complement is None
    assert visites == [] and pauses == []
