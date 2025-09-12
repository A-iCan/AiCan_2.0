#!/usr/bin/env bash
# Input Validation and Security Module - SOLID compliant
# Single Responsibility: Comprehensive input validation and security checks
# Follows OWASP security guidelines and Google security best practices

set -euo pipefail

# Load dependencies (Dependency Inversion Principle)
source "$(dirname "${BASH_SOURCE[0]}")/logging.sh" 2>/dev/null || {
    echo "[ERROR] Failed to load logging.sh dependency" >&2
    exit 1
}

# Validation Constants (Interface Segregation)
declare -r MAX_STRING_LENGTH=1000
declare -r MAX_PATH_LENGTH=4096
declare -r MAX_URL_LENGTH=2048
declare -r MAX_EMAIL_LENGTH=254
declare -r MAX_COMMAND_LENGTH=1000

# Security whitelist patterns
declare -A ALLOWED_PATTERNS=(
    ["file_extension"]="^\.(sh|yaml|yml|json|txt|md|log)$"
    ["command_name"]="^[a-zA-Z0-9_-]+$"
    ["config_key"]="^[a-zA-Z0-9_./-]+$"
    ["homebrew_formula"]="^[a-zA-Z0-9_/-]+$"
    ["github_repo"]="^[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+$"
)

# Common malicious patterns (security scanning)
declare -A MALICIOUS_PATTERNS=(
    ["command_injection"]="[;&|`$()]"
    ["path_traversal"]="\\.\\./"
    ["shell_metachar"]="[;&|><]"
    ["script_injection"]="<script|javascript:|data:"
    ["sql_injection"]="union.*select|drop.*table|insert.*into"
)

# Validation Interface (Open/Closed Principle)
validate_string() {
    local value="$1"
    local max_length="${2:-$MAX_STRING_LENGTH}"
    local pattern="${3:-}"
    local field_name="${4:-input}"
    
    # Null/empty check
    if [[ -z "$value" ]]; then
        log_security "Empty value validation failed" "medium" "Field: $field_name"
        return 1
    fi
    
    # Length validation
    if [[ ${#value} -gt $max_length ]]; then
        log_security "String length validation failed" "medium" "Field: $field_name, Length: ${#value}, Max: $max_length"
        return 1
    fi
    
    # Pattern validation if provided
    if [[ -n "$pattern" ]] && ! [[ "$value" =~ $pattern ]]; then
        log_security "Pattern validation failed" "medium" "Field: $field_name, Pattern: $pattern"
        return 1
    fi
    
    # Security scan for malicious patterns
    scan_for_malicious_patterns "$value" "$field_name" || return 1
    
    log_debug "String validation passed" "Field: $field_name, Length: ${#value}"
    return 0
}

# File path validation with security checks
validate_file_path() {
    local file_path="$1"
    local must_exist="${2:-false}"
    local allowed_extensions="${3:-}"
    
    # Basic string validation
    validate_string "$file_path" "$MAX_PATH_LENGTH" "" "file_path" || return 1
    
    # Path traversal protection
    if [[ "$file_path" =~ \.\./|^\/ ]]; then
        log_security "Path traversal attempt detected" "high" "Path: $file_path"
        return 1
    fi
    
    # Normalize path and check for suspicious patterns
    local normalized_path
    normalized_path=$(realpath -m "$file_path" 2>/dev/null) || {
        log_security "Path normalization failed" "medium" "Path: $file_path"
        return 1
    }
    
    # Ensure path is within allowed directories
    if ! is_path_within_allowed_directories "$normalized_path"; then
        log_security "Path outside allowed directories" "high" "Path: $normalized_path"
        return 1
    fi
    
    # Extension validation
    if [[ -n "$allowed_extensions" ]]; then
        local file_ext="${file_path##*.}"
        if [[ "$allowed_extensions" != *"$file_ext"* ]]; then
            log_security "File extension not allowed" "medium" "Path: $file_path, Extension: $file_ext"
            return 1
        fi
    fi
    
    # Existence check
    if [[ "$must_exist" == "true" ]] && [[ ! -f "$file_path" ]]; then
        log_error "Required file does not exist: $file_path"
        return 1
    fi
    
    log_debug "File path validation passed" "Path: $file_path"
    return 0
}

# URL validation with security checks
validate_url() {
    local url="$1"
    local allowed_schemes="${2:-https http}"
    local allowed_domains="${3:-}"
    
    # Basic string validation
    validate_string "$url" "$MAX_URL_LENGTH" "" "url" || return 1
    
    # URL format validation
    local url_pattern='^https?://[a-zA-Z0-9.-]+(/.*)?$'
    if ! [[ "$url" =~ $url_pattern ]]; then
        log_security "URL format validation failed" "medium" "URL: $url"
        return 1
    fi
    
    # Extract scheme and domain
    local scheme domain
    scheme=$(echo "$url" | cut -d':' -f1)
    domain=$(echo "$url" | cut -d'/' -f3)
    
    # Scheme validation
    if [[ "$allowed_schemes" != *"$scheme"* ]]; then
        log_security "URL scheme not allowed" "medium" "URL: $url, Scheme: $scheme"
        return 1
    fi
    
    # Domain whitelist validation
    if [[ -n "$allowed_domains" ]]; then
        local domain_allowed=false
        IFS=' ' read -ra DOMAINS <<< "$allowed_domains"
        for allowed_domain in "${DOMAINS[@]}"; do
            if [[ "$domain" == *"$allowed_domain" ]]; then
                domain_allowed=true
                break
            fi
        done
        
        if [[ "$domain_allowed" == false ]]; then
            log_security "URL domain not in whitelist" "high" "URL: $url, Domain: $domain"
            return 1
        fi
    fi
    
    # Check for suspicious URL patterns
    if [[ "$url" =~ (javascript:|data:|vbscript:|file:) ]]; then
        log_security "Suspicious URL scheme detected" "high" "URL: $url"
        return 1
    fi
    
    log_debug "URL validation passed" "URL: $url"
    return 0
}

# Email validation
validate_email() {
    local email="$1"
    
    # Basic string validation
    validate_string "$email" "$MAX_EMAIL_LENGTH" "" "email" || return 1
    
    # Email format validation (RFC 5322 simplified)
    local email_pattern='^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if ! [[ "$email" =~ $email_pattern ]]; then
        log_security "Email format validation failed" "medium" "Email: $email"
        return 1
    fi
    
    # Check for common email injection patterns
    if [[ "$email" =~ [;\r\n\t] ]]; then
        log_security "Email injection attempt detected" "high" "Email: $email"
        return 1
    fi
    
    log_debug "Email validation passed" "Email: $email"
    return 0
}

# Command validation for shell execution
validate_command() {
    local command="$1"
    local allowed_commands="${2:-}"
    local strict_mode="${3:-true}"
    
    # Basic string validation
    validate_string "$command" "$MAX_COMMAND_LENGTH" "" "command" || return 1
    
    # Extract command name (first word)
    local command_name
    command_name=$(echo "$command" | awk '{print $1}')
    
    # Command name validation
    if ! [[ "$command_name" =~ ${ALLOWED_PATTERNS["command_name"]} ]]; then
        log_security "Command name validation failed" "high" "Command: $command_name"
        return 1
    fi
    
    # Whitelist validation if provided
    if [[ -n "$allowed_commands" ]]; then
        local command_allowed=false
        IFS=' ' read -ra COMMANDS <<< "$allowed_commands"
        for allowed_cmd in "${COMMANDS[@]}"; do
            if [[ "$command_name" == "$allowed_cmd" ]]; then
                command_allowed=true
                break
            fi
        done
        
        if [[ "$command_allowed" == false ]]; then
            log_security "Command not in whitelist" "high" "Command: $command_name"
            return 1
        fi
    fi
    
    # Strict mode security checks
    if [[ "$strict_mode" == "true" ]]; then
        # Check for command injection patterns
        if [[ "$command" =~ ${MALICIOUS_PATTERNS["command_injection"]} ]]; then
            log_security "Command injection attempt detected" "high" "Command: $command"
            return 1
        fi
        
        # Check for shell metacharacters
        if [[ "$command" =~ ${MALICIOUS_PATTERNS["shell_metachar"]} ]]; then
            log_security "Shell metacharacter detected" "medium" "Command: $command"
            return 1
        fi
    fi
    
    log_debug "Command validation passed" "Command: $command_name"
    return 0
}

# Configuration key validation
validate_config_key() {
    local key="$1"
    
    validate_string "$key" 100 "${ALLOWED_PATTERNS["config_key"]}" "config_key" || return 1
    
    # Additional checks for configuration keys
    if [[ "$key" =~ ^\.|\.$|\.\.+ ]]; then
        log_security "Invalid config key format" "medium" "Key: $key"
        return 1
    fi
    
    log_debug "Config key validation passed" "Key: $key"
    return 0
}

# Homebrew formula validation
validate_homebrew_formula() {
    local formula="$1"
    
    validate_string "$formula" 100 "${ALLOWED_PATTERNS["homebrew_formula"]}" "homebrew_formula" || return 1
    
    # Check against known malicious or deprecated formulas
    local dangerous_formulas=("rm" "sudo" "su" "chmod" "chown")
    for dangerous in "${dangerous_formulas[@]}"; do
        if [[ "$formula" == "$dangerous" ]]; then
            log_security "Dangerous Homebrew formula detected" "high" "Formula: $formula"
            return 1
        fi
    done
    
    log_debug "Homebrew formula validation passed" "Formula: $formula"
    return 0
}

# GitHub repository validation
validate_github_repo() {
    local repo="$1"
    
    validate_string "$repo" 100 "${ALLOWED_PATTERNS["github_repo"]}" "github_repo" || return 1
    
    # Additional GitHub-specific checks
    local owner repo_name
    owner=$(echo "$repo" | cut -d'/' -f1)
    repo_name=$(echo "$repo" | cut -d'/' -f2)
    
    if [[ ${#owner} -lt 1 ]] || [[ ${#repo_name} -lt 1 ]]; then
        log_security "Invalid GitHub repository format" "medium" "Repo: $repo"
        return 1
    fi
    
    log_debug "GitHub repo validation passed" "Repo: $repo"
    return 0
}

# Scan for malicious patterns (Single Responsibility)
scan_for_malicious_patterns() {
    local value="$1"
    local field_name="$2"
    
    for pattern_name in "${!MALICIOUS_PATTERNS[@]}"; do
        local pattern="${MALICIOUS_PATTERNS[$pattern_name]}"
        if [[ "$value" =~ $pattern ]]; then
            log_security "Malicious pattern detected: $pattern_name" "high" "Field: $field_name, Value: $value"
            return 1
        fi
    done
    
    return 0
}

# Check if path is within allowed directories
is_path_within_allowed_directories() {
    local path="$1"
    local allowed_dirs=(
        "$HOME/.aican-automation"
        "$(pwd)"
        "/tmp/aican-automation"
        "/usr/local/var/log"
    )
    
    for allowed_dir in "${allowed_dirs[@]}"; do
        # Normalize allowed directory path
        local normalized_allowed
        normalized_allowed=$(realpath -m "$allowed_dir" 2>/dev/null) || continue
        
        # Check if path starts with allowed directory
        if [[ "$path" == "$normalized_allowed"* ]]; then
            return 0
        fi
    done
    
    return 1
}

# Network validation for CI/CD security
validate_network_access() {
    local host="$1"
    local port="${2:-443}"
    
    # Validate host format
    validate_string "$host" 253 "" "hostname" || return 1
    
    # Port validation
    if ! [[ "$port" =~ ^[0-9]+$ ]] || [[ $port -lt 1 ]] || [[ $port -gt 65535 ]]; then
        log_security "Invalid port number" "medium" "Port: $port"
        return 1
    fi
    
    # Private/internal network protection
    local private_patterns=(
        "^127\."          # Loopback
        "^10\."           # Private Class A
        "^192\.168\."     # Private Class C
        "^172\.(1[6-9]|2[0-9]|3[01])\."  # Private Class B
        "^169\.254\."     # Link-local
    )
    
    for pattern in "${private_patterns[@]}"; do
        if [[ "$host" =~ $pattern ]]; then
            log_security "Private network access attempt" "medium" "Host: $host"
            # Allow localhost for development but log it
            if [[ "$host" =~ ^127\.0\.0\.1$ ]]; then
                log_debug "Localhost access allowed" "Host: $host"
                return 0
            fi
            return 1
        fi
    done
    
    log_debug "Network access validation passed" "Host: $host, Port: $port"
    return 0
}

# Input sanitization (defensive programming)
sanitize_input() {
    local input="$1"
    local sanitization_type="${2:-basic}"
    
    case "$sanitization_type" in
        "basic")
            # Remove control characters and dangerous symbols
            echo "$input" | tr -d '\000-\037' | sed 's/[;&|`$(){}]//g'
            ;;
        "filename")
            # Sanitize for safe filename use
            echo "$input" | tr -cd '[:alnum:]._-' | cut -c1-255
            ;;
        "config_value")
            # Sanitize for configuration values
            echo "$input" | sed 's/[^a-zA-Z0-9._/-]//g'
            ;;
        *)
            log_error "Unknown sanitization type: $sanitization_type"
            echo "$input"
            ;;
    esac
}

# Validation summary for debugging
validation_summary() {
    log_info "Validation Module Status" "framework.validation"
    log_info "Security patterns loaded: ${#MALICIOUS_PATTERNS[@]}"
    log_info "Allowed patterns configured: ${#ALLOWED_PATTERNS[@]}"
    log_info "Maximum string length: $MAX_STRING_LENGTH"
    log_info "Maximum path length: $MAX_PATH_LENGTH"
}

# Initialize validation module
init_validation() {
    log_debug "Validation module initialized"
    
    # Load custom security patterns if available
    local custom_patterns_file
    custom_patterns_file=$(get_config "security.custom_patterns_file" "")
    
    if [[ -n "$custom_patterns_file" ]] && [[ -f "$custom_patterns_file" ]]; then
        source "$custom_patterns_file" || log_warning "Failed to load custom security patterns"
    fi
}

# Demo and testing when run directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    init_logging
    init_validation
    
    echo "Running validation tests..."
    
    # Test valid inputs
    validate_string "test_string" 50 && echo "✅ String validation passed"
    validate_file_path "./test.sh" false "sh" && echo "✅ File path validation passed"
    validate_url "https://github.com/user/repo" && echo "✅ URL validation passed"
    validate_email "test@example.com" && echo "✅ Email validation passed"
    validate_command "brew install yq" "brew" && echo "✅ Command validation passed"
    
    # Test malicious inputs (should fail)
    echo "Testing security patterns..."
    validate_string "test; rm -rf /" 50 && echo "❌ Should have failed" || echo "✅ Command injection blocked"
    validate_file_path "../../../etc/passwd" false && echo "❌ Should have failed" || echo "✅ Path traversal blocked"
    validate_url "javascript:alert(1)" && echo "❌ Should have failed" || echo "✅ XSS URL blocked"
    
    validation_summary
fi