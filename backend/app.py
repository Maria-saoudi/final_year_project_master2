"""
Backend Flask — Prévision des Flux Financiers Journaliers
Architecture : Frontend → Flask API → pandas → CSV
"""

import os
import math
from pathlib import Path
from flask import Flask, jsonify, send_from_directory
try:
    from flask_cors import CORS
except ImportError:
    CORS = None
import pandas as pd
import numpy as np

# ── Configuration des chemins ─────────────────────────────────────────────────
BASE_DIR   = Path(__file__).resolve().parent.parent   # racine du projet
DATA_DIR   = BASE_DIR / "data"
FRONT_DIR  = BASE_DIR / "frontend"

app = Flask(__name__, static_folder=str(FRONT_DIR), static_url_path="")
if CORS: CORS(app)   # autorise les requêtes cross-origin du frontend


# ── Utilitaires ───────────────────────────────────────────────────────────────

def clean_float(val):
    """Convertit une valeur en float Python natif ; None si non numérique."""
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def df_to_records(df: pd.DataFrame) -> list[dict]:
    """Convertit un DataFrame en liste de dict JSON-safe (NaN → None)."""
    df = df.where(pd.notna(df), other=None)
    return df.to_dict(orient="records")


def load_csv(filename: str, required_cols: list[str] | None = None) -> pd.DataFrame | None:
    """
    Charge un CSV depuis DATA_DIR.
    Retourne None si le fichier est absent ou illisible.
    """
    path = DATA_DIR / filename
    if not path.exists():
        app.logger.warning(f"Fichier introuvable : {path}")
        return None
    try:
        df = pd.read_csv(path)
        df.columns = df.columns.str.strip()

        # Vérification des colonnes obligatoires
        if required_cols:
            missing = [c for c in required_cols if c not in df.columns]
            if missing:
                app.logger.warning(f"{filename} — colonnes manquantes : {missing}")

        return df
    except Exception as exc:
        app.logger.error(f"Erreur lecture {filename} : {exc}")
        return None


def clean_tresorerie(df: pd.DataFrame) -> pd.DataFrame:
    """Nettoyage du CSV principal de trésorerie."""
    # Normalise la colonne date
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.strftime("%Y-%m-%d")
        df.dropna(subset=["date"], inplace=True)
        df.sort_values("date", inplace=True)

    numeric_cols = [
        "recette_total", "recette_fiscale", "recette_petrole",
        "depense_total", "depense_salaire", "depense_sociale",
        "depense_equipement", "depense_fonctionnement", "solde",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    return df


def clean_predictions(df: pd.DataFrame) -> pd.DataFrame:
    """Nettoyage des CSV de prédictions XGBoost (historique)."""
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.strftime("%Y-%m-%d")
        df.dropna(subset=["date"], inplace=True)
        df.sort_values("date", inplace=True)
    if "predit" in df.columns:
        df["predit"] = pd.to_numeric(df["predit"], errors="coerce").fillna(0)
    return df


def clean_future(df: pd.DataFrame) -> pd.DataFrame:
    """Nettoyage du CSV des prévisions futures."""
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.strftime("%Y-%m-%d")
        df.dropna(subset=["date"], inplace=True)
        df.sort_values("date", inplace=True)
    for col in ["recette_total", "rec", "depense_total", "dep"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    return df


# ── Routes API ────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Sert le frontend (index.html)."""
    return send_from_directory(str(FRONT_DIR), "index.html")


@app.route("/api/health")
def health():
    """Endpoint de santé — vérifie la présence des fichiers CSV."""
    files = [
        "tresorerie_pretraitee2.csv",
        "xgb_pred_recette_total.csv",
        "xgb_pred_depense_total.csv",
        "xgb_future_predictions.csv",
    ]
    status = {f: (DATA_DIR / f).exists() for f in files}
    all_ok = all(status.values())
    return jsonify({
        "status": "ok" if all_ok else "partial",
        "files": status,
        "data_dir": str(DATA_DIR),
    }), 200

@app.route("/api/risk-horizon")
def get_risk_horizon():
    df = load_csv("xgb_prevision_horizon_30j (1).csv")

    if df is None:
        return jsonify({"error": "fichier introuvable"}), 404

    df = df.fillna(0)

    return jsonify(df_to_records(df))

@app.route("/api/tresorerie")
def get_tresorerie():
    """
    Retourne toutes les lignes journalières du CSV principal.
    Colonnes exposées : date, recette_total, recette_fiscale, recette_petrole,
    depense_total, depense_salaire, depense_sociale, depense_equipement,
    depense_fonctionnement, solde
    """
    df = load_csv("tresorerie_pretraitee2.csv", required_cols=["date"])
    if df is None:
        return jsonify({"error": "Fichier tresorerie_pretraitee2.csv introuvable"}), 404

    df = clean_tresorerie(df)
    return jsonify(df_to_records(df))


@app.route("/api/tresorerie/monthly")
def get_tresorerie_monthly():
    """
    Agrégation mensuelle : somme des recettes / dépenses / solde par mois.
    Retourne aussi le taux de couverture (recette / dépense).
    """
    df = load_csv("tresorerie_pretraitee2.csv", required_cols=["date"])
    if df is None:
        return jsonify({"error": "Fichier introuvable"}), 404

    df = clean_tresorerie(df)
    df["month"] = pd.to_datetime(df["date"]).dt.to_period("M").astype(str)

    agg_cols = {
        "recette_total":          "sum",
        "recette_fiscale":        "sum",
        "recette_petrole":        "sum",
        "depense_total":          "sum",
        "depense_salaire":        "sum",
        "depense_sociale":        "sum",
        "depense_equipement":     "sum",
        "depense_fonctionnement": "sum",
        "solde":                  "sum",
    }
    existing = {k: v for k, v in agg_cols.items() if k in df.columns}
    monthly = df.groupby("month").agg(existing).reset_index()
    monthly.rename(columns={"month": "date"}, inplace=True)

    if "recette_total" in monthly.columns and "depense_total" in monthly.columns:
        monthly["couverture"] = monthly.apply(
            lambda r: clean_float(r["recette_total"] / r["depense_total"])
            if r["depense_total"] > 0 else None,
            axis=1,
        )

    return jsonify(df_to_records(monthly))


@app.route("/api/predictions/recette")
def get_pred_recette():
    """Retourne les prédictions XGBoost historiques pour les recettes."""
    df = load_csv("xgb_pred_recette_total.csv", required_cols=["date", "predit"])
    if df is None:
        return jsonify({"error": "Fichier xgb_pred_recette_total.csv introuvable"}), 404
    df = clean_predictions(df)
    return jsonify(df_to_records(df))


@app.route("/api/predictions/depense")
def get_pred_depense():
    """Retourne les prédictions XGBoost historiques pour les dépenses."""
    df = load_csv("xgb_pred_depense_total.csv", required_cols=["date", "predit"])
    if df is None:
        return jsonify({"error": "Fichier xgb_pred_depense_total.csv introuvable"}), 404
    df = clean_predictions(df)
    return jsonify(df_to_records(df))


@app.route("/api/predictions/future")
def get_pred_future():
    """Retourne les prévisions futures (horizon 30 j) issues du CSV."""
    df = load_csv("xgb_future_predictions.csv")
    if df is None:
        return jsonify({"error": "Fichier xgb_future_predictions.csv introuvable"}), 404
    df = clean_future(df)
    return jsonify(df_to_records(df))


@app.route("/api/kpis")
def get_kpis():
    """
    Calcule et retourne les KPIs synthétiques pour les cartes du header :
    - Mois courant vs mois précédent
    - Volatilité (écart-type sur 6 mois)
    - Taux de couverture
    """
    df = load_csv("tresorerie_pretraitee2.csv", required_cols=["date"])
    if df is None:
        return jsonify({"error": "Données indisponibles"}), 404

    df = clean_tresorerie(df)
    df["month"] = pd.to_datetime(df["date"]).dt.to_period("M").astype(str)

    monthly = df.groupby("month").agg({
        "recette_total": "sum",
        "depense_total": "sum",
        "solde":         "sum",
    }).reset_index()

    if len(monthly) < 1:
        return jsonify({"error": "Données insuffisantes"}), 404

    cur  = monthly.iloc[-1]
    prev = monthly.iloc[-2] if len(monthly) >= 2 else None
    last6 = monthly.tail(6)["solde"]

    std_sol = float(last6.std()) if len(last6) > 1 else 0.0

    rec_cur  = clean_float(cur["recette_total"])
    dep_cur  = clean_float(cur["depense_total"])
    sol_cur  = clean_float(cur["solde"])
    cov_cur  = clean_float(rec_cur / dep_cur) if dep_cur and dep_cur > 0 else None

    result = {
        "current": {
            "month":         str(cur["month"]),
            "recette_total": rec_cur,
            "depense_total": dep_cur,
            "solde":         sol_cur,
            "couverture":    cov_cur,
        },
        "previous": None,
        "volatilite_solde_6m": round(std_sol, 2),
    }

    if prev is not None:
        rec_prev = clean_float(prev["recette_total"])
        dep_prev = clean_float(prev["depense_total"])
        sol_prev = clean_float(prev["solde"])
        cov_prev = clean_float(rec_prev / dep_prev) if dep_prev and dep_prev > 0 else None
        result["previous"] = {
            "month":         str(prev["month"]),
            "recette_total": rec_prev,
            "depense_total": dep_prev,
            "solde":         sol_prev,
            "couverture":    cov_prev,
        }

    return jsonify(result)


# ── Lancement ─────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print(f"📂 Répertoire données : {DATA_DIR}")
    print(f"🌐 Frontend servi depuis : {FRONT_DIR}")
    app.run(debug=True, port=5000)