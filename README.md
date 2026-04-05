# EdgeCampus AI — ENSAB
**Assistant IA génératif Edge pour campus intelligent**  
Module : Technologies émergentes & quantum | Encadrant : Pr. TOUIL

---

## Structure du projet

```
TEQ_MINIPROJET/
├── app.py               ← Serveur Flask (point d'entrée)
├── edge_engine.py       ← Routeur intelligent Edge
├── cloud_engine.py      ← Wrapper API Anthropic (Claude)
├── cache_manager.py     ← Cache local SQLite
├── sentiment.py         ← Analyse de sentiment (stress/frustration)
├── database.db          ← Base de données SQLite (créée automatiquement)
├── requirements.txt
├── templates/
│   └── index.html       ← Interface utilisateur (Flask Jinja2)
└── static/
    ├── css/
    │   └── main.css     ← Styles de l'application
    └── js/
        └── app.js       ← Logique frontend (appels /api/*)
```

---

## Installation

```bash
# 1. Créer et activer l'environnement virtuel
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Linux / macOS

# 2. Installer les dépendances
pip install -r requirements.txt

# 3. Configurer la clé API Anthropic
set ANTHROPIC_API_KEY=sk-ant-...    # Windows CMD
$env:ANTHROPIC_API_KEY="sk-ant-..." # Windows PowerShell
export ANTHROPIC_API_KEY=sk-ant-... # Linux / macOS

# 4. Lancer le serveur
python app.py
```

Ouvrir dans le navigateur : **http://127.0.0.1:5000**

---

## Architecture Edge-Cloud

```
Étudiant (navigateur)
        │  Question
        ▼
  ┌─────────────────────────────────────────┐
  │         Couche Edge (Flask local)       │
  │                                         │
  │  [Cache SQLite] ──HIT──────────────►   │
  │       │ MISS                   Réponse  │
  │       ▼                        locale   │
  │  [Analyse sentiment]                    │
  │       │                                 │
  │       ▼                                 │
  │  [Modèle local simulé]                  │
  │  score de confiance                     │
  │       │                                 │
  │       ▼                                 │
  │  [Routeur] ──confiance OK──────────►   │
  │       │ confiance insuffisante  Réponse │
  └───────┼─────────────────────────────────┘
          │
          ▼
  ┌───────────────┐
  │  Cloud distant │
  │  Claude API    │
  └───────────────┘
          │
          ▼
  Synchronisation périodique (cache)
```

## API REST

| Méthode | Route             | Description                        |
|---------|-------------------|------------------------------------|
| POST    | `/api/chat`       | Envoie un message à l'assistant    |
| POST    | `/api/planning`   | Génère un planning de révision     |
| GET     | `/api/cache/stats`| Statistiques du cache SQLite       |
| POST    | `/api/cache/clear`| Vide le cache local                |

### Exemple `/api/chat`

```json
// Request
{
  "message": "Explique le edge computing",
  "threshold": 60,
  "cloud_enabled": true,
  "cache_enabled": true
}

// Response
{
  "response": "...",
  "route": "Cloud API",
  "latency_ms": 843,
  "confidence": 92,
  "stressed": false,
  "cached": false,
  "log": ["[CACHE] MISS", "[LOCAL] ...", "[CLOUD] ..."]
}
```
