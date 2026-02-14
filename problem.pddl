(define (problem assist-task-XXX)
  (:domain assist-supermarket)

  (:objects
    entree rayon-lait rayon-cafe caisse
    lait cafe
    client1
  )

  (:init
    (at entree)
    (product-at lait rayon-lait)
    (product-at cafe rayon-cafe)
  )

  (:goal
    (and
      ;; SECTION À ADAPTER SELON LA DEMANDE UTILISATEUR
      ;; Prédicats autorisés:
      ;; - (product-detected <produit>)  où <produit> in {lait, cafe}
      ;; - (emotion-checked <personne>)  où <personne> = client1
      ;; - (paid <produit>)              où <produit> in {lait, cafe}
    )
  )
)
