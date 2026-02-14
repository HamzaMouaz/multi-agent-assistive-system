from agents.detection_objet_agent import object_detection_node
from langgraph.graph import StateGraph, END, START
from agents.state import AgentState
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from agents.planner_agent import planner_agent
from agents.orchestrator_agent import orchestrator_node
from agents.emotion_agent import emotion_agent
def move_to(location: str):
    """Mock navigation."""
    print(f"\n  [Tool] 🚶 Moving to {location}...")
    return f"Arrived at {location}"
#def navigation_node(state: AgentState):
#    print("\n--- NAVIGATION AGENT ---")
#    plan = state["plan"]
#    idx = state["current_step"]
#    action = plan[idx]
#    
#    location = action.replace("navigate_to_", "")
#    move_to(location)
#    
#    
#    return {"current_step": idx + 1, "messages": [AIMessage(content=f"Navigated to {location}")]}
def navigation_node(state: AgentState):
    print("\n--- NAVIGATION NODE ---")

    # Simuler la navigation
    print("🧭 Navigation terminée")

    state["current_step"] += 1

    # IMPORTANT : demander un nouvel input utilisateur
    state["awaiting_user_input"] = True

    return state
# #
# #graph = StateGraph(AgentState)
# #
# ## Nodes
# #graph.add_node("planner", planner_agent)
# #graph.add_node("orchestrator", orchestrator_node)
# #graph.add_node("emotion_agent", emotion_agent)
# #
# ## Entry
# #graph.set_entry_point("planner")
# #
# ## Edges fixes
# #graph.add_edge("planner", "orchestrator")
# #graph.add_edge("emotion_agent", "orchestrator")
# #
# ## 🔥 ROUTAGE UNIQUE VIA L’ORCHESTRATOR
# #graph.add_conditional_edges(
# #    "orchestrator",
# #    lambda state: (
# #        "emotion_agent"
# #        if (
# #            state["current_step"] < len(state["plan"])
# #            and "emotion" in state["plan"][state["current_step"]]
# #            and not state.get("emotion_checked", False)
# #        )
# #        else END
# #        if state["current_step"] >= len(state["plan"])
# #        else "orchestrator"
# #    ),
# #)
# #
# #app = graph.compile()

# from langgraph.graph import StateGraph, END
# from agents.state import AgentState

# from agents.planner_agent import planner_agent
# from agents.orchestrator_agent import orchestrator_node
# from agents.emotion_agent import emotion_agent

# graph = StateGraph(AgentState)

# graph.add_node("planner", planner_agent)
# graph.add_node("orchestrator", orchestrator_node)
# graph.add_node("emotion_agent", emotion_agent)

# graph.set_entry_point("planner")

# graph.add_edge("planner", "orchestrator")
# graph.add_edge("emotion_agent", "orchestrator")

# graph.add_conditional_edges(
#     "orchestrator",
#     lambda s:
#         "emotion_agent"
#         if s["current_step"] < len(s["plan"])
#         and "emotion" in s["plan"][s["current_step"]]
#         and not s["emotion_checked"]
#         else END if s["awaiting_user_input"]
#         else "orchestrator"
# )

# app = graph.compile()


# --- Graph Construction ---


workflow = StateGraph(AgentState)

# Add Nodesplanner
workflow.add_node("planner", planner_agent)
workflow.add_node("orchestrator", orchestrator_node)
workflow.add_node("navigation_agent", navigation_node)
workflow.add_node("object_detection_agent", object_detection_node)
workflow.add_node("emotion_agent", emotion_agent)
#workflow.add_node("user_agent", user_node)

# Set Entry Point
workflow.set_entry_point("orchestrator")

# Agents -> Back to Orchestrator
workflow.add_edge("planner", "orchestrator")
workflow.add_edge("navigation_agent", "orchestrator")
workflow.add_edge("object_detection_agent", "orchestrator")
workflow.add_edge("emotion_agent", "orchestrator")
#workflow.add_edge("user_agent", "orchestrator")

# Conditional Router Logic
def router(state):
    if state.get("finished"):
        return END
    
    # PRIORITY: INTERRUPT
    #if state.get("interrupt_signal"):
    #    return "user_agent"
    
    plan = state.get("plan", [])
    # IF NO PLAN -> ROUTE TO PLANNER
    if not plan:
        return "planner"

    idx = state.get("current_step", 0)
    if idx >= len(plan):
        return END

    return state.get("next_agent")

#workflow.add_edge(START, "orchestrator")
workflow.add_conditional_edges(
    "orchestrator",
    router,
    {
        "planner": "planner",
        "navigation_agent": "navigation_agent",
        "object_detection_agent": "object_detection_agent",
        "emotion_agent": "emotion_agent",
        #"user_agent": "user_agent",
        END: END
    }
)

app = workflow.compile()
