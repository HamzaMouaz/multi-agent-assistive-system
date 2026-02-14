from ollama import chat
from agents.state import AgentState
#def planner_agent(state: AgentState):
#    goal = state["user_goal"].lower()
#
#    plan = []
#
#    if "emotion" in goal or "émotion" in goal:
#        plan = [
#            "navigate_to_person",
#            "check_human_emotion"
#        ]
#        state["event"] = "CHECK_HUMAN_EMOTION"
#
#    elif "acheter" in goal or "lait" in goal:
#        prompt = f"""
#                    Tu es un planner pour une personne malvoyante DÉJÀ dans un supermarché.
#                    Objectif utilisateur : "{goal}"
#
#                    Génère un plan sous forme de liste Python.
#                    Utilise uniquement des actions atomiques du supermarché.
#
#                    Exemples d’actions valides :
#                    - aller_au_rayon_x
#                    - detecter_produits_x
#                    - verifier_produit_cible_x
#                    - interagir_avec_personne
#                    - aller_a_la_caisse
#
#                    Retourne UNIQUEMENT la liste.
#                    """
#        response = llm.invoke(prompt)
#        plan_text = response.content.strip()
#
#        plan = eval(plan_text)  # OK pour un demo hackathon
#
#
#    state["plan"] = plan
#    state["current_step"] = 0
#
#    print("🧠 PLAN GÉNÉRÉ :", plan)
#    return state

###

def planner_agent(state: AgentState):
    goal = state["user_goal"].lower()
    plan = []

    # if "emotion" in goal or "émotion" in goal:
    #     plan = [
    #         "navigate_to_person",
    #         "check_human_emotion"
    #     ]
    #     state["event"] = "CHECK_HUMAN_EMOTION"
    #     state["plan"] = plan

    #     state["current_step"] = 0
    #     state["finished"] = False
    #     state["awaiting_user_input"] = False

    #     return {"plan": plan, "current_step": 0, "finished": False}

    # else:
    prompt = f"""
# Tu es un PLANNER pour une personne malvoyante DÉJÀ dans un supermarché.
# Objectif utilisateur : "{goal}"
#
# Instructions :
# - Si l'objectif concerne un produit à acheter, génère un plan SIMPLE de 3 actions :
#     1) Aller au rayon du produit
#     2) Détecter le produit recherché
#     3) Aller à la caisse
# - Si l'objectif concerne l'analyse d'émotion d'une personne, génère un plan SIMPLE de 2 actions :
#     1) Aller à la personne
#     2) Détecter l'émotion de la personne
#
# Actions autorisées :
# - Pour achat produit :
#     - aller_au_rayon_x          → navigation_agent
#     - detecter_produits_x       → object_detection_agent
#     - aller_a_la_caisse         → navigation_agent
# - Pour détection émotion :
#     - aller_a_personne          → navigation_agent
#     - detecter_emotion_personne → emotion_agent
#
# RÈGLES STRICTES :
# - Ne générer que le plan correspondant à l'objectif
# - Ne pas mélanger les deux types d’actions
# - Ne pas ajouter d’interaction humaine
# - Ne pas fournir d’explications
# - Retourner UNIQUEMENT la liste Python
"""

    response = chat(
        model='qwen3-vl:235b-cloud',
        messages=[
            {
                'role': 'user',
                'content': prompt,
            }
        ],
    )
    
    plan = eval(response.message.content.strip())

    state["plan"] = plan
    state["current_step"] = 0
    state["finished"] = False
    state["awaiting_user_input"] = False

    print("🧠 PLAN GÉNÉRÉ :", plan)
        #return state
    
    return {"plan": plan, "current_step": 0, "finished": False}





#planner_agent(state = {
#    "user_goal": input("🗣️ Que voulez-vous faire ? "),
#    "plan": [],
#    "current_step": 0,
#    "event": None,
#    "emotion_checked": False,
#    "reasoner": None,
#    "finished": False,
#    "awaiting_user_input": False
#})
###


#def planner_agent(state: AgentState):
#    print("\n🧠 PLANNER AGENT")
#
#    goal = state["user_goal"]
#
#    prompt = f"""
#Tu es un planner pour une personne malvoyante DÉJÀ dans un supermarché.
#Objectif utilisateur : "{goal}"
#
#Génère un plan sous forme de liste Python.
#Utilise uniquement des actions atomiques du supermarché.
#
#Exemples d’actions valides :
#- aller_au_rayon_x
#- detecter_produits
#- verifier_produit_cible
#- interagir_avec_personne
#- aller_a_la_caisse
#
#Retourne UNIQUEMENT la liste.
#"""
#
#    response = llm.invoke(prompt)
#    plan_text = response.content.strip()
#
#    plan = eval(plan_text)  # OK pour un demo hackathon
#
#    return {
#        "plan": plan,
#        "current_step": 0
#    }

##