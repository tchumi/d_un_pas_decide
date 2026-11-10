from source.backend.adapters.scraping.run_poc002 import (
    ARRET_BLOCAGE,
    ARRET_VIDES,
    VISITE_BLOQUEE,
    VISITE_ECHEC,
    VISITE_LUE,
    lire_lot,
    page_bloquee,
    profils_du_releve,
    selectionner_reliquat,
)
from source.backend.adapters.storage.profile_store import LECTURE_DEJA_LUE, LECTURE_ECRITE
from source.backend.core.profile_scoring import charger_regles


def _profil(url, score, categorie="coach_business_indifferencie", date_visite_email=""):
    return {
        "url": url,
        "score": str(score),
        "categorie": categorie,
        "date_visite_email": date_visite_email,
    }


def test_reliquat_ecarte_les_profils_sous_le_seuil():
    regles = charger_regles()
    seuil = regles.seuil_profil_interessant
    profils = [_profil("a", seuil), _profil("b", seuil - 1)]

    assert [p["url"] for p in selectionner_reliquat(profils, regles)] == ["a"]


def test_reliquat_ecarte_les_profils_exclus_meme_bien_notes():
    regles = charger_regles()
    profils = [_profil("a", 100, categorie=regles.categorie_exclusion)]

    assert selectionner_reliquat(profils, regles) == []


def test_reliquat_ecarte_les_profils_deja_visites():
    regles = charger_regles()
    profils = [_profil("a", 100, date_visite_email="2026-08-28"), _profil("b", 100)]

    assert [p["url"] for p in selectionner_reliquat(profils, regles)] == ["b"]


def test_releve_ne_retient_que_des_profils_du_magasin():
    magasin = [_profil("https://www.linkedin.com/in/a", 60)]
    urls = ["https://www.linkedin.com/in/a?miniProfile=x", "https://www.linkedin.com/in/z"]

    trouves, inconnues = profils_du_releve(urls, magasin)

    assert [p["url"] for p in trouves] == ["https://www.linkedin.com/in/a"]
    assert inconnues == ["https://www.linkedin.com/in/z"]


def test_page_bloquee_reconnait_cloudflare_et_les_redirections_de_securite():
    profil = "https://www.linkedin.com/in/a/"

    assert page_bloquee(profil, "Attention Required! | Cloudflare")
    assert page_bloquee("https://www.linkedin.com/checkpoint/challenge/x", "LinkedIn")
    assert page_bloquee("https://www.linkedin.com/authwall?x=1", "LinkedIn")
    assert not page_bloquee(profil, "Prénom Nom | LinkedIn")


# --- POC-016 step 7: reading run loop ----------------------------------------


def _lot(*urls):
    return [{"url": u, "nom": u} for u in urls]


def _lecteur(resultats):
    """lire_profil stub: url -> (etat, contenu), recording the visits."""
    visites = []

    def lire_profil(profil):
        visites.append(profil["url"])
        return resultats[profil["url"]]

    return lire_profil, visites


def _ecrivain(statut=LECTURE_ECRITE):
    ecrits = []

    def ecrire(url, experience, infos):
        ecrits.append((url, experience, infos))
        return statut

    return ecrire, ecrits


def _lu(experience="Coach depuis 2015", infos=""):
    return VISITE_LUE, {"experience": experience, "infos": infos}


def test_lecture_ecrit_chaque_profil_lu():
    lire, _ = _lecteur({"a": _lu("Exp a", "Infos a"), "b": _lu("Exp b")})
    ecrire, ecrits = _ecrivain()

    bilan = lire_lot(_lot("a", "b"), lire, ecrire)

    assert ecrits == [("a", "Exp a", "Infos a"), ("b", "Exp b", "")]
    assert bilan.lus == [("a", 5, 7), ("b", 5, 0)]
    assert bilan.arret == ""


def test_blocage_arrete_le_run_et_garde_les_profils_deja_lus():
    lire, visites = _lecteur(
        {"a": _lu(), "b": _lu(), "c": (VISITE_BLOQUEE, "Cloudflare"), "d": _lu()}
    )
    ecrire, ecrits = _ecrivain()

    bilan = lire_lot(_lot("a", "b", "c", "d"), lire, ecrire)

    assert [e[0] for e in ecrits] == ["a", "b"]
    assert visites == ["a", "b", "c"]
    assert (bilan.arret, bilan.detail_arret, bilan.non_traites) == (ARRET_BLOCAGE, "Cloudflare", 2)


def test_page_non_chargee_n_est_pas_marquee_et_le_run_continue():
    lire, _ = _lecteur({"a": (VISITE_ECHEC, None), "b": _lu()})
    ecrire, ecrits = _ecrivain()

    bilan = lire_lot(_lot("a", "b"), lire, ecrire)

    assert [e[0] for e in ecrits] == ["b"]
    assert bilan.echecs == ["a"]


def test_profil_vide_est_ecrit_pour_poser_la_date():
    lire, _ = _lecteur({"a": _lu("", ""), "b": _lu()})
    ecrire, ecrits = _ecrivain()

    bilan = lire_lot(_lot("a", "b"), lire, ecrire)

    assert ecrits[0] == ("a", "", "")
    assert bilan.vides == ["a"]
    assert bilan.arret == ""


def test_profils_vides_consecutifs_arretent_le_run():
    # Several empty profiles in a row more likely mean broken selectors.
    lire, visites = _lecteur({"a": _lu(), "b": _lu("", ""), "c": _lu("  ", ""), "d": _lu()})
    ecrire, ecrits = _ecrivain()

    bilan = lire_lot(_lot("a", "b", "c", "d"), lire, ecrire)

    assert [e[0] for e in ecrits] == ["a", "b", "c"]
    assert visites == ["a", "b", "c"]
    assert (bilan.arret, bilan.vides, bilan.non_traites) == (ARRET_VIDES, ["b", "c"], 1)


def test_un_profil_lu_remet_le_compteur_de_vides_a_zero():
    lire, _ = _lecteur({"a": _lu("", ""), "b": _lu(), "c": _lu("", ""), "d": _lu()})
    ecrire, _ = _ecrivain()

    bilan = lire_lot(_lot("a", "b", "c", "d"), lire, ecrire)

    assert bilan.arret == ""
    assert len(bilan.lus) == 4


def test_un_refus_du_magasin_est_signale_et_non_compte_comme_lu():
    lire, _ = _lecteur({"a": _lu()})
    ecrire, _ = _ecrivain(statut=LECTURE_DEJA_LUE)

    bilan = lire_lot(_lot("a"), lire, ecrire)

    assert bilan.lus == []
    assert bilan.refus == [("a", LECTURE_DEJA_LUE)]


class _PageFactice:
    url = "https://www.linkedin.com/in/x/"

    def goto(self, url, timeout=0):
        self.url = url

    def title(self):
        return "Prénom Nom | LinkedIn"


def test_pause_entre_profils_mais_pas_avant_le_premier(monkeypatch):
    from source.backend.adapters.scraping import run_poc002

    pauses = []
    monkeypatch.setattr(run_poc002, "pause_humaine", lambda a, b: pauses.append((a, b)))
    monkeypatch.setattr(run_poc002, "scroll_profile_page", lambda page: None)
    monkeypatch.setattr(
        run_poc002, "extract_rubriques_from_profile_page", lambda page: {"experience": "x"}
    )
    lire = run_poc002._lecteur_playwright(_PageFactice())

    lire({"url": "a", "nom": "A"})
    assert run_poc002.PAUSE_ENTRE_PROFILS not in pauses
    lire({"url": "b", "nom": "B"})
    assert pauses.count(run_poc002.PAUSE_ENTRE_PROFILS) == 1
    bas, haut = run_poc002.PAUSE_ENTRE_PROFILS
    assert 10 <= bas < haut <= 60


def test_mesure_rubrique_compte_les_plus_sans_rendre_le_texte():
    from source.backend.adapters.scraping.run_poc002 import mesure_rubrique

    texte = "Coach\nUn long paragraphe\n… plus\nAutre poste\n… plus"
    assert mesure_rubrique(texte) == (len(texte), 2)
    assert mesure_rubrique("") == (0, 0)


# --- step 7 bis: complementary reading ---------------------------------------


def test_echecs_consecutifs_arretent_le_run():
    from source.backend.adapters.scraping import run_poc002

    lot = [{"url": f"u{i}"} for i in range(5)]
    ecrits = []

    bilan = run_poc002.lire_lot(
        lot,
        lambda p: (run_poc002.VISITE_ECHEC, None),
        lambda url, e, i: ecrits.append(url) or run_poc002.LECTURE_ECRITE,
    )

    assert bilan.arret == run_poc002.ARRET_ECHECS
    assert bilan.echecs == ["u0", "u1"]
    assert bilan.non_traites == 3
    assert ecrits == []


def test_un_profil_lu_remet_le_compteur_d_echecs_a_zero():
    from source.backend.adapters.scraping import run_poc002

    etats = iter([run_poc002.VISITE_ECHEC, run_poc002.VISITE_LUE, run_poc002.VISITE_ECHEC])

    def lire(profil):
        etat = next(etats)
        return etat, {"experience": "Coach", "infos": ""} if etat == run_poc002.VISITE_LUE else None

    bilan = run_poc002.lire_lot(
        [{"url": "a"}, {"url": "b"}, {"url": "c"}], lire, lambda *a: run_poc002.LECTURE_ECRITE
    )

    assert bilan.arret == ""
    assert bilan.echecs == ["a", "c"]


_COACH = "Coach\nCabinet · Indépendant\n2015 - aujourd’hui · 11 ans"
_FORMATEUR = "\nFormateur\nÉcole · CDI\n2018 - aujourd’hui · 7 ans"


def _deja_lu(url, experience, infos="", date="2026-07-03"):
    return {
        "url": url,
        "nom": url,
        "date_collecte": date,
        "date_lecture_parcours": "2026-11-09",
        "texte_experience": experience,
        "texte_infos": infos,
    }


def test_urls_a_completer_provisoires_sur_liste_tronquee_et_vides():
    from source.backend.adapters.scraping.run_poc002 import urls_a_completer

    profils = [
        _deja_lu("bon-tronque", _COACH + "\nTout afficher", date="2026-10-07"),
        _deja_lu("bon-entier", _COACH),
        _deja_lu("bon-plus-seul", _COACH + "\nUn texte\n… plus", "Infos\n… plus"),
        _deja_lu("mauvais-tronque", _COACH + _FORMATEUR + "\nTout afficher"),
        _deja_lu("vide", ""),
        {**_deja_lu("jamais-lu", ""), "date_lecture_parcours": ""},
    ]

    assert urls_a_completer(profils) == ["vide", "bon-tronque"]

