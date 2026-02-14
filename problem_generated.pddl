(define (problem assist-task)
  (:domain assist-supermarket)
  (:objects
    entree caisse rayon-lait - location
    lait - product
    personne1 - person
  )
  (:init
    (at entree)
    (product-at lait rayon-lait)
    (person-at personne1 entree)
  )
  (:goal
    (and
      (product-detected lait) (at caisse)
    )
  )
)