"""
Homebrew Integration System - macOS Distribution
==============================================

Custom Homebrew tap architecture with formula templates, version management,
automatic updates, and brew services integration.
"""

import hashlib
import json
import logging
import os
import subprocess
import tempfile
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .interfaces import IConfiguration


@dataclass
class FormulaMetadata:
    """Homebrew formula metadata."""

    name: str
    version: str
    homepage: str
    description: str
    license: str
    dependencies: List[str] = field(default_factory=list)
    build_dependencies: List[str] = field(default_factory=list)
    test_dependencies: List[str] = field(default_factory=list)
    conflicts: List[str] = field(default_factory=list)
    provides: List[str] = field(default_factory=list)


@dataclass
class ReleaseAsset:
    """Release asset information."""

    name: str
    url: str
    sha256: str
    size: int
    content_type: str


@dataclass
class ReleaseInfo:
    """Release information for formula."""

    version: str
    tag_name: str
    assets: List[ReleaseAsset]
    release_notes: str
    published_at: str
    prerelease: bool = False


class IFormulaGenerator(ABC):
    """Interface for formula generation - Single Responsibility."""

    @abstractmethod
    def generate_formula(self, metadata: FormulaMetadata, release: ReleaseInfo) -> str:
        """Generate Homebrew formula content."""
        pass

    @abstractmethod
    def validate_formula(self, formula_content: str) -> bool:
        """Validate formula syntax."""
        pass


class IReleaseManager(ABC):
    """Interface for release management - Single Responsibility."""

    @abstractmethod
    def get_latest_release(self, repository: str) -> Optional[ReleaseInfo]:
        """Get latest release information."""
        pass

    @abstractmethod
    def download_asset(self, asset: ReleaseAsset, destination: str) -> bool:
        """Download release asset."""
        pass

    @abstractmethod
    def calculate_sha256(self, file_path: str) -> str:
        """Calculate SHA256 hash of file."""
        pass


class ITapManager(ABC):
    """Interface for tap management - Single Responsibility."""

    @abstractmethod
    def create_tap(self, tap_name: str, repository_url: str) -> bool:
        """Create new Homebrew tap."""
        pass

    @abstractmethod
    def add_formula(
        self, tap_name: str, formula_name: str, formula_content: str
    ) -> bool:
        """Add formula to tap."""
        pass

    @abstractmethod
    def update_formula(
        self, tap_name: str, formula_name: str, formula_content: str
    ) -> bool:
        """Update existing formula in tap."""
        pass

    @abstractmethod
    def remove_formula(self, tap_name: str, formula_name: str) -> bool:
        """Remove formula from tap."""
        pass


class RubyFormulaGenerator(IFormulaGenerator):
    """Ruby DSL formula generator implementation."""

    def __init__(self):
        self._logger = logging.getLogger(__name__)

    def generate_formula(self, metadata: FormulaMetadata, release: ReleaseInfo) -> str:
        """Generate Homebrew formula in Ruby DSL."""

        # Find macOS asset
        macos_asset = self._find_macos_asset(release.assets)
        if not macos_asset:
            raise ValueError("No macOS asset found in release")

        # Generate formula template
        formula = f"""class {self._class_name(metadata.name)} < Formula
  desc "{metadata.description}"
  homepage "{metadata.homepage}"
  version "{metadata.version}"
  license "{metadata.license}"

  url "{macos_asset.url}"
  sha256 "{macos_asset.sha256}"

"""

        # Add dependencies
        if metadata.dependencies:
            for dep in metadata.dependencies:
                formula += f'  depends_on "{dep}"\n'
            formula += "\n"

        # Add build dependencies
        if metadata.build_dependencies:
            for dep in metadata.build_dependencies:
                formula += f'  depends_on "{dep}" => :build\n'
            formula += "\n"

        # Add test dependencies
        if metadata.test_dependencies:
            for dep in metadata.test_dependencies:
                formula += f'  depends_on "{dep}" => :test\n'
            formula += "\n"

        # Add conflicts
        if metadata.conflicts:
            for conflict in metadata.conflicts:
                formula += f'  conflicts_with "{conflict}"\n'
            formula += "\n"

        # Add installation method
        formula += """  def install
    bin.install "aican"

    # Install framework files
    libexec.install Dir["*"] - ["aican"]

    # Create wrapper script
    (bin/"aican").write <<~EOS
      #!/bin/bash
      exec "#{libexec}/aican" "$@"
    EOS

    # Install configuration files
    etc.install "config/aican.yaml" => "aican/aican.yaml" if File.exist?("config/aican.yaml")

    # Install man page
    man1.install "docs/aican.1" if File.exist?("docs/aican.1")
  end

"""

        # Add service definition if applicable
        if self._has_service_config(metadata):
            formula += """  service do
    run [opt_bin/"aican", "daemon", "--config", etc/"aican/aican.yaml"]
    keep_alive true
    log_path var/"log/aican.log"
    error_log_path var/"log/aican.error.log"
    environment_variables PATH: std_service_path_env
  end

"""

        # Add test method
        formula += """  test do
    system "#{bin}/aican", "--version"
    system "#{bin}/aican", "status"

    # Test configuration
    (testpath/"test.yaml").write <<~EOS
      framework:
        name: aican
        version: #{version}
    EOS

    system "#{bin}/aican", "--config", testpath/"test.yaml", "status"
  end
end
"""

        return formula

    def validate_formula(self, formula_content: str) -> bool:
        """Validate formula syntax using Ruby parser."""
        try:
            # Create temporary file
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".rb", delete=False
            ) as temp_file:
                temp_file.write(formula_content)
                temp_file.flush()

                # Use Ruby to check syntax
                result = subprocess.run(
                    ["ruby", "-c", temp_file.name], capture_output=True, text=True
                )

                # Clean up
                os.unlink(temp_file.name)

                return result.returncode == 0

        except Exception as e:
            self._logger.error(f"Formula validation failed: {e}")
            return False

    def _find_macos_asset(self, assets: List[ReleaseAsset]) -> Optional[ReleaseAsset]:
        """Find macOS-compatible asset."""
        # Look for macOS-specific assets
        for asset in assets:
            if any(
                keyword in asset.name.lower() for keyword in ["macos", "darwin", "mac"]
            ):
                return asset

        # Look for universal assets
        for asset in assets:
            if any(
                keyword in asset.name.lower() for keyword in ["universal", "all", "any"]
            ):
                return asset

        # Fallback to first asset
        return assets[0] if assets else None

    def _class_name(self, formula_name: str) -> str:
        """Convert formula name to Ruby class name."""
        # Remove special characters and capitalize
        clean_name = "".join(c for c in formula_name if c.isalnum() or c in "_-")
        return "".join(
            word.capitalize() for word in clean_name.replace("-", "_").split("_")
        )

    def _has_service_config(self, metadata: FormulaMetadata) -> bool:
        """Check if formula should include service configuration."""
        # Check if it's a daemon or service application
        service_keywords = ["daemon", "service", "server", "monitor"]
        return any(
            keyword in metadata.description.lower() for keyword in service_keywords
        )


class GitHubReleaseManager(IReleaseManager):
    """GitHub-based release manager implementation."""

    def __init__(self, github_token: Optional[str] = None):
        self._github_token = github_token
        self._logger = logging.getLogger(__name__)

    def get_latest_release(self, repository: str) -> Optional[ReleaseInfo]:
        """Get latest release from GitHub repository."""
        try:
            api_url = f"https://api.github.com/repos/{repository}/releases/latest"
            request = urllib.request.Request(api_url)

            # Add authentication if token provided
            if self._github_token:
                request.add_header("Authorization", f"token {self._github_token}")

            with urllib.request.urlopen(request) as response:
                data = json.loads(response.read().decode("utf-8"))

            # Parse assets
            assets = []
            for asset_data in data.get("assets", []):
                # Download asset to calculate SHA256
                asset_sha256 = self._get_asset_sha256(
                    asset_data["browser_download_url"]
                )

                assets.append(
                    ReleaseAsset(
                        name=asset_data["name"],
                        url=asset_data["browser_download_url"],
                        sha256=asset_sha256,
                        size=asset_data["size"],
                        content_type=asset_data["content_type"],
                    )
                )

            return ReleaseInfo(
                version=data["tag_name"].lstrip("v"),
                tag_name=data["tag_name"],
                assets=assets,
                release_notes=data.get("body", ""),
                published_at=data["published_at"],
                prerelease=data.get("prerelease", False),
            )

        except Exception as e:
            self._logger.error(f"Failed to get latest release for {repository}: {e}")
            return None

    def download_asset(self, asset: ReleaseAsset, destination: str) -> bool:
        """Download release asset to destination."""
        try:
            urllib.request.urlretrieve(asset.url, destination)

            # Verify SHA256
            calculated_sha = self.calculate_sha256(destination)
            if calculated_sha != asset.sha256:
                self._logger.error(
                    f"SHA256 mismatch for {asset.name}: "
                    f"expected {asset.sha256}, got {calculated_sha}"
                )
                return False

            return True

        except Exception as e:
            self._logger.error(f"Failed to download asset {asset.name}: {e}")
            return False

    def calculate_sha256(self, file_path: str) -> str:
        """Calculate SHA256 hash of file."""
        sha256_hash = hashlib.sha256()

        with open(file_path, "rb") as file:
            for chunk in iter(lambda: file.read(4096), b""):
                sha256_hash.update(chunk)

        return sha256_hash.hexdigest()

    def _get_asset_sha256(self, asset_url: str) -> str:
        """Get SHA256 hash of asset by downloading it temporarily."""
        try:
            with tempfile.NamedTemporaryFile(delete=False) as temp_file:
                urllib.request.urlretrieve(asset_url, temp_file.name)
                sha256 = self.calculate_sha256(temp_file.name)
                os.unlink(temp_file.name)
                return sha256

        except Exception as e:
            self._logger.error(f"Failed to calculate SHA256 for {asset_url}: {e}")
            return "0" * 64  # Return placeholder hash


class LocalTapManager(ITapManager):
    """Local filesystem-based tap manager."""

    def __init__(self, taps_directory: str):
        self._taps_directory = Path(taps_directory)
        self._taps_directory.mkdir(parents=True, exist_ok=True)
        self._logger = logging.getLogger(__name__)

    def create_tap(self, tap_name: str, repository_url: str) -> bool:
        """Create new Homebrew tap directory structure."""
        try:
            tap_dir = self._taps_directory / tap_name
            tap_dir.mkdir(exist_ok=True)

            # Create Formula directory
            formula_dir = tap_dir / "Formula"
            formula_dir.mkdir(exist_ok=True)

            # Create README
            readme_path = tap_dir / "README.md"
            if not readme_path.exists():
                readme_content = f"""# {tap_name}

Custom Homebrew tap for AiCan Framework tools.

## Installation

```bash
brew tap aican/{tap_name.split('/')[-1]} {repository_url}
```

## Available Formulas

- aican: Terminal automation framework
"""
                readme_path.write_text(readme_content)

            # Create .github directory for workflows
            github_dir = tap_dir / ".github" / "workflows"
            github_dir.mkdir(parents=True, exist_ok=True)

            # Create auto-update workflow
            workflow_path = github_dir / "update-formulas.yml"
            if not workflow_path.exists():
                workflow_content = self._generate_update_workflow()
                workflow_path.write_text(workflow_content)

            self._logger.info(f"Tap created: {tap_name}")
            return True

        except Exception as e:
            self._logger.error(f"Failed to create tap {tap_name}: {e}")
            return False

    def add_formula(
        self, tap_name: str, formula_name: str, formula_content: str
    ) -> bool:
        """Add new formula to tap."""
        try:
            formula_path = self._get_formula_path(tap_name, formula_name)

            if formula_path.exists():
                self._logger.warning(f"Formula already exists: {formula_name}")
                return False

            formula_path.write_text(formula_content)

            self._logger.info(f"Formula added: {formula_name} to {tap_name}")
            return True

        except Exception as e:
            self._logger.error(f"Failed to add formula {formula_name}: {e}")
            return False

    def update_formula(
        self, tap_name: str, formula_name: str, formula_content: str
    ) -> bool:
        """Update existing formula in tap."""
        try:
            formula_path = self._get_formula_path(tap_name, formula_name)

            # Backup existing formula
            if formula_path.exists():
                backup_path = formula_path.with_suffix(".rb.backup")
                backup_path.write_text(formula_path.read_text())

            formula_path.write_text(formula_content)

            self._logger.info(f"Formula updated: {formula_name} in {tap_name}")
            return True

        except Exception as e:
            self._logger.error(f"Failed to update formula {formula_name}: {e}")
            return False

    def remove_formula(self, tap_name: str, formula_name: str) -> bool:
        """Remove formula from tap."""
        try:
            formula_path = self._get_formula_path(tap_name, formula_name)

            if not formula_path.exists():
                self._logger.warning(f"Formula not found: {formula_name}")
                return False

            formula_path.unlink()

            self._logger.info(f"Formula removed: {formula_name} from {tap_name}")
            return True

        except Exception as e:
            self._logger.error(f"Failed to remove formula {formula_name}: {e}")
            return False

    def _get_formula_path(self, tap_name: str, formula_name: str) -> Path:
        """Get path to formula file."""
        return self._taps_directory / tap_name / "Formula" / f"{formula_name}.rb"

    def _generate_update_workflow(self) -> str:
        """Generate GitHub Actions workflow for auto-updates."""
        return """name: Update Formulas

on:
  schedule:
    - cron: '0 6 * * *'  # Daily at 6 AM
  workflow_dispatch:

jobs:
  update-formulas:
    runs-on: ubuntu-latest

    steps:
    - name: Checkout
      uses: actions/checkout@v3

    - name: Setup Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'

    - name: Install dependencies
      run: |
        pip install pyyaml requests

    - name: Update formulas
      env:
        GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
      run: |
        python scripts/update_formulas.py

    - name: Commit changes
      run: |
        git config --local user.email "action@github.com"
        git config --local user.name "GitHub Action"
        git add Formula/
        git diff --staged --quiet || git commit -m "Auto-update formulas"

    - name: Push changes
      uses: ad-m/github-push-action@master
      with:
        github_token: ${{ secrets.GITHUB_TOKEN }}
        branch: main
"""


class HomebrewIntegration:
    """
    Main Homebrew integration orchestrator.
    Coordinates formula generation, release management, and tap operations.
    """

    def __init__(
        self,
        formula_generator: IFormulaGenerator,
        release_manager: IReleaseManager,
        tap_manager: ITapManager,
        config: IConfiguration,
    ):
        # Dependency injection
        self._formula_generator = formula_generator
        self._release_manager = release_manager
        self._tap_manager = tap_manager
        self._config = config

        self._logger = logging.getLogger(__name__)

    def create_tap(self, tap_name: str) -> bool:
        """Create new Homebrew tap."""
        repository_url = self._config.get("homebrew.repository_url")
        if not repository_url:
            self._logger.error("Repository URL not configured")
            return False

        return self._tap_manager.create_tap(tap_name, repository_url)

    def update_formula_from_release(
        self, tap_name: str, formula_name: str, repository: str
    ) -> bool:
        """Update formula from latest GitHub release."""

        # Get latest release
        release = self._release_manager.get_latest_release(repository)
        if not release:
            self._logger.error(f"No release found for repository: {repository}")
            return False

        # Get formula metadata from config
        metadata = self._get_formula_metadata(formula_name)
        metadata.version = release.version

        # Generate formula
        try:
            formula_content = self._formula_generator.generate_formula(
                metadata, release
            )

            if not self._formula_generator.validate_formula(formula_content):
                self._logger.error("Generated formula failed validation")
                return False

            # Update formula in tap
            return self._tap_manager.update_formula(
                tap_name, formula_name, formula_content
            )

        except Exception as e:
            self._logger.error(f"Failed to update formula: {e}")
            return False

    def install_formula_locally(self, tap_name: str, formula_name: str) -> bool:
        """Install formula locally for testing."""
        try:
            # Use brew to install from local tap
            result = subprocess.run(
                ["brew", "install", f"{tap_name}/{formula_name}"],
                capture_output=True,
                text=True,
            )

            if result.returncode == 0:
                self._logger.info(f"Formula installed successfully: {formula_name}")
                return True
            else:
                self._logger.error(f"Formula installation failed: {result.stderr}")
                return False

        except Exception as e:
            self._logger.error(f"Failed to install formula locally: {e}")
            return False

    def test_formula(self, tap_name: str, formula_name: str) -> bool:
        """Test formula installation and functionality."""
        try:
            # Run brew test
            result = subprocess.run(
                ["brew", "test", f"{tap_name}/{formula_name}"],
                capture_output=True,
                text=True,
            )

            if result.returncode == 0:
                self._logger.info(f"Formula tests passed: {formula_name}")
                return True
            else:
                self._logger.error(f"Formula tests failed: {result.stderr}")
                return False

        except Exception as e:
            self._logger.error(f"Failed to test formula: {e}")
            return False

    def _get_formula_metadata(self, formula_name: str) -> FormulaMetadata:
        """Get formula metadata from configuration."""
        formula_config = self._config.get(f"homebrew.formulas.{formula_name}", {})

        return FormulaMetadata(
            name=formula_name,
            version="1.0.0",  # Will be overridden by release version
            homepage=formula_config.get(
                "homepage", "https://github.com/aican/framework"
            ),
            description=formula_config.get(
                "description", "AiCan Terminal Automation Framework"
            ),
            license=formula_config.get("license", "MIT"),
            dependencies=formula_config.get("dependencies", []),
            build_dependencies=formula_config.get("build_dependencies", []),
            test_dependencies=formula_config.get("test_dependencies", []),
            conflicts=formula_config.get("conflicts", []),
            provides=formula_config.get("provides", []),
        )
