import hashlib
import sqlite3

import pytest

from source.backend.adapters.storage import run_poc016_evaluation as evaluation
from source.backend.adapters.storage.run_poc016_evaluation import (
    A_CONTACTER,
    A_ECARTER,
    LOT_CONTROLE,
    LOT_REGLAGE,
    NON_DECIDE,
    VERDICT_INDETERMINE,
    afficher,
    lot_de,
    mesurer_profils,
    resumer,
)
from source.backend.adapters.storage.run_poc014_evaluation import (
    VERDICT_BON,
    VERDICT_EXCELLENT,
    VERDICT_MAUVAIS,
    VERDICT_RIEN_A_VOIR,
)
from source.backend.core.profile_scoring import charger_regles

# Synthetic Experience texts, one per estimated verdict. No real profile.
EXP_EXCELLENT = (
    "Coach de dirigeants\nCabinet Exemple · Indépendant\n2018 - aujourd'hui · 6 ans 10 mois\n"
    "Directeur général\nIndustrie Exemple · CDI\n2005 - 2018 · 13 ans"
)
EXP_BON = "Coach professionnel\nCabinet Exemple · Indépendant\n2018 - aujourd'hui · 6 ans 10 mois"
EXP_MAUVAIS = (
    EXP_BON + "\nFormateur\nÉcole Exemple · CDI\n2020 - aujourd'hui · 4 ans"
)
EXP_RIEN = "Comptable\nSociété Exemple · CDI\n2018 - aujourd'hui · 6 ans"
EXP_BON_TRONQUE = EXP_BON + "\nTout afficher"
MARQUEUR_TEXTE_BRUT = "Zorglub-texte-brut-unique"


def _profil(url, exp, commentaire, date="2026-08-26", titre="Coach professionnel certifié"):
    return {
        "url": url,
        "nom": f"Nom {url}",
        "titre": titre,
        "date_collecte": date,
        "commentaire_client": commentaire,
        "texte_experience": exp,
        "texte_infos": "",
    }


PROFILS = [
    _profil("u1", EXP_EXCELLENT, "excellent profil"),
    _profil("u2", EXP_BON, "bon profil"),
    _profil("u3", EXP_MAUVAIS, "mauvais profil, multi fonction"),
    _profil("u4", EXP_RIEN, "rien à voir", titre="Responsable RH"),
    _profil("u5", "", "bon profil"),
    _profil("u6", EXP_BON_TRONQUE, "mauvais profil"),
    _profil("u7", EXP_BON, "pas de verdict"),
    _profil("u8", EXP_BON, "bon profil", date="2026-10-07"),
]


@pytest.fixture
def lignes():
    return {l.url: l for l in mesurer_profils(PROFILS, charger_regles())}


def test_verdict_estime_et_decision_par_profil(lignes):
    attendus = {
        "u1": (VERDICT_EXCELLENT, A_CONTACTER),
        "u2": (VERDICT_BON, A_CONTACTER),
        "u3": (VERDICT_MAUVAIS, A_ECARTER),
        "u4": (VERDICT_RIEN_A_VOIR, A_ECARTER),
        "u5": (VERDICT_INDETERMINE, NON_DECIDE),
        "u6": (VERDICT_BON, A_CONTACTER),
    }
    for url, (verdict, decision) in attendus.items():
        assert (lignes[url].verdict_estime, lignes[url].decision_estimee) == (verdict, decision)
    assert lignes["u6"].provisoire and lignes["u6"].lecture_incomplete
    assert not lignes["u2"].lecture_incomplete


def test_commentaire_sans_verdict_sorti_de_la_mesure(lignes):
    assert "u7" not in lignes


def test_lot_selon_la_date_de_collecte():
    assert lot_de({"date_collecte": "2026-08-26"}) == LOT_REGLAGE
    assert lot_de({"date_collecte": "2026-10-07"}) == LOT_CONTROLE


def test_matrice_et_table_de_decision(lignes):
    resume = resumer([l for l in lignes.values() if l.lot == LOT_REGLAGE])

    assert resume.nb == 6
    assert resume.matrice[(VERDICT_BON, VERDICT_MAUVAIS)] == 1
    assert resume.matrice[(VERDICT_INDETERMINE, VERDICT_BON)] == 1
    # Contacted u1, u2, u6; right on u1 and u2. Client positives: u1, u2, u5.
    assert resume.estime.contactes == 3
    assert resume.estime.contactes_justes == 2
    assert resume.estime.positifs_client == 3
    assert resume.estime.croisement[(NON_DECIDE, A_CONTACTER)] == 1
    assert resume.excellents_estime == (1, 1, 1)


def test_cas_qui_decident_la_lecture_complementaire(lignes):
    resume = resumer(list(lignes.values()))

    assert resume.cas_lecture_complementaire == 1
    assert lignes["u6"].cas_lecture_complementaire
    assert not lignes["u3"].cas_lecture_complementaire


def test_regles_v2_sur_le_meme_lot(lignes):
    # "Responsable RH" is excluded by the title rules, the coach titles are kept.
    assert lignes["u4"].decision_v2 == A_ECARTER
    assert lignes["u2"].decision_v2 == A_CONTACTER


def test_motifs_croises_avec_le_verdict_client(lignes):
    resume = resumer(list(lignes.values()))

    assert resume.par_motif["activité en parallèle"][VERDICT_MAUVAIS] == 1
    assert resume.par_motif["pas coach en activité"][VERDICT_RIEN_A_VOIR] == 1


def test_rapport_sans_texte_brut_et_lot_par_lot(capsys):
    # A disagreement (client "bon", estimate "mauvais"), so that the profile is listed.
    profils = [
        dict(
            PROFILS[2],
            texte_experience=EXP_MAUVAIS + "\n" + MARQUEUR_TEXTE_BRUT,
            commentaire_client="bon profil",
        )
    ]
    profils.append(_profil("u9", EXP_BON, "mauvais profil", date="2026-10-07"))

    afficher(mesurer_profils(profils, charger_regles()), LOT_REGLAGE)
    sortie = capsys.readouterr().out

    assert MARQUEUR_TEXTE_BRUT not in sortie
    assert "Nom u3" in sortie
    assert "Nom u9" not in sortie


def test_mesure_ne_modifie_pas_les_profils_recus():
    avant = [dict(p) for p in PROFILS]

    mesurer_profils(PROFILS, charger_regles())

    assert PROFILS == avant


def test_main_lit_le_magasin_sans_l_ecrire(tmp_path, monkeypatch, capsys):
    chemin = tmp_path / "profils.db"
    conn = sqlite3.connect(chemin)
    colonnes = list(PROFILS[0])
    conn.execute(f"CREATE TABLE profils ({', '.join(c + ' TEXT' for c in colonnes)})")
    conn.executemany(
        f"INSERT INTO profils VALUES ({', '.join('?' * len(colonnes))})",
        [[p[c] for c in colonnes] for p in PROFILS],
    )
    conn.commit()
    conn.close()
    empreinte = hashlib.md5(chemin.read_bytes()).hexdigest()
    monkeypatch.setattr(evaluation, "DEFAULT_DB_PATH", chemin)

    evaluation.main([])

    assert hashlib.md5(chemin.read_bytes()).hexdigest() == empreinte
    sortie = capsys.readouterr().out
    assert "Nom u8" not in sortie  # control batch hidden without --controle


# --- step 7 bis: complementary reading, before / after ----------------------

EXP_BON_COMPLET_MAUVAIS = EXP_BON + "\nFormateur\nÉcole Exemple · CDI\n2020 - aujourd'hui · 4 ans"


def _complete(profil, experience="", infos="", date="2026-11-11"):
    return {
        **profil,
        "texte_experience_complet": experience,
        "texte_infos_complet": infos,
        "date_lecture_complementaire": date,
    }


def test_textes_du_parcours_prend_le_complement_rubrique_par_rubrique():
    profil = _complete(
        {**_profil("u", "premier", "bon profil"), "texte_infos": "infos premieres"},
        experience="complet",
    )

    assert evaluation.textes_du_parcours(profil) == ("complet", "infos premieres")
    assert evaluation.textes_du_parcours(profil, avec_complement=False) == (
        "premier",
        "infos premieres",
    )


def test_complement_sans_date_est_ignore():
    profil = _complete(_profil("u", "premier", "bon profil"), experience="complet", date="")

    assert evaluation.textes_du_parcours(profil) == ("premier", "")


def test_le_complement_change_le_verdict_et_avant_le_retrouve():
    # u6: client bad, first reading truncated and estimated good (step 7 bis case);
    # the full list shows a parallel activity.
    profils = [
        _complete(p, experience=EXP_BON_COMPLET_MAUVAIS) if p["url"] == "u6" else p
        for p in PROFILS
    ]

    apres = {l.url: l for l in mesurer_profils(profils, charger_regles())}
    avant = {
        l.url: l for l in mesurer_profils(profils, charger_regles(), avec_complement=False)
    }

    assert avant["u6"].verdict_estime == VERDICT_BON
    assert avant["u6"].cas_lecture_complementaire
    assert apres["u6"].verdict_estime == VERDICT_MAUVAIS
    assert not apres["u6"].lecture_incomplete
    assert not apres["u6"].cas_lecture_complementaire


def test_main_avant_annonce_la_premiere_lecture_seule(tmp_path, monkeypatch, capsys):
    chemin = tmp_path / "profils.db"
    profils = [_complete(p, experience=EXP_BON_COMPLET_MAUVAIS) for p in PROFILS[:1]]
    colonnes = list(profils[0])
    conn = sqlite3.connect(chemin)
    conn.execute(f"CREATE TABLE profils ({', '.join(c + ' TEXT' for c in colonnes)})")
    conn.executemany(
        f"INSERT INTO profils VALUES ({', '.join('?' * len(colonnes))})",
        [[p[c] for c in colonnes] for p in profils],
    )
    conn.commit()
    conn.close()
    monkeypatch.setattr(evaluation, "DEFAULT_DB_PATH", chemin)

    evaluation.main(["--avant"])
    assert "lecture complementaire : 1 profil(s), IGNOREE" in capsys.readouterr().out
    evaluation.main([])
    assert "lecture complementaire : 1 profil(s), prise en compte" in capsys.readouterr().out
