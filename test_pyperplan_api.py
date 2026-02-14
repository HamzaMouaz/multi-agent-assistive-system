#!/usr/bin/env python3
"""Script pour tester et documenter l'API pyperplan"""

import sys
try:
    # Test 1: Import basique
    from pyperplan.pddl.parser import Parser
    print("✓ Parser importé avec succès")
    
    # Test 2: Initialiser Parser
    parser = Parser("domain.pddl", "problem.pddl")
    print("✓ Parser initialisé")
    
    # Test 3: Parser le domaine
    domain = parser.parse_domain()
    print("✓ Domaine parsé")
    
    # Test 4: Parser le problème
    problem = parser.parse_problem(domain)
    print("✓ Problème parsé")
    
    print(f"\nDomain: {domain}")
    print(f"Problem: {problem}")
    
    # Test 5: Chercher plan
    from pyperplan.planner import search
    plan = search(problem)
    print(f"✓ Plan trouvé: {plan}")
    if plan:
        for action in plan:
            print(f"  - {action}")
    
except Exception as e:
    print(f"✗ Erreur: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
