import csv

from source.backend.adapters.storage.csv_export import (
    EXPORT_CSV,
    PROFILE_CSV_FIELDS,
    export_profiles_to_csv,
)


def test_export_writes_expected_fields_including_email(tmp_path):
    profiles = [
        {
            "nom": "Marie Dupont",
            "url": "https://www.linkedin.com/in/marie-dupont",
            "localisation": "Paris, Île-de-France",
            "titre": "Coach business expérimentée",
            "email": "marie.dupont@example.com",
        }
    ]
    output_path = tmp_path / "profils.csv"

    export_profiles_to_csv(profiles, output_path)

    with open(output_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    assert reader.fieldnames == PROFILE_CSV_FIELDS
    assert "email" in reader.fieldnames
    assert rows[0]["nom"] == "Marie Dupont"
    assert rows[0]["localisation"] == "Paris, Île-de-France"
    assert rows[0]["email"] == "marie.dupont@example.com"


def test_export_defaults_missing_email_to_empty_string(tmp_path):
    profiles = [
        {
            "nom": "Jean Martin",
            "url": "https://www.linkedin.com/in/jean-martin",
            "localisation": "Lyon",
            "titre": "Coach business",
        }
    ]
    output_path = tmp_path / "profils.csv"

    export_profiles_to_csv(profiles, output_path)

    with open(output_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    assert rows[0]["email"] == ""


def test_export_defaults_missing_email_web_and_site_web_to_empty_string(tmp_path):
    profiles = [
        {
            "nom": "Jean Martin",
            "url": "https://www.linkedin.com/in/jean-martin",
            "localisation": "Lyon",
            "titre": "Coach business",
        }
    ]
    output_path = tmp_path / "profils.csv"

    export_profiles_to_csv(profiles, output_path)

    with open(output_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    assert reader.fieldnames == PROFILE_CSV_FIELDS
    assert rows[0]["email_web"] == ""
    assert rows[0]["site_web"] == ""


def test_export_writes_scoring_columns(tmp_path):
    profiles = [
        {
            "nom": "Marie Dupont",
            "url": "https://www.linkedin.com/in/marie-dupont",
            "localisation": "Paris",
            "titre": "Coach business certifiée ICF",
            "categorie": "coach_business_indifferencie",
            "score": "85",
            "justification": "base_coach +20 (coach) | focus_business +40 (coach business)",
        }
    ]
    output_path = tmp_path / "profils.csv"

    export_profiles_to_csv(profiles, output_path)

    with open(output_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    assert reader.fieldnames == PROFILE_CSV_FIELDS
    assert rows[0]["categorie"] == "coach_business_indifferencie"
    assert rows[0]["score_titre"] == "85"
    assert rows[0]["justification"].startswith("base_coach +20")
    # Filled in by the client, blank when we export.
    assert rows[0]["commentaire_client"] == ""


def test_export_defaults_missing_scoring_columns_to_empty_string(tmp_path):
    profiles = [
        {
            "nom": "Jean Martin",
            "url": "https://www.linkedin.com/in/jean-martin",
            "localisation": "Lyon",
            "titre": "Coach business",
        }
    ]
    output_path = tmp_path / "profils.csv"

    export_profiles_to_csv(profiles, output_path)

    with open(output_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert rows[0]["categorie"] == ""
    assert rows[0]["score_titre"] == ""
    assert rows[0]["justification"] == ""
    assert rows[0]["commentaire_client"] == ""


def test_export_handles_empty_profile_list(tmp_path):
    output_path = tmp_path / "empty.csv"

    export_profiles_to_csv([], output_path)

    with open(output_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    assert rows == []
    assert reader.fieldnames == PROFILE_CSV_FIELDS


def test_export_creates_missing_parent_directory(tmp_path):
    output_path = tmp_path / "nested" / "profils.csv"

    export_profiles_to_csv([], output_path)

    assert output_path.exists()


def test_export_writes_store_columns(tmp_path):
    profiles = [
        {
            "nom": "Marie Dupont",
            "url": "https://www.linkedin.com/in/marie-dupont",
            "localisation": "Paris",
            "titre": "Coach business",
            "date_collecte": "2026-08-26",
            "ne_plus_traiter": "0",
        }
    ]
    output_path = tmp_path / "profils.csv"

    export_profiles_to_csv(profiles, output_path)

    with open(output_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    # POC-006: the CSV is a view of the store, RGPD columns included so the
    # client can express an objection directly in the file.
    assert reader.fieldnames == PROFILE_CSV_FIELDS
    assert rows[0]["date_collecte"] == "2026-08-26"
    assert rows[0]["ne_plus_traiter"] == "0"


def test_export_defaults_missing_store_columns_to_empty_string(tmp_path):
    profiles = [
        {
            "nom": "Jean Martin",
            "url": "https://www.linkedin.com/in/jean-martin",
            "localisation": "Lyon",
            "titre": "Coach business",
        }
    ]
    output_path = tmp_path / "profils.csv"

    export_profiles_to_csv(profiles, output_path)

    with open(output_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert rows[0]["date_collecte"] == ""
    assert rows[0]["ne_plus_traiter"] == ""


def test_export_writes_poc009_columns(tmp_path):
    profiles = [
        {
            "nom": "Marie Dupont",
            "url": "https://www.linkedin.com/in/marie-dupont",
            "localisation": "Paris",
            "titre": "Coach business",
            "email_web": "marie@mycoach.fr",
            "site_web": "mycoach.fr",
            "date_visite_email": "2026-08-28",
            "date_enrichissement_web": "2026-08-28",
            "statut_coordonnees": "candidat",
        }
    ]
    output_path = tmp_path / "profils.csv"

    export_profiles_to_csv(profiles, output_path)

    with open(output_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    # POC-009: the status is exported because that is how the human review
    # comes back into the store, exactly like commentaire_client.
    assert reader.fieldnames == PROFILE_CSV_FIELDS
    assert rows[0]["date_visite_email"] == "2026-08-28"
    assert rows[0]["date_enrichissement_web"] == "2026-08-28"
    assert rows[0]["statut_coordonnees"] == "candidat"


def test_export_defaults_missing_poc009_columns_to_empty_string(tmp_path):
    profiles = [
        {
            "nom": "Jean Martin",
            "url": "https://www.linkedin.com/in/jean-martin",
            "localisation": "Lyon",
            "titre": "Coach business",
        }
    ]
    output_path = tmp_path / "profils.csv"

    export_profiles_to_csv(profiles, output_path)

    with open(output_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert rows[0]["date_visite_email"] == ""
    assert rows[0]["date_enrichissement_web"] == ""
    assert rows[0]["statut_coordonnees"] == ""


def test_export_csv_est_le_fichier_unique_partage_par_les_scripts():
    # POC-009 hygiene point: run_poc001 wrote profils_extraits.csv and
    # run_poc003 profils_extraits_scores.csv - two names for two views of the
    # same store. One name now, and it says what the file is.
    assert EXPORT_CSV.name == "profils_magasin.csv"


def test_export_preserves_emoji_in_names(tmp_path):
    # Real LinkedIn names carry emoji (two such profiles in the store,
    # 28/08/2026). They broke the console output of a run script; the data
    # path must stay UTF-8 clean whatever the console can display.
    profiles = [
        {
            "nom": "Charlotte Leveque🔥Coaching Professionnel",
            "url": "https://www.linkedin.com/in/charlotte-leveque",
            "localisation": "Lille",
            "titre": "Coach business",
        }
    ]
    output_path = tmp_path / "profils.csv"

    export_profiles_to_csv(profiles, output_path)

    with open(output_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert rows[0]["nom"] == "Charlotte Leveque🔥Coaching Professionnel"


# --- POC-015: departement, derived at export time ------------------------


def test_export_derive_le_departement_juste_apres_la_localisation(tmp_path):
    profiles = [
        {
            "nom": "Marie Dupont",
            "url": "https://www.linkedin.com/in/marie-dupont",
            "localisation": "Strasbourg, Grand Est, France",
            "titre": "Coach business",
        }
    ]
    output_path = tmp_path / "profils.csv"

    export_profiles_to_csv(profiles, output_path)

    with open(output_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    position = reader.fieldnames.index("localisation")
    assert reader.fieldnames[position + 1] == "departement"
    assert rows[0]["departement"] == "67 - Bas-Rhin"
    # The source column is exported untouched.
    assert rows[0]["localisation"] == "Strasbourg, Grand Est, France"


def test_export_laisse_vide_un_departement_non_rattachable(tmp_path):
    profiles = [
        {"nom": "A", "url": "https://www.linkedin.com/in/a", "localisation": "Paris et périphérie"},
        {"nom": "B", "url": "https://www.linkedin.com/in/b", "localisation": "France"},
        {"nom": "C", "url": "https://www.linkedin.com/in/c"},
    ]
    output_path = tmp_path / "profils.csv"

    export_profiles_to_csv(profiles, output_path)

    with open(output_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert [row["departement"] for row in rows] == ["", "", ""]


def test_export_recalcule_le_departement_meme_s_il_est_fourni(tmp_path):
    """A value typed in a returned workbook must not be re-exported as derived."""
    profiles = [
        {
            "nom": "Marie Dupont",
            "url": "https://www.linkedin.com/in/marie-dupont",
            "localisation": "Strasbourg, Grand Est, France",
            "departement": "88 - Vosges",
        },
        {
            "nom": "Jean Martin",
            "url": "https://www.linkedin.com/in/jean-martin",
            "localisation": "Paris et périphérie",
            "departement": "75 - Paris",
        },
    ]
    output_path = tmp_path / "profils.csv"

    export_profiles_to_csv(profiles, output_path)

    with open(output_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert [row["departement"] for row in rows] == ["67 - Bas-Rhin", ""]
    # The caller's dicts are left as they were.
    assert profiles[0]["departement"] == "88 - Vosges"


# --- POC-018: estimated verdict and its indicators, derived at export time ---

from source.backend.adapters.storage.csv_export import (  # noqa: E402
    COLONNES_PARCOURS,
    DERIVED_CSV_FIELDS,
    colonnes_parcours,
)
from source.backend.core import parcours  # noqa: E402

# Distinctive phrases: if any reaches the file, the raw text leaked.
_EXPERIENCE_DIRIGEANT = (
    "Expérience\nCoach professionnel\nCabinet Zorglub · Indépendant\n"
    "janv. 2019 - aujourd'hui · 5 ans 10 mois\nDirecteur commercial\n"
    "Société Industrie Xyzzy · CDI\n2010 - 2018 · 8 ans"
)
_EXPERIENCE_FONCTIONNAIRE = (
    "Expérience\nCoach professionnel\nCabinet Zorglub · Indépendant\n"
    "janv. 2024 - aujourd'hui · 1 an 6 mois\nProfesseur\n"
    "Education nationale · Fonctionnaire\n2000 - 2019 · 19 ans\nTout afficher"
)
_EXPERIENCE_COACH = (
    "Expérience\nCoach professionnel\nCabinet Zorglub · Indépendant\n"
    "janv. 2019 - aujourd'hui · 5 ans 10 mois"
)
_INFOS = "Infos secrètes Plugh : vingt ans de carrière"


def _profil_lu(experience, **autres):
    return {
        "nom": "Marie Dupont",
        "url": "https://www.linkedin.com/in/marie-dupont",
        "localisation": "Paris, Île-de-France",
        "commentaire_client": "bon profil",
        "texte_experience": experience,
        "texte_infos": _INFOS,
        "date_lecture_parcours": "2026-11-10",
        **autres,
    }


def _exporter(tmp_path, profils):
    chemin = tmp_path / "profils.csv"
    export_profiles_to_csv(profils, chemin)
    with open(chemin, newline="", encoding="utf-8") as f:
        lecteur = csv.DictReader(f)
        return lecteur.fieldnames, list(lecteur), chemin.read_text(encoding="utf-8")


def test_colonnes_parcours_suivent_commentaire_client_dans_l_ordre():
    debut = PROFILE_CSV_FIELDS.index("commentaire_client") + 1
    assert PROFILE_CSV_FIELDS[debut : debut + 9] == [
        "proposition_contact",
        "verdict_experience",
        "motif_verdict",
        "coach_business_en_cours",
        "anciennete_coach",
        "activite_parallele",
        "fonction_publique",
        "ancien_dirigeant_prive",
        "lecture",
    ]
    assert len(PROFILE_CSV_FIELDS) == 26
    assert set(COLONNES_PARCOURS) <= set(DERIVED_CSV_FIELDS)


def test_score_du_titre_exporte_sous_le_nom_score_titre(tmp_path):
    """12/11/2026: the store keeps "score", the file names it after the title."""
    assert "score" not in PROFILE_CSV_FIELDS
    assert PROFILE_CSV_FIELDS.index("score_titre") == PROFILE_CSV_FIELDS.index("categorie") + 1
    # Rows of an earlier export, passed back, keep their score.
    _, lignes, _ = _exporter(tmp_path, [{"nom": "X", "score_titre": "70"}])
    assert lignes[0]["score_titre"] == "70"


def test_ancien_dirigeant_prive_donne_excellent_et_ses_indicateurs(tmp_path):
    _, lignes, _ = _exporter(tmp_path, [_profil_lu(_EXPERIENCE_DIRIGEANT)])

    assert {c: lignes[0][c] for c in COLONNES_PARCOURS} == {
        "proposition_contact": "",  # no title score given: nothing to start from
        "verdict_experience": "excellent",
        "motif_verdict": "ancien dirigeant privé",
        "coach_business_en_cours": "oui",
        "anciennete_coach": "5,8",
        "activite_parallele": "non",
        "fonction_publique": "non",
        "ancien_dirigeant_prive": "oui",
        "lecture": "entière",
    }


def test_fonction_publique_sur_liste_tronquee_donne_mauvais_lecture_partielle(tmp_path):
    _, lignes, _ = _exporter(tmp_path, [_profil_lu(_EXPERIENCE_FONCTIONNAIRE)])

    ligne = lignes[0]
    assert ligne["verdict_experience"] == "mauvais"
    assert ligne["motif_verdict"] == "fonction publique"
    assert ligne["fonction_publique"] == "oui"
    assert ligne["anciennete_coach"] == "1,5"
    assert ligne["lecture"] == "partielle"


def test_bon_sans_motif_est_explique(tmp_path):
    _, lignes, _ = _exporter(tmp_path, [_profil_lu(_EXPERIENCE_COACH)])

    assert lignes[0]["verdict_experience"] == "bon"
    assert lignes[0]["motif_verdict"] == "aucun critère négatif"


def test_le_complement_de_lecture_l_emporte_comme_dans_la_mesure(tmp_path):
    """Same text as run_poc016_evaluation: the complete list replaces the first one."""
    profil = _profil_lu(
        _EXPERIENCE_FONCTIONNAIRE,
        texte_experience_complet=_EXPERIENCE_COACH,
        date_lecture_complementaire="2026-11-11",
    )
    _, lignes, _ = _exporter(tmp_path, [profil])

    assert lignes[0]["verdict_experience"] == "bon"
    assert lignes[0]["lecture"] == "entière"


def test_page_vide_est_indeterminee_sans_oui_ni_non(tmp_path):
    _, lignes, _ = _exporter(tmp_path, [_profil_lu("", texte_infos="")])

    ligne = lignes[0]
    assert ligne["verdict_experience"] == "indéterminé"
    assert ligne["motif_verdict"] == "aucun poste lu"
    assert ligne["lecture"] == "page vide"
    for colonne in (
        "coach_business_en_cours",
        "anciennete_coach",
        "activite_parallele",
        "fonction_publique",
        "ancien_dirigeant_prive",
    ):
        assert ligne[colonne] == ""


def test_profil_non_lu_ou_sans_texte_fourni_laisse_les_colonnes_vides(tmp_path):
    """run_poc001/003/004 pass no career text: "not computed", never "non"."""
    _, lignes, _ = _exporter(
        tmp_path, [{"nom": "Jean", "url": "https://www.linkedin.com/in/jean"}]
    )

    assert all(lignes[0][c] == "" for c in COLONNES_PARCOURS)


def test_valeurs_recues_pour_les_colonnes_calculees_sont_recalculees(tmp_path):
    """A cell retyped in a returned workbook must not survive a re-export."""
    profil = _profil_lu(
        _EXPERIENCE_DIRIGEANT, verdict_experience="mauvais", fonction_publique="oui"
    )
    _, lignes, _ = _exporter(tmp_path, [profil, {"nom": "X", "verdict_experience": "bon"}])

    assert lignes[0]["verdict_experience"] == "excellent"
    assert lignes[0]["fonction_publique"] == "non"
    assert lignes[1]["verdict_experience"] == ""


def test_aucun_texte_brut_du_parcours_dans_le_csv(tmp_path):
    profil = _profil_lu(
        _EXPERIENCE_FONCTIONNAIRE,
        texte_experience_complet=_EXPERIENCE_DIRIGEANT,
        texte_infos_complet=_INFOS,
        date_lecture_complementaire="2026-11-11",
    )
    entete, _, contenu = _exporter(tmp_path, [profil])

    for interdit in ("Zorglub", "Xyzzy", "Plugh", "Education nationale", "texte_"):
        assert interdit not in contenu
    assert not any(c.startswith("texte_") or c.startswith("date_lecture") for c in entete)


def test_verdict_exporte_egal_a_celui_de_la_mesure(tmp_path):
    """The workbook shows the verdict run_poc016_evaluation measures, profile by profile."""
    profils = [
        _profil_lu(_EXPERIENCE_DIRIGEANT, url="https://www.linkedin.com/in/a"),
        _profil_lu(_EXPERIENCE_FONCTIONNAIRE, url="https://www.linkedin.com/in/b"),
        _profil_lu(_EXPERIENCE_COACH, url="https://www.linkedin.com/in/c"),
        _profil_lu("", texte_infos="", url="https://www.linkedin.com/in/d"),
        _profil_lu(
            _EXPERIENCE_FONCTIONNAIRE,
            url="https://www.linkedin.com/in/e",
            texte_experience_complet=_EXPERIENCE_COACH,
            date_lecture_complementaire="2026-11-11",
        ),
    ]
    for profil in profils:
        profil.update(titre="Coach professionnel", score="60")
    _, lignes, _ = _exporter(tmp_path, profils)

    from source.backend.adapters.storage import run_poc016_evaluation as evaluation
    from source.backend.core.profile_scoring import charger_regles

    mesure = {
        m.url: m.verdict_estime
        for m in evaluation.mesurer_profils([dict(p) for p in profils], charger_regles())
    }
    assert len(mesure) == len(profils)
    exporte = {
        l["url"]: evaluation._VERDICT_DU_PARCOURS[l["verdict_experience"]] for l in lignes
    }
    assert exporte == mesure
    assert {"excellent", "mauvais", "bon", "indetermine"} <= set(mesure.values())
    assert colonnes_parcours(profils[0])["verdict_experience"] == parcours.EXCELLENT


# --- 12/11/2026: proposition_contact, the title then the Experience verdict ---

_EXPERIENCE_SANS_COACH = (
    "Expérience\nDirecteur commercial\nSociété Industrie Xyzzy · CDI\n"
    "janv. 2019 - aujourd'hui · 5 ans 10 mois"
)


def _regles():
    from source.backend.core.profile_scoring import charger_regles

    return charger_regles()


def _profil_note(experience, score, categorie="coach_business_indifferencie", **autres):
    return _profil_lu(experience, score=str(score), categorie=categorie, **autres)


def test_proposition_contact_suit_la_combinaison_du_mail(tmp_path):
    regles = _regles()
    seuil = regles.seuil_profil_interessant
    cas = {
        "a": (_profil_note(_EXPERIENCE_DIRIGEANT, seuil), "excellent", "à contacter"),
        "b": (_profil_note(_EXPERIENCE_COACH, seuil + 20), "bon", "à contacter"),
        "c": (_profil_note(_EXPERIENCE_DIRIGEANT, seuil - 1), "excellent", "écarté par le titre"),
        "d": (
            _profil_note(_EXPERIENCE_DIRIGEANT, 90, categorie=regles.categorie_exclusion),
            "excellent",
            "écarté par le titre",
        ),
        "e": (_profil_note(_EXPERIENCE_FONCTIONNAIRE, seuil), "mauvais", "écarté par l'expérience"),
        "f": (_profil_note(_EXPERIENCE_SANS_COACH, seuil), "rien à voir", "écarté par l'expérience"),
        # Nothing read: the Experience removes nobody, the title's choice stands.
        "g": (_profil_note("", seuil, texte_infos=""), "indéterminé", "à contacter"),
    }
    profils = [dict(p, url=f"https://www.linkedin.com/in/{k}") for k, (p, _, _) in cas.items()]
    _, lignes, _ = _exporter(tmp_path, profils)

    obtenu = {l["url"].rsplit("/", 1)[1]: (l["verdict_experience"], l["proposition_contact"]) for l in lignes}
    assert obtenu == {k: (verdict, proposition) for k, (_, verdict, proposition) in cas.items()}


def test_proposition_contact_vide_si_profil_non_lu_ou_sans_score(tmp_path):
    non_lu = {"nom": "Jean", "url": "https://www.linkedin.com/in/jean", "score": "90"}
    sans_score = _profil_lu(_EXPERIENCE_COACH, url="https://www.linkedin.com/in/sans-score")
    _, lignes, _ = _exporter(tmp_path, [non_lu, sans_score])

    assert [l["proposition_contact"] for l in lignes] == ["", ""]
    assert lignes[1]["verdict_experience"] == "bon"


def test_proposition_contact_retenue_comme_selectionner_profils_interessants():
    """Same title selection as the measure and the enrichment step, not a copy of it."""
    from source.backend.core.profile_scoring import selectionner_profils_interessants

    regles = _regles()
    for score in (0, regles.seuil_profil_interessant - 1, regles.seuil_profil_interessant, 100):
        profil = _profil_note(_EXPERIENCE_COACH, score)
        retenu = bool(selectionner_profils_interessants([profil], regles=regles))
        attendu = "à contacter" if retenu else "écarté par le titre"
        assert colonnes_parcours(profil, regles)["proposition_contact"] == attendu


def test_proposer_contact_ne_depend_que_du_titre_et_du_verdict():
    assert parcours.proposer_contact(False, parcours.EXCELLENT) == parcours.ECARTE_PAR_LE_TITRE
    assert parcours.proposer_contact(True, parcours.MAUVAIS) == parcours.ECARTE_PAR_L_EXPERIENCE
    assert parcours.proposer_contact(True, parcours.RIEN_A_VOIR) == parcours.ECARTE_PAR_L_EXPERIENCE
    for verdict in (parcours.EXCELLENT, parcours.BON, parcours.INDETERMINE):
        assert parcours.proposer_contact(True, verdict) == parcours.A_CONTACTER


# --- POC-016 step 11: frozen indicators once the raw text is deleted ---------

import pytest  # noqa: E402

from source.backend.adapters.storage.csv_export import (  # noqa: E402
    IndicateursIndisponibles,
    indicateurs_du_texte,
)
from source.backend.adapters.storage.profile_store import (  # noqa: E402
    INDICATEURS_FIGES,
    PREFIXE_FIGE,
    TEXTE_PARCOURS_COLUMNS,
)


def _figer_puis_vider(profil):
    """The profile as the store holds it after step 11: frozen, then text emptied."""
    figes = {PREFIXE_FIGE + c: v for c, v in indicateurs_du_texte(profil).items()}
    return {
        **profil,
        **figes,
        **dict.fromkeys(TEXTE_PARCOURS_COLUMNS, ""),
        "date_figeage": "2026-11-12",
        "date_suppression_texte": "2026-11-12",
    }


def _profils_varies():
    regles = _regles()
    seuil = regles.seuil_profil_interessant
    return [
        _profil_note(_EXPERIENCE_DIRIGEANT, seuil, url="https://www.linkedin.com/in/a"),
        _profil_note(_EXPERIENCE_FONCTIONNAIRE, seuil + 5, url="https://www.linkedin.com/in/b"),
        _profil_note(_EXPERIENCE_COACH, seuil - 1, url="https://www.linkedin.com/in/c"),
        _profil_note(_EXPERIENCE_SANS_COACH, seuil, url="https://www.linkedin.com/in/d"),
        _profil_note("", seuil, texte_infos="", url="https://www.linkedin.com/in/e"),
        _profil_note(
            _EXPERIENCE_FONCTIONNAIRE,
            seuil,
            url="https://www.linkedin.com/in/f",
            texte_experience_complet=_EXPERIENCE_COACH,
            date_lecture_complementaire="2026-11-11",
        ),
        {"nom": "Non lu", "url": "https://www.linkedin.com/in/g", "score": "90"},
    ]


def test_indicateurs_figes_alignes_sur_les_colonnes_calculees_hors_proposition():
    assert INDICATEURS_FIGES == COLONNES_PARCOURS[1:]
    assert COLONNES_PARCOURS[0] == "proposition_contact"


def test_export_depuis_les_figes_identique_a_l_export_sur_le_texte(tmp_path):
    """The check run before the deletion, on every verdict and the empty page."""
    profils = _profils_varies()
    _, sur_texte, _ = _exporter(tmp_path, profils)
    vides = [_figer_puis_vider(p) if p.get("date_lecture_parcours") else p for p in profils]
    _, apres, contenu = _exporter(tmp_path, vides)

    assert apres == sur_texte
    assert {l["verdict_experience"] for l in apres} == {
        "excellent", "mauvais", "bon", "rien à voir", "indéterminé", ""
    }
    for interdit in ("Zorglub", "Xyzzy", "Plugh", "Education nationale"):
        assert interdit not in contenu


def test_depuis_figes_force_lit_les_valeurs_figees_meme_avec_le_texte():
    profil = _figer_puis_vider(_profil_lu(_EXPERIENCE_DIRIGEANT))
    profil |= {"texte_experience": _EXPERIENCE_FONCTIONNAIRE, "date_suppression_texte": ""}

    assert colonnes_parcours(profil, depuis_figes=True)["verdict_experience"] == "excellent"
    assert colonnes_parcours(profil, depuis_figes=False)["verdict_experience"] == "mauvais"


def test_proposition_contact_recalculee_depuis_le_score_et_le_verdict_fige():
    """Not frozen: it follows the title score, which survives the deletion."""
    regles = _regles()
    profil = _figer_puis_vider(_profil_note(_EXPERIENCE_DIRIGEANT, regles.seuil_profil_interessant))
    assert colonnes_parcours(profil, regles)["proposition_contact"] == "à contacter"
    profil["score"] = str(regles.seuil_profil_interessant - 1)
    assert colonnes_parcours(profil, regles)["proposition_contact"] == "écarté par le titre"


def test_texte_supprime_sans_valeurs_figees_leve_une_erreur(tmp_path):
    """Blank cells would pass for "not read": the export must fail loudly instead."""
    profil = _profil_lu("", texte_infos="", date_suppression_texte="2026-11-12")
    with pytest.raises(IndicateursIndisponibles):
        colonnes_parcours(profil)
    with pytest.raises(IndicateursIndisponibles):
        export_profiles_to_csv([profil], tmp_path / "x.csv")
    figes = _figer_puis_vider(_profil_lu(_EXPERIENCE_COACH))
    with pytest.raises(IndicateursIndisponibles):
        colonnes_parcours(figes, depuis_figes=False)


def test_valeurs_figees_retapees_au_retour_ne_sont_pas_lues_sous_leur_nom_exporte(tmp_path):
    """Only the fige_* store columns count: a cell named like the export is ignored."""
    profil = _figer_puis_vider(_profil_lu(_EXPERIENCE_DIRIGEANT))
    profil["verdict_experience"] = "mauvais"
    _, lignes, _ = _exporter(tmp_path, [profil])
    assert lignes[0]["verdict_experience"] == "excellent"
