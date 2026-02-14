from pathlib import Path
import subprocess
import tempfile
from typing import List, Dict
from dataclasses import dataclass
from ollama import chat


# =========================
# Structures de données
# =========================

@dataclass
class ParsedRequest:
    task_type: str        # "product" ou "emotion"
    product: str = "produit"
    rayon: str = "rayon-lait"
    need_weigh: str = ""  # "(need-weigh X)" si fruits/légumes, sinon ""


# Rayons disponibles
RAYONS_LIST = [
    "rayon-lait",
    "rayon-cafe",
    "rayon-pates",
    "rayon-fruits",
    "rayon-legumes",
    "rayon-boissons",
]

# Mapping rapide mots-clés → rayon
KEYWORD_TO_RAYON: Dict[str, str] = {
    "lait": "rayon-lait", "crème": "rayon-lait",
    "café": "rayon-cafe", "cafe": "rayon-cafe", "thé": "rayon-cafe",
    "pâtes": "rayon-pates", "pates": "rayon-pates", "riz": "rayon-pates",
    "fruits": "rayon-fruits", "pommes": "rayon-fruits", "bananes": "rayon-fruits",
    "légumes": "rayon-legumes", "legumes": "rayon-legumes", "carottes": "rayon-legumes",
    "eau": "rayon-boissons", "soda": "rayon-boissons", "jus": "rayon-boissons",
}


# =========================
# PDDL : domaine & template
# =========================

DOMAIN_PDDL = """
(define (domain supermarche-assistance)
  (:requirements :strips :typing)
  (:types location product person)
  (:predicates
    (at ?l - location)
    (product-at ?p - product ?l - location)
    (person-at ?per - person ?l - location)
    (product-detected ?p - product)
    (emotion-checked ?per - person)
    (paid ?p - product)
    (need-weigh ?p - product)
    (in-cart ?p - product)
  )

  ;; Déplacement générique
  (:action navigate
    :parameters (?from ?to - location)
    :precondition (at ?from)
    :effect (and (not (at ?from)) (at ?to))
  )

  ;; Détection produit
  (:action detect-product
    :parameters (?p - product ?l - location)
    :precondition (and (at ?l) (product-at ?p ?l))
    :effect (product-detected ?p)
  )

  ;; Prendre le produit
  (:action take-product
    :parameters (?p - product ?l - location)
    :precondition (and (at ?l) (product-detected ?p) (product-at ?p ?l))
    :effect (and (not (product-at ?p ?l)) (in-cart ?p))
  )

  ;; Peser (fruits/légumes)
  (:action weigh-product
    :parameters (?p - product)
    :precondition (and (in-cart ?p) (need-weigh ?p) (at balance))
    :effect (not (need-weigh ?p))
  )

  ;; Détection émotion : UNE SEULE ACTION, UN SEUL PARAMÈTRE (personne)
  (:action detect-emotion
    :parameters (?per - person)
    :precondition (person-at ?per entree)
    :effect (emotion-checked ?per)
  )

  ;; Paiement
  (:action pay-product
    :parameters (?p - product)
    :precondition (and (in-cart ?p) (at caisse))
    :effect (paid ?p)
  )
)
""".strip()


PROBLEM_TEMPLATE = """
(define (problem mission)
  (:domain supermarche-assistance)
  (:objects
    entree balance caisse {rayon} - location
    {product} - product
    personne1 - person
  )
  (:init
    (at entree)
    (product-at {product} {rayon})
    {need_weigh}
    (person-at personne1 entree)
  )
  (:goal
    (and {goals})
  )
)
""".strip()


# =========================
# Fonctions LLM
# =========================

def ask_llm(prompt: str) -> str:
    response = chat(
        model="qwen3-vl:235b-cloud",
        messages=[{"role": "user", "content": prompt}],
    )
    return response["message"]["content"].strip()


def classify_task_type(text: str) -> str:
    """Retourne 'product' ou 'emotion'."""
    prompt = f"""
Tu es un classifieur pour un assistant de supermarché.
Décide si la demande utilisateur parle de :
- achat ou recherche de PRODUITS → réponds exactement : product
- analyse ou détection d'ÉMOTION d'une personne → réponds exactement : emotion

Réponds UNIQUEMENT par 'product' ou 'emotion' en minuscules, sans ponctuation.
Demande utilisateur: "{text}"
"""
    res = ask_llm(prompt).lower()
    if "emotion" in res:
        return "emotion"
    if "product" in res:
        return "product"
    return "product"


def llm_extract_product(text: str) -> str:
    """Extrait un nom de produit propre via le LLM quand les keywords ne suffisent pas."""
    prompt = f"""
Tu aides un client dans un supermarché.
À partir de la phrase suivante, extrais UNIQUEMENT le nom DU PRODUIT PRINCIPAL à acheter.
Contraintes:
- Pas de phrase complète.
- Pas de déterminant (pas "du", "de la", etc.).
- Renvoie un seul mot ou une très courte expression.
- Pas de guillemets.

Phrase: "{text}"
Réponse:
"""
    return ask_llm(prompt).lower().strip()


def llm_choose_rayon(product: str) -> str:
    """Choisit le meilleur rayon pour un produit donné."""
    rayons_str = ", ".join(RAYONS_LIST)
    prompt = f"""
Tu es un expert en organisation de rayons dans un supermarché.

Rayons disponibles :
- rayon-lait : laits, crèmes, produits laitiers basiques
- rayon-cafe : cafés, thés, boissons chaudes
- rayon-pates : pâtes, riz, semoule, féculents secs
- rayon-fruits : fruits frais
- rayon-legumes : légumes frais
- rayon-boissons : eaux, jus, sodas, boissons froides

Tâche :
Pour le produit suivant: "{product}"
choisis le rayon le PLUS approprié dans cette liste : {rayons_str}

CONTRAINTES :
- Réponds UNIQUEMENT par un des identifiants EXACTS de rayon (ex: rayon-lait).
- Aucun texte en plus, aucun commentaire.

Réponse:
"""
    rayon = ask_llm(prompt).strip()
    if rayon not in RAYONS_LIST:
        rayon = "rayon-pates"
    return rayon


# =========================
# Parsing de la demande
# =========================

def parse_user_request(text: str) -> ParsedRequest:
    """Détecte type de tâche, produit, rayon et besoin de pesée."""
    task_type = classify_task_type(text)
    lowered = text.lower()
    product, rayon = "produit", RAYONS_LIST[0]
    need_weigh = ""

    if task_type == "product":
        # 1. Mapping direct par mots-clés
        for keyword, r in KEYWORD_TO_RAYON.items():
            if keyword in lowered:
                product = keyword.replace("é", "e")
                rayon = r
                if keyword in ["fruits", "légumes", "legumes", "pommes", "bananes", "carottes"]:
                    need_weigh = f"(need-weigh {product})"
                break
        else:
            # 2. Aucun keyword → extraction produit via LLM
            product = llm_extract_product(text)
            # 3. Rayon via LLM
            rayon = llm_choose_rayon(product)

        # 4. Heuristique pour pesée
        if any(w in product for w in ["pomme", "banane", "tomate", "carotte", "orange"]):
            need_weigh = f"(need-weigh {product})"

    # Pour 'emotion', on garde product par défaut, rayon importe peu
    return ParsedRequest(task_type=task_type, product=product, rayon=rayon, need_weigh=need_weigh)


# =========================
# Génération du problème PDDL
# =========================

def build_problem_pddl(parsed: ParsedRequest) -> str:
    if parsed.task_type == "product":
        goals = f"(paid {parsed.product})"
    else:
        goals = "(emotion-checked personne1)"

    return PROBLEM_TEMPLATE.format(
        rayon=parsed.rayon,
        product=parsed.product,
        need_weigh=parsed.need_weigh,
        goals=goals,
    )


# =========================
# Appel du planner (pyperplan)
# =========================

def run_pddl_planner(domain_content: str, problem_content: str,
                     product: str, rayon: str, task_type: str) -> List[str]:
    with tempfile.TemporaryDirectory() as tmpdir:
        domain_path = Path(tmpdir) / "domain.pddl"
        problem_path = Path(tmpdir) / "problem.pddl"
        domain_path.write_text(domain_content, encoding="utf-8")
        problem_path.write_text(problem_content, encoding="utf-8")

        try:
            result = subprocess.run(
                ["pyperplan", str(domain_path), str(problem_path)],
                check=False, capture_output=True, text=True
            )
            print("=== PYPERPLAN STDOUT ===")
            print(result.stdout)
            print("=== PYPERPLAN STDERR ===")
            print(result.stderr)
            if result.returncode == 0:
                soln_path = problem_path.with_suffix(".soln")
                if soln_path.exists():
                    return [
                        line.strip()
                        for line in soln_path.read_text().splitlines()
                        if line.strip()
                    ]
            else:
                print("⚠️ pyperplan a échoué, code:", result.returncode)
        except FileNotFoundError:
            print("❌ pyperplan non trouvé (pip install pyperplan)")

    # Fallback logique si aucun plan trouvé
    print("⚠️ Aucun plan trouvé, fallback logique simple.")
    if task_type == "emotion":
        # Une seule action avec un seul paramètre (personne1)
        return [
            "detect-emotion(personne1)",
        ]
    else:
        return [
            f"navigate(entree, {rayon})",
            f"detect-product({product}, {rayon})",
            f"take-product({product}, {rayon})",
            f"navigate({rayon}, caisse)",
            f"pay-product({product})",
        ]


# =========================
# Main pour test CLI
# =========================

def main() -> None:
    request = input("Entrez la demande utilisateur: ").strip()
    parsed = parse_user_request(request)
    print(f"[DEBUG] Parsed: {parsed}")

    problem_pddl = build_problem_pddl(parsed)
    print("\n📁 PROBLEM PDDL généré:\n")
    print(problem_pddl)

    plan = run_pddl_planner(
        DOMAIN_PDDL,
        problem_pddl,
        product=parsed.product,
        rayon=parsed.rayon,
        task_type=parsed.task_type,
    )

    print("\n--- PLAN PDDL ---")
    for step in plan:
        print(step)


if __name__ == "__main__":
    main()

