/**
 * api.js — Couche d'accès aux données via le backend Flask
 * Remplace les appels Papa.parse() directs vers les CSV.
 *
 * Usage : importer ce fichier AVANT dashboard.js dans index.html
 *   <script src="js/api.js"></script>
 */

const API_BASE = "";   // vide = même origine ; mettre "http://localhost:5000" en dev séparé

/**
 * Récupère toutes les données journalières de trésorerie.
 * @returns {Promise<Array>}
 */
async function fetchTresorerie() {
  const res = await fetch(`${API_BASE}/api/tresorerie`);
  if (!res.ok) throw new Error(`/api/tresorerie — HTTP ${res.status}`);
  return res.json();
}

/**
 * Récupère les données mensuelles agrégées.
 * @returns {Promise<Array>}
 */
async function fetchTresorerieMonthly() {
  const res = await fetch(`${API_BASE}/api/tresorerie/monthly`);
  if (!res.ok) throw new Error(`/api/tresorerie/monthly — HTTP ${res.status}`);
  return res.json();
}

/**
 * Récupère les prédictions XGBoost historiques pour les recettes.
 * @returns {Promise<Array>}
 */
async function fetchPredictionsRecette() {
  const res = await fetch(`${API_BASE}/api/predictions/recette`);
  if (!res.ok) throw new Error(`/api/predictions/recette — HTTP ${res.status}`);
  return res.json();
}

/**
 * Récupère les prédictions XGBoost historiques pour les dépenses.
 * @returns {Promise<Array>}
 */
async function fetchPredictionsDepense() {
  const res = await fetch(`${API_BASE}/api/predictions/depense`);
  if (!res.ok) throw new Error(`/api/predictions/depense — HTTP ${res.status}`);
  return res.json();
}

/**
 * Récupère les prévisions futures (horizon 30 j).
 * @returns {Promise<Array>}
 */
async function fetchPredictionsFuture() {
  const res = await fetch(`${API_BASE}/api/predictions/future`);
  if (!res.ok) throw new Error(`/api/predictions/future — HTTP ${res.status}`);
  return res.json();
}

/**
 * Récupère les KPIs synthétiques (mois courant/précédent + volatilité).
 * @returns {Promise<Object>}
 */
async function fetchKPIs() {
  const res = await fetch(`${API_BASE}/api/kpis`);
  if (!res.ok) throw new Error(`/api/kpis — HTTP ${res.status}`);
  return res.json();
}

/**
 * Vérifie la santé du backend et la disponibilité des fichiers CSV.
 * @returns {Promise<Object>}
 */
async function fetchHealth() {
  const res = await fetch(`${API_BASE}/api/health`);
  return res.json();
}