# Prévision des Flux Financiers — Backend Flask

## Architecture

```
Frontend (HTML/JS)
      │  fetch("/api/...")
      ▼
Flask API (app.py)
      │  pandas.read_csv()
      ▼
Fichiers CSV  (data/)
```

## Structure du projet

```
dashboard_project/
├── backend/
│   └── app.py                        ← Serveur Flask (API REST)
├── frontend/
│   ├── index.html                    ← Dashboard (votre fichier existant)
│   └── js/
│       └── api.js                    ← Couche fetch() vers l'API
├── data/
│   ├── tresorerie_pretraitee2.csv
│   ├── xgb_pred_recette_total.csv
│   ├── xgb_pred_depense_total.csv
│   └── xgb_future_predictions.csv
├── requirements.txt
├── run.py                            ← Point d'entrée unique
└── README.md
```

## Installation

```bash
# 1. Créer un environnement virtuel
python -m venv venv
source venv/bin/activate          # Windows : venv\Scripts\activate

# 2. Installer les dépendances
pip install -r requirements.txt

# 3. Placer vos fichiers CSV dans data/

# 4. Lancer le serveur
python run.py
```

Ouvrez ensuite : **http://localhost:5000**

## Endpoints API

| Méthode | Route                        | Description                               |
|---------|------------------------------|-------------------------------------------|
| GET     | `/`                          | Sert le frontend (index.html)             |
| GET     | `/api/health`                | Santé du backend + présence des CSV       |
| GET     | `/api/tresorerie`            | Données journalières complètes            |
| GET     | `/api/tresorerie/monthly`    | Agrégation mensuelle (sommes + couverture)|
| GET     | `/api/predictions/recette`   | Prédictions XGBoost historiques recettes  |
| GET     | `/api/predictions/depense`   | Prédictions XGBoost historiques dépenses  |
| GET     | `/api/predictions/future`    | Prévisions horizon 30 jours               |
| GET     | `/api/kpis`                  | KPIs synthétiques (mois courant/précédent)|

## Intégration dans index.html

Ajoutez **avant** la fermeture `</body>` :

```html
<!-- Couche API (remplace les Papa.parse directs) -->
<script src="js/api.js"></script>
```

Puis remplacez dans votre JS les appels `Papa.parse('fichier.csv', ...)` :

```js
// AVANT (Papa.parse direct)
Papa.parse('tresorerie_pretraitee2.csv', {
  download: true, header: true,
  complete: function(results) { /* ... */ }
});

// APRÈS (via API Flask)
fetchTresorerie().then(rows => {
  // rows est directement un tableau d'objets, identique à results.data
  DAILY_DATA = rows.map(r => ({ /* même mapping qu'avant */ }));
  initDashboard();
}).catch(err => console.error(err));
```

## Nettoyage des données effectué côté backend

- **Dates** : parsing `pd.to_datetime`, suppression des lignes sans date valide
- **Numériques** : `pd.to_numeric(errors='coerce')` + remplacement des NaN par 0
- **NaN/Inf JSON** : convertis en `null` avant sérialisation
- **Tri** : toutes les séries sont triées par date croissante