

#def orchestrator_node(state: AgentState):
#    print("\n--- 🧩 ORCHESTRATOR ---")
#
#    plan = state["plan"]
#    idx = state["current_step"]
#
#    # ✅ Fin du plan
#    if idx >= len(plan):    
#        print("🟢 Plan terminé – attente utilisateur")
#        return {
#            "awaiting_user_input": True,
#            "finished": True
#        }
#
#    action = plan[idx]
#    print(f"➡️ Action courante : {action}")
#
#    # 🧠 EMOTION
#    if "emotion" in action:
#        if state.get("emotion_checked", False):
#            return {"current_step": idx + 1}
#        else:
#            return {}  # va vers emotion_agent
#
#    # 🧭 NAVIGATION
#    if "navigate" in action:
#        print("🧭 Navigation OK")
#        return {"current_step": idx + 1}
#
#    # 📦 PRODUIT
#    if "detect" in action or "verify" in action:
#        print("📦 Produit traité")
#        return {"current_step": idx + 1}
#
#    return {"current_step": idx + 1}

##
#from langchain_ollama import ChatOllama
#from state import AgentState
#import json
#
#def orchestrator_node(state: AgentState):
#    print("\n--- ORCHESTRATOR NODE ---")
#    plan = state.get("plan", [])
#    current_step_idx = state.get("current_step", 0)
#    user_goal = state.get("user_goal", "")
#    
#
#
#    # 2. Receive User Input -> Route to Planner if no plan
#    if not plan and user_goal:
#        print(f"📩 Received User Goal: '{user_goal}'")
#        print("🧠 Missing Plan. Routing to -> Planner")
#        return {"next_agent": "planner"}  # Explicitly route to planner
#
#    # 3. Check Execution Complete
#    if current_step_idx >= len(plan):
#        print("🎉 Plan completed!")
#        return {"finished": True}
#
#     
#    prompt = """
#                Tu es un AGENT ORCHESTRE.
#
#                RÔLE :
#                Lire l’action prochaine et choisir UN SEUL agent capable de l’exécuter.
#
#                ACTION :
#                {plan[current_step_idx]} 
#
#                AGENTS DISPONIBLES :
#                - navigation_agent
#                - object_detection_agent
#                - emotion_detection_agent
#                - human_interaction_agent
#
#                RÈGLES :
#                - Choisir un seul agent
#                - Aucune explication
#                - Aucun texte hors JSON
#
#                SORTIE (JSON STRICT) :
#                {
#                "prochain_agent": "nom_agent"
#                }
#
#                """
#
#    
#
#    llm = ChatOllama(model="mistral", temperature=0)
#    response = llm.invoke(prompt)
#
#    #response_text = eval(response.content.strip())
#
#    #print("Qwen:", response.message.content)
#    response_text = response.message.content  # ton JSON complet
#    try:
#    # Transformer le texte JSON en dictionnaire
#     data = json.loads(response_text)
#     current_action = data["prochain_agent"]
#    except json.JSONDecodeError:
#    # En cas d'erreur de parsing (ex: guillemets incorrects), on récupère tel quel
#     current_action = response_text.strip()
#
#    print("Nom de l'agent :", current_action)
#    current_action=response.message.content
#
#
#    # 4. Identify next agent
#    next_agent = ""
#    if "navigation_agent" in current_action:
#        next_agent = "navigation_agent"
#    elif "object_detection_agent" in current_action or "pick_up" in current_action:
#        next_agent = "object_detection_agent"
#    elif "emotion_detection_agent" in current_action:
#        next_agent = "emotion_detection_agent"
#    else:
#        next_agent = "navigation_agent" # Default
#
#    print(f"👉 Current Step ({current_step_idx + 1}/{len(plan)}): {current_action}")
#    print(f"🤖 Routing to Agent: {next_agent}")
#    
#    return {"next_agent": next_agent} 

#orchestrator_node(state = {
#    "user_goal": input("🗣️ Que voulez-vous faire ? "),
#    "plan": [],
#    "current_step": 0,
#    "event": None,
#    "emotion_checked": False,
#    "reasoner": None,
#    "finished": False,
#    "awaiting_user_input": False
#})




from agents.state import AgentState
from ollama import chat

from langchain_ollama import ChatOllama
import json

def orchestrator_node(state: AgentState):
    print("\n--- ORCHESTRATOR NODE ---")
    plan = state.get("plan", [])
    current_step_idx = state.get("current_step", 0)
    user_goal = state.get("user_goal", "")
    


    # 2. Receive User Input -> Route to Planner if no plan
    if not plan and user_goal:
        print(f"📩 Received User Goal: '{user_goal}'")
        print("🧠 Missing Plan. Routing to -> Planner")
        return {"next_agent": "planner"}  # Explicitly route to planner

    # 3. Check Execution Complete
    #if current_step_idx > len(plan):
    #    print(plan)
    #    print("current_step_idx:", current_step_idx)
    #    print("🎉 Plan completed!")
    #    return {"finished": True}

    if current_step_idx >= len(plan):
        print("🎉 Plan completed!")
        if state["awaiting_user_input"]:
                answer = input("\n🛒 Voulez-vous un autre produit ? (nom / non) : ").lower()
                if answer != "non":
                    state["user_goal"] = f"{answer}"
                    print(f"🤖 Nouveau goal utilisateur : {state['user_goal']}")

                    # Réinitialiser le plan pour le nouveau produit
                    state["plan"] = []
                    state["current_step"] = 0
                    state["finished"] = False
                    state["awaiting_user_input"] = False

                    return {"next_agent": "planner", **state} 
        return {
            "finished": True,
            "awaiting_user_input": True
        }

     
    prompt = f"""
Tu es un AGENT ORCHESTRATEUR.

OBJECTIF :
Analyser l’action courante et sélectionner UN SEUL agent capable de l’exécuter correctement.

ACTION À EXÉCUTER :
{plan[current_step_idx]}

AGENTS DISPONIBLES :

- navigation_agent : déplacement
- object_detection_agent : détection d’objets
- emotion_agent : analyse émotionnelle

RÈGLES STRICTES :
- Choisir UN SEUL agent
- Aucun texte hors JSON

SORTIE (JSON STRICT) :
{{
  "prochain_agent": "nom_agent"
}}
"""


    

    response = chat(
        model='qwen3-vl:235b-cloud',
        messages=[
            {
                'role': 'user',
                'content': prompt
            }
        ],
        options={
            "temperature": 0
        }
    )
       

    #response_text = eval(response.content.strip())

    #print("Qwen:", response.message.content)
    #print("Response content:", response)
    
    response_text = response['message']['content'].strip()
    print("Réponse brute :", response_text) # ton JSON complet
    try:
        data = json.loads(response_text)
        current_action = data["prochain_agent"]
    except json.JSONDecodeError:
        print("Erreur JSON :", response_text)
        current_action = None


    print("Nom de l'agent :", current_action)
    
    # 4. Identify next agent
    next_agent = ""
    if "navigation_agent" in current_action:
        if "caisse" in plan[current_step_idx]:
            if state["awaiting_user_input"]:
                answer = input("\n🛒 Voulez-vous un autre produit ? (nom / non) : ").lower()
                if answer != "non":
                    state["user_goal"] = f"je veux acheter {answer}"
                    print(f"🤖 Nouveau goal utilisateur : {state['user_goal']}")

                    # Réinitialiser le plan pour le nouveau produit
                    state["plan"] = []
                    state["current_step"] = 0
                    state["finished"] = False
                    state["awaiting_user_input"] = False

                    return {"next_agent": "planner", **state}  # <-- Renvoie tout le state
                else:
                    print("💳 Direction la caisse. Merci !")
                    next_agent = current_action
    #if "navigation_agent" in current_action:
    #    if "caisse" in plan[current_step_idx]:
    #        if state["awaiting_user_input"]:
    #            answer = input("\n🛒 Voulez-vous un autre produit ? (nom / non) : ").lower()
    #            if answer != "non":
    #                
    #                state["user_goal"] = f" je veux acheter {answer}"
    #                print(f"🤖 Routing to Agent: {state['user_goal']}")
#
    #                current_action="planner"
    #                next_agent = current_action
    #                
    #                return {"next_agent":next_agent}
    #            else:
    #                print("💳 Direction la caisse. Merci !")
    #                next_agent = current_action
                
        else:
            next_agent = current_action
        
        print(f"🤖 Routing to Agent: {next_agent}")
        return {"next_agent": next_agent}
    elif "object_detection_agent" in current_action or "pick_up" in current_action:
        next_agent = "object_detection_agent"
    elif "emotion_agent" in current_action:

        next_agent = "emotion_agent"
    else:
        next_agent = "navigation_agent" # Default

    print(f"👉 Current Step ({current_step_idx + 1}/{len(plan)}): {current_action}")
    print(f"🤖 Routing to Agent: {next_agent}")
    
    return {"next_agent": next_agent}

#  je veux acheter canette redbull
# liquide daily

#je veux detecter emotion d'une personne