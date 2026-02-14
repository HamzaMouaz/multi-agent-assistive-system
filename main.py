#from graph import app   # ton graphe LangGraph compilé
#
#initial_state = {
#    "user_goal": "je veux savoir l'émotion de cette personne",
#    #"user_goal": "je veux acheter du gateau",
#    "plan": [],
#    "current_step": 0,
#    "event": None,
#    "emotion_checked": False,
#    "reasoner": None,
#    "finished": False
#}
#
#
#result = app.invoke(initial_state)
#
#print("✅ Résultat final :", result)


from graph import app

state = {
    "user_goal": input("🗣️ Que voulez-vous faire ? "),
    "plan": [],
    "current_step": 0,
    "event": None,
    "emotion_checked": False,
    "reasoner": None,
    "finished": False,
    "awaiting_user_input": False
}
result = app.invoke(state)
state.update(result)
#while True:
#    print("ffffffff")
#    result = app.invoke(state)
#    state.update(result)
#
#    if state["awaiting_user_input"]:
#        answer = input("\n🛒 Voulez-vous un autre produit ? (nom / non) : ").lower()
#
#        if answer == "non":
#            print("💳 Direction la caisse. Merci !")
#            break
#        else:
#            state["user_goal"] = f" {answer}"
#            state["plan"] = []
#            state["current_step"] = 0
#            state["finished"] = False
#            state["awaiting_user_input"] = False

