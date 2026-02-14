# test_planner.py (copie-colle le planner_agent.py dedans, puis ajoute :)
from agents import pddl_planner_pipeline
if __name__ == "__main__":
    from agents.state import AgentState
    state = AgentState(user_goal="je veux acheter du lait")
    result = pddl_planner_pipeline(state)
    print("✅ Plan OK:", result["plan"])