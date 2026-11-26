# Analyse Technique & Forensique des 20 Systèmes — Benchmark v2.0 (25 novembre 2026)

> **Date unique d'exécution :** l'ensemble des **20 systèmes** (10 logiciels SaaS/bureautiques/locaux + 10 moteurs API/open-weights) ont généré leurs transcriptions le **25 novembre 2026** sur les 3 fichiers neutres `sample_01.mp3`, `sample_02.mp3` et `sample_03.mp3` (10 min exactes chacun, 30 min au total, 4 121 mots de vérité terrain).

Ce document détaille :
1. **L'architecture technologique réelle** derrière chaque modèle et chaque logiciel SaaS (y compris les liens empiriques prouvés par empreinte lexicale entre les plateformes SaaS et les moteurs ASR sous-jacents) ;
2. **La typologie concrète des erreurs ASR observées** sur les 3 entretiens semi-directifs de recherche et les raisons techniques pour lesquelles chaque famille d'architecture commet ces erreurs spécifiques.

---

## 1. Cartographie des technologies : quel SaaS s'appuie sur quel moteur ?

L'analyse croisée des 20 sorties brutes générées le **25 novembre 2026** (similarité lexicale par paires sur les 1 500 premiers mots + partage d'erreurs phonétiques signatures) révèle **5 grandes familles technologiques** :

### Famille A — Pipeline multimodal raisonné en 2 passes (LLM audio + relecture contextuelle)
| Rang | Solution | Architecture exacte | Rév. Word *(vrais mots)* | WER | Subst. (S) | Sigles (40) |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: |
| **1** | **Le Scribe Audio** | Passe 1 `gemini-3.8-flash` + Passe 2 **Gemini 4 Hydrogen Low** (Google Cloud Vertex AI Europe, mode *Lissé*) | **82,0** | **7,88 %** | **71** | **97,2 %** |

- **Pourquoi cette architecture domine :** contrairement à un moteur ASR mono-passe qui décode phonétiquement tranche par tranche, la Passe 2 raisonne sur l'ensemble du contexte disciplinaire (psychiatrie/autisme, physique-chimie des verres/patrimoine, hydrobiologie) pour lever les homophonies, rétablir les accords grammaticaux muets en français et unifier les sigles scientifiques.

---

### Famille B — Grands modèles multimodaux / ASR nouvelle génération mono-passe (fin 2026)
| Rang | Solution | Architecture exacte | Rév. Word *(vrais mots)* | WER | Subst. (S) | cpWER | Sigles (40) |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **2** | **Mistral Voxtral Small Transcribe 3** | API Mistral (`voxtral-small-transcribe-3`, `language="fr"`, `diarize=true`) | **95,0** | 8,41 % | 117 | 8,43 % | 82,9 % |
| **4** | **Google Gemini 3.5 Transcribe** | API Google (`gemini-3.5-transcribe`, `mode="smart"`, `fr-FR`) | **108,0** | 10,11 % | 131 | 18,04 %* | 87,7 % |
| **13** | **ElevenLabs Scribe v3** | API ElevenLabs (`scribe_v3`, `language_code="fra"`, `diarize=true`) | **153,3** | 14,95 % | 107 | 14,95 % | 87,7 % |
| **14** | **OpenAI GPT-4o Transcribe Diarize** | API OpenAI (`gpt-4o-transcribe-diarize`, `language="fr"`, `diarized_json`) | **160,3** | 15,91 % | 326 | 29,63 % | 73,0 % |
| **19** | **Microsoft MAI-Transcribe-2** | Azure AI Speech Fast Transcription (`api-version=2025-10-15`, `East US`) | **211,7** | 20,77 % | 140 | 46,72 % | 87,7 % |

*\*Note : sur `gemini-3.5-transcribe`, l'activation du mode `smart` (lissage natif) désactive la diarisation des locuteurs, ce qui explique l'écart entre son WER (`10,11 %`) et son `cpWER` (`18,04 %`).*

---

### Famille C — Écosystème AssemblyAI + surcouche de nettoyage SaaS
| Rang | Solution | Architecture & lien empirique observé | Rév. Word *(vrais mots)* | WER | Subst. (S) | cpWER | Sigles (40) |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **3** | **Noota** | **SaaS français** : **90,9 % de similarité lexicale** avec `AssemblyAI STT-3.7`, enrichi d'une couche LLM de nettoyage des disfluences et de nommage automatique des intervenants (*« Marie, chercheuse en postdoctorat au CNRS »*) | **101,7** | 8,60 % | 114 | 10,17 % | 88,1 % |
| **10** | **AssemblyAI STT-3.7** | API brute (`assemblyai-stt-3-7`, `language_code="fr"`, `speaker_labels=true`) | **138,0** | 12,55 % | 120 | 14,06 % | 92,9 % |

- **Signature forensique partagée :** Noota et AssemblyAI produisent exactement la même erreur phonétique rare **`pour Aurochs`** (au lieu de *Port-aux-Rocs*) ainsi que les mêmes couples `Lelord / le lore`, `C2RMF`, `laboratoire du Louvre` et `MANAA`. La couche de post-traitement de Noota réduit nettement les insertions orales (`325` → révisions mots `101,7` vs `138,0`), faisant de Noota le meilleur logiciel SaaS concurrent du panel, tout en héritant des erreurs de décodage acoustique d'AssemblyAI.

---

### Famille D — Le « Cluster OpenAI Whisper Large v3 » (4 logiciels locaux et SaaS)
| Rang | Solution | Architecture exacte | Rév. Word *(vrais mots)* | WER | Subst. (S) | cpWER | Sigles (40) |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **5** | **MacWhisper** | Local macOS Apple M1 Pro — `Whisper Large v3 (WhisperKit)` + *Speaker Recognition* | **116,3** | 9,62 % | 152 | 9,75 % | 80,1 % |
| **6** | **TurboScribe** | Cloud SaaS — `Whisper Large v3` (*Mode Baleine* + diarisation) | **118,3** | 10,39 % | 152 | 10,96 % | 80,6 % |
| **7** | **Good Tape** | Cloud SaaS UE — moteur basé sur `Whisper Large v3` (~87–88 % similarité avec TurboScribe/noScribe) | **122,3** | 9,72 % | 139 | 9,89 % | 75,4 % |
| **8** | **noScribe v0.8** | Local macOS Apple M1 Pro — `faster-whisper (Whisper Large v3)` + `pyannote.audio` (`2 locuteurs`, `mots de remplissage=Non`) | **125,3** | 9,72 % | 136 | 9,99 % | 80,6 % |

- **Signature forensique commune aux 4 outils :** les quatre logiciels partagent **85 % à 88 % de similarité lexicale** et commettent exactement les **mêmes erreurs caractéristiques de Whisper Large v3** sur le français :
  - **`laboratoire du Loutre`** (MacWhisper, TurboScribe, Good Tape) ou **`laboratoire du Lout`** (noScribe) au lieu de *laboratoire du Louvre* ;
  - **`Port-au-Roc`** au lieu de *Port-aux-Rocs* ;
  - **`MANA` / `mana`** au lieu de `MANAA` (*mise à niveau en arts appliqués*) ;
  - **`des alozes` / `des aloes` / `des alloses`** au lieu de *des aloses* ;
  - **`le lore`** ou **`Lelort`** au lieu de *Lelord*.
- **Vitesse locale :** en local sur Apple M1 Pro (16 Go RAM), MacWhisper (`RTF 0,416`, ~4 min 10 s / 10 min) et noScribe (`RTF 0,518`, ~5 min 11 s / 10 min) sont **3× à 4× plus lents** que le pipeline cloud en 2 passes de Le Scribe Audio (`RTF 0,134`).

---

### Famille E — Moteurs ASR industriels spécialisés (Speechmatics, Sonix, Happy Scribe, Word 365, AmberScript, Gladia, Deepgram, Parakeet)
| Rang | Solution | Architecture & lien empirique observé | Rév. Word *(vrais mots)* | WER | Subst. (S) | cpWER | Sigles (40) |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **9** | **Happy Scribe** | SaaS européen — pipeline ASR propriétaire/hybride | **129,0** | 10,89 % | 121 | 10,89 % | 78,2 % |
| **11** | **Sonix** | **SaaS US : `99,7 %` de similarité lexicale avec Speechmatics Ursa 2** (même nombre exact de substitutions `173`, même score sigles `87,7 %`, même mono-locuteur sur `sample_01`) | **141,3** | 12,83 % | 173 | 16,71 % | 87,7 % |
| **12** | **Speechmatics Ursa 2** | API européenne (EU1, `enhanced`, `diarization="speaker"`) — modèle SSL auto-supervisé | **141,7** | 12,79 % | 173 | 16,67 % | 87,7 % |
| **15** | **Microsoft Word 365** | Fonction *Transcrire* intégrée (infrastructure Azure Speech classique) | **161,0** | 14,44 % | 188 | 14,75 % | 82,9 % |
| **16** | **AmberScript** | SaaS européen (proche du profil Speechmatics, `87,4 %` de similarité) | **162,7** | 15,00 % | 231 | 18,13 % | 69,8 % |
| **17** | **Gladia** | API européenne (`solaria-3`, `language="fr"`, `diarization=true`) | **179,0** | 14,60 % | 215 | 15,79 % | 75,0 % |
| **18** | **Deepgram Nova-3** | API US haute vitesse (`nova-3`, `smart_format=true`, `diarize=true`) — record de vitesse (`RTF 0,008`, ~5 s) | **182,0** | 15,55 % | 200 | 16,84 % | 72,6 % |
| **20** | **NVIDIA Parakeet TDT v3** | Modèle open-weights local (`nvidia/parakeet-tdt-0.6b-v3`, ONNX FP32 + Silero VAD, Apple M1 Pro) — **25 langues sans verrouillage `language="fr"`** | **220,3** | 26,53 % | 475 | 35,45 % | 70,2 % |

- **Preuve forensique Sonix = Speechmatics (`99,7 %`) :** les deux sorties partagent mot pour mot les mêmes erreurs singulières : **`laboratoire du loot`** (pour *laboratoire du Louvre*), **`C2 Rmf`**, **`L'arapi`** (majuscule anormale sur `L'`), **`au soir`** (pour *Aussois*), **`Port Rock` / `pour Rock`** (pour *Port-aux-Rocs*) et la détection d'un seul locuteur (`Speaker 1` / `S1`) sur l'ensemble de `sample_01`.

---

## 2. Pourquoi chaque famille commet-elle tel type d'erreurs ASR ?

Les 4 121 mots des trois entretiens mettent en évidence **5 mécanismes d'erreurs radicalement distincts** :

### 1. Phonétisation des noms propres et sigles scientifiques (absence de raisonnement contextuel)
Les moteurs ASR mono-passe traduisent un signal acoustique local sans vérifier la cohérence sémantique de la phrase :
- **Gilbert Lelord** (psychiatre fondateur de l'ARAPI) devient *« le lore »* (Mistral, MacWhisper, TurboScribe, Good Tape, Deepgram, AmberScript, MAI-Transcribe-2), *« Le leur »* (Speechmatics, Sonix, Gladia) ou *« le lauréat »* (OpenAI GPT-4o Transcribe).
- **Aussois** (village de Savoie où se trouve le chalet du CNRS près de Modane) devient *« au soir »* (Mistral, ElevenLabs, Speechmatics, Sonix, AmberScript), *« au soi / Au Soie »* (Gemini 3.5, Good Tape, Gladia, Deepgram) ou *« Auxoies »* (AssemblyAI).
- **Port-aux-Rocs** (au Croisic) devient *« pour Aurochs »* (AssemblyAI, Noota), *« pour Eurox »* (Deepgram), *« Port Rock / pour Rock »* (Sonix, Speechmatics, Mistral) ou *« Погорок »* en cyrillique (NVIDIA Parakeet v3).
- **Laboratoire du Louvre** devient *« laboratoire du Loutre »* (MacWhisper, TurboScribe, Good Tape), *« laboratoire du loot »* (Sonix, Speechmatics), *« laboratoire du luth »* (AmberScript) ou *« laboratoire de l'Outre »* (OpenAI).
- **Seul Le Scribe Audio (`97,2 %` de sigles)** restitue simultanément `ARAPI`, `Lelord`, `Aussois`, `Port aux Rocs`, `C2RMF`, `laboratoire du Louvre`, `MANAA` et `aloses`.

### 2. Surcharge de verbatim brut / disfluences orales (Insertions `I` massives)
Les API brutes conservent littéralement tous les *« euh »*, répétitions (*« qui qui »*, *« de de »*, *« dans dans dans »*) et faux départs tronqués (*« au dé- au départ »*, *« Str- à Strasbourg »*) :
- **Microsoft MAI-Transcribe-2** génère **`635` insertions** (`WER = 20,77 %`, qui redescend à `15,20 %` hors disfluences) ;
- **ElevenLabs Scribe v3** génère **`450` insertions** (`WER = 14,95 %` → `11,79 %` hors disfluences) — son décodage lexical est bon (`107` substitutions seulement, 2e meilleur du panel !), mais sa sortie brute est très chargée en hésitations et coupures (`--`) ;
- **Deepgram Nova-3 (`338` insertions)**, **AssemblyAI (`325`)**, **Gladia (`303`)** et **Speechmatics (`284`)** nécessitent un nettoyage lourd avant tout usage éditorial ou qualitatif.

### 3. Dérive multilingue spontanée (Code-Switching / Traduction involontaire)
Deux modèles de fin 2026 souffrent d'un défaut grave sur du français spontané :
- **OpenAI `gpt-4o-transcribe-diarize`** : malgré le paramètre explicite `language="fr"`, le modèle bascule et **traduit spontanément 3 paragraphes entiers en anglais** sur `sample_02` (*« Et donc Marie, aujourd'hui uh you work, I mean you work since a year uh with the for the conducting C_N_R_S_... »*, *« Uh basically it's just because... »*), ce qui fait exploser ses substitutions à **`326`** (pire taux de contresens de toutes les API cloud).
- **NVIDIA Parakeet TDT v3 (`parakeet-tdt-0.6b-v3`)** : le modèle détecte automatiquement la langue parmi 25 idiomes européens **sans option de verrouillage `language="fr"`**. Sur les phrases courtes ou les noms propres étrangers (*Claude Bernstein*), il dérive en cours de phrase vers l'anglais (*« We have also the drug of the environment »*) et même vers le cyrillique ukrainien/russe (*« Клодберштайн »*, *« Де період до стажа »*, *« Погорок »*), portant ses substitutions à **`475`**.

### 4. Défaillances de diarisation (`cpWER` vs `WER`)
Séparer deux voix féminines proches dans un entretien asymétrique (enquêteur qui relance brièvement vs enquêtée qui parle longuement) reste un piège majeur :
- **Inversion de locuteurs en cours d'entretien :** **Microsoft MAI-Transcribe-2** inverse `Intervenant 1` et `Intervenant 2` au milieu de `sample_01`, propulsant son `cpWER` à **`46,72 %`** (+26 points au-dessus de son WER).
- **Sur-segmentation (locuteurs fantômes) :** **OpenAI `gpt-4o-transcribe-diarize`** invente **6 locuteurs** sur `sample_01` et **4 locuteurs** sur `sample_02` (pour 2 voix réelles), dégradant son `cpWER` à **`29,63 %`**.
- **Sous-segmentation (fusion en 1 seul locuteur) :** **Speechmatics / Sonix** (sur `sample_01`) et **AmberScript** (sur `sample_02`) ne détectent qu'une seule voix sur tout l'extrait ; **Google Gemini 3.5 Transcribe** désactive la diarisation dès que le mode `smart` est activé (`cpWER = 18,04 %`).
- **Diarisation quasi parfaite (`Δ cpWER - WER < 0,2 pt`) :** **Le Scribe Audio (`7,88 %`)**, **Mistral Voxtral 3 (`8,43 %`)**, **MacWhisper (`9,75 %`)**, **Good Tape (`9,89 %`)**, **noScribe (`9,99 %`)** et **Happy Scribe (`10,89 %`)**.

### 5. Compromis vitesse (`RTF`) vs qualité
- Les API mono-passe ultra-rapides (**Deepgram Nova-3** `0,008`, **Microsoft MAI-Transcribe-2** `0,009`, **AssemblyAI** `0,013`, **Gemini 3.5** `0,015`, **ElevenLabs v3** `0,017`) traitent 10 minutes en **5 à 10 secondes**, mais au prix d'un effort de post-édition Word **1,3× à 2,6× supérieur** sur les mots réels.
- À l'inverse, **OpenAI `gpt-4o-transcribe-diarize` (`RTF 0,430`, 4 min 18 s)** et les solutions locales Whisper sur M1 Pro (**MacWhisper** `0,416`, **noScribe** `0,518`) sont nettement plus lentes que **Le Scribe Audio (`RTF 0,134`, ~80 s pour les 2 passes complètes)** tout en laissant 42 % à 96 % d'erreurs de mots supplémentaires.
