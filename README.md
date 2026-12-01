# Fuel Analyser

Tableau de bord Streamlit pour explorer les prix des six carburants en France depuis 2007 et mesurer leur effet sur le budget d’un automobiliste.

## Lancer le projet sur Windows

Installer **Python 3.14 64 bits**. Ouvrir un terminal dans le dossier contenant `app.py` et exécuter :

```powershell
python -m pip install --user -r requirements.txt
python -m streamlit run app.py
```

La première commande installe les bibliothèques pour l’utilisateur Windows. Aux lancements suivants, seule la deuxième commande est nécessaire. Ouvrir l’adresse locale affichée dans le terminal. Pour arrêter l’application, appuyer sur **Ctrl+C**.

### Données déjà fournies ou dépôt cloné

- **Dossier fourni avec les données** : conserver `data/cleaned/` et `data/quality/` à leur place. Les graphiques utilisent ces fichiers. Le premier calcul des synthèses peut prendre plusieurs minutes.
- **Clone Git sans les données** : avec une connexion Internet, exécuter `python -m scripts.update_local` depuis la racine pour télécharger les archives annuelles, préparer les tables historiques et récupérer l’instantané. Relancer ensuite l’application. Prévoir plusieurs gigaoctets d’espace libre.

### Première installation hors ligne

Sur un PC Windows avec Python 3.14 64 bits déjà installé, si le dossier fourni contient `dist/wheels/`, utiliser ces commandes :

```powershell
python -m pip install --user --no-index --find-links dist/wheels -r requirements.txt
python -m streamlit run app.py
```

Pour préparer ce dossier sur un PC Windows compatible et connecté : `python -m pip download --only-binary=:all: --dest dist/wheels -r requirements.txt`. Pour travailler entièrement hors ligne, fournir aussi les données préparées.

## Parcours conseillé

1. **Dashboard** — choisir une année, un carburant, une région ou un type de route.
2. **Price analysis** — explorer un événement et comparer son effet sur un plein de 50 L.
3. **Budget** — adapter le calcul au kilométrage mensuel et à la consommation du véhicule.
4. **Recommendations** — retrouver trois constats, deux recommandations et la limite de l’analyse.

**Data & methodology** documente les KPI et les règles qualité. **Forecast** estime les douze mois suivant le dernier mois complet. **News** affiche une édition enregistrée hors ligne. L’actualisation des données, les nouvelles publications et les requêtes en ligne de **Hakunaviz** nécessitent Internet. La clé facultative `GROQ_API_KEY` se configure sur le poste qui utilise l’IA.

## Données et reproductibilité

- [Flux officiel sur data.gouv.fr](https://www.data.gouv.fr/datasets/prix-des-carburants-en-france-flux-instantane-v2-amelioree) et [archives annuelles](https://donnees.roulez-eco.fr/opendata/annee).
- [Structure, préparation des données et calculs](docs/guide_projet.md) · [Règles de qualité](docs/qualite_donnees.md) · [Attribution de la carte](assets/maps/SOURCE.md).
- Tests : `python -m unittest discover -s tests -q`.
- Notebooks facultatifs : `python -m pip install --user -r requirements-notebook.txt`, puis `python -m jupyterlab notebooks/analyses.ipynb`.
