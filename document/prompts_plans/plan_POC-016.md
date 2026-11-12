# Plan POC-016 — Extraction des rubriques « Expérience » et « Infos »

Validé par l'utilisateur le 29/10/2026. Session préparatoire avant le call client du 05/11/2026.

## Diagnostic (29/10/2026)

- Magasin vérifié en lecture seule : 131 profils, 131 commentaires, `user_version` 2, 0 opposé,
  empreinte `189e64e0f6c1aa234851422686103ff5`. 5 profils visités pour l'email (28/08), 0 email.
  **101 profils au seuil 60 ou plus, dont 97 jamais visités.**
- [Code] `run_poc002` **ne filtrait pas sur le score** : il visitait tout profil non visité et non
  opposé. Un des 5 profils visités le 28/08 est sous le seuil ou exclu. La restriction est à
  ajouter, sur le modèle de `run_poc004`.
- [Code] Le scoring et `run_poc014_evaluation` ne lisent que le `titre` : mesurer l'apport exige
  d'étendre l'évaluateur (périmètre élargi, décision utilisateur n°6).
- [Inférence, à vérifier au relevé] La page profil ne montre peut-être qu'une partie de
  l'expérience (lien vers `/details/experience/`) et charge ses sections au défilement : « sans
  visite supplémentaire » n'est tenable qu'avec une capture partielle.
- [Inférence] Le « multi-fonction » illisible dans le titre peut se lire dans la **structure** de
  l'expérience (nombre de postes en cours simultanément), sans piège de sous-chaîne.

## Décisions de l'utilisateur (29/10/2026)

1–5. Ne pas attendre le call : proposer au client des réponses par défaut, à faire valider (par
     mail avant le call, ou au call).
6.   Périmètre élargi à `run_poc014_evaluation.py`, et à `core/profile_scoring.py` quand une règle
     naîtra.
7.   Restriction de `run_poc002` au seuil 60 : **tout de suite**.
8.   Relevé de DOM : oui, sur des profils qui confrontent le titre au commentaire du client et
     testent la discrimination.
9.   Plafonds : 5, puis 10, puis 20 par run après un run sans incident.
10.  `profil_dirigeant` : mesurer sa neutralisation en mémoire maintenant, trancher après le call.

## Réponses proposées au client (questions 1 à 5, à faire valider)

| # | Question | Proposition par défaut |
|---|---|---|
| 1 | Faire le ticket ? | Oui : ~100 visites de profil, au rythme actuel (pauses humaines, lots de 5, 10, puis 20), **arrêt immédiat en cas de blocage**. Le client arbitre en connaissant l'incident du 30/10 (voir plus bas). |
| 2 | Texte brut ou signaux ? | Texte brut **temporaire** pendant la mesure, puis purge ; ne restent que des signaux dérivés. |
| 3 | Durée de conservation du texte brut | Jusqu'à la fin de la mesure, **au plus 3 mois** ; purge tracée dans `handoff.md`. |
| 4 | Qu'est-ce que « pratiquer le coaching » ? | Un poste de coach **en cours**, en activité indépendante ou en cabinet, **depuis au moins 2 ans**, et **pas d'autre poste salarié en cours**. À corriger par le client : cette définition laisse passer Patrick Sisco (voir plus bas). |
| 5 | Capture partielle acceptable ? | Oui : on lit seulement les postes visibles sur la page principale ; on ne visite pas de seconde page. |

Signaux dérivés candidats : nombre de postes en cours ; présence d'un poste de coach en cours et
son ancienneté ; ancienne fonction de direction (parcours, plus le titre) ; employeur public ;
longueur et présence de « Infos ».

### Actualisation du 31/10/2026, après le relevé

- **Question 1, incident du 30/10** : page Cloudflare sur la page d'accueil, avant toute visite,
  signalée à 10:10 (heure locale). Accès revenu à 10:23 au plus tard, avant la première modification
  de code du jour (10:27) ; `browser_session.py` inchangé depuis le 03/07. Clé Wi-Fi changée avant le
  lancement et conservée, donc présente au blocage comme au retour de l'accès. **Cause inconnue.**
  Pas de contournement : si le blocage revient, arrêt et décision du client.
- **Question 4, Patrick Sisco** : verdict « mauvais profil », sans justification. Le parcours montre
  un coach en cours sans autre poste, plus un poste de directeur sous contrat « Fonctionnaire ». La
  grille du client classe « Carrière fonction publique » en mauvais profil (`Backlog.md`, retour du
  11/09) : explication probable, à faire confirmer. Sur les titres, ce critère était resté au taux
  de base (1/3).
- **Le scoring reste fondé sur le seul titre à ce jour.**
- **Proposition au client, décidée par l'utilisateur le 31/10, à faire valider au call** : lire
  **les 131 profils**, y compris les 30 sous le seuil, et construire la note avec « Expérience »,
  réglée sur les 81 premières annotations et contrôlée sur les 50 suivantes. Si le client accepte, cela
  remplace la décision n°7 et le critère d'acceptation « visite restreinte au seuil » (`run_poc002`
  reste restreint au seuil tant que ce n'est pas décidé), le découpage 60/41 et le ticket distinct
  envisagé pour la note.

## Actualisation du 05/11/2026, après le call

Sources : mail de Christophe du 03/11 (« OK pour tes autres propositions dans POUR CONTINUER »,
grille mise à jour), compte rendu Geremy du call du 05/11, décisions de l'utilisateur du 05/11.
**Ce qui suit remplace, là où il les contredit, les décisions n°5, 7 et 9, les réponses proposées
aux questions 1 à 5 et les étapes 5 et suivantes.**

### Décisions

| # | Sujet | Décision | Source |
|---|---|---|---|
| D1 | Périmètre | Lecture des **131 profils** non opposés. Les 81 du lot 1 d'abord, puis les 50 du lot du 07/10 | Client, 03/11 |
| D2 | Coordonnées | La visite de lecture **n'ouvre plus la fenêtre « Coordonnées »** (0 email sur 30). Le code de l'email reste en place, non appelé | Utilisateur, 05/11 |
| D3 | Stockage | Texte brut des deux rubriques en base locale, hors des fichiers envoyés. Indicateurs et verdict estimé **calculés, non stockés**, tant que les règles bougent ; figés en base à la suppression du texte | Client, 03/11 |
| D4 | Conservation | Proposition : suppression **au plus tard 30 jours après la présentation de la nouvelle note**. **À confirmer par écrit par le client** | Call, 05/11 |
| D5 | Blocage | Arrêt immédiat ; reprise décidée **au cas par cas entre l'utilisateur et l'agent** | Utilisateur, 05/11 |
| D6 | Rythme | Paliers 5, 10, puis 20 ; **2 lancements par jour** au plus ; volume à rediscuter entre nous | Utilisateur, 05/11 |
| D7 | Annotations | Non reclassées, `commentaire_client` intact. Le **verdict estimé par le nouveau scoring** va dans une colonne distincte. Correction d'Edouard Pierre (« bon ») demandée au client par le retour Excel | Utilisateur, 05/11 |
| D8 | Excel | Verdict estimé et variables intermédiaires dans l'export : **ticket distinct POC-018** | Utilisateur, 05/11 |

### Grille du client, règles retenues

Ordre : **les critères négatifs l'emportent**. (a) Pas de coach business en activité → rien à
voir ; (b) sinon, fonction publique, activité en parallèle ou coach de vie → mauvais ; (c) sinon,
ancien dirigeant privé → excellent ; (d) sinon → bon. Le mail du 03/11 le dit déjà (« même si coach
en activité », « quelle que soit la carrière »).

- **Ancien dirigeant** : DG, PDG, gérant, fondateur, directeur d'une fonction. Ni « responsable »
  ni « manager ».
- **Coach business** : mots-clés du 22/10, plus « coach de leader » et « leadership coaching ». Un coach
  sans qualificatif compte comme business ; un coach de vie est mauvais.
- **Indépendant** : n'est plus un filtre. Le salarié ou l'associé d'un cabinet est gardé.
- **Moins de 2 ans** : non éliminatoire, classé bon, avec un indicateur « coach récent ». Durées
  de postes de coach successifs non cumulées.
- **Activité en parallèle**, salariée ou non (mandat associatif inscrit dans « Expérience » compris)
  → mauvais. « Coach et formateur » dans un même poste ne suffit pas.
- **Fonction publique** : un poste suffit. Contrat « Fonctionnaire » **et** noms d'employeurs
  publics. Liste à valider par l'utilisateur ; faux positifs comptés sur le lot 1.
- **Associatif** : ne compte pas comme privé pour « excellent » (dirigeant associatif → bon). Noms
  d'employeurs associatifs, liste à valider ; un EHPAD seul ne suffit pas.
- **`profil_dirigeant`** (règle sur le titre) : proposé au remplacement par le signal de parcours
  « ancien dirigeant privé ». Tranché à la mesure.

### Étapes actualisées

5. **Mail de confirmation** au client (brouillon dans `document/compte_rendu/`, envoyé par
   l'utilisateur) : D4, D7, grille.
6. **Migration v3** (hors ligne) : `texte_experience`, `texte_infos`, `date_lecture_parcours`,
   additive et idempotente comme v2. Code et tests sur base temporaire, **sauvegarde datée**, puis
   application et contrôle ligne à ligne.
7. **Run de lecture** (réel, lancé par l'utilisateur) : `run_poc002` lit les deux rubriques et
   écrit texte et date ; profils non lus et non opposés, lot 1 d'abord ; marqueur posé même si
   rien n'est trouvé ; arrêt sur page de blocage ; sauvegarde et contrôle des `commentaire_client`
   avant et après chaque run.
8. **Signaux et verdict estimé** (hors ligne) : nouveaux signaux dans `core/parcours.py`
   (coach business, coach de vie, dirigeant privé, fonction publique et associatif par employeur),
   verdict selon la grille, fonction pure dans `core/`.
9. **Mesure** (hors ligne) : évaluateur étendu, réglage sur le lot 1, contrôle sur le lot 2.
   Décision à contacter / à écarter, et excellent à part ; Edouard Pierre signalé comme erreur
   d'annotation connue. `config/scoring_rules.json` inchangé avant la mesure.
10. **Présentation au client**, avant tout changement de la note. Échéance annoncée : fin de la
    semaine du 09/11, sans engagement ferme.
11. **Suppression du texte** dans le délai confirmé, indicateurs figés auparavant.

**Ajout du 10/11/2026 (utilisateur), à la clôture de l'étape 7** : ne jamais passer à côté d'un
élément éliminatoire situé dans la partie non lue de l'Expérience. 14 profils sur 128 non vides
seulement sont lus sans troncature visible (54 « Tout afficher », 96 Expériences et 89 Infos avec
« … plus »). Un critère négatif lu suffit pour « mauvais » ; **sans critère négatif, lecture
incomplète → « indéterminé »**, jamais « bon » ni « excellent ». Lecture complémentaire (étape
7 bis : relevé, page `/details/experience/`, « … plus ») proposée, à décider.
**Puis, même jour (utilisateur)** : aller d'abord au bout (étapes 8 et 9) sur le texte déjà lu.
Verdict calculé sur la partie lue + indicateur « lecture incomplète » (« bon » / « excellent »
alors provisoires) ; mesure sur 131, lus en entier, lus en partie ; les erreurs « client mauvais,
estimé bon ou excellent, lecture incomplète » décident de l'étape 7 bis, faite ensuite.

### Critères d'acceptation modifiés

- « Capturées pendant la visite que `run_poc002` fait déjà pour l'email » devient : capturées
  pendant **une seule visite par profil**, sans ouvrir la fenêtre « Coordonnées ».
- « Visite restreinte aux profils au seuil 60 » devient : lecture des **131 profils non opposés**.
- Ajouté : le verdict estimé est mesuré contre les annotations du client avant toute présentation.

## Ce qui se fait hors ligne, ce qui exige un run réel

| | Hors ligne (aucune visite LinkedIn) | Run réel (lancé par l'utilisateur) |
|---|---|---|
| **Objectif** | Préparer et sécuriser : code, tests, mesures en mémoire sur ce qu'on a déjà | Observer ce que seul LinkedIn montre : DOM, texte des rubriques |
| **Avant le call** | Restriction au seuil ; mesure de `profil_dirigeant` neutralisé ; extraction et dérivation des signaux sur HTML synthétique + tests ; code de migration v3 testé sur base temporaire **sans l'appliquer** | **Relevé de DOM sur 5 profils** : rien d'écrit en base, signaux calculés en mémoire et affichés en regard du verdict client |
| **Après accord du client** | Sauvegarde datée ; migration v3 appliquée ; contrôle ligne à ligne ; évaluateur étendu ; mesure de l'apport | Runs de production par lots (5, 10, 20) jusqu'aux 97 profils ; contrôle des `commentaire_client` après chaque run |
| **Interdit avant accord** | Migration appliquée au magasin réel ; modification de `config/scoring_rules.json` | Écriture de texte de parcours dans le magasin |

## Profils du relevé (décision n°8)

Cinq profils, choisis pour la discrimination, plafond 5 du premier run :

- **Le même titre, « Coach professionnel », score 60, verdicts opposés** (lot du 07/10) :
  1 excellent, 1 bon, 1 « mauvais, multi fonction », 1 mauvais sans précision. Le titre ne peut
  pas les départager ; le relevé dit si le parcours le peut.
- **Un « mauvais, multi fonction » noté 100** (faux positif de tête) : le parcours montre-t-il
  plusieurs postes en cours ?

Ces 5 profils ne sont pas marqués visités par le relevé : la production les revisitera (5 visites
de plus, assumées).

## Étapes

1. **Restriction au seuil de `run_poc002`** (hors ligne) — sélection au seuil puis reliquat, comme
   `run_poc004` ; test unitaire.
2. **Extraction et signaux** (hors ligne) — fonctions pures sur HTML synthétique, sélecteurs
   provisoires dans `selectors.py` ; rubrique absente ou illisible → `""`, jamais d'exception.
3. **Relevé de DOM** (run réel, 5 profils) — mode `--releve` de `run_poc002`, aucune écriture en
   base ; sélecteurs confirmés ou corrigés ensuite.
4. **Mesure de `profil_dirigeant` neutralisé** (hors ligne, en mémoire, règles candidates hors de
   `config/`).
5. **Après accord du client** : migration v3 (sauvegarde, contrôle), runs de production, mesure de
   l'apport — signaux réglés sur les profils au seuil du lot 1 (60), mesurés sur ceux du lot 2
   (41), pour éviter le sur-apprentissage de POC-014.

## Tests prévus

- Sélection de `run_poc002` : sous le seuil, exclu, déjà visité → écartés.
- Extraction : rubrique présente, absente, tronquée, illisible ; postes en cours comptés.
- Migration v3 (si décidée) : additive, idempotente, aucune donnée existante touchée,
  `commentaire_client` intact.
- Point de départ : 277 passed.

## Étape 6 — Migration v3, plan détaillé (validé le 09/11/2026)

État vérifié avant : 306 passed ; magasin 131 profils, 131 commentaires, 0 opposé,
`user_version` 2, empreinte `189e64e0f6c1aa234851422686103ff5`.

Deux constats de lecture :

- [Code] `PROFILE_COLUMNS` est aligné par test sur les colonnes stockées de `PROFILE_CSV_FIELDS`,
  qui alimente le CSV et le xlsx : y mettre le texte l'enverrait au client (contraire à D3). Les
  colonnes v3 vont dans une liste distincte, `PARCOURS_COLUMNS`, hors export, hors
  `_CHAMPS_COMPLETABLES`.
- [Code] `ouvrir_magasin` migre à l'ouverture, et cinq scripts l'appellent : code, tests,
  sauvegarde et application s'enchaînent sans lancer de script entre eux.

1. **Code** (`profile_store.py`) : `SCHEMA_VERSION = 3` ; `texte_experience`, `texte_infos`,
   `date_lecture_parcours`, toutes `TEXT NOT NULL DEFAULT ''`, dans le schéma et `_MIGRATIONS[3]` ;
   `migrer_schema` inchangée. Écriture du texte et sélection « non lus » : étape 7.
2. **Tests** (base temporaire, schéma v2 écrit en entier) : v2 → v3 ajoute exactement les 3
   colonnes ; les 16 colonnes v2 intactes, les 3 nouvelles vides ; idempotence ; v1 → v3 en un
   appel (6 colonnes, ordre v2 puis v3) ; migration partielle à la main ; aucune colonne v3 dans
   `PROFILE_CSV_FIELDS` ni dans `lister_profils`. Test v1 existant ajusté (3 → 6 colonnes).
3. **Sauvegarde datée** de `profils.db` et `journal_collecte.csv` dans
   `D:\Documents\Dev\_backup_prospection\`, MD5 de la copie = MD5 de l'original.
4. **Application** par une commande ponctuelle, avec l'accord explicite de l'utilisateur.
5. **Contrôle ligne à ligne** contre la sauvegarde, en lecture seule : 131 URL, 131 × 16 valeurs
   v2 identiques, `commentaire_client` identiques, colonnes v3 vides, `user_version` 3,
   `integrity_check` ok, nouvelle empreinte notée.

Vigilance : les sauvegardes prises à partir de l'étape 7 contiendront le texte brut ; la
suppression de l'étape 11 devra aussi les couvrir.

## Étape 7 — Run de lecture, plan détaillé (validé le 09/11/2026)

État vérifié avant : 312 passed ; magasin v3, empreinte `54179a0bd97e5f269b31e44fb5c79b1d` ;
lot 1 = 81 profils (07-03 : 25, 07-07 : 6, 08-26 : 50), lot 2 = 50 (10-07) ; 0 opposé, 0 lu.

Constats de lecture :

- [Code] `lister_profils` ne renvoie pas les colonnes v3 (testé) : sélection par une requête dédiée.
- [Code] `main` écrivait après la boucle du navigateur : un plantage perdait tout. Écriture
  **profil par profil**, un commit chacun.
- [Code] `selectionner_reliquat` (seuil, email) n'a plus d'appelant : gardé avec ses tests, comme le
  code de l'email. Export CSV de fin de run retiré du mode lecture (aucune colonne exportée ne change).

1. **`profile_store.py`** :
   - `profils_a_lire(conn)` : `ne_plus_traiter = 0 AND date_lecture_parcours = ''`,
     `ORDER BY date_collecte, nom` (lot 1 d'abord, sans seuil).
   - `enregistrer_lecture_parcours(conn, url, experience, infos, date_lecture=None)` : un profil,
     un commit ; écrit seulement les 3 colonnes v3 ; date posée même si tout est vide ; garde
     `ne_plus_traiter = 0 AND date_lecture_parcours = ''` (jamais de réécriture d'un profil lu) ;
     renvoie `ecrit` / `inconnu` / `oppose` / `deja_lu`.
2. **`run_poc002.py`** : boucle testable `lire_lot(lot, lire_profil, ecrire)` ; blocage → arrêt
   immédiat ; échec de chargement → non marqué, on continue ; **2 profils consécutifs vides des
   deux rubriques → arrêt** (garde-fou contre des sélecteurs cassés ; les 2 restent datés et sont
   signalés). Plus de fenêtre « Coordonnées » ; `--releve` inchangé. Bilan : longueurs, jamais le texte.
3. **Paliers** : `MAX_PROFILES` 5 → 10 → 20, un commit par palier après un run validé ;
   2 lancements par jour : règle de procédure, non codée. **Révisé le 09/11 par l'utilisateur :
   palier 30 au lieu de 20, pause de 15 à 45 s entre deux profils** (commit `bc45786`).
4. **Tests** : sélection (opposés, déjà lus, ordre), écriture (date sur vide, aucune autre colonne,
   refus déjà lu / opposé / inconnu, URL normalisée), boucle (blocage, échec, vide, garde-fou, plafond).
5. **Premier run de 5** : sauvegarde datée (base + journal, MD5), lot nominatif, commande lancée par
   l'utilisateur, contrôle en lecture seule contre la sauvegarde (v2 et `commentaire_client`
   identiques, v3 remplies seulement pour les URL lues, `integrity_check`), liste des sauvegardes
   contenant du texte brut tenue pour l'étape 11.

## Étape 8 — Signaux et verdict estimé, plan détaillé (validé le 10/11/2026)

Hors ligne, fonctions pures dans `core/parcours.py`, tests dans `tests/unit/test_parcours.py`.
Rien d'écrit dans le magasin ; verdict et indicateurs **calculés, non stockés** (D3) ;
`config/scoring_rules.json` inchangé.

Diagnostic (relevé `mode=ro`, 10/11) : 225 employeurs distincts, 6 contrats « Fonctionnaire ».
Poste sans dates sous deux formes (titre + « Employeur · Fonctionnaire » sans dates ; titre +
employeur sans « · » en tête de liste). Postes regroupés : « Employeur », ligne de durée seule,
puis sous-postes titre + dates. « Formation au coaching » lu à tort comme poste de coach.

1. **Lecteur de postes** : titre = ligne juste avant les dates (ou celle d'avant si elle porte
   « · », qui est alors « Employeur · contrat ») ; une ligne de durée seule ouvre un groupe dont la
   ligne précédente est l'employeur des sous-postes ; poste sans dates reconnu sur
   « X · type de contrat connu » non suivi de dates, ou sur les lignes entre l'en-tête
   « Expérience » et le premier poste ; « chef d'entreprise » ajouté à la direction ; titre en
   « Formation… » / « Certification… » : pas un poste de coach. Chaque poste porte `employeur` et
   `contrat`.
2. **Signaux** : coach business en activité ; coach de vie ; activité en parallèle (autre poste en
   cours, sauf chez le même employeur que le coaching) ; ancien dirigeant privé (employeur ni
   public ni associatif) ; fonction publique (contrat « Fonctionnaire » ou employeur public, un
   poste suffit, en cours ou passé) ; associatif ; coach récent (< 24 mois, plus long poste de
   coach business en cours, non cumulé).
3. **Lecture incomplète** : liste tronquée (« Tout afficher » / total annoncé), Expérience coupée,
   Infos coupée (ligne finissant par « … plus », hors lignes de compétences).
4. **Verdict** : aucun poste lu → indéterminé ; (a) aucun poste de coach en cours → rien à voir ;
   (b) fonction publique, activité en parallèle ou coach de vie → mauvais ; (c) ancien dirigeant
   privé → excellent ; (d) bon. « Mauvais » toujours sûr ; « rien à voir », « bon », « excellent »
   **provisoires** si lecture incomplète.
5. **Tests** (texte synthétique) puis **aperçu en mémoire** sur les 131 : répartition des
   verdicts, lus en entier / en partie.

Décisions de l'utilisateur (10/11, recommandations acceptées) :
- **Employeurs publics**, motifs sur la ligne employeur : ministère, Éducation nationale, rectorat,
  académie, mairie, ville de, commune, département de, conseil départemental / régional, région,
  agglomération, métropole, communauté de communes, université, lycée, collège, CHU, centre
  hospitalier, AP-HP, CNFPT, IRA, préfecture, police, gendarmerie, armée, France Travail, Pôle
  emploi, CAF, CPAM, URSSAF. **Non publics** : EDF, La Poste, CCI Formation, École polytechnique,
  ENGEES, EM Strasbourg.
- **Employeurs associatifs** : association, fédération, fondation, ONG, Croix-Rouge, réseau
  Initiative ; « EHPAD » seul ne suffit pas ; Carrières Club exclu.
- **Coach de vie** : coach de vie, life coach, coaching de vie, développement personnel,
  bien-être, parental, holistique ; un coach de vie seul est « mauvais » (b), pas « rien à voir ».
- **Poste sans dates** : en cours s'il est en tête de liste, terminé sinon [Inférence].
- **« Rien à voir » sur lecture incomplète** : provisoire.

## Étape 9 — Mesure du verdict estimé, plan détaillé (validé le 10/11/2026)

Hors ligne, en mémoire, magasin lu en `mode=ro`. `config/scoring_rules.json` inchangé ; verdict
et indicateurs calculés, non stockés (D3).

1. **Calcul pur** dans un module voisin, `adapters/storage/run_poc016_evaluation.py`
   (`run_poc014_evaluation` reste intact ; `lire_profils_lecture_seule` et `parser_verdict`
   réutilisés) : matrice estimé (5) × client (4) ; décision à contacter / à écarter, excellent à
   part ; découpage lus en entier / en partie ; décompte « client mauvais, estimé bon ou
   excellent, lecture incomplète » (décide de l'étape 7 bis) ; même découpage pour les règles v2
   sur le titre ; désaccords avec leurs motifs, **en console seulement**, sans texte brut.
2. **Tests** sur profils synthétiques (`tests/unit/test_parcours_evaluation.py`).
3. **Mesure sur le lot 1** (81, `date_collecte` avant le 07/10/2026) ; le lot 2 (50, collecte du
   07/10) n'est affiché que sur option explicite, une fois les réglages figés.
4. **Réglages proposés un par un** sur le lot 1, codés après accord de l'utilisateur, lot 1
   remesuré.
5. **Contrôle unique sur le lot 2**, comparé aux règles v2.

Décisions de l'utilisateur (10/11) :
- « Indéterminé » n'est ni à contacter ni à écarter : colonne à part, hors précision.
- « Bon » / « excellent » provisoires comptent « à contacter » ; même table donnée sur les seuls
  lus en entier.
- Règles v2 : à contacter = score ≥ 60, excellent = score ≥ 80.
- **Edouard Pierre** : la note est **corrigée dans le magasin** (remplace D7 pour ce profil) :
  « bon profil (corrigé le 10/11/2026 : annoté « excellent profil » par erreur, reconnu par le
  client au call du 05/11/2026) ». Sauvegarde prise avant
  (`_backup_prospection/profils_avant_correction_edouard_2026-11-10.db` + journal, MD5 vérifiés),
  contrôle : 131 URL, seul écart ce commentaire, `integrity_check` ok, journal inchangé. Nouvelle
  empreinte : `d8796b3e161ed2d8fb767437c18aaec7`. À surveiller : un ré-import d'Excel client
  portant l'ancienne note la rétablirait.

Résultats et décisions de fin d'étape (10/11) : aucun réglage sur le lot 1 (les bons profils
perdus sont surtout des exceptions du client à sa grille, 8 sur 12) ; contrôle sur le lot 2 ;
réglage « un stage n'est pas la fonction publique » décidé par l'utilisateur sur un cas du lot 2
(lot 1 inchangé). Chiffres dans `Backlog.md`, section POC-016. Suite : étape 7 bis, puis étape 10.

## Étape 7 bis — Lecture complémentaire, plan détaillé (validé le 10/11/2026)

État vérifié avant : `master` propre, 373 passed, empreinte `d8796b3e161ed2d8fb767437c18aaec7`,
journal `d3bf1938fafdc22ac82f7a6e6b0c969d`.

Constats (lecture seule) : sur les 114 profils lus en partie, **47 sont « mauvais »** (critère
négatif lu : lire la suite ne change pas le verdict) et **67 provisoires**, dont 25 avec liste de
postes tronquée et 42 avec seulement des « … plus ». « … plus » est toujours une ligne à part (396
fois) : [Inférence] si ce n'est qu'une coupure CSS, `inner_text` a déjà tout le texte. Les 10 cas
« client mauvais, estimé à contacter, lecture incomplète » sont tous parmi les 67.

1. **Relevé sans écriture** (`run_poc002 --releve`, 4 profils : Marc Michaud, Myriam Korchi,
   Jérémy Azoulay, Charlotte Levêque ; 8 pages au plus ; 1 lancement) : longueur des rubriques
   avant / après clic sur les « … plus », requêtes réseau pendant les clics, visite de
   `/details/experience/` (postes lus contre total annoncé), dump HTML gitignoré. Sélecteurs
   centralisés dans `selectors.py`, ajustés sur les dumps.
2. **Migration v4**, additive, sauvegarde datée avant : `texte_experience_complet`,
   `texte_infos_complet`, `date_lecture_complementaire`, dans `PARCOURS_COLUMNS` (hors exports,
   testé).
3. **Écriture en complément**, jamais en remplacement : `profils_a_completer`,
   `enregistrer_lecture_complementaire` (profil déjà lu, pas encore complété, non opposé ; garde
   répétée dans le `WHERE` ; colonnes v3 jamais touchées ; un commit par profil).
4. **Runs `run_poc002 --complement`** lancés par l'utilisateur : blocage → arrêt, garde-fou des
   vides, paliers, 2 lancements par jour au plus, sauvegarde datée avant chaque run (magasin +
   journal, MD5), contrôle `mode=ro` après (131 URL, aucun écart hors colonnes du parcours, 131
   `commentaire_client` identiques, colonnes v3 inchangées).
5. **Re-mesure** : `run_poc016_evaluation` lit le texte complémentaire s'il existe ; `--avant`
   refait la mesure sur la première lecture seule. Mêmes tableaux qu'à l'étape 9 ; le lot 2 a déjà
   été vu.

Décisions de l'utilisateur (10/11) :
- Périmètre : les **67 provisoires et les 3 vides (70)** ; réduit aux listes tronquées (environ
  25 + 3) si le relevé montre que « … plus » n'est qu'une coupure CSS.
- **Complément** avec migration v4, pas de remplacement : la première lecture et sa date restent.
- Hors liste initiale, accepté : ajout de la lecture de la page de détail et des « … plus » dans
  `profile_email.py` (sans modifier l'existant) ; `run_poc016_evaluation.py` modifié pour la
  re-mesure.
- Inchangés : `config/scoring_rules.json`, `commentaire_client`, verdict et indicateurs non
  stockés (D3).

Relevé du 10/11/2026 (3e lancement du jour, au-delà de D6, décision de l'utilisateur ; 4 profils,
8 pages, sans blocage, rien écrit) et décisions qui en découlent :
- **« … plus » n'est qu'une coupure d'affichage** : 5 clics sur 3 profils, chaque fois le texte
  perd la seule étiquette (−7 car.), rien de caché. `lecture_incomplete` ne repose plus que sur la
  liste tronquée (`core/parcours.py`) ; « coupée » reste un indicateur.
- **La page de détail donne la liste entière** dans `div[data-testid^="profile_ExperienceDetailsSection"]`
  (pas de titre « Expérience », jamais `<main>`, qui contient « Plus de profils pour vous ») :
  Marc Michaud 6 → 10 postes (fonction publique trouvée → mauvais, comme le client), Myriam Korchi
  5 → 10 (→ excellent, client mauvais), Jérémy Azoulay 2 → 2.
- Charlotte Levêque : « Il y a un problème » sur les deux pages (vide côté LinkedIn).
- **« En formation chez … » est une formation**, pas un poste de coach (décision de l'utilisateur,
  trouvé sur Jérémy Azoulay, lot 1).
- **Périmètre retenu : 28 profils** (provisoires sur liste tronquée + 3 vides), une page de détail
  chacun, plus la page profil pour les vides. Un run au palier 30, le 11/11.
- `--complement` : bloc du détail absent → échec non marqué ; **2 échecs consécutifs → arrêt**
  (garde-fou ajouté à `lire_lot`, vaut aussi pour la lecture normale).

Run `--complement` du 11/11/2026 (1 lancement, lancé par l'utilisateur, sauvegarde
`profils_avant_complement_run1_2026-11-11.db` + journal prise avant, MD5 vérifiés) : 28 profils,
**25 complétés, 3 échecs non marqués** (Charlotte Levêque, Aleth Merquiol, Michael HALO : les 3
vides, page profil relue aussi), sans blocage. Seule l'Expérience est lue sur la page de détail
(Infos complémentaires vides, la première lecture est gardée). Contrôle `mode=ro` conforme.
Re-mesure (`--avant` → après) : lot 1 contactés 25 dont 14 (56 %, rappel 54 %) → 22 dont 13
(59 %, rappel 50 %), lus en entier 43 → 61, cas 4 → 0, compromis 15/20 → 14/19 ; lot 2 18 dont
13 (72 %) inchangé, lus en entier 34 → 41, cas 1 → 0, compromis 14/19 inchangé. **Étape 7 bis
faite** ; aucun 2e run ; aucun réglage. Prochaine : étape 10.

## Étape 10 — Présentation au client, plan (validé le 11/11/2026)

État vérifié avant : `master` propre, 396 passed, empreinte `98e9e4ddaaa449be9b1fa6cf657c17bb`,
journal `d3bf1938fafdc22ac82f7a6e6b0c969d`. Chiffres repris de `run_poc016_evaluation --controle`
et `--controle --avant` relancés en lecture seule ; compromis recalculé par un script du
scratchpad (retenu v2 et décision estimée différente de « à écarter ») : lot 1 15/20 → 14/19
(rappel 58 % → 54 %), lot 2 14/19 inchangé (rappel 74 %).

Document : `document/compte_rendu/2026 11 11 - brouillon mail Michel - resultat du verdict estime
(a coller dans Outlook).txt`, format texte des mails du 30/10 et du 05/11 (listes, pas de tableaux),
envoyé par l'utilisateur.

1. Ce qui a été fait (131 lus, 25 relus sur la page de détail, note inchangée, verdict non stocké).
2. Résultat par lot : titre seul, verdict de l'outil, combinaison.
3. Apport de la lecture complète (5 cas tranchés : 2 rejoignent le client, 3 désaccords ; 1 bon perdu).
4. Ce qui marche (fonction publique, « pas coach en activité »), ce qui ne marche pas (excellents,
   19 bons perdus : 13 par la grille appliquée à la lettre, 2 pages vides, 4 erreurs ou douteux).
5. Réserves : lot 2 déjà vu, « En formation » trouvé sur le lot 1, 3 profils vides, excellents mal
   repérés, petits effectifs.
6. Questions : note à adopter (combinaison recommandée) ; exceptions nommées (activité en
   parallèle, fonction publique) ; Ringenbach et Gaag posés à part (« aucun poste de coach en
   cours lu ») ; désaccords Drouillard, Goyon, Korchi (indicateurs seulement) ; POC-018,
   durée de conservation, étape 11 ; « avez-vous commencé à contacter ? ».

Décisions de l'utilisateur (11/11) : Ringenbach et Gaag à part ; la correction d'Edouard Pierre
dans le magasin est dite au client. Minimisation : aucun texte de profil, noms seulement là où le
client tranche. Aucun réglage ; `config/scoring_rules.json`, magasin et `commentaire_client`
inchangés.

## Étape 11 — Suppression du texte brut, indicateurs figés auparavant (validé le 12/11/2026)

État vérifié avant : `master`, 436 tests collectés ; magasin `user_version` 4, 181 profils, 181
lus, 34 complétés, 179 avec texte, 131 `commentaire_client`, 0 opposé ; empreintes magasin
`1012be4c0e13e290908791f358fc8f87`, journal `1004381645d669d476880667fee75e85`. Mail parti le
12/11/2026 : suppression au plus tard le **12/12/2026**.

Constats : [Code] `proposition_contact` dérive du `score` (titre) et du verdict, les 8 autres
colonnes calculées du texte seul ; `date_lecture_parcours` porte « lu » (`profils_a_lire`,
`_est_lu`) ; `run_poc016_evaluation` donnerait 181 « indéterminé » sans le dire une fois le texte
vidé ; `run_poc015` ne joint que `PARCOURS_COLUMNS`.

Décisions de l'utilisateur (12/11, recommandations acceptées) :
- **8 colonnes figées** (`verdict_experience`, `motif_verdict`, 5 indicateurs, `lecture`) ;
  `proposition_contact` **recalculée** depuis `score` et le verdict figé (reste cohérente avec
  `score_titre`).
- Périmètre étendu à `run_poc015.py` (jointure) et `run_poc016_evaluation.py` (refus explicite de
  mesurer sur texte supprimé ; chiffres publiés = référence).
- Dates de lecture conservées ; `date_suppression_texte` trace la suppression.

1. **Code** : migration v5 (`fige_*` ×8, `date_figeage`, `date_suppression_texte`, hors
   `PROFILE_COLUMNS`) ; `figer_indicateurs` (jamais de réécriture) ; `supprimer_texte_parcours`
   (verrou : profil lu sans valeurs figées refusé, tout ou rien) ; `colonnes_parcours` lit les
   valeurs figées après suppression, erreur si texte supprimé sans valeurs figées ; script
   `run_poc016_suppression` (`--figer`, `--controler`, `--supprimer [--appliquer]`). Tests.
2. **Sauvegarde datée** base + journal (`_backup_prospection`), MD5 vérifiés.
3. **Migration et figeage** des 181, **contrôle** : export depuis les valeurs figées = export
   calculé sur le texte, cellule par cellule (181 × 26), sinon arrêt ; `mode=ro` contre la
   sauvegarde : 0 écart hors colonnes v5, 131 commentaires identiques.
4. **Suppression** (accord explicite) : 4 textes vidés, `VACUUM`, recherche d'octets du texte dans
   le fichier, `integrity_check`, contrôle de l'export après ; nouvelle empreinte ; sauvegarde
   sans texte.
5. **Inventaire** des sauvegardes et copies contenant du texte brut, présenté à l'utilisateur, qui
   les supprime lui-même.

Réalisé le 12/11/2026 : étapes 1 à 3 et 5 (code `0f591f7`, sauvegarde, v5 + figeage des 181,
contrôle 0 écart, inventaire). **Étape 4 (suppression) différée par l'utilisateur** : attendre la
réponse du client au mail (règles susceptibles de changer, D3), au plus tard le 08/12/2026. Si les
règles changent avant : re-figeage explicite à ajouter, contrôle, puis suppression.
