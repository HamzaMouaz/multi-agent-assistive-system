#from typing import TypedDict, List, Optional
#
#class AgentState(TypedDict):
#    user_goal: str
#    plan: List[str]
#    current_step: int
#    event: Optional[str]          # ex: "CHECK_HUMAN_EMOTION"
#    emotion_checked: bool
#    reasoner: Optional[str]
#    finished: bool

from typing import TypedDict, List, Optional

class AgentState(TypedDict):
    user_goal: str
    plan: List[str]
    current_step: int
    event: Optional[str]
    emotion_checked: bool
    reasoner: Optional[str]
    finished: bool
    awaiting_user_input: bool   # 👈 NOUVEAU
