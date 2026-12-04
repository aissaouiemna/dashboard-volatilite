# Dashboard de volatilité d'un titre

Test technique – Sanso Longchamp AM

Cette application web aide un gérant de portefeuille à répondre vite à une question :
**le niveau de volatilité d'un titre est-il normal, ou particulier par rapport à son historique ?**

Deux actions sont disponibles dans un menu déroulant : **SMA Solar Technology** et **Siemens Energy**.
Quand on change d'action, tous les chiffres et tous les graphiques se mettent à jour.

---

## 1. Lancer l'application (pas à pas)

### Ce qu'il faut avoir
- **Python 3.10 ou plus récent** (téléchargeable sur python.org ; sous Windows, cocher « Add Python to PATH » à l'installation).
- **Une connexion Internet** (les prix sont téléchargés depuis Yahoo Finance).

### Les commandes
Ouvrir un terminal (Windows : « Invite de commandes » ou PowerShell ; Mac : « Terminal »), puis :

```bash
# 1. Aller dans le dossier du projet (adapter le chemin)
cd chemin/vers/dashboard-volatilite

# 2. Créer un environnement isolé (recommandé, à faire une seule fois)
python -m venv .venv

# 3. L'activer
#    Windows :
.venv\Scripts\activate
#    Mac / Linux :
source .venv/bin/activate

# 4. Installer les bibliothèques (à faire une seule fois)
pip install -r requirements.txt

# 5. Lancer l'application
streamlit run app.py
```

Le navigateur s'ouvre tout seul sur **http://localhost:8501**. Sinon, copier cette adresse dans le navigateur.
Pour arrêter l'application : `Ctrl + C` dans le terminal.

### Utilisation
Dans le **menu de gauche** :
- **Action** : choisir SMA Solar Technology ou Siemens Energy.
- **Période d'analyse** : 1, 2, 3 ou 5 ans d'historique.
- **Fenêtre de calcul** : nombre de jours utilisés pour mesurer la volatilité (30 par défaut).
- **EWMA** : affiche en plus une volatilité qui réagit plus vite aux événements récents.
- **Clé API Google AI Studio** (gratuite, optionnelle) : active le mode IA de l'assistant (voir ci-dessous).

### L'assistant (chatbot)
En bas de page, un assistant répond aux questions. Il a deux modes :

| Mode | Quand ? | Ce qu'il fait |
|---|---|---|
| **Simple** (par défaut) | Toujours disponible, gratuit, sans clé | Explique les notions (volatilité, EWMA, percentile, régime...) et donne des **insights calculés** : régime, tendance sur un mois, signal EWMA, pic de la période, performance du cours. |
| **IA** | Si une clé API Google AI Studio est fournie (gratuite) | Répond aux questions libres en s'appuyant **uniquement sur les chiffres du dashboard**, sans inventer de données ni donner de conseil d'achat ou de vente. |

Pour activer le mode IA :
1. Créer une clé gratuite sur **https://aistudio.google.com/apikey** (compte Google, sans carte bancaire). Elle commence par `AQ.` (ou `AIza` pour les clés plus anciennes).
2. Puis, au choix :
   - coller la clé dans le champ du menu de gauche ;
   - ou créer un fichier `.streamlit/secrets.toml` contenant `GEMINI_API_KEY = "votre-clé"` (ce fichier est exclu de Git) ;
   - ou définir la variable d'environnement `GEMINI_API_KEY`.

Si l'IA ne répond pas (clé invalide, pas de connexion), l'assistant repasse automatiquement en mode simple.

### En cas de problème
| Message ou symptôme | Solution |
|---|---|
| `python` n'est pas reconnu | Essayer `python3` ; sinon réinstaller Python en cochant « Add to PATH » |
| « Aucune donnée reçue » | Vérifier la connexion Internet, puis recharger la page (touche `R`) |
| Erreur à l'installation de `streamlit` | Mettre pip à jour : `python -m pip install --upgrade pip`, puis relancer l'étape 4 |

---

## 2. Que montre le dashboard ?

1. **Une phrase de lecture** en français simple (ex. « plus agitée que d'habitude »).
2. **Quatre chiffres clés** : volatilité actuelle, médiane de la période, percentile actuel, régime (Basse / Normale / Élevée).
3. **Le cours de l'action** sur la période choisie.
4. **La volatilité dans le temps**, avec la zone « habituelle » en gris, la médiane en pointillés et la situation d'aujourd'hui en rouge.
5. **Un histogramme** pour voir où se situe la volatilité d'aujourd'hui par rapport à tous les jours passés.
6. **Un assistant** qui explique les notions et commente la situation du titre.

Ces éléments répondent aux deux besoins de l'énoncé : comprendre **comment la volatilité a évolué** (graphique 4) et savoir **si la situation actuelle est particulière** (percentile, régime, histogramme).

---

## 3. Les fichiers

```
dashboard-volatilite/
├── app.py                  # L'application : ce qu'on voit à l'écran
├── volatility.py           # Les calculs (rendements, volatilité, percentile...)
├── data.py                 # Le téléchargement des prix + la liste des actions
├── chatbot.py              # L'assistant : fiches de notions, insights, mode IA
├── tests/
│   ├── test_volatility.py  # Les tests qui vérifient que les formules sont justes
│   └── test_chatbot.py     # Les tests de l'assistant (mode simple)
├── requirements.txt        # La liste des bibliothèques à installer
└── README.md               # Ce fichier
```

| Fichier | Rôle | À retenir |
|---|---|---|
| `app.py` | Construit la page : menu, cartes de chiffres, graphiques. | Il est lu de haut en bas à chaque changement de réglage. Il appelle les deux autres fichiers. |
| `volatility.py` | Toutes les formules. Ne contient **aucun** affichage ni téléchargement. | Fonctions courtes, chacune testable séparément. |
| `data.py` | Contient le dictionnaire `ACTIONS` (nom → symbole) et la fonction `charger_prix`. | Pour ajouter une action, il suffit d'ajouter une ligne dans `ACTIONS`. |
| `chatbot.py` | Les deux modes de l'assistant : règles (fiches + insights) et IA. | Le mode simple ne dépend d'aucun service externe. Pour ajouter une notion, il suffit d'ajouter une fiche dans `NOTIONS`. |
| `tests/` | 14 tests avec des résultats connus d'avance. | Lancer avec `python -m pytest -v`. |
| `requirements.txt` | Bibliothèques nécessaires. | Utilisé par `pip install -r`. |

**Pourquoi séparer en plusieurs fichiers ?** Chaque fichier a un seul rôle : afficher, calculer, récupérer les données, ou répondre aux questions. Si Yahoo Finance est remplacé par une autre source, seul `data.py` change. Si une formule change, seul `volatility.py` change.

---

## 4. Les choix techniques, et pourquoi

| Choix | Pourquoi | Alternative écartée |
|---|---|---|
| **Python** | Langage standard de l'analyse de données et de la finance quantitative ; très lisible. | Excel/VBA (peu reproductible), R (moins courant pour une application web). |
| **pandas + numpy** | Les séries de prix (une valeur par jour) se manipulent en une ligne : rendements, fenêtres glissantes, quantiles. | Boucles Python « à la main » (plus longues et plus risquées). |
| **yfinance (Yahoo Finance)** | Gratuit, sans clé API ni inscription, donc l'équipe peut lancer l'application tout de suite. | Bloomberg ou Refinitiv : données de meilleure qualité, mais payants et non disponibles ici. |
| **Streamlit** | Permet de créer un dashboard **uniquement en Python**, sans HTML ni JavaScript. Un menu = une ligne de code. Se lance avec une commande. | Dash (plus de code), React (nécessite une API et un projet front-end séparé : trop lourd pour ce besoin). |
| **Plotly** | Graphiques interactifs (survol pour voir les valeurs, zoom) : utile pour explorer une série temporelle. | Matplotlib (images fixes). |
| **pytest** | Vérifie que les formules donnent bien les résultats attendus. | Tester « à l'œil » seulement. |
| **Assistant hybride (règles + Gemini de Google)** | Le mode simple marche partout sans clé ; le mode IA comprend les questions libres, avec le modèle Gemini (offre gratuite de Google AI Studio). L'IA reçoit les chiffres du dashboard et a pour consigne de ne rien inventer. | IA seule (inutilisable sans clé), règles seules (ne comprend pas les questions libres). |

**Principe général : la simplicité.** Le besoin est volontairement peu détaillé, donc j'ai privilégié un code court et lisible, qu'un gérant ou un développeur peut relire et modifier rapidement.

---

## 5. Les choix d'analyse, et pourquoi

| Choix | Justification |
|---|---|
| **Données : Yahoo Finance, cours de clôture ajustés** | Ajustés des dividendes et divisions d'actions, pour que les rendements soient corrects. |
| **Période : 3 ans par défaut** (modifiable de 1 à 5 ans) | Assez long pour contenir des périodes calmes **et** agitées, donc pour juger si le présent est « particulier ». Plus long, on mélange des contextes trop différents. |
| **Rendements logarithmiques** | Standard en finance ; s'additionnent dans le temps. |
| **Fenêtre de 30 jours** (modifiable de 10 à 90) | Environ un mois de bourse : bon compromis entre réactivité et stabilité. Plus court = courbe bruitée ; plus long = réagit trop lentement. |
| **Annualisation × √252** | Exprime la volatilité en % par an, comparable aux chiffres des professionnels. |
| **Percentile et régime (Basse / Normale / Élevée)** | Répond directement à « la situation actuelle paraît-elle particulière ? » sans avoir à interpréter un chiffre brut. |
| **EWMA en option** | Indicateur complémentaire utilisé en gestion des risques : donne plus de poids aux jours récents, donc réagit plus vite à un choc. |

### Limites à connaître
- La volatilité **décrit le passé** ; elle ne prédit ni une hausse ni une baisse.
- Le résultat dépend de la **fenêtre** et de la **période** choisies.
- Elle traite de la même façon une hausse brutale et une baisse brutale.
- Les données Yahoo Finance sont un service gratuit non officiel : correct pour un test, mais en production on utiliserait une source professionnelle.
- Le seuil Basse/Élevée (25 % / 75 %) est une convention simple, pas une règle absolue.

### Pistes d'amélioration
Donner à l'assistant l'accès aux séries complètes (pas seulement au résumé), comparer deux actions sur un même graphique, ajouter la baisse maximale (drawdown) et la VaR, ajouter l'estimateur de Parkinson (utilise les plus hauts et plus bas du jour), ou un modèle GARCH pour prévoir la volatilité.

---

## 6. Vérifications effectuées

Lancer les tests :
```bash
python -m pytest -v
```
Ils vérifient notamment que :
- un prix constant donne une volatilité de 0 ;
- des rendements d'écart-type 1 % par jour donnent bien 15,87 % par an (1 % × √252) ;
- le rendement log de 100 → 102 vaut ln(1,02) ;
- l'EWMA réagit plus vite qu'une fenêtre classique après un choc ;
- le percentile et le régime sont corrects ;
- une période récente très agitée est bien détectée comme « Élevée » ;
- l'assistant reconnaît les notions (même sans accents ni majuscules), donne les insights quand on l'interroge sur la situation, et repère une volatilité en hausse.

---

## 7. Utilisation de l'IA

### Méthode
Un assistant IA de programmation a écrit une grande partie du code. Mon rôle a été de :
- **cadrer** : choix d'analyse (fenêtre, période, percentile, régime), découpage en fichiers, fonctionnement de l'assistant ;
- **relire** chaque fichier et comprendre chaque formule avant de la garder ;
- **vérifier** : tests à résultat connu, puis essais réels dans le navigateur, avec les vraies données et une vraie clé API ;
- **corriger** quand le résultat ne tenait pas face au réel.

### Limites rencontrées, et ce que j'en ai fait

| Problème | Comment je l'ai repéré | Correction |
|---|---|---|
| Le code n'acceptait que les clés Google au format `AIza...`, alors que les clés récentes commencent par `AQ.` | Essai avec ma propre clé : refusée par l'application | Validation élargie aux deux formats, et test ajouté |
| Quand Google coupait une réponse en cours de route, un bout de phrase restait affiché au-dessus de la réponse de secours | Essai dans le navigateur (les tests automatiques ne le voyaient pas) | Zone de réponse effacée en cas de coupure, puis nouvel essai |
| Le service gratuit renvoie parfois « serveur surchargé » (erreur 503) | Erreur observée lors des essais | Jusqu'à 3 nouvelles tentatives automatiques, puis repli sur le mode simple |
| Le modèle le plus puissant (`gemini-3.8-flash`) n'est gratuit que jusqu'au 31/12/2026 | Vérification sur la page de tarifs de Google, pas sur la proposition de l'IA | Choix de `gemini-3.5-flash-lite`, gratuit sans limite de date |
| Une formule peut « tourner » tout en étant fausse | Principe de prudence | Tests sur des cas calculables à la main : prix constant → volatilité 0 ; 1 %/jour → 15,87 %/an |

### Ce que je retiens
- Le code généré **marche souvent du premier coup sur le cas simple** ; les erreurs apparaissent sur les cas réels (formats qui changent, service qui coupe, quotas). Il faut donc tester en conditions réelles, pas seulement relire.
- L'IA propose avec assurance des informations qui peuvent être **périmées** (formats, modèles, tarifs) : je les vérifie à la source.
- Un **secret** (clé API) ne doit jamais être dans le code : il est dans `.streamlit/secrets.toml`, exclu de Git.

### Limites de l'IA dans le dashboard lui-même
- L'assistant ne reçoit **que les chiffres affichés** et a pour consigne de ne rien inventer et de ne pas conseiller d'achat ou de vente ; il peut malgré tout mal formuler une explication.
- Il dépend d'un service externe (quota, pannes) : c'est pourquoi le mode simple, sans IA, reste toujours disponible.
- Avec l'offre gratuite, Google peut utiliser les échanges pour améliorer ses produits : acceptable ici (données de marché publiques), à proscrire avec des données de portefeuille confidentielles.

*Avertissement : outil d'analyse, ne constitue pas un conseil en investissement.*
