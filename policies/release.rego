package pipeline
deny[msg] {
  input.artifacts.sbom == false
  msg := "SBOM is required before release"
}