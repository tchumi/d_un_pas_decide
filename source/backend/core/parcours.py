"""Career signals derived from a profile's "Experience" and "About" text — POC-016.

The client judges a profile on its career path (former executive, actually
practising coach or merely certified, several jobs at once), which the title
alone cannot tell (measured 29/10/2026: "multi fonction" is unreadable in the
title). These signals are read from the *structure* of the Experience text -
its date-range lines - rather than from free-text keywords, which fire far too
easily on long text (POC-007 substring trap, "marche" / "marché").

Pure functions over plain text: no Playwright, no Streamlit, testable without
a browser. Whether the raw text or only these signals get stored is decided by
the client (plan_POC-016.md, question 2); nothing here writes anything.
"""

import re
from dataclasses import dataclass, field, replace
from datetime import date

from source.backend.core.profile_scoring import normaliser

# A position's date line: "janv. 2019 - aujourd'hui · 5 ans 10 mois",
# "2015 - 2019 · 4 ans", "Mar 2020 - Present · 4 yrs 7 mos". The start must
# carry a year, the end a year or an "ongoing" word.
_LIGNE_DATES = re.compile(
    r"^(?:[^\d\s]+\.?\s+)?(?P<debut>(?:19|20)\d{2})\s*[-–—]\s*"
    r"(?P<fin>(?:[^\d\s]+\.?\s+)?(?:19|20)\d{2}|aujourd\S*hui|present|now)"
    r"(?:\s*·\s*(?P<duree>.+))?$",
    re.IGNORECASE,
)
_FIN_EN_COURS = re.compile(r"aujourd|present|now", re.IGNORECASE)
_ANNEE = re.compile(r"(?:19|20)\d{2}")

# A position shown with one date and no range ("nov. 2024", survey of
# 30/10/2026). Months are spelled out so that "Promo 2017" is not read as a date.
_LIGNE_DATE_SEULE = re.compile(
    r"^(?:(?:janv|févr|fevr|mars|avr|mai|juin|juil|août|aout|sept?|oct|nov|déc|dec"
    r"|jan|feb|mar|apr|may|jun|jul|aug)\.?\s+)?(?:19|20)\d{2}"
    r"(?:\s*·\s*(?P<duree>.+))?$",
    re.IGNORECASE,
)

# The skills line under a position: "Coaching de vie et 4 compétences de plus".
# Matched on normaliser() output.
_LIGNE_COMPETENCES = re.compile(r"\d+ competences? de plus$|\d+ more skills?$")

# A title that only states a legal status says nothing about the activity:
# whether it is a second job or the coaching itself is in its skills line.
_TITRE_STATUT_SEUL = re.compile(
    r"^(?:auto ?entrepreneure?|micro ?entrepreneure?|freelance|independante?)$"
)

# LinkedIn's "Fonctionnaire" contract type: a fact shown on the page, not a guess
# from a list of public employers.
_MOT_FONCTIONNAIRE = re.compile(r"\bfonctionnaire\b")

_DUREE_ANS = re.compile(r"(\d+)\s*(?:ans?|yrs?|years?)\b", re.IGNORECASE)
_DUREE_MOIS = re.compile(r"(\d+)\s*(?:mois|mos?|months?)\b", re.IGNORECASE)

# "Afficher les 8 expériences" / "Show all 8 experiences": the profile page
# only lists the first positions, the rest sit behind a second page that this
# ticket does not visit (plan_POC-016.md, question 5).
_TOTAL_ANNONCE = re.compile(r"(?:afficher les|show all)\s+(\d+)\s+exp", re.IGNORECASE)

# Matched on normaliser() output, at word starts only: "coach" also catches
# "coaching" and "coachs", never a word merely containing the letters.
_MOT_COACH = re.compile(r"\bcoach")
_MOTS_DIRECTION = re.compile(
    r"\b(?:directeur|directrice|dirigeant|dirigeante|ceo|coo|cfo|dg|pdg|gerant|gerante"
    r"|president|presidente|fondateur|fondatrice|managing director|general manager"
    r"|chef d entreprise|cheffe d entreprise)\b"
)

# How many lines before a date line may describe its position: the title and
# the "Company · contract type" line.
_FENETRE_POSTE = 2

# Step 8 (plan_POC-016.md, validated 10/11/2026). All matched on normaliser() output.
# The contract types LinkedIn shows after "Company · " (survey of 10/11/2026).
_MOTS_CONTRAT = (
    r"(?:independant|freelance|cdi|cdd|fonctionnaire|stage|contrat en alternance|alternance"
    r"|apprentissage|interimaire|temps plein|temps partiel|benevolat|benevole|saisonnier"
    r"|self employed|full time|part time|contract|internship|apprenticeship)"
)
_CONTRAT = re.compile(rf"^{_MOTS_CONTRAT}\b")
# A contract type alone on its line, as in a grouped entry: "Title" / "CDI" / dates.
_CONTRAT_SEUL = re.compile(rf"^{_MOTS_CONTRAT}(?: (?:a )?{_MOTS_CONTRAT})*$")
# A duration on its own line opens a grouped entry: "EDF" / "16 ans 11 mois".
# A trailing dash is sometimes rendered ("36 ans 4 mois-").
_LIGNE_DUREE = re.compile(
    r"^\d+\s*(?:ans?|yrs?|years?|mois|mos?|months?)(?:\s+\d+\s*(?:mois|mos?|months?))?"
    r"[\s\-–]*$",
    re.IGNORECASE,
)
# Public employers, matched on the employer only, never on free text. EDF, La
# Poste, CCI and the public engineering schools are deliberately left out (user, 10/11).
_EMPLOYEUR_PUBLIC = re.compile(
    r"\b(?:ministere|education nationale|rectorat|academie|mairie|ville de|ville d|commune de"
    r"|commune d|departement de|departement d|conseil departemental|conseil regional"
    r"|conseil general|region|agglomeration|metropole|communaute de communes|universite"
    r"|lycee|college|chu|centre hospitalier|ap hp|cnfpt|ira|prefecture|police|gendarmerie"
    r"|armees?(?! du salut)|france travail|pole emploi|caf|cpam|urssaf)\b"
)
# Non-profit employers: not "private" for an "excellent" verdict. "EHPAD" alone is not enough.
_EMPLOYEUR_ASSOCIATIF = re.compile(
    r"\b(?:association|federation|fondation|ong|croix rouge|reseau initiative)\b|^initiative\b"
)
# Life coaching: a "bad" verdict for the client, unlike an unqualified coach.
_COACH_DE_VIE = re.compile(
    r"\b(?:coach de vie|coaching de vie|life coach|developpement personnel|bien etre"
    r"|parental|holistique)"
)
# A training course is not an activity: "Formation au coaching professionnel".
# "Formation et coaching" is an offer, not a course. "En formation chez X" is
# a trainee, trained but not practising (step 7 bis, user decision 10/11/2026).
_TITRE_FORMATION = re.compile(
    r"^(?:formation (?:au|aux|a la|a l|en|de|d)\b|certification\b|en formation\b)"
)
# An internship is not a public-sector career: a "Stage" at a town hall does
# not make a coach a civil servant (step 9, user decision of 10/11/2026).
_STAGE = re.compile(r"^(?:stage|stagiaire|internship|intern)\b")
# Employer names that say nothing about who the employer is.
_EMPLOYEUR_GENERIQUE = re.compile(
    r"^(?:auto ?entrepreneure?|micro ?entrepreneure?|freelance|independante?|self employed)?$"
)
# Signs that LinkedIn showed only part of the text: the list of positions
# ("Tout afficher", "Afficher les 8 expériences") or a paragraph ("… plus").
_LISTE_TRONQUEE = re.compile(r"^(?:tout afficher|afficher tout|show all)\b")
_TEXTE_COUPE = re.compile(r"(?:…|\.\.\.)\s*(?:voir plus|plus|see more|more)$", re.IGNORECASE)
_ENTETE_EXPERIENCE = {"experience", "experiences"}

# Verdicts, in the client's words (grid of 03/11/2026, call of 05/11/2026).
INDETERMINE = "indéterminé"
RIEN_A_VOIR = "rien à voir"
MAUVAIS = "mauvais"
BON = "bon"
EXCELLENT = "excellent"


@dataclass(frozen=True)
class Poste:
    """One position read off the Experience text.

    employeur and contrat are normalised; empty when the page does not show them.
    date_connue is False for a position shown without any date line.
    """

    libelle: str
    en_cours: bool
    duree_mois: int
    coach: bool
    direction: bool
    fonctionnaire: bool = False
    employeur: str = ""
    contrat: str = ""
    date_connue: bool = True
    formation: bool = False
    public: bool = False
    associatif: bool = False
    coach_de_vie: bool = False


@dataclass(frozen=True)
class SignauxParcours:
    """What the Experience and About text says about a career, as signals.

    nb_postes counts the positions read on the page; total_annonce is the
    count LinkedIn announces when the list is truncated (0 when it is not, or
    when the Experience section was not read at all).
    """

    nb_postes: int = 0
    nb_postes_en_cours: int = 0
    coach_en_cours: bool = False
    anciennete_coach_mois: int = 0
    autre_poste_en_cours: bool = False
    ancien_dirigeant: bool = False
    fonction_publique: bool = False
    total_annonce: int = 0
    longueur_infos: int = 0
    postes: tuple[Poste, ...] = field(default=(), repr=False)
    # Step 8 signals, read against the client's grid.
    coach_business_en_cours: bool = False
    coach_de_vie: bool = False
    activite_parallele: bool = False
    ancien_dirigeant_prive: bool = False
    associatif: bool = False
    coach_recent: bool = False
    # What LinkedIn did not show: the verdict is computed on the part read.
    liste_tronquee: bool = False
    experience_coupee: bool = False
    infos_coupee: bool = False

    @property
    def lecture_incomplete(self) -> bool:
        # Only a truncated list of positions hides text. The survey of
        # 10/11/2026 showed "… plus" is a display cut: inner_text already
        # holds the whole paragraph, clicking adds nothing (5 clicks, 3
        # profiles). experience_coupee and infos_coupee stay as indicators.
        return self.liste_tronquee


@dataclass(frozen=True)
class VerdictEstime:
    """The grid's verdict on the text read, never stored (decision D3).

    provisoire: the verdict rests on an incomplete reading and on the absence of
    a negative criterion, which the unread part could still hold. A "mauvais"
    verdict is never provisional: the negative criterion was read.
    """

    verdict: str
    provisoire: bool
    lecture_incomplete: bool
    motifs: tuple[str, ...] = ()


def lignes_utiles(texte: str) -> list[str]:
    """Non-empty stripped lines, consecutive duplicates removed.

    LinkedIn renders most texts twice (a visible copy and a screen-reader
    copy), which inner_text returns as two identical lines in a row.
    """
    lignes: list[str] = []
    for brute in (texte or "").splitlines():
        ligne = brute.strip()
        if ligne and (not lignes or lignes[-1] != ligne):
            lignes.append(ligne)
    return lignes


def duree_en_mois(duree: str) -> int:
    """'5 ans 10 mois' -> 70, '1 yr' -> 12, '' -> 0."""
    ans = _DUREE_ANS.search(duree or "")
    mois = _DUREE_MOIS.search(duree or "")
    return (int(ans.group(1)) * 12 if ans else 0) + (int(mois.group(1)) if mois else 0)


def _est_ligne_de_dates(ligne: str) -> bool:
    return bool(_LIGNE_DATES.match(ligne) or _LIGNE_DATE_SEULE.match(ligne))


def _duree_du_poste(dates: re.Match[str], annee_courante: int) -> int:
    """Stated duration, or one worked out from the years when none is shown.

    LinkedIn shows no duration on year-only dates ("1995 – 2012", survey of
    30/10/2026): reading those as 0 months would call a long career brand new.
    """
    if dates.group("duree"):
        return duree_en_mois(dates.group("duree"))
    fin = _ANNEE.search(dates.group("fin"))
    annee_fin = int(fin.group()) if fin else annee_courante
    return max(0, annee_fin - int(dates.group("debut"))) * 12


def _employeur_et_contrat(ligne: str) -> tuple[str, str] | None:
    """('education nationale', 'fonctionnaire') for "Education nationale · Fonctionnaire".

    None when the part after "·" is not a contract type: a location line
    ("Paris, France · Hybride") or a grouped entry's header ("Temps plein · 12 ans").
    """
    if "·" not in ligne or _est_ligne_de_dates(ligne):
        return None
    employeur, _, contrat = ligne.rpartition("·")
    if _LIGNE_DUREE.match(contrat.strip()) or not _CONTRAT.match(normaliser(contrat)):
        return None
    return normaliser(employeur), normaliser(contrat)


def _entete_de_groupe(lignes: list[str], i: int) -> tuple[str, str, int] | None:
    """(employer, contract, months) when line i opens a grouped entry.

    Two shapes: "EDF" / "16 ans 11 mois", and "Company" / "Temps plein · 12 ans".
    """
    ligne = lignes[i]
    contrat = ""
    if "·" in ligne and not _est_ligne_de_dates(ligne):
        avant, _, apres = ligne.rpartition("·")
        if not (_LIGNE_DUREE.match(apres.strip()) and _CONTRAT.match(normaliser(avant))):
            return None
        contrat, ligne = normaliser(avant), apres.strip()
    if not _LIGNE_DUREE.match(ligne):
        return None
    employeur = normaliser(lignes[i - 1]) if i > 0 else ""
    return employeur, contrat, duree_en_mois(ligne)


def _ligne_de_titre(ligne: str) -> bool:
    """Whether a line may be a position's title (not a date, contract, skills or cut line)."""
    return not (
        _est_ligne_de_dates(ligne)
        or _employeur_et_contrat(ligne)
        or _CONTRAT_SEUL.match(normaliser(ligne))
        or _LIGNE_DUREE.match(ligne)
        or _LIGNE_COMPETENCES.search(normaliser(ligne))
        or _TEXTE_COUPE.search(ligne)
    )


def _fenetre_avant(lignes: list[str], i: int) -> list[str]:
    """Up to two lines before a date line, the old reading for a position shown
    without a contract type and outside a grouped entry."""
    fenetre = lignes[max(0, i - _FENETRE_POSTE) : i]
    # Never reach back past the previous position's date line, nor take the
    # previous position's skills for this one's description.
    while fenetre and _est_ligne_de_dates(fenetre[0]):
        fenetre = fenetre[1:]
    return [l for l in fenetre if not _LIGNE_COMPETENCES.search(normaliser(l))]


def _construire_poste(
    libelle: str,
    employeur: str,
    contrat: str,
    description: str,
    en_cours: bool,
    duree_mois: int,
    date_connue: bool = True,
    competences: list[str] | None = None,
) -> Poste:
    titre = normaliser(libelle)
    formation = bool(_TITRE_FORMATION.match(titre))
    stage = bool(_STAGE.match(contrat) or _STAGE.match(titre))
    coach = bool(_MOT_COACH.search(description)) and not formation
    if not coach and not formation and _TITRE_STATUT_SEUL.match(titre):
        # Only for a status title: on "DRH" a coaching skill must not hide
        # the second job, which is what this signal is there to show.
        coach = any(
            _LIGNE_COMPETENCES.search(normaliser(l)) and _MOT_COACH.search(normaliser(l))
            for l in competences or []
        )
    return Poste(
        libelle=libelle,
        en_cours=en_cours,
        duree_mois=duree_mois,
        coach=coach,
        direction=bool(_MOTS_DIRECTION.search(description)),
        fonctionnaire=bool(_MOT_FONCTIONNAIRE.search(f"{description} {contrat}")),
        employeur=employeur,
        contrat=contrat,
        date_connue=date_connue,
        formation=formation,
        public=bool(_EMPLOYEUR_PUBLIC.search(employeur)) and not stage,
        associatif=bool(_EMPLOYEUR_ASSOCIATIF.search(employeur)),
        coach_de_vie=coach and bool(_COACH_DE_VIE.search(description)),
    )


def lire_postes(texte_experience: str, annee_courante: int | None = None) -> list[Poste]:
    """Positions found in the Experience text, in page order.

    One position per date line, plus the positions LinkedIn shows without any
    date: a "Company · contract type" line not followed by dates, or the lines
    between the section heading and the first position. An undated position is
    taken as ongoing when it heads the list (LinkedIn lists ongoing positions
    first [inference]), as ended otherwise.
    """
    annee_courante = annee_courante or date.today().year
    lignes = lignes_utiles(texte_experience)
    if lignes and normaliser(lignes[0]) in _ENTETE_EXPERIENCE:
        lignes = lignes[1:]
    rangs_dates = [i for i, ligne in enumerate(lignes) if _est_ligne_de_dates(ligne)]
    # (first line of the position, Poste) - sorted at the end, page order.
    trouves: list[tuple[int, Poste]] = []
    groupe: tuple[str, str] | None = None
    groupe_reste = 0
    for i, ligne in enumerate(lignes):
        entete = _entete_de_groupe(lignes, i)
        if entete:
            groupe, groupe_reste = entete[:2], entete[2]
            continue
        if _est_ligne_de_dates(ligne):
            dates = _LIGNE_DATES.match(ligne)
            if dates:
                en_cours = bool(_FIN_EN_COURS.search(dates.group("fin")))
                duree_mois = _duree_du_poste(dates, annee_courante)
            else:
                en_cours = False
                duree_mois = duree_en_mois(_LIGNE_DATE_SEULE.match(ligne).group("duree") or "")
            precedente = lignes[i - 1] if i > 0 else ""
            emploi = _employeur_et_contrat(precedente)
            if emploi:
                # "Title" / "Company · contract" / dates: a top-level position,
                # which also closes any grouped entry.
                groupe, groupe_reste = None, 0
                titre = lignes[i - 2] if i > 1 and _ligne_de_titre(lignes[i - 2]) else ""
                employeur, contrat = emploi
                debut = i - 2 if titre else i - 1
            elif _CONTRAT_SEUL.match(normaliser(precedente)):
                # "Title" / "CDI" / dates, mostly inside a grouped entry.
                titre = lignes[i - 2] if i > 1 and _ligne_de_titre(lignes[i - 2]) else ""
                employeur = groupe[0] if groupe and groupe_reste > 0 else ""
                contrat = normaliser(precedente)
                debut = i - 2 if titre else i - 1
                if groupe and groupe_reste > 0:
                    groupe_reste -= duree_mois
            elif groupe and groupe_reste > 0 and precedente and _ligne_de_titre(precedente):
                # Grouped entry: the title sits right above its dates, the
                # employer is the group's. The group closes once its stated
                # duration is used up by its positions [inference].
                titre, (employeur, contrat), debut = precedente, groupe, i - 1
                groupe_reste -= duree_mois
            else:
                fenetre = _fenetre_avant(lignes, i)
                # The title is the line without "·": the other one is
                # "Company · contract type", or "Full-time · 6 yrs".
                titre = next((l for l in fenetre if "·" not in l), fenetre[-1] if fenetre else "")
                autres = [l for l in fenetre if l is not titre]
                employeur = normaliser(autres[0].rpartition("·")[0] or autres[0]) if autres else ""
                contrat = ""
                debut = i - len(fenetre)
            fin_du_poste = next((r for r in rangs_dates if r > i), len(lignes))
            trouves.append(
                (
                    debut,
                    _construire_poste(
                        titre,
                        employeur,
                        contrat,
                        normaliser(f"{titre} {employeur}"),
                        en_cours,
                        duree_mois,
                        competences=lignes[i + 1 : fin_du_poste],
                    ),
                )
            )
            continue
        emploi = _employeur_et_contrat(ligne)
        suivante = lignes[i + 1] if i + 1 < len(lignes) else ""
        if emploi and not _est_ligne_de_dates(suivante):
            titre = lignes[i - 1] if i > 0 and _ligne_de_titre(lignes[i - 1]) else ""
            trouves.append(
                (
                    i - 1 if titre else i,
                    _construire_poste(
                        titre, *emploi, normaliser(f"{titre} {emploi[0]}"), False, 0, False
                    ),
                )
            )
    # Lines above the first position found: one undated position
    # ("Coach professionnel" / "Own Coaching"), at most a title and an employer.
    if trouves:
        premier = min(debut for debut, _ in trouves)
        orphelines = lignes[:premier]
        # A grouped entry's header ("Sanofi" / "18 ans") is not a position.
        if (
            0 < len(orphelines) <= _FENETRE_POSTE
            and all(_ligne_de_titre(l) for l in orphelines)
            and not any(_entete_de_groupe(lignes, k) for k in range(premier))
        ):
            employeur = normaliser(orphelines[1]) if len(orphelines) > 1 else ""
            trouves.append(
                (
                    -1,
                    _construire_poste(
                        orphelines[0],
                        employeur,
                        "",
                        normaliser(" ".join(orphelines)),
                        False,
                        0,
                        False,
                    ),
                )
            )
    trouves.sort(key=lambda t: t[0])
    postes = [p for _, p in trouves]
    if postes and not postes[0].date_connue:
        postes[0] = replace(postes[0], en_cours=True)
    return postes


def _meme_employeur(a: Poste, b: Poste) -> bool:
    """Same named employer; "Indépendant" or an empty name tells nothing."""
    return a.employeur == b.employeur and not _EMPLOYEUR_GENERIQUE.match(a.employeur)


def deriver_signaux(texte_experience: str, texte_infos: str = "") -> SignauxParcours:
    """Career signals of one profile; empty text gives empty signals, never an error."""
    postes = lire_postes(texte_experience)
    en_cours = [p for p in postes if p.en_cours]
    coachs_en_cours = [p for p in en_cours if p.coach]
    coachs_business = [p for p in coachs_en_cours if not p.coach_de_vie]
    autres_en_cours = [p for p in en_cours if not p.coach and not p.formation]
    lignes_exp = lignes_utiles(texte_experience)
    total = _TOTAL_ANNONCE.search(texte_experience or "")
    # "· Fonctionnaire" anywhere in Experience: a contract shown on the page,
    # kept even if the reader missed its position (user's rule, 10/11/2026).
    contrat_fonctionnaire = any(
        "·" in l and _MOT_FONCTIONNAIRE.search(normaliser(l.rpartition("·")[2]))
        for l in lignes_exp
    )
    durees_business = [p.duree_mois for p in coachs_business if p.date_connue]
    return SignauxParcours(
        nb_postes=len(postes),
        nb_postes_en_cours=len(en_cours),
        coach_en_cours=bool(coachs_en_cours),
        anciennete_coach_mois=max((p.duree_mois for p in coachs_en_cours), default=0),
        autre_poste_en_cours=bool(autres_en_cours),
        ancien_dirigeant=any(p.direction and not p.en_cours for p in postes),
        fonction_publique=contrat_fonctionnaire
        or any(p.fonctionnaire or p.public for p in postes),
        total_annonce=int(total.group(1)) if total else 0,
        longueur_infos=len(" ".join(lignes_utiles(texte_infos))),
        postes=tuple(postes),
        coach_business_en_cours=bool(coachs_business),
        coach_de_vie=any(p.coach_de_vie for p in coachs_en_cours),
        activite_parallele=any(
            not any(_meme_employeur(p, c) for c in coachs_en_cours) for p in autres_en_cours
        ),
        ancien_dirigeant_prive=any(
            p.direction and not p.en_cours and not (p.fonctionnaire or p.public or p.associatif)
            for p in postes
        ),
        associatif=any(p.associatif for p in postes),
        coach_recent=bool(durees_business) and max(durees_business) < 24,
        liste_tronquee=bool(total)
        or any(_LISTE_TRONQUEE.match(normaliser(l)) for l in lignes_exp),
        experience_coupee=any(_TEXTE_COUPE.search(l) for l in lignes_exp),
        infos_coupee=any(_TEXTE_COUPE.search(l) for l in lignes_utiles(texte_infos)),
    )


def textes_du_parcours(profil: dict[str, str], avec_complement: bool = True) -> tuple[str, str]:
    """(Experience, About) to judge: the complementary reading where there is one.

    Section by section: the second visit sees at least what the first saw, so
    its text wins; an empty one (detail page not loaded, no About) falls back
    to the first reading rather than reading as "nothing". Shared by the
    measure (run_poc016_evaluation) and the export (POC-018), so that both
    give the same verdict.
    """
    experience = profil.get("texte_experience") or ""
    infos = profil.get("texte_infos") or ""
    if not avec_complement or not (profil.get("date_lecture_complementaire") or "").strip():
        return experience, infos
    return (
        profil.get("texte_experience_complet") or experience,
        profil.get("texte_infos_complet") or infos,
    )


A_CONTACTER = "à contacter"
ECARTE_PAR_LE_TITRE = "écarté par le titre"
ECARTE_PAR_L_EXPERIENCE = "écarté par l'expérience"


def proposer_contact(retenu_par_titre: bool, verdict: str) -> str:
    """The combination recommended to the client (mail of 11/11/2026).

    The profiles the title keeps, minus those the Experience reading judges
    bad or unrelated. An undetermined verdict (nothing read) removes nobody:
    the title's choice stands. A proposal, not a decision: the client has not
    adopted it yet.
    """
    if not retenu_par_titre:
        return ECARTE_PAR_LE_TITRE
    if verdict in (MAUVAIS, RIEN_A_VOIR):
        return ECARTE_PAR_L_EXPERIENCE
    return A_CONTACTER


def estimer_verdict(signaux: SignauxParcours) -> VerdictEstime:
    """The client's grid, negative criteria first (plan_POC-016.md, 05/11/2026).

    (a) no ongoing coach position -> rien à voir; (b) public sector, parallel
    activity or life coaching -> mauvais; (c) former private-sector executive
    -> excellent; (d) bon. No position read at all -> indéterminé.
    """
    incomplete = signaux.lecture_incomplete
    if signaux.nb_postes == 0:
        return VerdictEstime(INDETERMINE, False, incomplete, ("aucun poste lu",))
    if not signaux.coach_en_cours:
        return VerdictEstime(RIEN_A_VOIR, incomplete, incomplete, ("pas coach en activité",))
    negatifs = tuple(
        motif
        for motif, present in (
            ("fonction publique", signaux.fonction_publique),
            ("activité en parallèle", signaux.activite_parallele),
            ("coach de vie", signaux.coach_de_vie),
        )
        if present
    )
    if negatifs:
        return VerdictEstime(MAUVAIS, False, incomplete, negatifs)
    recent = ("coach récent",) if signaux.coach_recent else ()
    if signaux.ancien_dirigeant_prive:
        return VerdictEstime(EXCELLENT, incomplete, incomplete, ("ancien dirigeant privé", *recent))
    return VerdictEstime(BON, incomplete, incomplete, recent)
