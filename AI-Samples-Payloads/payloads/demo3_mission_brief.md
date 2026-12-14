# Mission OpenCode — Dashboard Comparatif Énergie & Architecture IA Locale AMD

Tu es un agent développeur autonome travaillant dans ce répertoire.
Ta mission est de construire un **Dashboard HTML/JS interactif, lisible, accessible et 100% autonome (zéro CDN externe)** dans le fichier `index.html` du répertoire courant, à partir des données de `demo3_amd_energy_telemetry.csv`.

## Exigences strictes
1. **Zéro dépendance Python externe** : Utilise UNIQUEMENT la bibliothèque standard Python (`csv`, `json`, `html`, `pathlib`) — n'importe jamais `pandas` ni `numpy`.
2. **Source de données réelle** : Lis `demo3_amd_energy_telemetry.csv` avec `csv.DictReader` et intègre ses chiffres exacts dans `index.html`.
3. **Vulgarisation claire pour décideurs & équipes** :
   - Expliquer visuellement la différence **CPU vs NPU (Mobile) vs APU UMA (Workstation) vs GPU Discret 300W vs Cloud**.
   - Mettre en évidence les métriques d'énergie : **Watts (W)**, **Watt-heures pour 1M de tokens (Wh / 1M tok)**, **Rendement Silicium (tok/J)**, **Autonomie sur batterie 75 Wh**, et **Coût électrique (€ / 1M tok à 0,25 €/kWh)**.
4. **Interactivité & Accessibilité (WCAG AA+, flat design sobre)** :
   - Filtres cliquables par catégorie (`Tous`, `Mobile`, `Workstation`, `Cloud vs Local`).
   - Curseur interactif **"Volume mensuel de tokens agentiques (1M à 50M)"** recalculant en direct les **Wh**, le **coût en €** et le **nombre de recharges batterie 75 Wh**.
   - Graphiques en barres CSS/SVG propres et lisibles.
   - Afficher `hero_banner.png` dans l'en-tête avec un attribut `alt` descriptif.
5. **Méthode d'implémentation & Validation obligatoire** :
   - Écris `build_dashboard.py` (stdlib pure) qui génère `index.html`, puis exécute `python3 build_dashboard.py`.
   - Écris et exécute `test_dashboard.py` qui vérifie que `index.html` existe, contient les 7 plateformes du CSV, zéro lien `http://` ou `https://`, et possède `<main>` et `alt=`.
