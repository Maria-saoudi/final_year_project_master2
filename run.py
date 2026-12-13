"""
run.py — Point d'entrée unique pour lancer le serveur Flask.
Lancez simplement : python run.py
"""
import sys
from pathlib import Path

# S'assure que le répertoire backend est dans le path Python
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from app import app

if __name__ == "__main__":
    print("=" * 52)
    print("  Flux Financiers — Serveur Flask")
    print("=" * 52)
    print("  URL  : http://localhost:5000")
    print("  API  : http://localhost:5000/api/health")
    print("  Mode : développement (debug=True)")
    print("=" * 52)
    app.run(debug=True, port=5000, host="0.0.0.0")