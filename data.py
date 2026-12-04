"""
data.py : récupération des PRIX de bourse.

Source : Yahoo Finance, via la bibliothèque `yfinance` (gratuite, sans clé API).
Ce fichier ne fait rien d'autre que "donne-moi les prix de cette action".
"""

import pandas as pd
import yfinance as yf

# Les deux actions demandées par le test.
# Clé = nom affiché dans le menu déroulant, valeur = symbole (ticker) Yahoo Finance.
# ".DE" signifie "cotée à la bourse électronique allemande Xetra".
ACTIONS = {
    "SMA Solar Technology": "S92.DE",
    "Siemens Energy": "ENR.DE",
}


def charger_prix(ticker: str, annees: int = 3) -> pd.DataFrame:
    """
    Télécharge les prix journaliers des `annees` dernières années.

    Renvoie un tableau avec une ligne par jour de bourse et les colonnes
    Open, High, Low, Close, Volume. On utilisera la colonne "Close" (clôture).
    `auto_adjust=True` corrige les prix des dividendes et des divisions
    d'actions, pour que les rendements soient justes.
    """
    brut = yf.download(ticker, period=f"{annees}y", auto_adjust=True, progress=False)

    if brut is None or brut.empty:
        raise RuntimeError(
            f"Aucune donnée reçue pour {ticker}. Vérifiez votre connexion Internet."
        )

    # Selon la version de yfinance, les colonnes peuvent avoir deux niveaux
    # (ex. ("Close", "S92.DE")) : on ne garde que le premier niveau.
    if isinstance(brut.columns, pd.MultiIndex):
        brut.columns = brut.columns.get_level_values(0)

    return brut.dropna(subset=["Close"])
