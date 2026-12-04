# Fuel Analyser

Tableau de bord Streamlit pour explorer les prix des six carburants en France depuis 2007 et mesurer leur effet sur le budget d’un automobiliste.

Lien pour tester : https://fuel-analytics-efrei.streamlit.app/  
Video de demonstration dans le repertoire.

## Lancer le projet sur Windows

Installer **Python 3.14 64 bits**. Ouvrir un terminal dans le dossier contenant `app.py` et exécuter :

```powershell
python -m pip install --user -r requirements.txt
python -m streamlit run app.py
```

La première commande installe les bibliothèques pour l’utilisateur Windows. Aux lancements suivants, seule la deuxième commande est nécessaire. Ouvrir l’adresse locale affichée dans le terminal. Pour arrêter l’application, appuyer sur **Ctrl+C**.

### GitHub et Streamlit Community Cloud

Le tableau de bord lit directement les synthèses annuelles et le dernier relevé dans `published/`. Après une mise en veille, il peut rouvrir ces fichiers sans retraiter les archives XML. Les filtres, la carte et la prévision utilisent ces synthèses.

Les analyses par station, dont Budget et certaines requêtes Hakunaviz, chargent uniquement les années nécessaires depuis [Hugging Face](https://huggingface.co/datasets/A1ex-C/fuel-analyser-data). Chaque fichier est lié à une version et contrôlé par SHA-256. Si le cache disparaît, ces détails seront téléchargés à nouveau à la demande. Une année sans version publiée reste consultable en synthèse.

[GitHub Actions](https://github.com/alex-05-20/Fuel_analyser/actions/workflows/fuel-data.yml) programme la préparation à 04 h 17 UTC chaque jour. Le premier passage traite toutes les années. Ensuite, seules les années manquantes ou encore ouvertes sont recalculées. Le flux des stations est renouvelé à chaque publication. En cas d’échec, la dernière version publiée reste disponible.

Dans cette édition, **Update data** ouvre le suivi GitHub. Un responsable du dépôt peut sélectionner **Run workflow** et, si nécessaire, demander une reconstruction complète. Le secret Actions `HF_TOKEN` doit autoriser l’écriture sur le jeu de données. Le job de publication doit pouvoir écrire sur main. Aucune clé Hugging Face n’est nécessaire dans Streamlit.

### Version Teams avec official-download.json et sans synthèses

L’application télécharge automatiquement le flux actuel référencé par data.gouv.fr et les archives annuelles depuis donnees.roulez-eco.fr. Laisser le terminal et la page ouverts pendant la préparation. Prévoir Internet et plusieurs gigaoctets libres. En cas d’interruption, relancer : les années préparées sont conservées. Ensuite le Dashboard utilise les fichiers locaux.

### Données déjà fournies

- **Dossier fourni avec les données** : conserver `data/cleaned/` et `data/quality/` à leur place. Les graphiques utilisent ces fichiers. Le premier calcul des synthèses peut prendre plusieurs minutes.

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
