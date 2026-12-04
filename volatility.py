"""
volatility.py : tous les CALCULS financiers du dashboard.

Ce fichier ne contient ni affichage ni téléchargement : uniquement des
fonctions simples qui prennent des prix et renvoient des chiffres.
C'est volontaire : on peut les tester facilement (voir tests/).
"""

import numpy as np
import pandas as pd

# Nombre de jours de bourse dans une année (convention utilisée en finance).
JOURS_DE_BOURSE = 252


def rendements_log(prix: pd.Series) -> pd.Series:
    """
    Rendement logarithmique journalier : ln(prix du jour / prix de la veille).

    Exemple : 100 -> 102 donne ln(102/100) = 0,0198 soit environ +1,98 %.
    On utilise le log car les rendements log s'additionnent dans le temps.
    """
    return np.log(prix / prix.shift(1)).dropna()


def volatilite_glissante(rendements: pd.Series, fenetre: int = 30) -> pd.Series:
    """
    Volatilité "glissante" annualisée.

    1) on prend l'écart-type des rendements sur les `fenetre` derniers jours
       (c'est la mesure de "à quel point le prix bouge") ;
    2) on le multiplie par racine(252) pour l'exprimer par an.
    Résultat : une courbe, avec une valeur par jour (à partir du jour `fenetre`).
    """
    return rendements.rolling(fenetre).std() * np.sqrt(JOURS_DE_BOURSE)


def volatilite_ewma(rendements: pd.Series, lam: float = 0.94) -> pd.Series:
    """
    Volatilité EWMA (méthode RiskMetrics de JP Morgan).

    Même idée, mais les jours récents comptent plus que les anciens
    (lam = 0,94 : chaque jour pèse 6 % de moins que le suivant).
    Elle réagit plus vite que la volatilité glissante classique.
    """
    variance = (rendements ** 2).ewm(alpha=1 - lam, adjust=False).mean()
    return np.sqrt(variance * JOURS_DE_BOURSE)


def percentile(historique: pd.Series, valeur: float) -> float:
    """
    Part (entre 0 et 1) des jours passés où la volatilité était <= `valeur`.

    Exemple : 0,90 veut dire "aujourd'hui est plus agité que 90 % des jours".
    """
    return float((historique.dropna() <= valeur).mean())


def regime(pct: float) -> str:
    """Traduit le percentile en mot simple : Basse / Normale / Élevée."""
    if pct >= 0.75:
        return "Élevée"
    if pct >= 0.25:
        return "Normale"
    return "Basse"


def resume(prix: pd.Series, fenetre: int = 30) -> dict:
    """
    Calcule tous les chiffres clés d'un titre et les renvoie dans un dictionnaire.
    C'est ce que l'application affiche dans les cartes du haut de page.
    """
    vol = volatilite_glissante(rendements_log(prix), fenetre).dropna()
    if len(vol) < 20:
        raise ValueError("Pas assez d'historique : réduisez la fenêtre ou allongez la période.")

    actuelle = float(vol.iloc[-1])
    pct = percentile(vol, actuelle)
    return {
        "actuelle": actuelle,            # volatilité du dernier jour
        "mediane": float(vol.median()),  # niveau "habituel"
        "minimum": float(vol.min()),
        "maximum": float(vol.max()),
        "percentile": pct,
        "regime": regime(pct),
        "q25": float(vol.quantile(0.25)),  # bas de la zone habituelle
        "q75": float(vol.quantile(0.75)),  # haut de la zone habituelle
    }


def phrase_de_lecture(nom: str, r: dict, fenetre: int) -> str:
    """Une phrase en français simple pour un gérant pressé."""
    comparaison = {
        "Basse": "plus calme que d'habitude",
        "Normale": "dans sa zone habituelle",
        "Élevée": "plus agitée que d'habitude",
    }[r["regime"]]
    return (
        f"La volatilité de {nom} ({fenetre} jours) est de {r['actuelle']:.1%}, "
        f"soit {comparaison} : la médiane est de {r['mediane']:.1%} et "
        f"le niveau actuel dépasse {r['percentile']:.0%} des jours de la période."
    )
