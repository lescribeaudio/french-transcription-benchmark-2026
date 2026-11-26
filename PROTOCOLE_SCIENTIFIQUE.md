# Protocole Scientifique — Benchmark v2.0 de Précision des IA de Transcription en Français (Cible : Transcription Lissée)

> Document méthodologique de référence pour la réutilisation dans les articles scientifiques, prépublications HAL, dépôts Zenodo (`v2.0.0`) et pages techniques de `lescribeaudio.com`.

---

## 1. Objet de la mesure & cadrage de la tâche cible

Les benchmarks ASR classiques évaluent principalement un *Word Error Rate* (WER) normalisé (minuscules, sans ponctuation) sur des corpus lus en studio. En pratique, pour les chercheurs en sciences humaines et sociales (SHS), les rédacteurs de procès-verbaux (CSE, conseils municipaux, assemblées) et les journalistes francophones, **le document attendu n'est pas un verbatim phonétique brut**, mais une **transcription lissée fidèle (*Clean Verbatim*)** : orthographe et accords grammaticaux exacts, ponctuation normée, sigles scientifiques respectés, et suppression des hésitations purement non lexicales (*euh, hm*, bégaiements).

Ce protocole mesure donc **deux dimensions complémentaires et explicitement dissociées** :
1. **L'effort réel de post-édition humaine (*Human Post-Editing Effort*)** nécessaire pour passer de la sortie clé en main d'un outil à un document lissé publiable, mesuré mécaniquement par `Révision > Comparer` de Microsoft Word (en nombre brut de révisions et en **taux pour 1 000 mots**).
2. **La précision lexicale académique pure**, mesurée par :
   - **WER normalisé (%)** et **CER normalisé (%)** (standard ASR, minuscules hors ponctuation),
   - **WER hors disfluences orales (%)** (filtrage uniforme des hésitations *euh, hm, hmm, bah, ben* avant alignement), afin d'**isoler mathématiquement** ce qui relève de la fidélité acoustique/grammaticale (homophones, accords, sigles, vocabulaire métier) de ce qui relève du lissage syntaxique,
   - **Précision sur les termes scientifiques clés (*Domain Term Accuracy*)** sur une liste figée d'entités et d'acronymes issus des entretiens,
   - **Précision de diarisation (`cpWER` — *Concatenated minimum-Permutation Word Error Rate*)**, standard académique mesurant le taux d'erreur incluant l'attribution des mots au bon locuteur après appariement optimal des voix.

---

## 2. Corpus audio public & neutralité d'entrée

### 2.1 Sélection des 3 entretiens Canal-U
Trois enregistrements publics francophones issus de la vidéothèque numérique de l'enseignement supérieur **Canal-U** (Université de Tours), retenus pour leur densité terminologique, la spontanéité de la parole et la présence d'acronymes et de noms propres scientifiques :
- **Échantillon 1 (`sample_01.mp3`)** — Recherche médicale & neurosciences : *C. Barthélémy — Créer des réseaux et mobiliser les politiques : de l'ARAPI au GIS Autisme et Troubles du neurodéveloppement*.
- **Échantillon 2 (`sample_02.mp3`)** — Physique & chimie des matériaux : *Marie Collin — Ingénieure de recherche au laboratoire CEMHTI / CNRS Orléans (projet VIVACE)*.
- **Échantillon 3 (`sample_03.mp3`)** — Sciences de l'environnement & hydrobiologie : *Catherine Boisneau — Parcours de chercheur·e·s (Piste 1 : Enfance et études, Univ. de Tours / CITERES)*.

### 2.2 Découpe exacte, suppression des métadonnées et noms neutres
Chaque source est découpée de `00:00:00.000` à `00:10:00.000` (`600,000 s`) via `ffmpeg` avec suppression complète des tags ID3/métadonnées (`-map_metadata -1`) et nommage strictement neutre (`sample_01.mp3`, `sample_02.mp3`, `sample_03.mp3`).
- **Justification méthodologique :** certains pipelines (dont *Le Scribe Audio*) utilisent le nom de fichier comme indice contextuel métier. Le nommage neutre supprime totalement cette fuite d'information (*metadata leakage*).
- Les empreintes cryptographiques **SHA-256** et les URL exactes sont consignées dans `corpus_manifest.json`.

---

## 3. Construction de la Vérité Terrain Lissée (*Gold Standard*)

### 3.1 Unicité, frappe intégrale depuis zéro et preuve vidéo (anti-ancrage absolu)
Une **seule vérité terrain unique et figée** est établie par extrait audio (selon la charte [CHARTE_VERITE_TERRAIN.md](./CHARTE_VERITE_TERRAIN.md)), puis gelée par empreinte **SHA-256** (`--freeze-gold`) **avant** le lancement des comparaisons.
- **Élimination totale du biais d'ancrage (*zero anchoring bias*) :** chaque vérité terrain est **frappée intégralement au clavier depuis un document vierge** à l'écoute de l'audio, sans s'appuyer sur la sortie d'aucun outil IA (ni *Le Scribe Audio*, ni aucun concurrent), avec **capture vidéo d'écran horodatée** publiée en accès direct (non répertorié) comme preuve d'indépendance :
  - Échantillon 1 (`34 min 43 s`) : https://youtu.be/C4l52mTF6wY
  - Échantillon 2 (`39 min 19 s`) : https://youtu.be/2XBsBGLTrV4
  - Échantillon 3 (`37 min 53 s`) : https://youtu.be/7WBY18tkcxE
- **Diarisation neutre :** les tours de parole sont notés strictement `Intervenant 1 :`, `Intervenant 2 :` par ordre d'apparition (sans prénoms/noms, sans coupure pour les simples *backchannels* non interruptifs), ce qui permet le calcul équitable du `cpWER` face à tous les moteurs.
- **Déterminisme :** la même vérité terrain étant confrontée mécaniquement à l'ensemble des moteurs, la variabilité inter-évaluateur d'un outil à l'autre est ramenée à zéro.

---

## 4. Inférence contrôlée & séparation des catégories

### 4.1 Deux catégories clairement identifiées et date unique d'exécution (**25 novembre 2026**)
Les **20 systèmes évalués** (produisant `20 × 3 = 60` rapports PDF Word natifs) ont **tous généré l'intégralité de leurs transcriptions le même jour : le 25 novembre 2026** (horodatage complet consigné dans `runs_metadata.json`). Cette exécution synchrone en une seule journée fige exactement l'état de production de chaque éditeur SaaS et de chaque API à cette date précise, éliminant tout biais lié aux mises à jour silencieuses des modèles cloud.

Les 20 systèmes sont étiquetés selon leur nature dans `runs_metadata.json` :
- **`software` (10 logiciels clé en main SaaS / bureautique / local)** : *Le Scribe Audio*, *Noota*, *MacWhisper*, *TurboScribe*, *Good Tape*, *noScribe v0.8*, *Happy Scribe*, *Sonix*, *Microsoft Word 365*, *AmberScript*.
- **`api_model` (10 moteurs IA / API de fondation)** : *Mistral Voxtral Small Transcribe 3*, *Google Gemini 3.5 Transcribe*, *AssemblyAI STT-3.7*, *Speechmatics Ursa 2*, *ElevenLabs Scribe v3*, *OpenAI GPT-4o Transcribe Diarize*, *Gladia (Solaria 3)*, *Deepgram Nova-3*, *Microsoft MAI-Transcribe-2*, *NVIDIA Parakeet TDT v3* (open-weights local ONNX FP32).

Une analyse technique et forensique détaillée des architectures sous-jacentes (y compris les correspondances empiriques entre plateformes SaaS et moteurs API) ainsi que de la typologie des erreurs ASR par famille est publiée dans [ANALYSE_TECHNIQUE_ERREURS_20_SYSTEMES.md](./ANALYSE_TECHNIQUE_ERREURS_20_SYSTEMES.md).

### 4.2 Mesure standardisée de la vitesse : `e2e-RTF` (*End-to-End Real-Time Factor*)
Pour chaque extrait de durée exacte $T_{\text{audio}} = 600{,}0\text{ s}$, le facteur temps réel est défini par :
$$\text{e2e-RTF} = \frac{T_{\text{traitement}}}{600{,}0}$$
- **Périmètre commun :** temps réel écoulé (*wall-clock*) mesuré entre la **fin de l'upload / déclenchement du traitement** et la **disponibilité de la transcription finale exploitable** (afin de ne pas biaiser les outils Cloud par le débit réseau local).
- **Modes consignés dans `runs_metadata.json` :** `api_wall_clock` (`time.perf_counter()` sur API, upload préalable séparé pour les endpoints asynchrones), `ui_stopwatch` (chronomètre / capture horodatée post-upload pour les SaaS sans API), `server_logs_and_ui_stopwatch` (*Le Scribe Audio*, incluant les **2 passes complètes** Passe 1 + Passe 2 Gemini 4 Hydrogen), et `local_wall_clock` (avec **spécification matérielle obligatoire** : puce, RAM, CPU/GPU pour *noScribe*, *MacWhisper*, *NVIDIA Parakeet*).
- **Agrégation :** moyenne et médiane sur les 3 extraits de 10 min, accompagnées de la date/heure UTC et du facteur vitesse équivalent (`1 / RTF`).

### 4.2 Garde-fous d'équité
1. **Zéro sur-apprentissage (*no test-set leakage*) :** les prompts et hyperparamètres de *Le Scribe Audio* (notamment la Passe 2 sur *Gemini 4 Hydrogen*) sont figés en production **avant** l'évaluation sur d'autres enregistrements ; aucun glossaire ni terme spécifique aux 3 entretiens Canal-U n'est injecté.
2. **Conditions identiques :** langue fixée à `fr` / `fr-FR`, diarisation activée partout où le modèle la supporte, options natives de nettoyage activées lorsqu'elles existent (ex. *Smart Transcription* sur *Gemini 3.5 Transcribe*) et documentées intégralement dans `runs_metadata.json` (date ISO, `model_id`, paramètres, `RTF`).

---

## 5. Pré-normalisation technique & évaluation automatisée

Avant tout calcul, le script open-source `scripts/run_benchmark_eval.py` applique **exactement les mêmes règles de pré-normalisation purement technique** à la vérité terrain et à chaque sortie brute :
1. Retrait des en-têtes/pieds de page d'export (y compris la mention de pied de page `.docx` de *Le Scribe Audio*).
2. Retrait des horodatages (`[00:01:23]`, `00:01:23 -`).
3. Uniformisation typographique stricte (apostrophes droites/courbes, guillemets, espaces insécables, espaces multiples, lignes vides).
4. **Séparation texte vs diarisation :**
   - Les comparaisons principales portent sur le **texte sans étiquettes de locuteurs** afin qu'une différence purement cosmétique (`Speaker 1:` vs `Intervenant 1:`) ne crée jamais de fausses révisions.
   - Une version diarisée normalisée est générée en parallèle pour évaluer séparément la segmentation des tours de parole.

### 5.1 Comptage Word natif, décomposition « vrais mots » vs ponctuation/casse et statistiques inférentielles
- **Preuves PDF Microsoft Word (`60` fichiers PDF + `60` `.docx` comparés) :** `Révision > Comparer` exécuté mécaniquement (`Original = sortie normalisée`, `Révisé = vérité terrain`) sur des `.docx` à mise en page identique, avec affichage en barré rouge dans le texte (*inline revisions*) et export PDF intégral.
- **Décomposition transparente du compteur Word (`ajouts + suppressions`) :** lors d'une comparaison en aveugle contre une vérité terrain unique frappée indépendamment au clavier, Word comptabilise à la fois les vraies corrections lexicales et les variations stylistiques de ponctuation/casse (`DEL ','`, `DEL '. Il'` + `INS '... il'`, `DEL 'La'` + `INS 'la'`). Le script open-source lit directement les balises XML `<w:ins>` et `<w:del>` de chaque `.docx` comparé pour publier **simultanément** :
  1. les **Révisions Word sur vrais mots** *(indicateur principal de classement, corrélé au WER)* ;
  2. les **Révisions de ponctuation / casse seule** ;
  3. les **Révisions Word totales** *(identiques à l'unité près au compteur affiché dans chaque PDF Word)*.
- **Significativité statistique :** calcul d'un **intervalle de confiance à 95 %** et d'une **p-value bilatérale** par *paired bootstrap* (`10 000` ré-échantillonnages par blocs de 25 mots alignés sur la vérité terrain), afin de vérifier la robustesse statistique des écarts malgré le nombre restreint d'entretiens (`N = 3`, `4 121` mots).

---

## 6. Déclaration de conflit d'intérêts & Limites de l'étude

### 6.1 Conflit d'intérêts (*Competing Interests Statement*)
Ce benchmark est conçu, financé et exécuté par **LE SCRIBE AUDIO**, éditeur de l'une des solutions évaluées. Afin de garantir une auditabilité complète par des tiers indépendants, **100 % des actifs du protocole** sont publiés en accès libre sous licence **CC-BY-4.0** (données, vérités terrain, sorties brutes, sorties pré-normalisées, rapports PDF Word) et **MIT** (scripts d'évaluation et de pré-normalisation).

### 6.2 Limites méthodologiques (*Limitations*)
- **Taille et homogénéité du corpus :** 30 minutes cumulées (3 × 10 min) d'entretiens scientifiques francophones enregistrés en conditions acoustiques propres à moyennes (2 locuteurs principaux par entretien). Les résultats ne se généralisent pas automatiquement aux réunions très bruitées à nombreux locuteurs simultanés, aux communications téléphoniques fortement compressées ou aux variétés de français présentant des accents régionaux ou internationaux marqués hors Hexagone.
- **Convention de transcription lissée :** la métrique principale reflète l'effort d'édition vers une transcription lissée publiable, et non un verbatim phonétique brut destiné à la linguistique interactionnelle. La publication simultanée du **WER normalisé** et du **WER hors disfluences** permet toutefois aux lecteurs d'évaluer séparément les deux dimensions.
- **Évolutivité des modèles Cloud :** les services SaaS et API propriétaires évoluant en continu, chaque score n'est valide qu'à la **date exacte d'exécution** et pour l'**identifiant de modèle** consignés dans `runs_metadata.json`.
