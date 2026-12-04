"""
app.py : l'APPLICATION (ce que l'utilisateur voit dans son navigateur).

Lancement :   streamlit run app.py

Principe de Streamlit : ce fichier est relu de haut en bas à chaque fois que
l'utilisateur change un réglage (menu, curseur...). Pas besoin de HTML/JavaScript.
"""

import os

import plotly.graph_objects as go
import streamlit as st

from chatbot import (
    cle_valide,
    contexte_pour_ia,
    erreur_ia_lisible,
    insights,
    repondre_ia,
    repondre_regles,
)
from data import ACTIONS, charger_prix
from volatility import (
    phrase_de_lecture,
    rendements_log,
    resume,
    volatilite_ewma,
    volatilite_glissante,
)

# ---------------------------------------------------------------------------
# 1. Configuration de la page
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Dashboard de volatilité", page_icon="📈", layout="wide")
st.title("📈 Dashboard de volatilité d'un titre")
st.caption("Le titre est-il plus agité ou plus calme que d'habitude ?")

# ---------------------------------------------------------------------------
# 2. Menu latéral : les choix de l'utilisateur
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Réglages")
    nom = st.selectbox("Action", list(ACTIONS))  # le menu déroulant demandé
    annees = st.selectbox("Période d'analyse (années)", [1, 2, 3, 5], index=2)
    fenetre = st.slider("Fenêtre de calcul (jours de bourse)", 10, 90, 30,
                        help="Nombre de jours utilisés pour mesurer la volatilité. "
                             "30 jours = environ 1 mois de bourse.")
    montrer_ewma = st.checkbox("Ajouter la volatilité EWMA (réagit plus vite)")

    # Clé API pour l'assistant : fichier .streamlit/secrets.toml, variable
    # d'environnement, ou saisie ici. Sans clé, l'assistant reste en mode simple.
    st.divider()
    st.subheader("Assistant")
    try:
        cle_api = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:  # pas de fichier secrets.toml
        cle_api = ""
    cle_api = cle_api or os.environ.get("GEMINI_API_KEY", "")
    if not cle_api:
        cle_api = st.text_input("Clé API Google AI Studio (gratuite, optionnelle)", type="password",
                                help="Sans clé, l'assistant explique les notions et donne "
                                     "des insights calculés, mais ne comprend pas les "
                                     "questions libres. Clé gratuite sur "
                                     "aistudio.google.com/apikey")
    mode_ia = cle_valide(cle_api)
    st.caption("✅ Mode IA activé" if mode_ia else "Mode simple (sans IA)")

ticker = ACTIONS[nom]  # ex. "Siemens Energy" -> "ENR.DE"


# ---------------------------------------------------------------------------
# 3. Données (mises en cache 1 h pour ne pas retélécharger à chaque clic)
# ---------------------------------------------------------------------------
@st.cache_data(ttl=3600, show_spinner="Téléchargement des prix...")
def prix_de(ticker: str, annees: int):
    return charger_prix(ticker, annees)


try:
    donnees = prix_de(ticker, annees)
    prix = donnees["Close"]
    rendements = rendements_log(prix)
    vol = volatilite_glissante(rendements, fenetre).dropna()
    chiffres = resume(prix, fenetre)
except Exception as erreur:  # connexion coupée, historique trop court...
    st.error(f"Impossible de calculer : {erreur}")
    st.stop()

# ---------------------------------------------------------------------------
# 4. Résumé : une phrase + 4 chiffres clés
# ---------------------------------------------------------------------------
st.info(phrase_de_lecture(nom, chiffres, fenetre))

c1, c2, c3, c4 = st.columns(4)
c1.metric("Volatilité actuelle", f"{chiffres['actuelle']:.1%}",
          delta=f"{chiffres['actuelle'] - chiffres['mediane']:+.1%} vs médiane",
          delta_color="off")
c2.metric("Médiane de la période", f"{chiffres['mediane']:.1%}")
c3.metric("Percentile actuel", f"{chiffres['percentile']:.0%}",
          help="Part des jours passés où la volatilité était plus basse qu'aujourd'hui.")
c4.metric("Régime", chiffres["regime"], help="Basse < 25 %, Normale, Élevée ≥ 75 % (percentile).")

# ---------------------------------------------------------------------------
# 5. Graphique 1 : le cours de l'action
# ---------------------------------------------------------------------------
st.subheader(f"Cours de {nom} ({ticker})")
fig_prix = go.Figure(go.Scatter(x=prix.index, y=prix, name="Cours", line=dict(width=2)))
fig_prix.update_layout(yaxis_title="Prix de clôture (€)", height=320, margin=dict(t=10))
st.plotly_chart(fig_prix, width="stretch")

# ---------------------------------------------------------------------------
# 6. Graphique 2 : la volatilité dans le temps (le coeur du dashboard)
# ---------------------------------------------------------------------------
st.subheader(f"Volatilité annualisée sur {fenetre} jours")
fig_vol = go.Figure()
# Zone grise = zone "habituelle" (entre le 25e et le 75e percentile)
fig_vol.add_hrect(y0=chiffres["q25"], y1=chiffres["q75"], fillcolor="grey",
                  opacity=0.15, line_width=0, annotation_text="zone habituelle")
fig_vol.add_trace(go.Scatter(x=vol.index, y=vol, name=f"Volatilité {fenetre} j",
                             line=dict(width=2)))
if montrer_ewma:
    ewma = volatilite_ewma(rendements)
    fig_vol.add_trace(go.Scatter(x=ewma.index, y=ewma, name="EWMA",
                                 line=dict(width=1.5, dash="dot")))
fig_vol.add_hline(y=chiffres["mediane"], line_dash="dash", line_color="grey",
                  annotation_text="médiane")
# Point rouge = situation actuelle
fig_vol.add_trace(go.Scatter(x=[vol.index[-1]], y=[vol.iloc[-1]], mode="markers",
                             name="Aujourd'hui", marker=dict(size=11, color="red")))
fig_vol.update_layout(yaxis_title="Volatilité annualisée", yaxis_tickformat=".0%",
                      height=400, margin=dict(t=10))
st.plotly_chart(fig_vol, width="stretch")

# ---------------------------------------------------------------------------
# 7. Graphique 3 : où se situe aujourd'hui par rapport à tout l'historique ?
# ---------------------------------------------------------------------------
st.subheader("Où se situe la volatilité d'aujourd'hui ?")
fig_hist = go.Figure(go.Histogram(x=vol, nbinsx=40, name="Historique"))
fig_hist.add_vline(x=chiffres["actuelle"], line_color="red", line_width=3,
                   annotation_text="aujourd'hui")
fig_hist.update_layout(xaxis_title="Volatilité annualisée", xaxis_tickformat=".0%",
                       yaxis_title="Nombre de jours", height=300, margin=dict(t=10))
st.plotly_chart(fig_hist, width="stretch")

# ---------------------------------------------------------------------------
# 8. Explications et avertissement
# ---------------------------------------------------------------------------
with st.expander("Comment sont calculés ces chiffres ?"):
    st.markdown(
        """
1. **Rendement du jour** = ln(prix du jour / prix de la veille).
2. **Volatilité** = écart-type des rendements sur la fenêtre choisie.
3. **Annualisation** = × √252 (252 jours de bourse par an).
4. **Percentile** = part des jours de la période où la volatilité était plus basse qu'aujourd'hui.
5. **Régime** : Basse (< 25 %), Normale, Élevée (≥ 75 %).

*Limites : la volatilité décrit le passé, dépend de la fenêtre choisie, et ne dit
pas si le titre va monter ou baisser.*
"""
    )

# ---------------------------------------------------------------------------
# 9. Assistant : explique les notions et commente les chiffres
# ---------------------------------------------------------------------------
st.subheader("💬 Assistant")
st.caption("Posez une question sur une notion (EWMA, percentile...) ou sur la situation du titre.")

# Une conversation par action : on repart de zéro quand l'action change.
if st.session_state.get("chat_action") != nom:
    st.session_state.chat = []
    st.session_state.chat_action = nom

liste_insights = insights(prix, fenetre, chiffres)

suggestions = ["Quelle est la situation actuelle ?", "C'est quoi l'EWMA ?",
               "Comment lire le percentile ?"]
question = None
for colonne, suggestion in zip(st.columns(len(suggestions)), suggestions):
    if colonne.button(suggestion, width="stretch"):
        question = suggestion

saisie = st.chat_input("Votre question...")
question = saisie or question

for message in st.session_state.chat:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if question:
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        reponse = None
        if mode_ia:
            contexte = contexte_pour_ia(nom, ticker, annees, fenetre, chiffres, liste_insights)
            zone = st.empty()  # zone effacée si la réponse est coupée en cours de route
            derniere_erreur = Exception("réponse vide")
            for essai in range(2):  # le service gratuit coupe parfois : un second essai
                try:
                    with zone.container():
                        reponse = st.write_stream(
                            repondre_ia(question, st.session_state.chat, contexte, cle_api))
                    break
                except Exception as erreur:
                    zone.empty()
                    reponse = None
                    derniere_erreur = erreur
            if not reponse:
                st.warning(f"IA indisponible : {erreur_ia_lisible(derniere_erreur)} "
                           "Réponse en mode simple :")
        if not reponse:
            reponse = repondre_regles(question, liste_insights)
            st.markdown(reponse)
    st.session_state.chat += [{"role": "user", "content": question},
                              {"role": "assistant", "content": reponse}]

st.caption("Données : Yahoo Finance (yfinance). Outil d'analyse, pas un conseil en investissement.")
