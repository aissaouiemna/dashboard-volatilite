"""
Tests des calculs. Lancement :  python -m pytest -v

Chaque test vérifie un résultat connu à l'avance, pour prouver que les
formules sont justes (et pas seulement "qu'elles tournent").
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

# Permet d'importer volatility.py depuis le dossier parent.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from volatility import (  # noqa: E402
    JOURS_DE_BOURSE,
    percentile,
    regime,
    rendements_log,
    resume,
    volatilite_ewma,
    volatilite_glissante,
)


def test_rendement_log_simple():
    # 100 -> 102 : ln(1,02) = 0,0198
    r = rendements_log(pd.Series([100.0, 102.0]))
    assert abs(r.iloc[0] - np.log(1.02)) < 1e-12


def test_prix_constant_donne_volatilite_nulle():
    prix = pd.Series([50.0] * 100)
    vol = volatilite_glissante(rendements_log(prix), 30).dropna()
    assert (vol == 0).all()


def test_annualisation():
    # Rendements de moyenne 0 et d'écart-type 1 % par jour
    # => volatilité annuelle attendue = 1 % * racine(252) = 15,87 %.
    rng = np.random.default_rng(0)
    r = pd.Series(rng.normal(0, 0.01, 20000))
    vol = volatilite_glissante(r, 20000).iloc[-1]
    assert abs(vol - 0.01 * np.sqrt(JOURS_DE_BOURSE)) < 0.003


def test_ewma_reagit_plus_vite_a_un_choc():
    # Calme pendant 100 jours, puis un choc de -10 % : l'EWMA monte plus que la glissante 60 j.
    r = pd.Series([0.001] * 100 + [-0.10])
    assert volatilite_ewma(r).iloc[-1] > volatilite_glissante(r, 60).iloc[-1]


def test_percentile_et_regime():
    historique = pd.Series(range(1, 101))  # 1..100
    assert percentile(historique, 90) == 0.90
    assert regime(0.90) == "Élevée"
    assert regime(0.50) == "Normale"
    assert regime(0.10) == "Basse"


def test_resume_detecte_une_periode_agitee():
    # 250 jours calmes puis 40 jours très agités : la vol actuelle doit être "Élevée".
    rng = np.random.default_rng(1)
    r = np.concatenate([rng.normal(0, 0.005, 250), rng.normal(0, 0.04, 40)])
    prix = pd.Series(100 * np.exp(np.cumsum(r)))
    res = resume(prix, fenetre=30)
    assert res["regime"] == "Élevée"
    assert res["actuelle"] > res["mediane"]
