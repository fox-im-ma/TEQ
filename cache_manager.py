# =============================================================
#  cache_manager.py — Cache local SQLite
#  Simule la couche Cache SQLite de l'architecture Edge
# =============================================================

import sqlite3
import hashlib
import time
from datetime import datetime


class CacheManager:
    """
    Gestion du cache local SQLite.
    Stocke les paires (question_hash → réponse) pour éviter
    les appels répétés au cloud ou au modèle local.
    """

    def __init__(self, db_path: str = "database.db"):
        self.db_path = db_path
        self.init_db()

    # ----------------------------------------------------------
    #  Initialisation
    # ----------------------------------------------------------

    def init_db(self):
        """Crée les tables si elles n'existent pas."""
        with self._conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cache (
                    key         TEXT PRIMARY KEY,
                    response    TEXT NOT NULL,
                    route       TEXT,
                    confidence  INTEGER,
                    created_at  TEXT,
                    hits        INTEGER DEFAULT 0
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS request_log (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    question    TEXT,
                    route       TEXT,
                    latency_ms  INTEGER,
                    confidence  INTEGER,
                    stressed    INTEGER,
                    cached      INTEGER,
                    created_at  TEXT
                )
            """)
            conn.commit()

    # ----------------------------------------------------------
    #  Connexion
    # ----------------------------------------------------------

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    # ----------------------------------------------------------
    #  Clé de cache
    # ----------------------------------------------------------

    @staticmethod
    def make_key(text: str) -> str:
        """Génère un hash SHA-256 tronqué depuis le texte normalisé."""
        normalized = " ".join(text.lower().split())[:200]
        return hashlib.sha256(normalized.encode()).hexdigest()[:32]

    # ----------------------------------------------------------
    #  Lecture / Écriture
    # ----------------------------------------------------------

    def get(self, text: str):
        """Retourne (response, route, confidence) si cache hit, sinon None."""
        key = self.make_key(text)
        with self._conn() as conn:
            row = conn.execute(
                "SELECT response, route, confidence FROM cache WHERE key = ?",
                (key,)
            ).fetchone()
            if row:
                # Incrémente le compteur de hits
                conn.execute(
                    "UPDATE cache SET hits = hits + 1 WHERE key = ?", (key,)
                )
                conn.commit()
                return {"response": row[0], "route": row[1], "confidence": row[2]}
        return None

    def set(self, text: str, response: str, route: str = "Cache local", confidence: int = 99):
        """Sauvegarde une réponse dans le cache."""
        key = self.make_key(text)
        now = datetime.utcnow().isoformat()
        with self._conn() as conn:
            conn.execute("""
                INSERT OR REPLACE INTO cache (key, response, route, confidence, created_at, hits)
                VALUES (?, ?, ?, ?, ?, 0)
            """, (key, response, route, confidence, now))
            conn.commit()

    # ----------------------------------------------------------
    #  Logging
    # ----------------------------------------------------------

    def log_request(self, question: str, route: str, latency_ms: int,
                    confidence: int, stressed: bool, cached: bool):
        """Enregistre chaque requête dans le journal."""
        now = datetime.utcnow().isoformat()
        with self._conn() as conn:
            conn.execute("""
                INSERT INTO request_log
                  (question, route, latency_ms, confidence, stressed, cached, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (question, route, latency_ms, confidence,
                  int(stressed), int(cached), now))
            conn.commit()

    # ----------------------------------------------------------
    #  Statistiques
    # ----------------------------------------------------------

    def get_stats(self) -> dict:
        """Retourne les statistiques globales du cache."""
        with self._conn() as conn:
            total_cache = conn.execute(
                "SELECT COUNT(*) FROM cache"
            ).fetchone()[0]

            total_requests = conn.execute(
                "SELECT COUNT(*) FROM request_log"
            ).fetchone()[0]

            cache_hits = conn.execute(
                "SELECT COUNT(*) FROM request_log WHERE cached = 1"
            ).fetchone()[0]

            avg_latency = conn.execute(
                "SELECT AVG(latency_ms) FROM request_log"
            ).fetchone()[0]

            cloud_calls = conn.execute(
                "SELECT COUNT(*) FROM request_log WHERE route = 'Cloud API'"
            ).fetchone()[0]

        return {
            "total_cache_entries": total_cache,
            "total_requests":      total_requests,
            "cache_hits":          cache_hits,
            "cache_rate":          round(cache_hits / total_requests * 100, 1) if total_requests else 0,
            "avg_latency_ms":      round(avg_latency, 1) if avg_latency else 0,
            "cloud_calls":         cloud_calls,
        }

    # ----------------------------------------------------------
    #  Maintenance
    # ----------------------------------------------------------

    def clear(self):
        """Supprime toutes les entrées du cache."""
        with self._conn() as conn:
            conn.execute("DELETE FROM cache")
            conn.commit()

    def count(self) -> int:
        """Nombre d'entrées dans le cache."""
        with self._conn() as conn:
            return conn.execute("SELECT COUNT(*) FROM cache").fetchone()[0]
