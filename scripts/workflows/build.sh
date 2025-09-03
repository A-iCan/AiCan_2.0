#!/usr/bin/env bash
# build.sh - Build and package the project
# Creates distributable artifacts for deployment
# Copyright 2024 - AiCan Project

# Source common library
# shellcheck source=/dev/null
source "$(dirname "${BASH_SOURCE[0]}")/../lib/common.sh"

# ============================================================================
# CONFIGURATION
# ============================================================================
readonly BUILD_TYPE="${1:-release}"  # debug, release, production
readonly OUTPUT_DIR="${PROJECT_ROOT}/dist"
readonly BUILD_DIR="${PROJECT_ROOT}/build"
readonly VERSION_FILE="${PROJECT_ROOT}/VERSION"

# Exit codes
readonly EXIT_SUCCESS=0
readonly EXIT_BUILD_FAILED=1

# Build metadata
readonly BUILD_NUMBER="${BUILD_NUMBER:-local}"
readonly BUILD_TIMESTAMP="$(date -u +"%Y%m%d%H%M%S")"
readonly GIT_COMMIT="$(git rev-parse --short HEAD 2>/dev/null || echo "unknown")"
readonly GIT_BRANCH="$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "unknown")"

# ============================================================================
# PREPARATION
# ============================================================================
prepare::clean() {
  log::info "Cleaning previous builds..."
  
  rm -rf "${OUTPUT_DIR}"
  rm -rf "${BUILD_DIR}"
  
  mkdir -p "${OUTPUT_DIR}"
  mkdir -p "${BUILD_DIR}"
  
  log::success "Build directories prepared"
}

prepare::version() {
  log::info "Determining version..."
  
  local version="0.0.0"
  
  # Try to get version from various sources
  if [[ -f "${VERSION_FILE}" ]]; then
    version=$(cat "${VERSION_FILE}")
  elif [[ -f "${PROJECT_ROOT}/package.json" ]]; then
    version=$(jq -r '.version' "${PROJECT_ROOT}/package.json" 2>/dev/null || echo "0.0.0")
  elif git describe --tags --abbrev=0 &>/dev/null; then
    version=$(git describe --tags --abbrev=0)
  fi
  
  # Add build metadata for non-release builds
  if [[ "${BUILD_TYPE}" != "release" ]]; then
    version="${version}-${BUILD_TYPE}.${BUILD_NUMBER}"
  fi
  
  export BUILD_VERSION="${version}"
  log::success "Version: ${BUILD_VERSION}"
}

# ============================================================================
# PYTHON BUILD
# ============================================================================
build::python() {
  log::section "Building Python Package"
  
  if [[ ! -f "${PROJECT_ROOT}/setup.py" ]] && [[ ! -f "${PROJECT_ROOT}/pyproject.toml" ]]; then
    log::info "No Python package configuration found"
    return 0
  fi
  
  # Create virtual environment if needed
  if [[ ! -d "${PROJECT_ROOT}/.venv" ]]; then
    log::info "Creating virtual environment..."
    python3 -m venv .venv
  fi
  
  # Activate virtual environment
  # shellcheck source=/dev/null
  source .venv/bin/activate
  
  # Install build tools
  pip install --quiet --upgrade pip setuptools wheel build
  
  # Install dependencies
  if [[ -f "${PROJECT_ROOT}/requirements.txt" ]]; then
    log::info "Installing dependencies..."
    pip install -r requirements.txt
  fi
  
  # Build package
  log::info "Building Python package..."
  
  if [[ -f "${PROJECT_ROOT}/pyproject.toml" ]]; then
    python -m build --outdir "${OUTPUT_DIR}"
  else
    python setup.py sdist bdist_wheel --dist-dir "${OUTPUT_DIR}"
  fi
  
  # Create requirements lock file
  pip freeze > "${OUTPUT_DIR}/requirements.lock"
  
  log::success "Python package built"
  deactivate
}

# ============================================================================
# JAVASCRIPT/TYPESCRIPT BUILD
# ============================================================================
build::javascript() {
  log::section "Building JavaScript/TypeScript"
  
  if [[ ! -f "${PROJECT_ROOT}/package.json" ]]; then
    log::info "No package.json found"
    return 0
  fi
  
  # Install dependencies
  if [[ ! -d "${PROJECT_ROOT}/node_modules" ]]; then
    log::info "Installing dependencies..."
    npm ci || npm install
  fi
  
  # Run build script if exists
  if jq -e '.scripts.build' "${PROJECT_ROOT}/package.json" &>/dev/null; then
    log::info "Running npm build..."
    npm run build
    
    # Copy build output to dist
    if [[ -d "${PROJECT_ROOT}/build" ]]; then
      cp -r "${PROJECT_ROOT}/build/"* "${OUTPUT_DIR}/"
    elif [[ -d "${PROJECT_ROOT}/dist" ]] && [[ "${PROJECT_ROOT}/dist" != "${OUTPUT_DIR}" ]]; then
      cp -r "${PROJECT_ROOT}/dist/"* "${OUTPUT_DIR}/"
    fi
  else
    log::info "No build script defined in package.json"
  fi
  
  # Bundle for production if webpack config exists
  if [[ -f "${PROJECT_ROOT}/webpack.config.js" ]]; then
    log::info "Running webpack..."
    npx webpack --mode="${BUILD_TYPE}"
  fi
  
  # TypeScript compilation
  if [[ -f "${PROJECT_ROOT}/tsconfig.json" ]]; then
    log::info "Compiling TypeScript..."
    npx tsc
  fi
  
  # Create package tarball
  if [[ "${BUILD_TYPE}" == "release" ]] || [[ "${BUILD_TYPE}" == "production" ]]; then
    log::info "Creating package tarball..."
    npm pack --pack-destination="${OUTPUT_DIR}"
  fi
  
  log::success "JavaScript/TypeScript build complete"
}

# ============================================================================
# GO BUILD
# ============================================================================
build::go() {
  log::section "Building Go Binary"
  
  if [[ ! -f "${PROJECT_ROOT}/go.mod" ]]; then
    log::info "No go.mod found"
    return 0
  fi
  
  # Download dependencies
  log::info "Downloading Go dependencies..."
  go mod download
  go mod verify
  
  # Determine output binary name
  local binary_name
  binary_name=$(go list -m | cut -d/ -f3)
  
  # Build flags based on build type
  local build_flags=""
  local ldflags="-X main.Version=${BUILD_VERSION} -X main.BuildTime=${BUILD_TIMESTAMP} -X main.GitCommit=${GIT_COMMIT}"
  
  case "${BUILD_TYPE}" in
    release|production)
      build_flags="-trimpath"
      ldflags="${ldflags} -s -w"  # Strip debug info
      ;;
    debug)
      build_flags=""
      ;;
  esac
  
  # Build for multiple platforms
  local platforms=("darwin/amd64" "darwin/arm64" "linux/amd64" "linux/arm64")
  
  for platform in "${platforms[@]}"; do
    local GOOS="${platform%/*}"
    local GOARCH="${platform#*/}"
    local output="${OUTPUT_DIR}/${binary_name}-${GOOS}-${GOARCH}"
    
    if [[ "${GOOS}" == "windows" ]]; then
      output="${output}.exe"
    fi
    
    log::info "Building for ${GOOS}/${GOARCH}..."
    
    GOOS="${GOOS}" GOARCH="${GOARCH}" go build \
      ${build_flags} \
      -ldflags "${ldflags}" \
      -o "${output}" \
      ./...
  done
  
  log::success "Go binaries built"
}

# ============================================================================
# DOCKER BUILD
# ============================================================================
build::docker() {
  log::section "Building Docker Images"
  
  # Find Dockerfiles
  local dockerfiles=()
  while IFS= read -r -d '' file; do
    dockerfiles+=("${file}")
  done < <(find "${PROJECT_ROOT}" \
    -maxdepth 2 \
    -type f \
    -name "Dockerfile" \
    -print0)
  
  if [[ ${#dockerfiles[@]} -eq 0 ]]; then
    log::info "No Dockerfiles found"
    return 0
  fi
  
  if ! util::command_exists docker; then
    log::warning "Docker not installed - skipping Docker build"
    return 0
  fi
  
  # Check if Docker daemon is running
  if ! docker info &>/dev/null; then
    log::warning "Docker daemon not running - skipping Docker build"
    return 0
  fi
  
  for dockerfile in "${dockerfiles[@]}"; do
    local context_dir
    context_dir=$(dirname "${dockerfile}")
    
    local image_name="${PROJECT_NAME:-app}"
    local image_tag="${BUILD_VERSION}"
    
    log::info "Building Docker image from ${dockerfile}..."
    
    docker build \
      --file "${dockerfile}" \
      --tag "${image_name}:${image_tag}" \
      --tag "${image_name}:latest" \
      --build-arg VERSION="${BUILD_VERSION}" \
      --build-arg BUILD_TIME="${BUILD_TIMESTAMP}" \
      --build-arg GIT_COMMIT="${GIT_COMMIT}" \
      "${context_dir}"
    
    # Save image to tarball for distribution
    if [[ "${BUILD_TYPE}" == "release" ]] || [[ "${BUILD_TYPE}" == "production" ]]; then
      log::info "Saving Docker image to tarball..."
      docker save "${image_name}:${image_tag}" | gzip > "${OUTPUT_DIR}/${image_name}-${image_tag}.tar.gz"
    fi
  done
  
  log::success "Docker images built"
}

# ============================================================================
# DOCUMENTATION BUILD
# ============================================================================
build::docs() {
  log::section "Building Documentation"
  
  # Sphinx documentation (Python)
  if [[ -f "${PROJECT_ROOT}/docs/conf.py" ]]; then
    log::info "Building Sphinx documentation..."
    
    if util::command_exists sphinx-build; then
      sphinx-build -b html docs "${BUILD_DIR}/docs/html"
      
      # Create documentation archive
      tar -czf "${OUTPUT_DIR}/docs.tar.gz" -C "${BUILD_DIR}/docs" html
      log::success "Sphinx documentation built"
    else
      log::warning "Sphinx not installed - skipping documentation build"
    fi
  fi
  
  # JSDoc (JavaScript)
  if [[ -f "${PROJECT_ROOT}/jsdoc.json" ]] || [[ -f "${PROJECT_ROOT}/.jsdoc.json" ]]; then
    log::info "Building JSDoc documentation..."
    
    if [[ -f "${PROJECT_ROOT}/node_modules/.bin/jsdoc" ]]; then
      npx jsdoc -c jsdoc.json -d "${BUILD_DIR}/docs/jsdoc"
      log::success "JSDoc documentation built"
    fi
  fi
  
  # TypeDoc (TypeScript)
  if [[ -f "${PROJECT_ROOT}/typedoc.json" ]]; then
    log::info "Building TypeDoc documentation..."
    
    if [[ -f "${PROJECT_ROOT}/node_modules/.bin/typedoc" ]]; then
      npx typedoc
      log::success "TypeDoc documentation built"
    fi
  fi
  
  # GoDoc
  if [[ -f "${PROJECT_ROOT}/go.mod" ]] && util::command_exists godoc; then
    log::info "Generating GoDoc..."
    # Note: godoc typically runs as a server, so we just verify it works
    godoc -http=:6060 &
    local godoc_pid=$!
    sleep 2
    kill ${godoc_pid} 2>/dev/null
    log::success "GoDoc verified"
  fi
}

# ============================================================================
# CREATE ARTIFACTS
# ============================================================================
create::artifacts() {
  log::section "Creating Build Artifacts"
  
  # Create build info file
  cat > "${OUTPUT_DIR}/build-info.json" <<EOF
{
  "version": "${BUILD_VERSION}",
  "build_type": "${BUILD_TYPE}",
  "build_number": "${BUILD_NUMBER}",
  "build_time": "${BUILD_TIMESTAMP}",
  "git_commit": "${GIT_COMMIT}",
  "git_branch": "${GIT_BRANCH}",
  "platform": "$(util::get_os)",
  "architecture": "$(util::get_arch)"
}
EOF
  
  # Create checksums
  log::info "Generating checksums..."
  
  cd "${OUTPUT_DIR}" || exit 1
  
  if util::command_exists sha256sum; then
    sha256sum ./* > SHA256SUMS 2>/dev/null || true
  elif util::command_exists shasum; then
    shasum -a 256 ./* > SHA256SUMS 2>/dev/null || true
  fi
  
  cd - > /dev/null || exit 1
  
  # Create release archive
  if [[ "${BUILD_TYPE}" == "release" ]] || [[ "${BUILD_TYPE}" == "production" ]]; then
    log::info "Creating release archive..."
    
    local archive_name="${PROJECT_NAME:-app}-${BUILD_VERSION}-${BUILD_TIMESTAMP}.tar.gz"
    tar -czf "${archive_name}" -C "${OUTPUT_DIR}" .
    mv "${archive_name}" "${OUTPUT_DIR}/"
    
    log::success "Release archive created: ${archive_name}"
  fi
  
  log::success "Build artifacts created"
}

# ============================================================================
# BUILD REPORT
# ============================================================================
generate_report() {
  log::section "Build Summary"
  
  local artifact_count
  artifact_count=$(find "${OUTPUT_DIR}" -type f | wc -l)
  
  local total_size
  total_size=$(du -sh "${OUTPUT_DIR}" | cut -f1)
  
  cat <<EOF
${COLOR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${COLOR_RESET}
  Build Complete
${COLOR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${COLOR_RESET}

  Version:             ${BUILD_VERSION}
  Build Type:          ${BUILD_TYPE}
  Git Commit:          ${GIT_COMMIT}
  Git Branch:          ${GIT_BRANCH}
  
  Output Directory:    ${OUTPUT_DIR}
  Artifacts Created:   ${artifact_count}
  Total Size:          ${total_size}
  
${COLOR_CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${COLOR_RESET}
EOF
  
  # List artifacts
  log::info "Build artifacts:"
  find "${OUTPUT_DIR}" -type f -exec basename {} \; | sort
}

# ============================================================================
# MAIN EXECUTION
# ============================================================================
main() {
  log::info "Starting build process (${BUILD_TYPE})..."
  
  # Preparation
  prepare::clean
  prepare::version
  
  # Run builds based on what's present
  build::python
  build::javascript
  build::go
  build::docker
  build::docs
  
  # Create final artifacts
  create::artifacts
  
  # Generate report
  generate_report
  
  log::success "Build completed successfully!"
  exit ${EXIT_SUCCESS}
}

# Handle special prepare command
if [[ "${1}" == "--prepare" ]]; then
  log::info "Preparing build environment..."
  prepare::clean
  prepare::version
  exit ${EXIT_SUCCESS}
fi

# Run main function
main "$@"