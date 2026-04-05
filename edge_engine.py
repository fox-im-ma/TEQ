# =============================================================
#  edge_engine.py — Routeur intelligent Edge
#  Orchestre : Cache → Sentiment → Local → Routeur → Cloud
# =============================================================

import time
import random


# Réponses locales de secours (mode dégradé / modèle local simulé)
LOCAL_RESPONSES = {
    "planning": (
        "Mode dégradé — Conseil Pomodoro : 25 min travail / 5 min pause. "
        "Commencez par les matières difficiles le matin. "
        "Activez le cloud pour un planning personnalisé."
    ),
    "stress": (
        "Je comprends que c'est difficile. Respirez profondément et organisez "
        "vos révisions par petites étapes. "
        "N'hésitez pas à demander de l'aide à vos camarades. "
        "(Mode dégradé — reconnectez-vous pour une aide complète)"
    ),
    "ml": (
        "Machine Learning (local) : algorithmes apprenant à partir de données. "
        "Types : supervisé (données étiquetées), non supervisé (clustering), "
        "par renforcement. Exemples : classification, régression, réseaux de neurones."
    ),
    "edge": (
        "Edge computing (local) : traitement des données près de la source. "
        "Avantages : faible latence, confidentialité, résilience. "
        "S'oppose au cloud centralisé. Utilisé en IoT, 5G, industrie 4.0."
    ),
    "cyber": (
        "Cybersécurité (local) : protection des systèmes et données. "
        "Concepts clés : CIA (Confidentialité, Intégrité, Disponibilité), "
        "chiffrement, authentification, pare-feu, détection d'intrusion."
    ),
    "resumer": (
        "Résumé non disponible en mode dégradé. "
        "Activez la connexion cloud pour générer un résumé structuré de votre cours."
    ),
    "default": (
        "Cloud indisponible — mode dégradé actif. "
        "Je peux répondre aux questions de base sur : ML, Edge Computing, "
        "Cybersécurité, Planning. Reconnectez-vous pour des réponses complètes."
    ),
}


class EdgeEngine:
    """
    Orchestre le flux complet d'une requête selon l'architecture Edge-Cloud :

        Étudiant
           │
           ▼
      [Cache SQLite] ──── HIT ──────────────────────► Réponse locale
           │ MISS
           ▼
      [Analyse sentiment]
           │
           ▼
      [Modèle local simulé] ──► score de confiance
           │
           ▼
      [Routeur] ──── confiance ≥ seuil ──────────────► Réponse locale
           │ confiance < seuil
           ▼
      [Cloud API] ──── disponible ──────────────────► Réponse Claude
           │ indisponible
           ▼
      [Mode dégradé] ──────────────────────────────► Réponse locale
    """

    def __init__(self, cache, sentiment, cloud):
        self.cache     = cache
        self.sentiment = sentiment
        self.cloud     = cloud

    # ----------------------------------------------------------
    #  Point d'entrée principal
    # ----------------------------------------------------------

    def process(self, message: str, threshold: int = 60,
                cloud_enabled: bool = True,
                cache_enabled: bool = True) -> dict:
        """
        Traite une requête et retourne :
          {
            response:   str,
            route:      str,        # "Cache local" | "Cloud API" | "Mode dégradé"
            latency_ms: int,
            confidence: int,        # 0–100
            stressed:   bool,
            cached:     bool,
            log:        list[str],  # trace du flux
          }
        """
        start  = time.time()
        log    = []
        cached = False

        # ── 1. Analyse de sentiment ─────────────────────────
        sentiment_result = self.sentiment.analyze(message)
        stressed         = sentiment_result["stressed"]
        if stressed:
            log.append(f"[SENTIMENT] Stress détecté (score={sentiment_result['score']}, "
                        f"intensité={sentiment_result['intensity']})")

        # ── 2. Vérification du cache ────────────────────────
        if cache_enabled:
            cached_data = self.cache.get(message)
            if cached_data:
                latency = int((time.time() - start) * 1000) + random.randint(5, 20)
                log.append("[CACHE] HIT — réponse servie depuis SQLite local")
                self.cache.log_request(message, "Cache local", latency, 99, stressed, True)
                return {
                    "response":   cached_data["response"],
                    "route":      "Cache local",
                    "latency_ms": latency,
                    "confidence": 99,
                    "stressed":   stressed,
                    "cached":     True,
                    "log":        log,
                }
            log.append("[CACHE] MISS — traitement requis")

        # ── 3. Modèle local simulé (score de confiance) ─────
        local_confidence = random.randint(45, 80)
        log.append(f"[LOCAL] Phi-2 simulé — score confiance: {local_confidence}%")

        # ── 4. Routeur intelligent ───────────────────────────
        log.append(f"[ROUTER] Seuil: {threshold}% / Confiance: {local_confidence}%")

        # ── 5. Décision de routage ───────────────────────────
        if not cloud_enabled:
            # Mode dégradé forcé
            response   = self._local_fallback(message)
            route      = "Mode dégradé"
            confidence = local_confidence
            log.append("[DÉGRADÉ] Cloud désactivé → réponse locale")

        elif local_confidence >= threshold:
            # Confiance locale suffisante → réponse locale
            response   = self._local_fallback(message)
            route      = "Mode dégradé"
            confidence = local_confidence
            log.append(f"[LOCAL] Confiance suffisante ({local_confidence}%) → réponse locale")

        else:
            # Confiance insuffisante → appel cloud
            log.append("[CLOUD] Envoi vers Claude API...")
            cloud_result = self.cloud.ask(message, stressed=stressed)

            if cloud_result["success"]:
                response   = cloud_result["response"]
                route      = "Cloud API"
                confidence = random.randint(86, 98)
                log.append(f"[CLOUD] Réponse reçue — confiance: {confidence}%")
            else:
                # Cloud indisponible → mode dégradé
                response   = self._local_fallback(message)
                route      = "Mode dégradé"
                confidence = local_confidence
                log.append("[DÉGRADÉ] Cloud inaccessible → réponse locale de secours")

        # ── 6. Mise en cache de la réponse ───────────────────
        if cache_enabled and route != "Cache local":
            self.cache.set(message, response, route, confidence)
            log.append(f"[CACHE] Réponse mise en cache (clé: {self.cache.make_key(message)[:8]}…)")

        latency = int((time.time() - start) * 1000)
        self.cache.log_request(message, route, latency, confidence, stressed, cached)

        return {
            "response":   response,
            "route":      route,
            "latency_ms": latency,
            "confidence": confidence,
            "stressed":   stressed,
            "cached":     False,
            "log":        log,
        }

    # ----------------------------------------------------------
    #  Réponses locales de secours
    # ----------------------------------------------------------

    @staticmethod
    def _local_fallback(message: str) -> str:
        """Sélectionne une réponse locale selon le sujet détecté."""
        lq = message.lower()

        if any(w in lq for w in ["planning", "révision", "réviser", "calendrier"]):
            return LOCAL_RESPONSES["planning"]
        if any(w in lq for w in ["stress", "stressé", "perdu", "angoiss", "paniq", "nul"]):
            return LOCAL_RESPONSES["stress"]
        if any(w in lq for w in ["machine learning", "ml ", " ml", "apprentissage automatique"]):
            return LOCAL_RESPONSES["ml"]
        if any(w in lq for w in ["edge", "computing", "fog", "iot"]):
            return LOCAL_RESPONSES["edge"]
        if any(w in lq for w in ["cyber", "sécurité", "chiffrement", "attaque", "intrusion"]):
            return LOCAL_RESPONSES["cyber"]
        if any(w in lq for w in ["résum", "résumé", "cours", "synthèse"]):
            return LOCAL_RESPONSES["resumer"]

        return LOCAL_RESPONSES["default"]
