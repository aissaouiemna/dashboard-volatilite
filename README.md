# Dashboard de volatilité d'un titre

*Test technique – Sanso Longchamp AM*

Un dashboard web qui aide un gérant à répondre à une question :
**la volatilité d'un titre est-elle normale, ou inhabituelle par rapport à son historique ?**

Titres disponibles : **SMA Solar Technology** (S92.DE) et **Siemens Energy** (ENR.DE).

---

## Lancer l'application

Prérequis : Python 3.10+ et une connexion Internet.

```bash
python -m venv .venv
.venv\Scripts\activate          # Mac / Linux : source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py            # s'ouvre sur http://localhost:8501
```

Tests : `python -m pytest -v` (14 tests).

---

## Ce que montre le dashboard

| Élément | Rôle |
|---|---|
| Phrase de lecture + 4 chiffres clés | Volatilité actuelle, médiane, percentile, régime (Basse / Normale / Élevée) |
| Cours de l'action | Contexte de prix sur la période |
| Volatilité dans le temps | **Comment elle a évolué** : zone habituelle en gris, médiane, point rouge = aujourd'hui |
| Histogramme | **Si la situation actuelle est particulière** : où se place aujourd'hui parmi tous les jours passés |
| Assistant | Explique les notions et commente la situation du titre |

Réglages (menu de gauche) : titre, période (1 à 5 ans), fenêtre de calcul (10 à 90 jours), EWMA en option.

---

## Choix d'analyse

| Choix | Pourquoi |
|---|---|
| Cours de clôture **ajustés** (Yahoo Finance) | Corrigés des dividendes et divisions : rendements justes |
| Période **3 ans** par défaut | Contient des phases calmes et agitées, sans mélanger des contextes trop anciens |
| Rendements **logarithmiques** | Standard en finance, additifs dans le temps |
| Fenêtre **30 jours** | ≈ 1 mois de bourse : compromis entre réactivité et stabilité |
| Annualisation **× √252** | Volatilité en % par an, comparable aux usages de marché |
| **Percentile** et **régime** (seuils 25 % / 75 %) | Répondent directement à « est-ce inhabituel ? » |
| **EWMA** (λ = 0,94, RiskMetrics) | Donne plus de poids aux jours récents : réagit plus vite à un choc |

**Limites :** la volatilité décrit le passé, ne donne pas la direction du prix, et dépend de la fenêtre et de la période choisies. Yahoo Finance convient pour un test ; en production, on utiliserait une source professionnelle.

---

## Organisation du code

| Fichier | Rôle |
|---|---|
| `data.py` | Liste des titres et téléchargement des prix |
| `volatility.py` | Toutes les formules (sans affichage, donc testables) |
| `app.py` | Interface Streamlit et graphiques Plotly |
| `chatbot.py` | Assistant : fiches de notions, insights, mode IA |
| `tests/` | 14 tests sur des cas au résultat connu (ex. 1 %/jour → 15,87 %/an) |

Un fichier = un rôle : changer de source de données ne touche que `data.py`, changer une formule ne touche que `volatility.py`.

**Technologies :** Python, pandas, numpy, yfinance, Streamlit, Plotly, pytest, Gemini (Google).

---

## L'assistant

| Mode | Fonctionnement |
|---|---|
| **Simple** (par défaut, sans clé) | Explique les notions et donne des insights calculés : régime, tendance sur un mois, signal EWMA, pic de la période |
| **IA** (clé Google gratuite) | Répond aux questions libres en s'appuyant uniquement sur les chiffres du dashboard, sans conseil d'achat ou de vente |

Activer le mode IA : créer une clé gratuite sur [aistudio.google.com/apikey](https://aistudio.google.com/apikey), puis la coller dans le menu de gauche ou dans `.streamlit/secrets.toml` :

```toml
GEMINI_API_KEY = "votre-clé"
```

En cas d'erreur (clé invalide, service indisponible), l'assistant repasse automatiquement en mode simple.

---

## Utilisation de l'IA

Un assistant IA de programmation a écrit une grande partie du code. Mon rôle a été de :
- **cadrer** : choix d'analyse, découpage en fichiers, fonctionnement de l'assistant ;
- **relire** chaque fichier et comprendre chaque formule avant de la garder ;
- **vérifier** : tests à résultat connu, puis essais réels avec les vraies données et une vraie clé API ;
- **corriger** quand le résultat ne tenait pas face au réel.

Limites de l'IA dans le dashboard :
- l'assistant ne reçoit que les chiffres affichés et a pour consigne de ne rien inventer ; il peut malgré tout mal formuler une explication ;
- il dépend d'un service externe (quota, pannes) : le mode simple reste donc toujours disponible.

---

*Outil d'analyse, ne constitue pas un conseil en investissement.*
