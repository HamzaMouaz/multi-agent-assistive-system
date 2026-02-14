(define (domain assist-supermarket)
  (:requirements :strips :typing)
  (:types location product person)
  (:predicates
    (at ?l - location)
    (product-at ?p - product ?l - location)
    (person-at ?per - person ?l - location)
    (product-detected ?p - product)
    (emotion-checked ?per - person)
  )

  (:action navigate
    :parameters (?from - location ?to - location)
    :precondition (at ?from)
    :effect (and (not (at ?from)) (at ?to))
  )

  (:action detect-product
    :parameters (?p - product ?l - location)
    :precondition (and (at ?l) (product-at ?p ?l))
    :effect (product-detected ?p)
  )

  (:action detect-emotion
    :parameters (?per - person ?l - location)
    :precondition (and (at ?l) (person-at ?per ?l))
    :effect (emotion-checked ?per)
  )
)