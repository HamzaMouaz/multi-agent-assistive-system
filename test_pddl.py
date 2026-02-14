"""Simple test script for pyperplan"""

from pyperplan.pddl.parser import Parser
from pyperplan.planner import search


def run_planner(domain_file, problem_file):
    """Run pyperplan solver"""
    print(f"Loading domain from: {domain_file}")
    print(f"Loading problem from: {problem_file}")
    
    # Parse domain and problem
    parser = Parser(domain_file, problem_file)
    domain = parser.parse_domain()
    problem = parser.parse_problem(domain)
    
    print(f"Domain: {domain.name}")
    print(f"Problem: {problem.name}")
    
    # Search for plan
    plan = search(problem)
    return plan


if __name__ == "__main__":
    plan = run_planner("domain.pddl", "problem.pddl")
    
    if not plan:
        print("\n❌ Aucun plan trouvé!")
        print("Vérifie ton domain.pddl et problem.pddl")
    else:
        print(f"\n✅ Plan trouvé ({len(plan)} actions):")
        for i, action in enumerate(plan, 1):
            print(f"  {i}. {action}")



