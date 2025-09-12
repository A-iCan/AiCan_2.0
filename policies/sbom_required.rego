package pipeline

deny[msg] {
  not input.artifacts.sbom
  msg := "SBOM is required for release"
}

deny[msg] {
  input.artifacts.sbom == false
  msg := "SBOM artifact must be present and valid"
}

warn[msg] {
  not input.security.trivy_scan
  msg := "Trivy security scan recommended"
}