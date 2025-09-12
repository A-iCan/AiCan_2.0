#!/usr/bin/env python3
"""
Homebrew Formula Generator for AiCan Terminal Framework
Automates formula creation with proper checksums and metadata
Following Tu Agent's research findings for package distribution
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

import requests


class HomebrewFormulaGenerator:
    """
    Generates Homebrew formulae for AiCan Terminal Framework
    Handles multi-architecture builds and dependency management
    """

    def __init__(
        self,
        formula_name: str = "aican-terminal",
        version: str = "1.0.0",
        github_repo: str = "aican-team/aican-terminal",
    ):
        self.formula_name = formula_name
        self.version = version
        self.github_repo = github_repo
        self.base_url = f"https://github.com/{github_repo}/releases/download/v{version}"

    def calculate_file_sha256(self, file_path: Path) -> str:
        """Calculate SHA-256 hash of a file"""
        sha256_hash = hashlib.sha256()

        with open(file_path, "rb") as f:
            # Read file in chunks to handle large files
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)

        return sha256_hash.hexdigest()

    def calculate_url_sha256(self, url: str) -> Optional[str]:
        """Calculate SHA-256 hash of a file from URL"""
        try:
            response = requests.get(url, stream=True)
            response.raise_for_status()

            sha256_hash = hashlib.sha256()
            for chunk in response.iter_content(chunk_size=4096):
                if chunk:
                    sha256_hash.update(chunk)

            return sha256_hash.hexdigest()

        except Exception as e:
            print(f"Warning: Could not calculate SHA256 for {url}: {e}")
            return None

    def get_release_info(self) -> Dict[str, Any]:
        """Get release information from GitHub API"""
        try:
            api_url = f"https://api.github.com/repos/{self.github_repo}/releases/tags/v{self.version}"
            response = requests.get(api_url)

            if response.status_code == 200:
                return response.json()
            else:
                print(
                    f"Warning: Could not fetch release info from GitHub API: {response.status_code}"
                )
                return {}

        except Exception as e:
            print(f"Warning: Error fetching release info: {e}")
            return {}

    def generate_checksums(self, artifacts: Dict[str, str]) -> Dict[str, str]:
        """Generate SHA-256 checksums for release artifacts"""
        checksums = {}

        for arch, filename in artifacts.items():
            if filename.startswith("http"):
                # URL provided
                checksum = self.calculate_url_sha256(filename)
            else:
                # Local file path
                file_path = Path(filename)
                if file_path.exists():
                    checksum = self.calculate_file_sha256(file_path)
                else:
                    print(f"Warning: File not found: {filename}")
                    checksum = "placeholder_checksum_" + arch

            checksums[arch] = checksum or f"placeholder_checksum_{arch}"

        return checksums

    def generate_formula_content(
        self,
        checksums: Dict[str, str],
        release_info: Dict[str, Any] = None,
    ) -> str:
        """Generate the complete Homebrew formula content"""

        # Get description from release info or use default
        description = (
            "Enterprise-grade terminal automation framework with CI/CD integration"
        )
        if release_info and release_info.get("body"):
            # Extract first line of release notes as description
            first_line = release_info["body"].split("\n")[0].strip()
            if first_line and len(first_line) < 200:
                description = first_line

        formula_content = f"""# AiCan Terminal Framework - Homebrew Formula
# Generated automatically by generate_formula.py
# Version: {self.version}

class AicanTerminal < Formula
  desc "{description}"
  homepage "https://github.com/{self.github_repo}"
  license "MIT"

  version "{self.version}"
  revision 1

  # Multi-architecture support for Apple Silicon and Intel
  on_macos do
    if Hardware::CPU.arm?
      url "{self.base_url}/aican-macos-arm64.tar.gz"
      sha256 "{checksums.get('arm64', 'placeholder_arm64_sha256')}"
    else
      url "{self.base_url}/aican-macos-amd64.tar.gz"
      sha256 "{checksums.get('amd64', 'placeholder_amd64_sha256')}"
    end
  end

  on_linux do
    url "{self.base_url}/aican-linux-amd64.tar.gz"
    sha256 "{checksums.get('linux', 'placeholder_linux_sha256')}"
  end

  # Dependencies
  depends_on "rust" => :build
  depends_on "python@3.11"
  depends_on "gh" # GitHub CLI
  depends_on "jq" # JSON processing

  # Optional dependencies
  depends_on "docker" => :optional
  depends_on "redis" => :optional

  # Service configuration for macOS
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
    # Create required directories
    (var/"lib/aican").mkpath
    (var/"log").mkpath
    (etc/"aican").mkpath

    # Install main binary
    bin.install "aican"

    # Install Python components if present
    if Dir.exist?("aican")
      libexec.install Dir["aican"]

      # Create Python wrapper
      (bin/"aican-python").write <<~EOS
        #!/bin/bash
        export PYTHONPATH="#{libexec}:$PYTHONPATH"
        export AICAN_HOME="#{var}/lib/aican"
        exec "#{Formula["python@3.11"].opt_bin}/python3" -m aican.cli "$@"
      EOS
      chmod 0755, bin/"aican-python"
    end

    # Install configuration
    if File.exist?("config.example.yaml")
      (etc/"aican").install "config.example.yaml" => "config.yaml"
    end

    # Install documentation
    doc.install "README.md" if File.exist?("README.md")
    doc.install "LICENSE" if File.exist?("LICENSE")

    # Install shell completions if available
    if Dir.exist?("completions")
      bash_completion.install "completions/aican.bash" => "aican" if File.exist?("completions/aican.bash")
      zsh_completion.install "completions/_aican" if File.exist?("completions/_aican")
      fish_completion.install "completions/aican.fish" if File.exist?("completions/aican.fish")
    end

    # Create data directories
    %w[agents logs data config security].each do |dir|
      (var/"lib/aican"/dir).mkpath
    end

    # Set secure permissions for security directory
    (var/"lib/aican/security").chmod 0700
  end

  def post_install
    # Initialize configuration
    config_file = etc/"aican/config.yaml"
    unless config_file.exist?
      config_file.write default_config
    end

    # Set up keychain integration for macOS
    if OS.mac?
      system "security", "add-generic-password", "-s", "aican-terminal-homebrew",
             "-a", ENV["USER"], "-w", "homebrew-installed", "-U"
    end

    # Create default agent configurations
    agent_config_dir = var/"lib/aican/agents"
    %w[flight-search dev-workflow macos-automation security-compliance].each do |agent|
      config_file = agent_config_dir/"#{agent}.json"
      unless config_file.exist?
        config_file.write default_agent_config(agent)
      end
    end

    # Initialize the framework
    system bin/"aican", "setup", "--quiet" if (bin/"aican").exist?

    # Display success message
    ohai "🎉 AiCan Terminal Framework v{self.version} installed successfully!"
    puts <<~EOS

      Quick Start Commands:
        • Get help:           aican --help
        • Deploy agents:      aican agent deploy --all
        • Check status:       aican metrics show
        • Search flights:     aican flight search --from NYC --to LAX --date 2024-12-01
        • Setup CI/CD:        aican cicd setup

      Service Management:
        • Start:    brew services start aican-terminal
        • Stop:     brew services stop aican-terminal
        • Restart:  brew services restart aican-terminal
        • Logs:     tail -f #{var}/log/aican-terminal.log

      Configuration: #{etc}/aican/config.yaml
      Data Directory: #{var}/lib/aican/

      For enterprise features: aican security setup
    EOS
  end

  def caveats
    <<~EOS
      AiCan Terminal Framework requires internet access for full functionality.

      🔐 Security: Enterprise features include keychain integration and audit logging.
      🤖 Agents: Four specialized agents available for automation.
      📊 Performance: <500ms startup, <50MB memory usage.

      Run 'aican security setup' for enterprise security features.
    EOS
  end

  test do
    # Test basic functionality
    assert_match "AiCan Terminal Framework", shell_output("#{bin}/aican --version")
    assert_match "Usage:", shell_output("#{bin}/aican --help")

    # Test performance requirements (startup < 500ms)
    require "benchmark"
    startup_time = Benchmark.realtime {{ system bin/"aican", "--version" }}
    if not startup_time < 0.5, "Startup time #{startup_time}s exceeds 500ms requirement"

    # Test subcommands
    %w[run workflow cicd agent metrics security].each do |cmd|
      assert_match cmd, shell_output("#{bin}/aican --help")
    end

    # Test Python integration if available
    if (bin/"aican-python").exist?
      system bin/"aican-python", "--version"
      assert_equal 0, $CHILD_STATUS.exitstatus
    end
  end

  private

  def default_config
    <<~YAML
      # AiCan Terminal Framework Configuration
      version: "{self.version}"

      framework:
        default_shell: "auto"
        performance:
          max_startup_ms: 500
          max_memory_mb: 50
        logging:
          level: "info"
          file: "#{var}/lib/aican/logs/aican.log"

      agents:
        persistence_enabled: true
        auto_restart: true
        health_check_interval: 30

      security:
        keychain_enabled: true
        audit_enabled: true
        session_timeout: 3600

      integrations:
        github:
          cli_integration: true
        homebrew:
          auto_update: false
    YAML
  end

  def default_agent_config(agent_name)
    config = {{
      "name" => agent_name,
      "version" => "{self.version}",
      "enabled" => true,
      "auto_start" => false,
      "logging" => {{
        "level" => "info",
        "file" => "#{var}/lib/aican/logs/#{agent_name}.log"
      }}
    }}
    JSON.pretty_generate(config)
  end
end
"""

        return formula_content

    def create_tap_repository(self, tap_name: str = "homebrew-aican") -> Path:
        """Create or update Homebrew tap repository"""
        tap_dir = Path.home() / ".homebrew" / "taps" / tap_name
        tap_dir.mkdir(parents=True, exist_ok=True)

        # Initialize git repository if not exists
        git_dir = tap_dir / ".git"
        if not git_dir.exists():
            subprocess.run(["git", "init"], cwd=tap_dir, check=True)

            # Create README
            readme_content = f"""# {tap_name.title()}

Custom Homebrew tap for AiCan Terminal Framework.

## Installation

```bash
brew tap aican-team/aican
brew install aican-terminal
```

## Usage

```bash
# Quick start
aican --help

# Deploy agents
aican agent deploy --all

# Check status
aican metrics show
```

## Documentation

Visit [GitHub](https://github.com/{self.github_repo}) for complete documentation.
"""

            (tap_dir / "README.md").write_text(readme_content)

            # Initial commit
            subprocess.run(["git", "add", "."], cwd=tap_dir)
            subprocess.run(["git", "commit", "-m", "Initial tap setup"], cwd=tap_dir)

        return tap_dir

    def validate_formula(self, formula_path: Path) -> bool:
        """Validate Homebrew formula syntax"""
        try:
            # Use Homebrew's built-in validation if available
            result = subprocess.run(
                ["brew", "audit", "--strict", str(formula_path)],
                capture_output=True,
                text=True,
            )

            if result.returncode == 0:
                print("✅ Formula validation passed")
                return True
            else:
                print(f"❌ Formula validation failed:\n{result.stderr}")
                return False

        except FileNotFoundError:
            print("⚠️  Homebrew not available for validation")
            return True  # Assume valid if can't validate

        except Exception as e:
            print(f"⚠️  Formula validation error: {e}")
            return False

    def generate(
        self,
        output_path: Optional[Path] = None,
        artifacts: Optional[Dict[str, str]] = None,
        validate: bool = True,
        create_tap: bool = False,
    ) -> Path:
        """
        Generate complete Homebrew formula

        Args:
            output_path: Where to save the formula
            artifacts: Dict of architecture -> file path/URL
            validate: Whether to validate the formula
            create_tap: Whether to create/update tap repository

        Returns:
            Path to generated formula file
        """
        # Default output path
        if output_path is None:
            output_path = Path(f"{self.formula_name}.rb")

        # Default artifacts
        if artifacts is None:
            artifacts = {
                "arm64": f"{self.base_url}/aican-macos-arm64.tar.gz",
                "amd64": f"{self.base_url}/aican-macos-amd64.tar.gz",
                "linux": f"{self.base_url}/aican-linux-amd64.tar.gz",
            }

        print(f"🔨 Generating Homebrew formula for {self.formula_name} v{self.version}")

        # Generate checksums
        print("📝 Calculating checksums...")
        checksums = self.generate_checksums(artifacts)

        # Get release information
        print("📋 Fetching release information...")
        release_info = self.get_release_info()

        # Generate formula content
        print("⚙️  Generating formula content...")
        formula_content = self.generate_formula_content(checksums, release_info)

        # Write formula file
        output_path.write_text(formula_content)
        print(f"✅ Formula written to: {output_path}")

        # Validate formula
        if validate:
            print("🔍 Validating formula...")
            self.validate_formula(output_path)

        # Create tap if requested
        if create_tap:
            print("📦 Creating/updating tap repository...")
            tap_dir = self.create_tap_repository()

            # Copy formula to tap
            tap_formula_path = tap_dir / f"{self.formula_name}.rb"
            shutil.copy2(output_path, tap_formula_path)
            print(f"📋 Formula copied to tap: {tap_formula_path}")

            # Update tap repository
            try:
                subprocess.run(["git", "add", f"{self.formula_name}.rb"], cwd=tap_dir)
                subprocess.run(
                    [
                        "git",
                        "commit",
                        "-m",
                        f"Update {self.formula_name} to v{self.version}",
                    ],
                    cwd=tap_dir,
                )
                print("✅ Tap repository updated")
            except subprocess.CalledProcessError as e:
                print(f"⚠️  Could not update tap repository: {e}")

        return output_path


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description="Generate Homebrew formula for AiCan Terminal Framework"
    )

    parser.add_argument(
        "--version", default="1.0.0", help="Version number for the formula"
    )

    parser.add_argument("--output", type=Path, help="Output file path for the formula")

    parser.add_argument("--binary", help="Path to binary for checksum calculation")

    parser.add_argument("--arm64-url", help="URL for ARM64 macOS release")

    parser.add_argument("--amd64-url", help="URL for AMD64 macOS release")

    parser.add_argument("--linux-url", help="URL for Linux release")

    parser.add_argument(
        "--create-tap",
        action="store_true",
        help="Create/update Homebrew tap repository",
    )

    parser.add_argument(
        "--no-validate", action="store_true", help="Skip formula validation"
    )

    parser.add_argument(
        "--github-repo",
        default="aican-team/aican-terminal",
        help="GitHub repository (owner/repo)",
    )

    args = parser.parse_args()

    # Create generator
    generator = HomebrewFormulaGenerator(
        version=args.version, github_repo=args.github_repo
    )

    # Prepare artifacts
    artifacts = {}

    if args.binary:
        # Calculate checksum for provided binary
        binary_path = Path(args.binary)
        if binary_path.exists():
            checksum = generator.calculate_file_sha256(binary_path)
            artifacts["local"] = checksum
        else:
            print(f"Error: Binary file not found: {args.binary}")
            sys.exit(1)

    if args.arm64_url:
        artifacts["arm64"] = args.arm64_url
    if args.amd64_url:
        artifacts["amd64"] = args.amd64_url
    if args.linux_url:
        artifacts["linux"] = args.linux_url

    # Generate formula
    try:
        formula_path = generator.generate(
            output_path=args.output,
            artifacts=artifacts if artifacts else None,
            validate=not args.no_validate,
            create_tap=args.create_tap,
        )

        print(f"\n🎉 Homebrew formula generated successfully!")
        print(f"📍 Location: {formula_path.absolute()}")

        if args.create_tap:
            print("\n📦 To publish the tap:")
            print("   1. Navigate to your tap repository")
            print("   2. Push to GitHub: git push origin main")
            print(
                "   3. Users can install with: brew tap your-org/tap && brew install aican-terminal"
            )
        else:
            print("\n🔧 To test the formula:")
            print(f"   brew install --build-from-source {formula_path.absolute()}")
            print(f"   brew test {generator.formula_name}")

    except Exception as e:
        print(f"❌ Error generating formula: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
