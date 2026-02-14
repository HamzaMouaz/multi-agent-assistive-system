#!/usr/bin/env python3
"""Découvrir l'API correcte de pyperplan"""

try:
    import pyperplan
    print("pyperplan attributes:", dir(pyperplan))
    
    from pyperplan import planner
    print("\nplanner attributes:", dir(planner))
    
    from pyperplan.pddl.parser import Parser
    print("\nParser imported successfully")
    
    # Essayer de voir ce qui est disponible
    from pyperplan.planner import search_plan
    print("search_plan found!")
except ImportError as e:
    print(f"ImportError: {e}")
except Exception as e:
    print(f"Error: {e}")
