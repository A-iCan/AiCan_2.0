package blueprint

deny contains msg if {
  input.appName == ""
  msg := "appName must be non-empty"
}

deny contains msg if {
  not re_match("^[a-z0-9]+(-[a-z0-9]+)*$", input.appName)
  msg := "appName must be kebab-case"
}

deny contains msg if {
  not input.sreRequirements.endpoints
  msg := "sreRequirements.endpoints missing"
}

deny contains msg if {
  not contains(input.sreRequirements.endpoints, "/live")
  msg := "must expose /live"
}

deny contains msg if {
  not contains(input.sreRequirements.endpoints, "/ready")
  msg := "must expose /ready"
}

deny contains msg if {
  not contains(input.sreRequirements.endpoints, "/metrics")
  msg := "must expose /metrics"
}
