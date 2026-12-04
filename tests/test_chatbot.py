"""
Tests de l'assistant (mode règles uniquement : pas d'IA ni d'Internet nécessaires).
Lancement :  python -m pytest -v
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chatbot import cle_valide, contexte_pour_ia, insights, repondre_regles  # noqa: E402
from volatility import resume  # noqa: E402


def _prix_calme_puis_agite():
    # 250 jours calmes puis 40 jours très agités, avec des dates de bourse.
    rng = np.random.default_rng(1)
    r = np.concatenate([rng.normal(0, 0.005, 250), rng.normal(0, 0.04, 40)])
    dates = pd.bdate_range("2024-01-01", periods=len(r))
    return pd.Series(100 * np.exp(np.cumsum(r)), index=dates)


def test_question_sur_une_notion():
    reponse = repondre_regles("C'est quoi l'EWMA ?", [])
    assert "EWMA" in reponse and "0,94" in reponse


def test_accents_et_majuscules_ignores():
    assert "Régime" in repondre_regles("pourquoi le RÉGIME est-il élevé ?", [])


def test_notion_precise_prioritaire_sur_volatilite_generale():
    # "volatilité EWMA" doit expliquer l'EWMA, pas la définition générale.
    reponse = repondre_regles("la volatilité EWMA", [])
    assert "EWMA" in reponse and "Volatilité** :" not in reponse


def test_question_sur_la_situation_donne_les_insights():
    reponse = repondre_regles("Quelle est la situation actuelle ?", ["INSIGHT-TEST"])
    assert "INSIGHT-TEST" in reponse


def test_question_inconnue_renvoie_l_aide():
    assert "Je peux" in repondre_regles("quel temps fait-il ?", [])


def test_insights_detectent_une_periode_agitee():
    prix = _prix_calme_puis_agite()
    chiffres = resume(prix, 30)
    texte = " ".join(insights(prix, 30, chiffres))
    assert "Élevée" in texte
    assert "en hausse" in texte


def test_contexte_ia_contient_les_chiffres():
    prix = _prix_calme_puis_agite()
    chiffres = resume(prix, 30)
    contexte = contexte_pour_ia("Test", "TST", 3, 30, chiffres, ["obs"])
    assert f"{chiffres['actuelle']:.1%}" in contexte and "Élevée" in contexte


def test_cle_valide():
    assert cle_valide("AIzaSy" + "x" * 33)             # ancien format
    assert cle_valide("AQ.Ab8RN6" + "x" * 44)          # nouveau format
    assert not cle_valide("AIza-trop-courte")
    assert not cle_valide("sk-ant-abc")
    assert not cle_valide("")
    assert not cle_valide(None)
