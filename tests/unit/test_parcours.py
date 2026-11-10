from source.backend.core.parcours import (
    BON,
    EXCELLENT,
    INDETERMINE,
    MAUVAIS,
    RIEN_A_VOIR,
    deriver_signaux,
    duree_en_mois,
    estimer_verdict,
    lignes_utiles,
    lire_postes,
)

# Synthetic Experience text shaped like LinkedIn's inner_text (every line
# rendered twice, a grouped entry, a truncated list). No real profile.
EXPERIENCE_MULTI_FONCTION = """Expérience
Expérience
Coach professionnelle
Coach professionnelle
Indépendant · Freelance
janv. 2021 - aujourd’hui · 3 ans 10 mois
janv. 2021 - aujourd’hui · 3 ans 10 mois
Strasbourg, Grand Est, France
Société Exemple
Temps plein · 12 ans
Responsable RH
sept. 2016 - aujourd’hui · 8 ans 2 mois
Chargée de recrutement
2012 - 2016 · 4 ans
Afficher les 7 expériences
"""

EXPERIENCE_ANCIEN_DIRIGEANT = """Expérience
Coach de dirigeants
Cabinet Exemple · Indépendant
2018 - aujourd'hui · 6 ans 10 mois
Directeur général
Industrie Exemple · CDI
2005 - 2018 · 13 ans
"""


EXPERIENCE_STATUT_ET_FONCTIONNAIRE = """Expérience
Auto-entrepreneur
Société Exemple · Indépendant
nov. 2024 - aujourd’hui · 2 ans
Coaching de cadres, Coaching de vie et 4 compétences de plus
Coach professionnel
Autre Exemple · Indépendant
janv. 2024 - aujourd’hui · 2 ans 10 mois
Ville Exemple · Hybride
Directeur
Administration Exemple · Fonctionnaire
nov. 2024
Finance, Droit et 1 compétence de plus
"""


def test_poste_a_date_unique_lu_comme_termine():
    signaux = deriver_signaux(EXPERIENCE_STATUT_ET_FONCTIONNAIRE)

    assert signaux.nb_postes == 3
    assert signaux.postes[2].libelle == "Directeur"
    assert not signaux.postes[2].en_cours
    assert signaux.ancien_dirigeant


def test_un_mot_suivi_d_une_annee_n_est_pas_une_date():
    assert lire_postes("Formateur\nPromo 2017\nStage\nMarathon 2019") == []


def test_statut_seul_avec_competences_de_coaching_n_est_pas_un_autre_poste():
    signaux = deriver_signaux(EXPERIENCE_STATUT_ET_FONCTIONNAIRE)

    assert signaux.postes[0].coach
    assert not signaux.autre_poste_en_cours


def test_statut_seul_sans_coaching_reste_un_autre_poste():
    texte = (
        "Auto-entrepreneur\nExemple · Indépendant\nnov. 2024 - aujourd’hui · 2 ans\n"
        "Plomberie, Chauffage et 2 compétences de plus"
    )

    assert deriver_signaux(texte).autre_poste_en_cours


def test_competence_de_coaching_ne_masque_pas_un_vrai_second_poste():
    texte = (
        "DRH\nExemple · CDI\nnov. 2024 - aujourd’hui · 2 ans\n"
        "Coaching, Paie et 2 compétences de plus"
    )

    signaux = deriver_signaux(texte)

    assert not signaux.postes[0].coach
    assert signaux.autre_poste_en_cours


def test_competences_du_poste_precedent_pas_attribuees_au_suivant():
    texte = (
        "Formateur\nExemple · CDI\n2020 - 2022 · 2 ans\n"
        "Coaching, Paie et 2 compétences de plus\nComptable\n2018 - 2020 · 2 ans"
    )

    assert not lire_postes(texte)[1].coach


def test_fonction_publique_lue_dans_le_type_de_contrat():
    assert deriver_signaux(EXPERIENCE_STATUT_ET_FONCTIONNAIRE).fonction_publique
    assert not deriver_signaux(EXPERIENCE_ANCIEN_DIRIGEANT).fonction_publique


def test_dates_en_annees_seules_donnent_une_duree_calculee():
    texte = "Coach\n2016 - aujourd'hui\nAssistante\n1995 – 2012\nStagiaire\n2012 - 2012"

    durees = [p.duree_mois for p in lire_postes(texte, annee_courante=2026)]

    assert durees == [120, 204, 0]


def test_duree_affichee_prioritaire_sur_le_calcul():
    postes = lire_postes("Coach\n2016 - aujourd'hui · 3 ans", annee_courante=2026)

    assert postes[0].duree_mois == 36


def test_lignes_utiles_retire_les_doublons_consecutifs_et_les_blancs():
    assert lignes_utiles("A\nA\n\n  B \nA\n") == ["A", "B", "A"]


def test_duree_en_mois_en_francais_et_en_anglais():
    assert duree_en_mois("5 ans 10 mois") == 70
    assert duree_en_mois("1 an") == 12
    assert duree_en_mois("3 mois") == 3
    assert duree_en_mois("4 yrs 7 mos") == 55
    assert duree_en_mois("") == 0


def test_un_poste_par_ligne_de_dates_meme_rendue_deux_fois():
    postes = lire_postes(EXPERIENCE_MULTI_FONCTION)

    assert [p.libelle for p in postes] == [
        "Coach professionnelle",
        "Responsable RH",
        "Chargée de recrutement",
    ]
    assert [p.en_cours for p in postes] == [True, True, False]


def test_multi_fonction_lu_dans_la_structure_du_parcours():
    signaux = deriver_signaux(EXPERIENCE_MULTI_FONCTION)

    assert signaux.nb_postes_en_cours == 2
    assert signaux.coach_en_cours
    assert signaux.anciennete_coach_mois == 46
    assert signaux.autre_poste_en_cours
    assert not signaux.ancien_dirigeant
    assert signaux.total_annonce == 7


def test_ancien_dirigeant_seulement_sur_un_poste_termine():
    signaux = deriver_signaux(EXPERIENCE_ANCIEN_DIRIGEANT)

    assert signaux.ancien_dirigeant
    assert signaux.coach_en_cours
    assert not signaux.autre_poste_en_cours
    assert signaux.total_annonce == 0


def test_un_dirigeant_en_poste_n_est_pas_un_ancien_dirigeant():
    texte = "Fondatrice et dirigeante\nCabinet · Indépendant\n2019 - aujourd’hui · 5 ans"

    assert not deriver_signaux(texte).ancien_dirigeant


def test_poste_en_cours_en_anglais():
    texte = "Executive Coach\nSelf-employed\nMar 2020 - Present · 4 yrs 7 mos"

    signaux = deriver_signaux(texte)
    assert signaux.coach_en_cours
    assert signaux.anciennete_coach_mois == 55


def test_rubriques_absentes_donnent_des_signaux_vides_sans_erreur():
    signaux = deriver_signaux("", "")

    assert signaux.nb_postes == 0
    assert not signaux.coach_en_cours
    assert not signaux.autre_poste_en_cours
    assert signaux.longueur_infos == 0


def test_texte_sans_ligne_de_dates_ne_devine_aucun_poste():
    assert deriver_signaux("Expérience\nCoach certifié depuis longtemps\n").nb_postes == 0


def test_un_mot_qui_contient_coach_sans_le_commencer_ne_compte_pas():
    texte = "Autocoaching produit\nSociété · CDI\n2020 - aujourd’hui · 4 ans"

    assert not deriver_signaux(texte).coach_en_cours


def test_longueur_infos_sans_doublons_de_rendu():
    assert deriver_signaux("", "Bonjour\nBonjour\nJe coache.").longueur_infos == len(
        "Bonjour Je coache."
    )


# --- Step 8: reader fixes, grid signals, estimated verdict (synthetic text only) ---

# A position shown without dates, above a dated one: kept, and ongoing since it heads the list.
EXPERIENCE_POSTE_SANS_DATES = """Expérience
Enseignante
Collège Exemple · Fonctionnaire
Coach professionnelle
Indépendant · Indépendant
janv. 2025 - aujourd’hui · 1 an 11 mois
"""

# A grouped entry: employer, total duration, then positions titled right above their dates.
EXPERIENCE_GROUPEE = """Expérience
Coach professionnel
Freelance · Indépendant
juin 2026 - aujourd’hui · 6 mois
Grande Entreprise
10 ans
Manager d'équipe
oct. 2020 - nov. 2022 · 2 ans 2 mois
Pilotage des projets du département.
… plus
Project Management
Chef de projet
sept. 2014 - sept. 2020 · 6 ans 1 mois
Coaching de chefs de projets
"""


def _verdict(experience, infos=""):
    return estimer_verdict(deriver_signaux(experience, infos))


def test_poste_sans_dates_garde_avec_son_contrat():
    postes = lire_postes(EXPERIENCE_POSTE_SANS_DATES)

    assert [p.libelle for p in postes] == ["Enseignante", "Coach professionnelle"]
    assert not postes[0].date_connue
    assert postes[0].en_cours
    assert postes[0].contrat == "fonctionnaire"


def test_poste_sans_dates_en_tete_rend_le_profil_mauvais():
    signaux = deriver_signaux(EXPERIENCE_POSTE_SANS_DATES)

    assert signaux.fonction_publique
    assert signaux.activite_parallele
    assert estimer_verdict(signaux).verdict == MAUVAIS


def test_poste_sans_dates_ni_contrat_en_tete_de_liste():
    texte = (
        "Expérience\nCoach professionnel\nMon Cabinet Coaching\nFormateur\n"
        "Organisme Exemple · Indépendant\njanv. 2018 - aujourd’hui · 8 ans"
    )

    postes = lire_postes(texte)

    assert [p.libelle for p in postes] == ["Coach professionnel", "Formateur"]
    assert postes[0].coach and postes[0].en_cours
    assert deriver_signaux(texte).activite_parallele


def test_poste_sans_dates_plus_bas_compte_comme_termine():
    texte = (
        "Coach\nCabinet · Indépendant\n2020 - aujourd’hui · 6 ans\n"
        "Assistante\nAutre Exemple · CDI"
    )

    postes = lire_postes(texte)

    assert [p.libelle for p in postes] == ["Coach", "Assistante"]
    assert not postes[1].en_cours


def test_postes_groupes_titres_et_employeur_du_groupe():
    postes = lire_postes(EXPERIENCE_GROUPEE)

    assert [p.libelle for p in postes] == ["Coach professionnel", "Manager d'équipe", "Chef de projet"]
    assert [p.employeur for p in postes[1:]] == ["grande entreprise", "grande entreprise"]


def test_la_description_d_un_poste_groupe_ne_deborde_pas_sur_le_suivant():
    postes = lire_postes(EXPERIENCE_GROUPEE)

    assert not postes[2].coach


def test_chef_d_entreprise_reconnu_comme_direction():
    texte = "Chef d'entreprise\nPME Exemple · Indépendant\n2000 - 2015 · 15 ans"

    assert lire_postes(texte)[0].direction


def test_formation_au_coaching_n_est_pas_un_poste_de_coach():
    texte = "Formation au coaching professionnel\nÉcole Exemple\noct. 2025 - aujourd’hui · 1 an"

    signaux = deriver_signaux(texte)

    assert not signaux.coach_en_cours
    assert not signaux.activite_parallele


def test_employeur_public_par_son_nom():
    texte = "Coach\nCabinet · Indépendant\n2020 - aujourd’hui · 6 ans\nAgent\nMairie de Exemple · CDD\n2010 - 2015 · 5 ans"

    assert deriver_signaux(texte).fonction_publique


def test_fondation_de_l_armee_du_salut_associative_pas_publique():
    postes = lire_postes("Directeur\nEHPAD Fondation de l'Armée du Salut · CDI\n2010 - 2015 · 5 ans")

    assert postes[0].associatif
    assert not postes[0].public


def test_entreprise_a_capitaux_publics_non_comptee_publique():
    assert not lire_postes("Ingénieur\nEDF · CDI\n2010 - 2015 · 5 ans")[0].public


def test_contrat_fonctionnaire_lu_meme_hors_poste_reconnu():
    texte = "Coach\nCabinet · Indépendant\n2020 - aujourd’hui · 6 ans\nAdministration · Fonctionnaire"

    assert deriver_signaux(texte).fonction_publique


def test_coach_de_vie_en_activite_est_mauvais():
    texte = "Coach de vie\nCabinet · Indépendant\n2019 - aujourd’hui · 7 ans"

    signaux = deriver_signaux(texte)

    assert signaux.coach_de_vie
    assert not signaux.coach_business_en_cours
    assert estimer_verdict(signaux).verdict == MAUVAIS


def test_second_poste_chez_le_meme_employeur_n_est_pas_une_activite_parallele():
    texte = (
        "Coach de dirigeants\nCabinet Exemple · Indépendant\n2019 - aujourd’hui · 7 ans\n"
        "Fondatrice\nCabinet Exemple · Indépendant\n2019 - aujourd’hui · 7 ans"
    )

    assert not deriver_signaux(texte).activite_parallele


def test_independant_n_est_pas_un_employeur_commun():
    texte = (
        "Coach\nIndépendant · Indépendant\n2019 - aujourd’hui · 7 ans\n"
        "Consultant RH\nIndépendant · Freelance\n2019 - aujourd’hui · 7 ans"
    )

    assert deriver_signaux(texte).activite_parallele


def test_ancien_dirigeant_associatif_donne_bon_pas_excellent():
    texte = (
        "Coach\nCabinet · Indépendant\n2020 - aujourd’hui · 6 ans\n"
        "Directrice\nAssociation Exemple · CDI\n2010 - 2020 · 10 ans"
    )

    signaux = deriver_signaux(texte)

    assert signaux.ancien_dirigeant and not signaux.ancien_dirigeant_prive
    assert estimer_verdict(signaux).verdict == BON


def test_ancien_dirigeant_prive_donne_excellent():
    verdict = _verdict(EXPERIENCE_ANCIEN_DIRIGEANT)

    assert verdict.verdict == EXCELLENT
    assert not verdict.provisoire


def test_coach_recent_classe_bon_avec_indicateur():
    signaux = deriver_signaux("Coach\nCabinet · Indépendant\nmars 2025 - aujourd’hui · 1 an 8 mois")

    assert signaux.coach_recent
    verdict = estimer_verdict(signaux)
    assert verdict.verdict == BON
    assert "coach récent" in verdict.motifs


def test_coach_recent_sans_cumul_des_postes_de_coach():
    texte = (
        "Coach\nCabinet A · Indépendant\nmars 2025 - aujourd’hui · 1 an 8 mois\n"
        "Coach\nCabinet B · Indépendant\n2015 - 2025 · 10 ans"
    )

    assert deriver_signaux(texte).coach_recent


def test_pas_de_coach_en_activite_rien_a_voir():
    assert _verdict("Comptable\nSociété · CDI\n2015 - aujourd’hui · 11 ans").verdict == RIEN_A_VOIR


def test_aucun_poste_lu_indetermine():
    assert _verdict("", "").verdict == INDETERMINE
    assert _verdict("Expérience\nCoach certifié depuis longtemps").verdict == INDETERMINE


def test_lecture_incomplete_detectee_sur_les_trois_signes():
    signaux = deriver_signaux(EXPERIENCE_GROUPEE + "Tout afficher\n", "Je coache.\n… plus")

    assert signaux.liste_tronquee
    assert signaux.experience_coupee
    assert signaux.infos_coupee
    assert signaux.lecture_incomplete


def test_plus_seul_n_est_pas_une_lecture_incomplete():
    # Survey of 10/11/2026: "… plus" is a display cut, the text is all there.
    signaux = deriver_signaux(
        "Coach\nCabinet · Indépendant\n2015 - aujourd’hui · 11 ans\nUn long texte\n… plus",
        "Je coache.\n… plus",
    )

    assert signaux.experience_coupee and signaux.infos_coupee
    assert not signaux.lecture_incomplete
    assert not estimer_verdict(signaux).provisoire


def test_en_formation_chez_n_est_pas_un_poste_de_coach():
    texte = (
        "En formation chez Coaching Ways France\nCoaching Ways France · Indépendant\n"
        "sept. 2025 - aujourd’hui · 1 an 3 mois\nCoach professionnel en formation"
    )

    signaux = deriver_signaux(texte)

    assert not signaux.coach_en_cours
    assert not signaux.activite_parallele
    assert estimer_verdict(signaux).verdict == RIEN_A_VOIR


def test_ligne_de_competences_n_est_pas_un_texte_coupe():
    assert not deriver_signaux("Coach\n2020 - aujourd’hui\nCoaching et 3 compétences de plus").experience_coupee


def test_bon_sur_lecture_incomplete_est_provisoire():
    verdict = _verdict("Coach\nCabinet · Indépendant\n2015 - aujourd’hui · 11 ans\nTout afficher")

    assert verdict.verdict == BON
    assert verdict.provisoire and verdict.lecture_incomplete


def test_mauvais_sur_lecture_incomplete_reste_sur():
    verdict = _verdict(EXPERIENCE_MULTI_FONCTION)

    assert verdict.verdict == MAUVAIS
    assert verdict.lecture_incomplete
    assert not verdict.provisoire


def test_rien_a_voir_sur_lecture_incomplete_est_provisoire():
    verdict = _verdict("Comptable\nSociété · CDI\n2015 - aujourd’hui · 11 ans\nTout afficher")

    assert verdict.verdict == RIEN_A_VOIR
    assert verdict.provisoire


EXPERIENCE_GROUPE_EN_TETE = """Expérience
Grande Entreprise
18 ans 11 mois
Responsable produit
CDI
janv. 2025 - aujourd’hui · 1 an 11 mois
Chef de produit
Temps plein
janv. 2020 - mars 2025 · 5 ans 3 mois
"""


def test_groupe_en_tete_de_liste_n_est_pas_un_poste_sans_dates():
    postes = lire_postes(EXPERIENCE_GROUPE_EN_TETE)

    assert [p.libelle for p in postes] == ["Responsable produit", "Chef de produit"]
    assert all(p.date_connue for p in postes)


def test_contrat_seul_sur_sa_ligne_dans_un_groupe():
    postes = lire_postes(EXPERIENCE_GROUPE_EN_TETE)

    assert [p.contrat for p in postes] == ["cdi", "temps plein"]
    assert [p.employeur for p in postes] == ["grande entreprise", "grande entreprise"]


def test_entete_de_groupe_avec_tiret_final():
    texte = "Expérience\nGrande Entreprise\nCDI · 36 ans 4 mois-\nVendeur\nmai 2025 - oct. 2026 · 1 an 6 mois"

    postes = lire_postes(texte)

    assert [p.libelle for p in postes] == ["Vendeur"]
    assert postes[0].employeur == "grande entreprise"


def test_teletravail_n_est_pas_un_contrat():
    texte = "Coach\nCabinet · Indépendant\n2020 - aujourd’hui · 6 ans\nParis, France · À distance"

    assert [p.libelle for p in lire_postes(texte)] == ["Coach"]


def test_formation_et_coaching_est_une_offre_pas_une_formation_suivie():
    texte = "Formation et coaching professionnel\nCabinet · Indépendant\n2020 - aujourd’hui · 6 ans"

    assert deriver_signaux(texte).coach_en_cours


def test_stage_chez_un_employeur_public_n_est_pas_la_fonction_publique():
    texte = (
        "Coach entreprise\nCabinet Exemple · Freelance\njanv. 2022 - aujourd'hui · 4 ans\n"
        "Stage - Assistante administrative\nMairie de Exemple · Stage\n2010 - 2010 · 3 mois"
    )

    signaux = deriver_signaux(texte)

    assert not signaux.postes[1].public
    assert not signaux.fonction_publique
    assert estimer_verdict(signaux).verdict == BON


def test_poste_salarie_chez_un_employeur_public_reste_la_fonction_publique():
    texte = (
        "Coach entreprise\nCabinet Exemple · Freelance\njanv. 2022 - aujourd'hui · 4 ans\n"
        "Assistante administrative\nMairie de Exemple · CDD\n2010 - 2012 · 2 ans"
    )

    assert deriver_signaux(texte).fonction_publique
