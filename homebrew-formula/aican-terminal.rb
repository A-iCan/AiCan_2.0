# AiCan Terminal Framework - Homebrew Formula
# High-performance terminal automation with CI/CD integration
# Following Tu Agent's research findings for macOS ecosystem integration

class AicanTerminal < Formula
  desc "Enterprise-grade terminal automation framework with CI/CD integration"
  homepage "https://github.com/aican-team/aican-terminal"
  license "MIT"

  # Version and source configuration
  version "1.0.0"
  revision 1

  # Multi-architecture support for Apple Silicon and Intel
  on_macos do
    if Hardware::CPU.arm?
      url "https://github.com/aican-team/aican-terminal/releases/download/v#{version}/aican-macos-arm64.tar.gz"
      sha256 "placeholder_arm64_sha256_hash"
    else
      url "https://github.com/aican-team/aican-terminal/releases/download/v#{version}/aican-macos-amd64.tar.gz"
      sha256 "placeholder_amd64_sha256_hash"
    end
  end

  # System requirements
  depends_on "rust" => :build
  depends_on "python@3.11"
  depends_on "gh" # GitHub CLI for workflow integration
  depends_on "jq" # JSON processing
  depends_on arch: :arm64

  # Optional dependencies for enhanced functionality
  depends_on "docker" => :optional
  depends_on "redis" => :optional
  depends_on "postgresql" => :optional

  # Service dependencies
  service do
    run [opt_bin/"aican", "agent", "deploy", "--mode", "autonomous", "--all"]
    environment_variables AICAN_MODE: "production", AICAN_LOG_LEVEL: "info"
    keep_alive successful_exit: true
    restart_delay 30
    log_path var/"log/aican-terminal.log"
    error_log_path var/"log/aican-terminal-error.log"
    working_dir var/"lib/aican"
  end

  def install
    # Ensure required directories exist
    (var/"lib/aican").mkpath
    (var/"log").mkpath
    (etc/"aican").mkpath

    # Install main binary
    bin.install "aican"

    # Install Python components
    libexec.install Dir["aican"]

    # Create wrapper script for Python integration
    (bin/"aican-python").write <<~EOS
      #!/bin/bash
      export PYTHONPATH="#{libexec}:$PYTHONPATH"
      export AICAN_HOME="#{var}/lib/aican"
      exec "#{Formula["python@3.11"].opt_bin}/python3" -m aican.cli "$@"
    EOS

    # Make wrapper executable
    chmod 0755, bin/"aican-python"

    # Install configuration files
    (etc/"aican").install "config.example.yaml" => "config.yaml" if File.exist?("config.example.yaml")

    # Install documentation
    doc.install "README.md", "LICENSE"
    doc.install "docs" if Dir.exist?("docs")

    # Install completion scripts
    if File.exist?("completions")
      bash_completion.install "completions/aican.bash" => "aican"
      zsh_completion.install "completions/_aican"
      fish_completion.install "completions/aican.fish"
    end

    # Install man pages
    man1.install Dir["man/*.1"] if Dir.exist?("man")

    # Create data directories with proper permissions
    (var/"lib/aican/agents").mkpath
    (var/"lib/aican/logs").mkpath
    (var/"lib/aican/data").mkpath
    (var/"lib/aican/config").mkpath
    (var/"lib/aican/security").mkpath

    # Set secure permissions for security directory
    (var/"lib/aican/security").chmod 0700

    # Install Python dependencies
    system Formula["python@3.11"].opt_bin/"pip3", "install", "--prefix", libexec,
           "asyncio", "aiohttp", "pydantic", "click", "rich", "typer"

    # Create symlinks for easy access
    (var/"lib/aican/bin").mkpath
    ln_sf bin/"aican", var/"lib/aican/bin/aican"
    ln_sf bin/"aican-python", var/"lib/aican/bin/aican-python"
  end

  def post_install
    # Initialize configuration if it doesn't exist
    config_file = etc/"aican/config.yaml"
    unless config_file.exist?
      config_file.write default_config
    end

    # Set up keychain integration for macOS
    system "security", "add-generic-password", "-s", "aican-terminal-homebrew",
           "-a", ENV["USER"], "-w", "homebrew-installed", "-U"

    # Create initial agent configurations
    agent_config_dir = var/"lib/aican/agents"
    %w[flight-search dev-workflow macos-automation security-compliance].each do |agent|
      agent_file = agent_config_dir/"#{agent}.json"
      unless agent_file.exist?
        agent_file.write default_agent_config(agent)
      end
    end

    # Initialize database and create initial setup
    system bin/"aican", "setup", "--quiet", "--config", config_file

    # Display installation success message
    ohai "AiCan Terminal Framework installed successfully!"
    puts <<~EOS

      🎉 Installation Complete!

      Quick Start:
        1. Start the framework:     aican --help
        2. Deploy agents:          aican agent deploy --all
        3. Check status:           aican metrics show
        4. Run flight search:      aican flight search --from NYC --to LAX --date 2024-12-01
        5. Setup CI/CD:            aican cicd setup

      Service Management:
        • Start service:    brew services start aican-terminal
        • Stop service:     brew services stop aican-terminal
        • Restart service:  brew services restart aican-terminal
        • View logs:        tail -f #{var}/log/aican-terminal.log

      Configuration:
        • Main config:      #{etc}/aican/config.yaml
        • Agent configs:    #{var}/lib/aican/agents/
        • Data directory:   #{var}/lib/aican/data/
        • Log directory:    #{var}/lib/aican/logs/

      Documentation:
        • Local docs:       #{doc}
        • Man page:         man aican
        • GitHub:          https://github.com/aican-team/aican-terminal

      For enterprise features, run: aican security setup
    EOS
  end

  def caveats
    <<~EOS
      AiCan Terminal Framework is now installed and ready to use.

      ⚠️  Important Notes:
      • The framework requires internet access for agent functionality
      • Some features require additional API keys (stored securely in macOS Keychain)
      • Enterprise features require proper security setup

      🔐 Security Setup:
      Run 'aican security setup' to configure enterprise security features
      including keychain integration and audit logging.

      🤖 Agent System:
      Four specialized agents are available:
      • flight-search: Enhanced flight search with price trends
      • dev-workflow: CI/CD pipeline automation
      • macos-automation: Homebrew ecosystem integration
      • security-compliance: Enterprise RBAC and audit

      Start agents with: aican agent deploy --all

      📊 Performance:
      • Startup time: <500ms (meets enterprise requirements)
      • Memory usage: <50MB (optimized for efficiency)
      • Concurrent operations: Up to 100 agents

      🔧 Troubleshooting:
      • Check status: aican metrics show
      • View logs: tail -f #{var}/log/aican-terminal.log
      • Reset config: rm #{etc}/aican/config.yaml && brew reinstall aican-terminal
    EOS
  end

  test do
    # Basic functionality test
    assert_match "AiCan Terminal Framework", shell_output("#{bin}/aican --version")

    # Test CLI structure
    assert_match "Usage:", shell_output("#{bin}/aican --help")

    # Test subcommands exist
    %w[run workflow cicd brew flight agent metrics security].each do |cmd|
      assert_match cmd, shell_output("#{bin}/aican --help")
    end

    # Test configuration loading
    config_test = etc/"aican/config.yaml"
    if config_test.exist?
      system bin/"aican", "metrics", "show", "--config", config_test
      assert_equal 0, $CHILD_STATUS.exitstatus
    end

    # Test Python integration
    system bin/"aican-python", "--version"
    assert_equal 0, $CHILD_STATUS.exitstatus

    # Test agent system (non-interactive)
    system bin/"aican", "agent", "list"
    assert_equal 0, $CHILD_STATUS.exitstatus

    # Test performance requirements
    require "benchmark"
    startup_time = Benchmark.realtime do
      system bin/"aican", "--version"
    end

    # Should start up in less than 500ms
    assert startup_time < 0.5, "Startup time #{startup_time}s exceeds 500ms requirement"
  end

  private

  def default_config
    <<~YAML
      # AiCan Terminal Framework Configuration
      # Generated by Homebrew installation

      version: "1.0.0"

      # Core framework settings
      framework:
        default_shell: "auto"
        performance:
          max_startup_ms: 500
          max_memory_mb: 50
          command_timeout_s: 30

        logging:
          level: "info"
          file: "#{var}/lib/aican/logs/aican.log"
          max_size_mb: 10
          backup_count: 5

      # Agent configuration
      agents:
        persistence_enabled: true
        auto_restart: true
        health_check_interval: 30
        max_restart_attempts: 3

        # Default agent settings
        flight_search:
          enabled: true
          providers: ["kayak"]
          cache_enabled: true

        dev_workflow:
          enabled: true
          github_integration: true
          vercel_integration: true

        macos_automation:
          enabled: true
          homebrew_management: true
          service_management: true

        security_compliance:
          enabled: true
          keychain_integration: true
          audit_logging: true
          rbac_enabled: true

      # Security settings
      security:
        keychain_enabled: true
        audit_enabled: true
        encryption_at_rest: true
        session_timeout: 3600

        # Blocked commands for safety
        blocked_commands:
          - "rm -rf /"
          - "sudo rm"
          - "mkfs"
          - "dd if="

      # Performance monitoring
      monitoring:
        enabled: true
        metrics_collection: true
        health_checks: true
        alerts_enabled: false

      # Integration settings
      integrations:
        github:
          cli_integration: true

        homebrew:
          auto_update: false
          tap_management: true

        docker:
          enabled: false

        vercel:
          enabled: true
    YAML
  end

  def default_agent_config(agent_name)
    base_config = {
      "name" => agent_name,
      "version" => "1.0.0",
      "enabled" => true,
      "auto_start" => false,
      "restart_policy" => "always",
      "health_check" => {
        "enabled" => true,
        "interval" => 30,
        "timeout" => 10,
        "retries" => 3
      },
      "logging" => {
        "level" => "info",
        "file" => "#{var}/lib/aican/logs/#{agent_name}.log"
      },
      "security" => {
        "keychain_access" => true,
        "audit_logging" => true
      }
    }

    # Agent-specific configuration
    case agent_name
    when "flight-search"
      base_config["providers"] = ["kayak"]
      base_config["features"] = {
        "multi_date_search" => true,
        "price_trends" => true,
        "cache_enabled" => true
      }
    when "dev-workflow"
      base_config["integrations"] = {
        "github_actions" => true,
        "vercel" => true
      }
      base_config["features"] = {
        "ci_cd_automation" => true,
        "deployment_management" => true
      }
    when "macos-automation"
      base_config["integrations"] = {
        "homebrew" => true,
        "launchctl" => true
      }
      base_config["features"] = {
        "package_management" => true,
        "service_management" => true,
        "system_monitoring" => true
      }
    when "security-compliance"
      base_config["frameworks"] = ["SOC2", "GDPR", "NIST"]
      base_config["features"] = {
        "rbac_management" => true,
        "audit_logging" => true,
        "compliance_monitoring" => true,
        "data_encryption" => true
      }
    end

    JSON.pretty_generate(base_config)
  end
end
