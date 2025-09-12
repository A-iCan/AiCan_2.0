package blueprint

deny[msg] {
  input.appName == ""
  msg := "appName must be non-empty"
}

deny[msg] {
  not re_match("^[a-z0-9]+(-[a-z0-9]+)*$", input.appName)
  msg := "appName must be kebab-case"
}

deny[msg] {
  not input.sreRequirements.endpoints
  msg := "sreRequirements.endpoints missing"
}

deny[msg] {
  input.sreRequirements.endpoints
  not array_contains(input.sreRequirements.endpoints, "/live")
  msg := "must expose /live"
}

deny[msg] {
  input.sreRequirements.endpoints  
  not array_contains(input.sreRequirements.endpoints, "/ready")
  msg := "must expose /ready"
}

deny[msg] {
  input.sreRequirements.endpoints
  not array_contains(input.sreRequirements.endpoints, "/metrics")
  msg := "must expose /metrics"
}

# Helper function
array_contains(arr, item) {
  arr[_] == item
}
