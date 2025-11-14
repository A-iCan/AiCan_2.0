package adsm

default allow = false

violation[msg] {
  input.request.kind.kind == "Deployment"
  risk := input.review.risk_level
  risk == "high"
  msg := sprintf("ADSM: high DRS blocks deploy (%v)", [risk])
}

allow {
  not violation[_]
}
