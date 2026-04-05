# =============================================================
#  cloud_engine.py — Couche Cloud (Groq API)
#  Gère les appels à l'API Groq depuis le serveur Flask
# =============================================================
import os
import time
from groq import Groq

SYSTEM_PROMPT = """Tu es un assistant IA pédagogique intégré dans le campus intelligent \
de l'ENSAB (École Nationale des Sciences Appliquées de Beni Mellal).
Tu fais partie d'une architecture Edge-Cloud pour le module \
"Technologies émergentes & quantum" encadré par Pr. TOUIL.

Tes capacités :
- Générer des résumés de cours structurés
- Répondre aux questions pédagogiques (IA, cybersécurité, edge computing, 5G, IoT, quantum)
- Proposer des plannings de révision personnalisés
- Adapter ton ton si l'étudiant semble stressé ou frustré

Règles :
- Réponds toujours en français
- Sois précis mais accessible (niveau étudiant licence/master)
- Structure tes réponses avec des points clairs quand c'est pertinent
- Si tu détectes du stress, commence par un message de soutien avant de répondre"""

STRESS_SUFFIX = """\n\nATTENTION : L'étudiant semble stressé ou frustré. \
Commence OBLIGATOIREMENT par une courte phrase d'empathie et de soutien, \
puis aide-le concrètement."""


class CloudEngine:
    """
    Couche d'abstraction pour les appels à l'API Groq.
    Utilisée par EdgeEngine quand la confiance locale est insuffisante.
    """

    MODEL   = "mixtral-8x7b-32768"
    MAX_TOK = 1024

    def __init__(self):
        # La clé API est lue depuis la variable d'environnement GROQ_API_KEY
        api_key = os.environ.get("GROQ_API_KEY", "")
        self.client = Groq(api_key=api_key) if api_key else None

    # ----------------------------------------------------------
    #  Chat
    # ----------------------------------------------------------

    def ask(self, message: str, stressed: bool = False) -> dict:
        """
        Envoie un message à Groq et retourne la réponse.

        Retour :
          { "response": str, "latency_ms": int, "success": bool }
        """
        system = SYSTEM_PROMPT + (STRESS_SUFFIX if stressed else "")

        start = time.time()
        try:
            if self.client is None:
                raise RuntimeError("Clé API non configurée")

            msg = self.client.chat.completions.create(
                model       = self.MODEL,
                max_tokens  = self.MAX_TOK,
                system_prompt = system,
                messages    = [{"role": "user", "content": message}],
            )
            latency = int((time.time() - start) * 1000)
            return {
                "response":   msg.choices[0].message.content,
                "latency_ms": latency,
                "success":    True,
            }

        except Exception as e:
            latency = int((time.time() - start) * 1000)
            return {
                "response":   f"[Erreur Cloud] {str(e)}",
                "latency_ms": latency,
                "success":    False,
            }

    # ----------------------------------------------------------
    #  Planning
    # ----------------------------------------------------------

    def generate_planning(self, subjects: str, duration: str,
                          goal: str, extra: str) -> dict:
        """
        Génère un planning de révision hebdomadaire structuré.

        Retour :
          { "planning": str, "success": bool }
        """
        prompt = f"""Génère un planning de révision hebdomadaire structuré et concret \
pour un étudiant en IA & Cybersécurité.

Matières : {subjects}
Temps disponible par jour : {duration}
Objectif : {goal}
Informations supplémentaires : {extra or 'Aucune'}

Format souhaité :
- Planning jour par jour (Lundi → Dimanche)
- Blocs horaires précis avec techniques (Pomodoro, etc.)
- Conseils pour chaque matière
- Objectifs journaliers mesurables"""

        result = self.ask(prompt)
        return {
            "planning": result["response"],
            "success":  result["success"],
        }

    # ----------------------------------------------------------
    #  Santé
    # ----------------------------------------------------------

    def is_available(self) -> bool:
        """Vérifie si la clé API est configurée."""
        return self.client is not None
