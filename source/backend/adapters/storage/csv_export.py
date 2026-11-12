"""CSV export for extracted LinkedIn profiles.

No Streamlit import here (see CLAUDE.md / ARCHITECTURE.md): this module must
stay usable standalone, independently of the UI.
"""

import csv
from pathlib import Path

from source.backend.adapters.storage.profile_store import INDICATEURS_FIGES, PREFIXE_FIGE
from source.backend.core import parcours
from source.backend.core.departement import deriver_departement
from source.backend.core.profile_scoring import (
    ReglesScoring,
    charger_regles,
    selectionner_profils_interessants,
)

# Email added in POC-002 (visited from the individual profile page); blank
# when the profile doesn't display it publicly.
# email_web/site_web added in POC-004 (deterministic web enrichment pipeline,
# no LLM): alternative contact found via Brave Search + regex extraction,
# blank when nothing conclusive was found.
# categorie/score/justification added in POC-003 (deterministic rule engine):
# blank when the profile hasn't been scored yet. commentaire_client is the
# column the client fills in to tell us whether the criterion/score is
# relevant - blank on a fresh export, re-imported into the store afterwards.
# date_collecte/ne_plus_traiter added in POC-006: they come from the profile
# store (the CSV is now a view of it) and carry the two RGPD guardrails,
# limited retention and right to object. Both are visible to the client
# (user decision, 26/08/2026) so an objection can be expressed in the CSV.
# date_visite_email/date_enrichissement_web/statut_coordonnees added in
# POC-009: the two dates tell "attempted, nothing found" apart from "not
# attempted yet", and statut_coordonnees carries the human ruling on the web
# contact details. The status is exported because that is how the review comes
# back into the store, exactly like commentaire_client.
# departement added in POC-015 (client suggestion of 11/09/2026, to sort the
# workbook): unlike every other column it is not read from the store, it is
# derived from localisation at export time - blank when the location cannot be
# tied to exactly one departement. No re-import path reads it back.
# The career columns added in POC-018 (client request of 05/11/2026: show why
# the tool ranks a profile, so the client can say which line is wrong) are
# derived the same way: computed at export time from the raw Experience and
# About text the caller passes in, with the complementary reading taken as the
# measure takes it (parcours.textes_du_parcours). The verdict is never stored
# (decision D3) and the raw text never leaves the store: only these indicator
# cells are written. A caller that passes no career text (run_poc001, 003,
# 004) gets them blank - "not computed", never a made-up "non".
# Renamed on 12/11/2026, before any workbook carrying them was sent: the
# verdict rests on the Experience section alone (About feeds no rule), hence
# verdict_experience; proposition_contact is the combination recommended in the
# mail of 11/11/2026 (title threshold, then the Experience verdict removes the
# bad and unrelated profiles) - a proposal, the client has not adopted it.
COLONNES_PARCOURS = [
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
DERIVED_CSV_FIELDS = ["departement", *COLONNES_PARCOURS]

PROFILE_CSV_FIELDS = [
    "nom",
    "url",
    "localisation",
    "departement",
    "titre",
    "email",
    "email_web",
    "site_web",
    "categorie",
    "score_titre",
    "justification",
    "commentaire_client",
    *COLONNES_PARCOURS,
    "date_collecte",
    "ne_plus_traiter",
    "date_visite_email",
    "date_enrichissement_web",
    "statut_coordonnees",
]

# Single export file shared by every run script (POC-009, user decision of
# 28/08/2026). Before it, run_poc001 wrote profils_extraits.csv and run_poc003
# profils_extraits_scores.csv - two names for two views of the same store,
# carrying identical content once the scoring had run, and the first no longer
# holding the raw extraction its name suggested. The older files are left on
# disk untouched (CLAUDE.md rule 3), they simply stop being written.
EXPORT_CSV = Path("./profils_magasin.csv")

# Exported name -> store column, where they differ (12/11/2026). The store keeps
# "score" (no migration); the file says it is the title's score, so that it is
# not read as an overall rating next to verdict_experience.
CHAMPS_RENOMMES = {"score_titre": "score"}


def _oui_non(valeur: bool) -> str:
    return "oui" if valeur else "non"


def _annees(mois: int) -> str:
    """70 -> '5,8', 18 -> '1,5', 12 -> '1': years, one decimal, French comma."""
    texte = f"{mois / 12:.1f}".replace(".", ",")
    return texte.removesuffix(",0")


def _est_lu(profil: dict[str, str]) -> bool:
    return bool(str(profil.get("date_lecture_parcours") or "").strip())


def _proposition_contact(
    profil: dict[str, str], verdict: str, regles: ReglesScoring | None
) -> str:
    """Blank when the profile has no title score to start from."""
    if not str(profil.get("score") or "").strip():
        return ""
    retenu = bool(selectionner_profils_interessants([profil], regles=regles or charger_regles()))
    return parcours.proposer_contact(retenu, verdict)


class IndicateursIndisponibles(ValueError):
    """A read profile whose text is gone and whose indicators were never frozen."""


def _texte_supprime(profil: dict[str, str]) -> bool:
    return bool(str(profil.get("date_suppression_texte") or "").strip())


def _indicateurs_figes(profil: dict[str, str]) -> dict[str, str]:
    if not str(profil.get("date_figeage") or "").strip():
        raise IndicateursIndisponibles(
            f"indicateurs non figes pour {profil.get('url', '?')} : export impossible"
        )
    return {c: str(profil.get(PREFIXE_FIGE + c) or "") for c in INDICATEURS_FIGES}


def colonnes_parcours(
    profil: dict[str, str],
    regles: ReglesScoring | None = None,
    depuis_figes: bool | None = None,
) -> dict[str, str]:
    """The POC-018 indicator cells of one profile, blank when it was not read.

    Computed from the same text as the measure (complement included), so the
    workbook shows the verdict run_poc016_evaluation measured. A profile with
    no position read is "indéterminé": its yes / no cells stay blank rather
    than claim "non" on a page that showed nothing. The title selection behind
    proposition_contact uses `regles`, loaded from the JSON file when omitted.

    POC-016 step 11: once the text is deleted (date_suppression_texte set), the
    cells are read from the frozen indicators, proposition_contact being
    recomputed from the title score and the frozen verdict. depuis_figes forces
    either source (True: frozen, False: text), for the cell-by-cell check
    before deletion. A read profile with neither text nor frozen indicators
    raises IndicateursIndisponibles: blank cells would pass for "not read".
    """
    if not _est_lu(profil):
        return dict.fromkeys(COLONNES_PARCOURS, "")
    if depuis_figes is None:
        depuis_figes = _texte_supprime(profil)
    if depuis_figes:
        cellules = _indicateurs_figes(profil)
    elif _texte_supprime(profil):
        raise IndicateursIndisponibles(
            f"texte supprime pour {profil.get('url', '?')} : rien a calculer"
        )
    else:
        cellules = indicateurs_du_texte(profil)
    return {
        "proposition_contact": _proposition_contact(
            profil, cellules["verdict_experience"], regles
        ),
        **cellules,
    }


def indicateurs_du_texte(profil: dict[str, str]) -> dict[str, str]:
    """The INDICATEURS_FIGES cells of a read profile, computed from its text.

    What figer_indicateurs stores before the deletion: every cell of
    colonnes_parcours except proposition_contact.
    """
    signaux = parcours.deriver_signaux(*parcours.textes_du_parcours(profil))
    estime = parcours.estimer_verdict(signaux)
    motif = " ; ".join(estime.motifs)
    if estime.verdict == parcours.BON and not motif:
        motif = "aucun critère négatif"
    if signaux.nb_postes == 0:
        lecture = "page vide"
    elif signaux.lecture_incomplete:
        lecture = "partielle"
    else:
        lecture = "entière"

    cellules = {
        "verdict_experience": estime.verdict,
        "motif_verdict": motif,
        "lecture": lecture,
        "coach_business_en_cours": "",
        "anciennete_coach": "",
        "activite_parallele": "",
        "fonction_publique": "",
        "ancien_dirigeant_prive": "",
    }
    if estime.verdict != parcours.INDETERMINE:
        cellules |= {
            "coach_business_en_cours": _oui_non(signaux.coach_business_en_cours),
            "anciennete_coach": _annees(signaux.anciennete_coach_mois)
            if signaux.coach_en_cours
            else "",
            "activite_parallele": _oui_non(signaux.activite_parallele),
            "fonction_publique": _oui_non(signaux.fonction_publique),
            "ancien_dirigeant_prive": _oui_non(signaux.ancien_dirigeant_prive),
        }
    return cellules


def export_profiles_to_csv(
    profiles: list[dict[str, str]],
    output_path: Path,
    regles: ReglesScoring | None = None,
    depuis_figes: bool | None = None,
) -> None:
    """Write extracted profiles to a CSV file with the expected field set.

    Derived columns are always recomputed, whatever the incoming dict carries:
    a value edited in a returned workbook must not survive a re-export as if
    it were derived. Each row is built on PROFILE_CSV_FIELDS only, so the raw
    career text a caller passes in can never reach the file. The scoring rules
    are loaded once, and only when some profile was read.
    """
    if regles is None and any(_est_lu(p) for p in profiles):
        regles = charger_regles()
    lignes = []
    for profil in profiles:
        derivees = {
            "departement": deriver_departement(profil.get("localisation")),
            **colonnes_parcours(profil, regles, depuis_figes),
        }
        # A renamed column is read under its store name, or under its exported
        # name when the caller passes back rows of an earlier export.
        lignes.append(
            {
                champ: derivees.get(
                    champ, profil.get(CHAMPS_RENOMMES.get(champ, champ), profil.get(champ, ""))
                )
                for champ in PROFILE_CSV_FIELDS
            }
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=PROFILE_CSV_FIELDS, restval="")
        writer.writeheader()
        writer.writerows(lignes)
