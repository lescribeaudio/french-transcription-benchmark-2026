# Charte éditoriale — Vérité Terrain Lissée (*Gold Standard* v2.0)

Convention unique appliquée aux 3 extraits (`sample_01.mp3`, `sample_02.mp3`, `sample_03.mp3`, `00:00:00 → 00:10:00`) avant toute comparaison automatisée.

## 1. Procédure anti-biais (Frappe intégrale depuis zéro & preuve vidéo)
- **Zéro biais d'ancrage :** chaque vérité terrain (`gold/gold_sample_01.txt` à `03.txt`) est **frappée intégralement au clavier depuis un document vierge**, sans partir de la sortie d'aucun outil IA (ni *Le Scribe Audio*, ni aucun concurrent).
- **Preuve visuelle horodatée :** la session de frappe est enregistrée par **capture vidéo d'écran** montrant le document vide au départ et la lecture de l'extrait `sample_0X.mp3`.
- **Gel cryptographique :** une fois les 3 fichiers validés, leurs empreintes SHA-256 sont gelées dans `corpus_manifest.json` (`--freeze-gold`) **avant** tout lancement des comparatifs.

## 2. Règles de rédaction (Verbatim lissé / *Clean Verbatim*)
1. **Disfluences non lexicales supprimées :** retirer les *euh*, *hm*, bégaiements et faux départs abandonnés (*« je… je pense »* → *« je pense »*).
2. **Fidélité lexicale stricte :** aucune reformulation, aucun synonyme, aucun résumé ; tous les mots porteurs de sens prononcés sont conservés.
3. **Syntaxe orale & accords :** rétablissement systématique du *« ne »* de négation (*« on n'a pas »*), accords grammaticaux et participes passés strictement normés.
4. **Sigles, noms propres & nombres :** orthographe officielle vérifiée (`ARAPI`, `GIS`, `CEMHTI`, `CNRS`, `VIVACE`, `CITERES`, `OFB`, etc.) ; convention uniforme pour les nombres (en chiffres à partir de 10, dates et pourcentages normés `20 %`).
5. **Ponctuation française standard :** phrases clairement délimitées, incises sobres, sans sur-ponctuation stylistique.

## 3. Règles de diarisation (pour le calcul du `cpWER`)
1. **Étiquettes neutres par ordre d'apparition :** utiliser strictement `Intervenant 1 : ` (1re voix entendue), `Intervenant 2 : ` (2e voix), etc. Ne jamais mettre de prénoms ou patronymes dans les étiquettes (afin de garantir une équité totale avec les moteurs ASR à identifiants anonymes).
2. **Un changement de locuteur = une nouvelle ligne :** pas d'horodatages, pas de gras obligatoire ; tant que la même personne parle (même sur plusieurs phrases), rester dans le même paragraphe sans répéter l'étiquette.
3. **Acquiescements de fond (*backchannels*) :** ne pas interrompre le tour de parole du locuteur principal pour de courts acquiescements de fond non interruptifs (*« hum hum »*, *« oui »*, *« d'accord »*). Ne créer un nouveau tour de parole que lors d'une véritable prise de parole (question, relance, précision).
4. **Chevauchements courts :** terminer la proposition du locuteur en cours puis passer à la ligne pour l'autre locuteur, dans l'ordre d'entrée des voix.
