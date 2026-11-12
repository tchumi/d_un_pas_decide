"""POC-016 step 9 entry script: measure the career-based verdict against the client's.

READ-ONLY, like run_poc014_evaluation whose store reader and verdict parser it
reuses: the store is opened with SQLite's `mode=ro`, the verdict of
core/parcours.py is computed in memory and never stored (decision D3).

Tuning is done on batch 1 (the 81 profiles collected before 07/10/2026); batch
2 (the 50 of 07/10) is the control set and is only shown with --controle, once
the rules are frozen (plan_POC-016.md, step 9) - looking at it while tuning is
how `profil_dirigeant` over-fitted.

The report shows names, verdicts, signal names and reading indicators, never
the raw Experience or About text.

Usage:
    python -m source.backend.adapters.storage.run_poc016_evaluation
    python -m source.backend.adapters.storage.run_poc016_evaluation --controle
    python -m source.backend.adapters.storage.run_poc016_evaluation --controle --avant

Step 7 bis: a profile read a second time (date_lecture_complementaire set) is
measured on its complementary text, section by section, the first reading
standing in for a section the second one left empty. --avant measures on the
first reading only, for the before / after comparison from the same store.

POC-016 step 11: once the raw text is deleted (date_suppression_texte set),
the measure cannot be replayed - the text is what it reads, and --avant needs
the first reading. The script then refuses rather than report every profile
"indetermine"; the figures published in document/Backlog.md are the reference.

Run standalone (never via `streamlit run`, see CLAUDE.md rule 6).
"""

import sys
from collections import Counter
from dataclasses import dataclass, field

from source.backend.adapters.storage.profile_store import DEFAULT_DB_PATH
from source.backend.adapters.storage.run_poc014_evaluation import (
    VERDICT_BON,
    VERDICT_EXCELLENT,
    VERDICT_MAUVAIS,
    VERDICT_RIEN_A_VOIR,
    VERDICTS,
    VERDICTS_POSITIFS,
    lire_profils_lecture_seule,
    parser_verdict,
)
from source.backend.core import parcours

# Moved to core/parcours.py in POC-018 so that the export reads the text
# exactly as this measure does; re-exported here for existing callers.
from source.backend.core.parcours import textes_du_parcours
from source.backend.core.profile_scoring import (
    ReglesScoring,
    charger_regles,
    scorer_profils,
    selectionner_profils_interessants,
)

# Batch 2, the control set, was collected on 07/10/2026; everything before is batch 1.
DEBUT_LOT_CONTROLE = "2026-10-07"
LOT_REGLAGE = "lot 1"
LOT_CONTROLE = "lot 2"

VERDICT_INDETERMINE = "indetermine"
VERDICTS_ESTIMES = (*VERDICTS, VERDICT_INDETERMINE)
# core/parcours.py speaks the client's accented words; the evaluator's are normalised.
_VERDICT_DU_PARCOURS = {
    parcours.EXCELLENT: VERDICT_EXCELLENT,
    parcours.BON: VERDICT_BON,
    parcours.MAUVAIS: VERDICT_MAUVAIS,
    parcours.RIEN_A_VOIR: VERDICT_RIEN_A_VOIR,
    parcours.INDETERMINE: VERDICT_INDETERMINE,
}

A_CONTACTER = "a contacter"
A_ECARTER = "a ecarter"
NON_DECIDE = "indetermine"

# The v2 title rules: kept at 60 (selection threshold), "excellent" tier at 80 (POC-014).
SEUIL_EXCELLENT_V2 = 80

# Signal names shown for a disagreement: what the verdict rests on, without the text.
_SIGNAUX_AFFICHES = (
    "coach_en_cours",
    "coach_business_en_cours",
    "coach_de_vie",
    "activite_parallele",
    "fonction_publique",
    "ancien_dirigeant_prive",
    "associatif",
    "coach_recent",
)
_INDICATEURS_LECTURE = ("liste_tronquee", "experience_coupee", "infos_coupee")


def decision(verdict: str) -> str:
    """Contact or not: excellent and good against bad and unrelated."""
    if verdict in VERDICTS_POSITIFS:
        return A_CONTACTER
    if verdict == VERDICT_INDETERMINE:
        return NON_DECIDE
    return A_ECARTER


def lot_de(profil: dict[str, str]) -> str:
    return LOT_CONTROLE if (profil.get("date_collecte") or "") >= DEBUT_LOT_CONTROLE else LOT_REGLAGE


@dataclass(frozen=True)
class LigneMesure:
    """One judged profile: client's verdict, estimated verdict, v2 title score."""

    url: str
    nom: str
    lot: str
    verdict_client: str
    verdict_estime: str
    provisoire: bool
    lecture_incomplete: bool
    motifs: tuple[str, ...]
    signaux: tuple[str, ...]
    indicateurs: tuple[str, ...]
    score_v2: int
    retenu_v2: bool

    @property
    def decision_client(self) -> str:
        return decision(self.verdict_client)

    @property
    def decision_estimee(self) -> str:
        return decision(self.verdict_estime)

    @property
    def decision_v2(self) -> str:
        return A_CONTACTER if self.retenu_v2 else A_ECARTER

    @property
    def excellent_v2(self) -> bool:
        return self.retenu_v2 and self.score_v2 >= SEUIL_EXCELLENT_V2

    @property
    def cas_lecture_complementaire(self) -> bool:
        """Client says bad, estimate says contact, part of the text unread:
        the case that decides whether step 7 bis (reading the rest) is worth it."""
        return (
            self.verdict_client == VERDICT_MAUVAIS
            and self.decision_estimee == A_CONTACTER
            and self.lecture_incomplete
        )


def mesurer_profils(
    profils: list[dict[str, str]], regles: ReglesScoring, avec_complement: bool = True
) -> list[LigneMesure]:
    """One LigneMesure per profile whose comment carries a verdict; nothing is modified."""
    scores = scorer_profils(profils, regles)
    retenus = {p["url"] for p in selectionner_profils_interessants(scores, regles=regles)}
    lignes = []
    for profil in scores:
        verdict_client = parser_verdict(profil.get("commentaire_client"))
        if verdict_client is None:
            continue
        signaux = parcours.deriver_signaux(*textes_du_parcours(profil, avec_complement))
        estime = parcours.estimer_verdict(signaux)
        lignes.append(
            LigneMesure(
                url=profil.get("url", ""),
                nom=profil.get("nom", ""),
                lot=lot_de(profil),
                verdict_client=verdict_client,
                verdict_estime=_VERDICT_DU_PARCOURS[estime.verdict],
                provisoire=estime.provisoire,
                lecture_incomplete=estime.lecture_incomplete,
                motifs=estime.motifs,
                signaux=tuple(s for s in _SIGNAUX_AFFICHES if getattr(signaux, s)),
                indicateurs=tuple(s for s in _INDICATEURS_LECTURE if getattr(signaux, s)),
                score_v2=int(profil["score"]),
                retenu_v2=profil.get("url", "") in retenus,
            )
        )
    return lignes


@dataclass(frozen=True)
class TableDecision:
    """Contact decision of one method against the client's."""

    # (method's decision, client's decision) -> number of profiles
    croisement: Counter = field(default_factory=Counter)

    @property
    def contactes(self) -> int:
        return sum(n for (m, _), n in self.croisement.items() if m == A_CONTACTER)

    @property
    def contactes_justes(self) -> int:
        return self.croisement[(A_CONTACTER, A_CONTACTER)]

    @property
    def positifs_client(self) -> int:
        return sum(n for (_, c), n in self.croisement.items() if c == A_CONTACTER)

    @property
    def precision(self) -> float:
        return self.contactes_justes / self.contactes if self.contactes else 0.0

    @property
    def rappel(self) -> float:
        return self.contactes_justes / self.positifs_client if self.positifs_client else 0.0


@dataclass(frozen=True)
class Resume:
    nb: int
    # (estimated verdict, client verdict) -> number of profiles
    matrice: Counter
    estime: TableDecision
    v2: TableDecision
    # (found, announced, client's) excellent counts
    excellents_estime: tuple[int, int, int]
    excellents_v2: tuple[int, int, int]
    cas_lecture_complementaire: int
    # motif -> client verdict -> number of profiles carrying it
    par_motif: dict[str, Counter]


def _excellents(lignes: list[LigneMesure], annonce) -> tuple[int, int, int]:
    annonces = [l for l in lignes if annonce(l)]
    return (
        sum(1 for l in annonces if l.verdict_client == VERDICT_EXCELLENT),
        len(annonces),
        sum(1 for l in lignes if l.verdict_client == VERDICT_EXCELLENT),
    )


def resumer(lignes: list[LigneMesure]) -> Resume:
    par_motif: dict[str, Counter] = {}
    for ligne in lignes:
        for motif in ligne.motifs:
            par_motif.setdefault(motif, Counter())[ligne.verdict_client] += 1
    return Resume(
        nb=len(lignes),
        matrice=Counter((l.verdict_estime, l.verdict_client) for l in lignes),
        estime=TableDecision(Counter((l.decision_estimee, l.decision_client) for l in lignes)),
        v2=TableDecision(Counter((l.decision_v2, l.decision_client) for l in lignes)),
        excellents_estime=_excellents(lignes, lambda l: l.verdict_estime == VERDICT_EXCELLENT),
        excellents_v2=_excellents(lignes, lambda l: l.excellent_v2),
        cas_lecture_complementaire=sum(1 for l in lignes if l.cas_lecture_complementaire),
        par_motif=par_motif,
    )


# --- display ---------------------------------------------------------------


def _afficher_table(nom: str, table: TableDecision) -> None:
    c = table.croisement
    print(
        f"  {nom:<16} contactes {table.contactes:>3} dont {table.contactes_justes:>3} bons ou exc."
        f" -> precision {table.precision:>4.0%}, rappel {table.rappel:>4.0%}"
        f" | ecartes a tort {c[(A_ECARTER, A_CONTACTER)]:>2}"
        f" | indetermines {c[(NON_DECIDE, A_CONTACTER)] + c[(NON_DECIDE, A_ECARTER)]:>2}"
        f" (dont {c[(NON_DECIDE, A_CONTACTER)]} bons ou exc.)"
    )


def _afficher_resume(titre: str, resume: Resume) -> None:
    print(f"--- {titre} : {resume.nb} profils ---")
    if not resume.nb:
        print()
        return
    _afficher_table("verdict estime", resume.estime)
    _afficher_table("regles v2 titre", resume.v2)
    for nom, (trouves, annonces, client) in (
        ("estime", resume.excellents_estime),
        ("v2 >= 80", resume.excellents_v2),
    ):
        print(f"  excellents {nom:<9}: {trouves} sur {annonces} annonces, {client} chez le client")
    print(
        f"  client mauvais, estime bon ou excellent, lecture incomplete : "
        f"{resume.cas_lecture_complementaire}"
    )
    print()


def _afficher_matrice(resume: Resume) -> None:
    abreges = {VERDICT_EXCELLENT: "exc", VERDICT_BON: "bon", VERDICT_MAUVAIS: "mauv",
               VERDICT_RIEN_A_VOIR: "rien", VERDICT_INDETERMINE: "indet"}
    print("Matrice estime (lignes) x client (colonnes)")
    print(f"  {'':<6}" + "".join(f"{abreges[v]:>6}" for v in VERDICTS) + f"{'total':>7}")
    for estime in VERDICTS_ESTIMES:
        valeurs = [resume.matrice[(estime, client)] for client in VERDICTS]
        print(f"  {abreges[estime]:<6}" + "".join(f"{v:>6}" for v in valeurs) + f"{sum(valeurs):>7}")
    print("\nMotifs du verdict estime x verdict client")
    for motif, compte in sorted(resume.par_motif.items()):
        detail = ", ".join(f"{abreges[v]} {compte[v]}" for v in VERDICTS if compte[v])
        print(f"  {motif:<24} {sum(compte.values()):>3} : {detail}")
    print()


def _afficher_desaccords(lignes: list[LigneMesure]) -> None:
    desaccords = [l for l in lignes if l.verdict_estime != l.verdict_client]
    desaccords.sort(key=lambda l: (l.decision_estimee == l.decision_client, l.verdict_client, l.nom))
    print(f"Desaccords de verdict : {len(desaccords)} (* = decision differente)")
    for l in desaccords:
        marque = "*" if l.decision_estimee != l.decision_client else " "
        provisoire = " (provisoire)" if l.provisoire else ""
        print(
            f" {marque} {l.nom:<28} client {l.verdict_client:<11} estime {l.verdict_estime}{provisoire}"
            f" | motifs: {', '.join(l.motifs) or '-'}"
            f" | signaux: {', '.join(l.signaux) or '-'}"
            f" | lecture: {', '.join(l.indicateurs) or 'entiere'}"
            f" | v2 {l.score_v2}"
        )
    print()


def afficher(lignes: list[LigneMesure], lot: str) -> None:
    du_lot = [l for l in lignes if l.lot == lot]
    print(f"=============== {lot} ===============")
    _afficher_resume(f"{lot}, tous", resumer(du_lot))
    _afficher_resume(f"{lot}, lus en entier", resumer([l for l in du_lot if not l.lecture_incomplete]))
    _afficher_resume(f"{lot}, lus en partie", resumer([l for l in du_lot if l.lecture_incomplete]))
    _afficher_matrice(resumer(du_lot))
    _afficher_desaccords(du_lot)


def textes_supprimes(profils: list[dict[str, str]]) -> int:
    """How many profiles had their raw career text deleted (POC-016 step 11)."""
    return sum(1 for p in profils if (p.get("date_suppression_texte") or "").strip())


def main(arguments: list[str] | None = None) -> None:
    # Names carry emoji: a cp1252 console must not kill the report (POC-009).
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    arguments = sys.argv[1:] if arguments is None else arguments
    profils = lire_profils_lecture_seule(DEFAULT_DB_PATH)
    supprimes = textes_supprimes(profils)
    if supprimes:
        print(
            f"Mesure impossible : texte du parcours supprime pour {supprimes} profil(s) "
            "(POC-016 etape 11). Les chiffres publies dans document/Backlog.md font reference."
        )
        return
    avec_complement = "--avant" not in arguments
    lignes = mesurer_profils(profils, charger_regles(), avec_complement=avec_complement)
    completes = sum(1 for p in profils if (p.get("date_lecture_complementaire") or "").strip())
    print(f"{len(profils)} profils lus (lecture seule), {len(lignes)} avec un verdict client")
    print(
        f"lecture complementaire : {completes} profil(s), "
        + ("prise en compte" if avec_complement else "IGNOREE (--avant, premiere lecture seule)")
        + "\n"
    )
    afficher(lignes, LOT_REGLAGE)
    if "--controle" in arguments:
        afficher(lignes, LOT_CONTROLE)
    else:
        print(f"({LOT_CONTROLE} non affiche : option --controle, une fois les reglages figes)")


if __name__ == "__main__":
    main()
