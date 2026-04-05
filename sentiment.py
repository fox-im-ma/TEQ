# =============================================================
#  sentiment.py — Analyse de sentiment (détection stress/frustration)
#  Couche Edge — traitement local, pas d'appel réseau
# =============================================================

import re


class SentimentAnalyzer:
    """
    Analyse textuelle simple pour détecter le stress ou la frustration
    dans les messages des étudiants.

    Approche : lexique de mots-clés pondérés + règles heuristiques.
    Fonctionne entièrement en local (aucun appel API).
    """

    # Mots-clés avec poids (1 = faible signal, 2 = signal fort)
    STRESS_LEXICON = {
        # Stress explicite
        "stressé":       2, "stressée":    2, "stressed":    2,
        "angoissé":      2, "angoissée":   2, "paniqué":     2,
        "paniquée":      2, "désespéré":   2, "désespérée":  2,

        # Incompréhension
        "comprends rien": 2, "je comprends pas": 2,
        "je comprends rien": 2, "j'arrive pas": 2,
        "j'y arrive pas": 2, "je sèche":    2,
        "nul en":         1, "je suis nul": 2, "je suis nulle": 2,
        "perdu":          1, "perdue":      1, "bloqué":      1,
        "bloquée":        1, "coincé":      1,

        # Difficulté
        "trop dur":       2, "trop difficile": 2, "impossible": 1,
        "j'arrive pas":   2, "c'est trop":  1,

        # Appel à l'aide
        "aidez moi":      1, "au secours":  2, "help":        1,
        "je sais plus":   2, "je sais pas": 1,

        # Urgence / temps
        "demain":         1, "ce soir":     1, "urgent":      2,
        "plus le temps":  2,
    }

    # Amplificateurs (doublent le score)
    AMPLIFIERS = ["vraiment", "tellement", "complètement", "totalement",
                  "absolument", "carrément", "trop", "très"]

    def __init__(self, threshold: int = 2):
        """
        :param threshold: Score minimum pour considérer un message comme stressé.
        """
        self.threshold = threshold

    # ----------------------------------------------------------
    #  API publique
    # ----------------------------------------------------------

    def analyze(self, text: str) -> dict:
        """
        Analyse un texte et retourne un dictionnaire :
          {
            "stressed":   bool,
            "score":      int,
            "keywords":   list[str],   # mots déclencheurs trouvés
            "intensity":  str,         # "low" | "medium" | "high"
          }
        """
        normalized = self._normalize(text)
        score      = 0
        keywords   = []

        # Détection des mots-clés
        for kw, weight in self.STRESS_LEXICON.items():
            if kw in normalized:
                score    += weight
                keywords.append(kw)

        # Amplificateurs
        amplified = any(amp in normalized for amp in self.AMPLIFIERS)
        if amplified and score > 0:
            score = int(score * 1.5)

        # Ponctuation (points d'exclamation multiples)
        exclamations = text.count("!")
        if exclamations >= 2:
            score += 1

        stressed  = score >= self.threshold
        intensity = self._intensity(score)

        return {
            "stressed":  stressed,
            "score":     score,
            "keywords":  keywords,
            "intensity": intensity,
        }

    def is_stressed(self, text: str) -> bool:
        """Raccourci : retourne True si le message indique du stress."""
        return self.analyze(text)["stressed"]

    # ----------------------------------------------------------
    #  Utilitaires privés
    # ----------------------------------------------------------

    @staticmethod
    def _normalize(text: str) -> str:
        """Met en minuscules et supprime les accents doublés."""
        return text.lower().strip()

    @staticmethod
    def _intensity(score: int) -> str:
        if score == 0:
            return "none"
        if score <= 2:
            return "low"
        if score <= 4:
            return "medium"
        return "high"
