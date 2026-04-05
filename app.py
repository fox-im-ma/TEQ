# =============================================================
#  app.py — Serveur Flask principal — EdgeCampus AI
#  ENSAB · Module TEQ · Pr. TOUIL
# =============================================================

from flask import Flask, render_template, request, jsonify
from flask_cors import CORS

from cache_manager import CacheManager
from edge_engine   import EdgeEngine
from cloud_engine  import CloudEngine
from sentiment     import SentimentAnalyzer

app = Flask(__name__)
CORS(app)

# --- Initialisation des modules --------------------------------
cache     = CacheManager("database.db")
sentiment = SentimentAnalyzer()
cloud     = CloudEngine()
edge      = EdgeEngine(cache, sentiment, cloud)


# ==============================================================
#  ROUTES HTML
# ==============================================================

@app.route("/")
def index():
    """Page principale de l'application."""
    return render_template("index.html")


# ==============================================================
#  API REST — Chat
# ==============================================================

@app.route("/api/chat", methods=["POST"])
def chat():
    """
    Point d'entrée principal de l'assistant IA Edge.

    Body JSON :
      { "message": str, "threshold": int,
        "cloud_enabled": bool, "cache_enabled": bool }

    Retour :
      { "response": str, "route": str, "latency": int,
        "confidence": int, "stressed": bool, "cached": bool }
    """
    data = request.get_json(force=True)

    message       = data.get("message", "").strip()
    threshold     = int(data.get("threshold", 60))
    cloud_enabled = bool(data.get("cloud_enabled", True))
    cache_enabled = bool(data.get("cache_enabled", True))

    if not message:
        return jsonify({"error": "Message vide"}), 400

    result = edge.process(
        message       = message,
        threshold     = threshold,
        cloud_enabled = cloud_enabled,
        cache_enabled = cache_enabled,
    )
    return jsonify(result)


# ==============================================================
#  API REST — Planning
# ==============================================================

@app.route("/api/planning", methods=["POST"])
def planning():
    """
    Génère un planning de révision personnalisé via Claude API.

    Body JSON :
      { "subjects": str, "duration": str, "goal": str, "extra": str }
    """
    data     = request.get_json(force=True)
    subjects = data.get("subjects", "Matières générales")
    duration = data.get("duration", "4 heures")
    goal     = data.get("goal", "Préparation examen")
    extra    = data.get("extra", "")

    result = cloud.generate_planning(subjects, duration, goal, extra)
    return jsonify(result)


# ==============================================================
#  API REST — Cache
# ==============================================================

@app.route("/api/cache/stats", methods=["GET"])
def cache_stats():
    """Retourne les statistiques du cache SQLite local."""
    return jsonify(cache.get_stats())


@app.route("/api/cache/clear", methods=["POST"])
def cache_clear():
    """Vide le cache local."""
    cache.clear()
    return jsonify({"status": "cleared"})


# ==============================================================
#  LANCEMENT
# ==============================================================

if __name__ == "__main__":
    cache.init_db()
    print("=" * 55)
    print("  EdgeCampus AI — ENSAB")
    print("  http://127.0.0.1:5000")
    print("=" * 55)
    app.run(debug=True, host="0.0.0.0", port=5000)
