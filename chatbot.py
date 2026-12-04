"""
chatbot.py : l'ASSISTANT du dashboard.

Deux modes :
1) Mode "règles" (toujours disponible, gratuit, sans Internet supplémentaire) :
   - explique les notions (volatilité, EWMA, percentile...) à partir de fiches écrites à l'avance ;
   - donne des "insights" calculés automatiquement sur les données affichées.
2) Mode "IA" (si une clé API Google AI Studio est fournie, gratuite) :
   - répond librement aux questions, en s'appuyant sur les chiffres du dashboard.

Si l'IA est indisponible (pas de clé, erreur réseau...), on retombe sur le mode règles.
"""

import unicodedata

import pandas as pd

from volatility import rendements_log, volatilite_ewma, volatilite_glissante

# Modèle Gemini de Google, disponible dans l'offre gratuite de l'API.
MODELE_IA = "gemini-3.5-flash-lite"

# ---------------------------------------------------------------------------
# 1. Fiches de notions (mode règles)
# ---------------------------------------------------------------------------
# Chaque fiche : (mots-clés à chercher dans la question, explication).
# L'ordre compte : les notions précises passent avant la notion générale "volatilité".
NOTIONS = [
    (["ewma", "riskmetrics", "exponentiel", "lambda"],
     "**EWMA** (moyenne mobile à pondération exponentielle) : une volatilité qui donne "
     "plus de poids aux jours récents. Chaque jour pèse 6 % de moins que le suivant "
     "(λ = 0,94, méthode RiskMetrics de J.P. Morgan). Elle réagit donc plus vite à un choc "
     "que la volatilité glissante, et ne « chute » pas brutalement quand un événement sort "
     "de la fenêtre."),
    (["percentile", "centile"],
     "**Percentile** : part des jours de la période où la volatilité était plus basse "
     "qu'aujourd'hui. 90 % signifie « aujourd'hui est plus agité que 90 % des jours observés ». "
     "C'est ce qui permet de dire si la situation actuelle est inhabituelle."),
    (["regime", "basse", "elevee"],
     "**Régime** : traduction du percentile en un mot. *Basse* si le percentile est sous 25 %, "
     "*Élevée* s'il est au-dessus de 75 %, *Normale* entre les deux. Ces seuils sont une "
     "convention simple, pas une règle absolue."),
    (["annualis", "252", "racine"],
     "**Annualisation** : on mesure l'écart-type des rendements *journaliers*, puis on le "
     "multiplie par √252 (252 jours de bourse par an) pour l'exprimer *par an*. Cela rend le "
     "chiffre comparable à ceux utilisés par les professionnels."),
    (["rendement", "logarithm", " log"],
     "**Rendement logarithmique** : ln(prix du jour / prix de la veille). Exemple : 100 → 102 "
     "donne ln(1,02) ≈ +1,98 %. On l'utilise car les rendements log s'additionnent dans le temps."),
    (["median"],
     "**Médiane** : la valeur du milieu. La moitié des jours ont eu une volatilité plus basse, "
     "l'autre moitié plus haute. Elle sert de niveau « habituel » et, contrairement à la "
     "moyenne, n'est pas tirée vers le haut par quelques jours de crise."),
    (["fenetre", "30 jours", "glissant"],
     "**Fenêtre de calcul** : nombre de jours utilisés pour mesurer la volatilité. 30 jours ≈ "
     "1 mois de bourse. Plus court : courbe réactive mais bruitée. Plus long : courbe lisse "
     "mais lente à réagir."),
    (["zone", "habituel", "quartile", "gris"],
     "**Zone habituelle** (bande grise) : l'intervalle entre le 25e et le 75e percentile de la "
     "volatilité sur la période. La moitié des jours se situent dans cette zone."),
    (["histogramme", "distribution"],
     "**Histogramme** : il montre combien de jours ont eu chaque niveau de volatilité. La ligne "
     "rouge place aujourd'hui dans cette distribution : plus elle est à droite, plus la "
     "situation est inhabituellement agitée."),
    (["volatil", "risque", "ecart-type", "ecart type"],
     "**Volatilité** : mesure de l'ampleur des variations du prix, qu'elles soient à la hausse "
     "ou à la baisse. C'est l'écart-type des rendements journaliers, exprimé en % par an. "
     "30 % par an signifie, en gros, que le titre bouge d'environ 30 % / √252 ≈ 1,9 % par jour "
     "en moyenne. Elle décrit le passé et ne prédit pas la direction du prix."),
]

MOTS_INSIGHTS = ["insight", "analyse", "resume", "situation", "normal", "particulier",
                 "inhabituel", "penser", "conclusion", "interpret", "aujourd", "maintenant",
                 "actuel", "tendance"]

AIDE = (
    "Je peux :\n"
    "- **expliquer une notion** : volatilité, EWMA, percentile, régime, annualisation, "
    "rendement log, médiane, fenêtre, zone habituelle, histogramme ;\n"
    "- **donner des insights** sur le titre affiché (demandez par exemple « quelle est la "
    "situation actuelle ? »)."
)


def _normaliser(texte: str) -> str:
    """Minuscules et sans accents, pour comparer « Élevée » et « elevee »."""
    sans_accents = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return sans_accents.lower()


# ---------------------------------------------------------------------------
# 2. Insights calculés automatiquement
# ---------------------------------------------------------------------------
def insights(prix: pd.Series, fenetre: int, chiffres: dict) -> list[str]:
    """
    Observations chiffrées sur le titre, en phrases courtes.
    `chiffres` est le dictionnaire renvoyé par volatility.resume().
    """
    rendements = rendements_log(prix)
    vol = volatilite_glissante(rendements, fenetre).dropna()
    ewma = volatilite_ewma(rendements)
    actuelle = chiffres["actuelle"]
    messages = []

    # Situation par rapport à l'historique
    messages.append(
        f"Régime **{chiffres['regime']}** : la volatilité actuelle ({actuelle:.1%}) dépasse "
        f"{chiffres['percentile']:.0%} des jours de la période (médiane {chiffres['mediane']:.1%})."
    )

    # Tendance sur environ un mois
    if len(vol) > 21:
        il_y_a_un_mois = float(vol.iloc[-22])
        variation = actuelle / il_y_a_un_mois - 1 if il_y_a_un_mois > 0 else 0.0
        if abs(variation) >= 0.10:
            sens = "en hausse" if variation > 0 else "en baisse"
            messages.append(
                f"Tendance : volatilité **{sens}** de {abs(variation):.0%} sur un mois "
                f"({il_y_a_un_mois:.1%} → {actuelle:.1%})."
            )
        else:
            messages.append("Tendance : volatilité **stable** sur un mois (variation < 10 %).")

    # EWMA vs glissante : les tout derniers jours sont-ils plus agités ?
    ewma_actuelle = float(ewma.iloc[-1])
    if actuelle > 0:
        ecart = ewma_actuelle / actuelle - 1
        if ecart >= 0.15:
            messages.append(
                f"Signal récent : l'EWMA ({ewma_actuelle:.1%}) est nettement au-dessus de la "
                f"volatilité {fenetre} j : **les tout derniers jours sont plus agités**, "
                "la volatilité glissante pourrait encore monter."
            )
        elif ecart <= -0.15:
            messages.append(
                f"Signal récent : l'EWMA ({ewma_actuelle:.1%}) est nettement sous la volatilité "
                f"{fenetre} j : **le marché se calme** sur les derniers jours."
            )

    # Pic de la période
    date_pic = vol.idxmax()
    date_txt = date_pic.strftime("%d/%m/%Y") if hasattr(date_pic, "strftime") else str(date_pic)
    messages.append(
        f"Pic de la période : {chiffres['maximum']:.1%} le {date_txt} "
        f"(minimum : {chiffres['minimum']:.1%})."
    )

    # Performance et baisse depuis le plus haut
    performance = float(prix.iloc[-1] / prix.iloc[0] - 1)
    baisse_depuis_plus_haut = float(prix.iloc[-1] / prix.max() - 1)
    messages.append(
        f"Cours : {performance:+.0%} sur la période ; actuellement à "
        f"{baisse_depuis_plus_haut:.0%} de son plus haut."
    )
    return messages


# ---------------------------------------------------------------------------
# 3. Mode règles : réponse sans IA
# ---------------------------------------------------------------------------
def repondre_regles(question: str, liste_insights: list[str]) -> str:
    """Cherche des mots-clés dans la question et renvoie les fiches correspondantes."""
    q = _normaliser(question)
    reponses = [texte for mots, texte in NOTIONS if any(m in q for m in mots)]

    # La fiche générale "volatilité" n'est utile que si rien de plus précis n'a été trouvé.
    fiche_generale = NOTIONS[-1][1]
    if len(reponses) > 1 and fiche_generale in reponses:
        reponses.remove(fiche_generale)

    if any(m in q for m in MOTS_INSIGHTS):
        reponses.append("**Ce que disent les données :**\n" +
                        "\n".join(f"- {i}" for i in liste_insights))
        # Une question sur la situation n'a pas besoin de la définition générale.
        if fiche_generale in reponses and len(reponses) > 1:
            reponses.remove(fiche_generale)

    return "\n\n".join(reponses) if reponses else "Je n'ai pas reconnu la question.\n\n" + AIDE


# ---------------------------------------------------------------------------
# 4. Mode IA
# ---------------------------------------------------------------------------
def contexte_pour_ia(nom: str, ticker: str, annees: int, fenetre: int,
                     chiffres: dict, liste_insights: list[str]) -> str:
    """Résume en texte ce que le dashboard affiche, pour que l'IA s'appuie dessus."""
    return (
        f"Titre affiché : {nom} ({ticker}), période {annees} an(s), fenêtre {fenetre} jours.\n"
        f"Volatilité actuelle : {chiffres['actuelle']:.1%} ; médiane : {chiffres['mediane']:.1%} ; "
        f"zone habituelle (25e-75e percentile) : {chiffres['q25']:.1%} - {chiffres['q75']:.1%} ; "
        f"min : {chiffres['minimum']:.1%} ; max : {chiffres['maximum']:.1%} ; "
        f"percentile actuel : {chiffres['percentile']:.0%} ; régime : {chiffres['regime']}.\n"
        "Observations calculées :\n" + "\n".join(f"- {i}" for i in liste_insights)
    )


CONSIGNES_IA = """Tu es l'assistant d'un dashboard de volatilité destiné à un gérant de portefeuille.
Réponds en français, de façon claire et concise (quelques phrases ou une courte liste).

Ton rôle :
- expliquer les notions (volatilité, EWMA, percentile, annualisation...) simplement, avec un exemple si utile ;
- interpréter les chiffres du titre affiché, fournis ci-dessous ; cite-les quand tu t'appuies dessus.

Règles :
- N'invente aucun chiffre : utilise uniquement les données fournies. Si une information manque, dis-le.
- La volatilité décrit le passé et ne prédit pas la direction du prix : rappelle-le si la question porte sur l'avenir.
- Ne donne pas de recommandation d'achat ou de vente ; tu peux décrire le niveau de risque.

Méthode du dashboard : rendements log journaliers ; volatilité = écart-type glissant × √252 ;
EWMA avec λ = 0,94 ; régime Basse < 25e percentile, Élevée ≥ 75e, Normale entre les deux.

Données actuelles du dashboard :
"""


def repondre_ia(question: str, historique: list[dict], contexte: str, cle_api: str):
    """
    Interroge Gemini et renvoie la réponse morceau par morceau (streaming),
    pour l'afficher au fur et à mesure.
    `historique` : messages précédents [{"role": "user"/"assistant", "content": "..."}].
    """
    # Importé ici : le mode règles fonctionne même sans cette bibliothèque.
    from google import genai
    from google.genai import types

    # L'offre gratuite renvoie parfois « serveur surchargé » (503) : on réessaie
    # automatiquement jusqu'à 3 fois, avec une courte attente entre les essais.
    client = genai.Client(
        api_key=cle_api,
        http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(
            attempts=3, initial_delay=1.0, http_status_codes=[429, 500, 503, 504])),
    )

    # Gemini nomme "model" le rôle de l'assistant.
    contenus = [
        {"role": "model" if m["role"] == "assistant" else "user",
         "parts": [{"text": m["content"]}]}
        for m in historique
    ]
    contenus.append({"role": "user", "parts": [{"text": question}]})

    a_ecrit = False
    for morceau in client.models.generate_content_stream(
        model=MODELE_IA,
        contents=contenus,
        config=types.GenerateContentConfig(system_instruction=CONSIGNES_IA + contexte),
    ):
        if morceau.text:
            a_ecrit = True
            yield morceau.text
    if not a_ecrit:
        yield "Je ne peux pas répondre à cette question. Reformulez-la, s'il vous plaît."


def erreur_ia_lisible(erreur: Exception) -> str:
    """Transforme une erreur technique en message compréhensible."""
    try:
        from google.genai import errors
    except ImportError:
        return "la bibliothèque `google-genai` n'est pas installée (pip install -r requirements.txt)."

    if isinstance(erreur, errors.APIError):
        if erreur.code in (400, 401) and "key" in str(erreur.message).lower():
            return "clé API invalide."
        if erreur.code == 403:
            return "cette clé API n'a pas accès au modèle."
        if erreur.code == 429:
            return "quota gratuit atteint, réessayez dans une minute."
        if erreur.code >= 500:
            return "le service Google est momentanément indisponible."
        return f"erreur du service ({erreur.code})."
    if "connect" in type(erreur).__name__.lower():
        return "impossible de joindre le service (connexion Internet ?)."
    return str(erreur)


def cle_valide(cle: str | None) -> bool:
    """
    La clé ressemble-t-elle à une clé Google AI Studio ?
    Google utilise deux formats : l'ancien commence par « AIza », le nouveau par « AQ. ».
    """
    cle = (cle or "").strip()
    return cle.startswith(("AIza", "AQ.")) and len(cle) >= 30 and " " not in cle
