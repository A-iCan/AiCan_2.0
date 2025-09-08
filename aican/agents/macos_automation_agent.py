#!/usr/bin/env python3
"""
macOS Automation Agent for Homebrew Ecosystem Integration
Enterprise-grade macOS development environment automation
Following SOLID principles and Tu Agent's research findings
"""

import asyncio
import json
import logging
import os
import plistlib
import re
import shutil
import subprocess
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from aican.agents.enhanced_base_agent import (
    AgentResponse,
    ApprovalLevel,
    EnhancedBaseAgent,
    ErrorSeverity,
    ExecutionContext,
    RecoveryStrategy,
)


class PackageManager(Enum):
    """Supported package managers"""

    HOMEBREW = "homebrew"
    MACPORTS = "macports"
    PKGSRC = "pkgsrc"


class ServiceType(Enum):
    """macOS service types"""

    LAUNCHD = "launchd"
    BREW_SERVICE = "brew_service"
    SYSTEM_SERVICE = "system_service"


class FormulaType(Enum):
    """Homebrew formula types"""

    FORMULA = "formula"
    CASK = "cask"
    TAP = "tap"


@dataclass
class PackageInfo:
    """Package information structure (Single Responsibility)"""

    name: str
    version: str
    description: str
    homepage: Optional[str] = None
    dependencies: List[str] = field(default_factory=list)
    installed: bool = False
    outdated: bool = False
    size: Optional[str] = None


@dataclass
class ServiceInfo:
    """macOS service information"""

    name: str
    service_type: ServiceType
    status: str  # loaded, unloaded, error
    pid: Optional[int] = None
    plist_path: Optional[str] = None
    auto_start: bool = False


@dataclass
class FormulaRequest:
    """Homebrew formula creation request"""

    name: str
    version: str
    homepage: str
    url: str
    sha256: str
    description: str
    dependencies: List[str] = field(default_factory=list)
    formula_type: FormulaType = FormulaType.FORMULA


@dataclass
class SystemInfo:
    """macOS system information"""

    os_version: str
    hardware: str
    homebrew_version: Optional[str] = None
    xcode_version: Optional[str] = None
    available_space_gb: float = 0.0
    total_memory_gb: float = 0.0


# Package Manager Interface (Dependency Inversion Principle)
class IPackageManager(ABC):
    """Abstract interface for package managers"""

    @abstractmethod
    async def install_package(self, package: str, options: List[str] = None) -> bool:
        """Install a package"""
        pass

    @abstractmethod
    async def uninstall_package(self, package: str, force: bool = False) -> bool:
        """Uninstall a package"""
        pass

    @abstractmethod
    async def update_package(self, package: str) -> bool:
        """Update a specific package"""
        pass

    @abstractmethod
    async def list_packages(self, installed_only: bool = False) -> List[PackageInfo]:
        """List available or installed packages"""
        pass

    @abstractmethod
    async def search_packages(self, query: str) -> List[PackageInfo]:
        """Search for packages"""
        pass

    @abstractmethod
    async def get_package_info(self, package: str) -> Optional[PackageInfo]:
        """Get detailed package information"""
        pass


# Homebrew Implementation (Open/Closed Principle)
class HomebrewManager(IPackageManager):
    """Homebrew package manager implementation"""

    def __init__(self):
        self.brew_path = self._find_brew_path()
        if not self.brew_path:
            raise RuntimeError("Homebrew not found. Please install Homebrew first.")

    def _find_brew_path(self) -> Optional[str]:
        """Find Homebrew installation path"""
        common_paths = [
            "/opt/homebrew/bin/brew",  # Apple Silicon
            "/usr/local/bin/brew",  # Intel
            "/home/linuxbrew/.linuxbrew/bin/brew",  # Linux
        ]

        for path in common_paths:
            if Path(path).exists():
                return path

        # Try to find in PATH
        try:
            result = subprocess.run(["which", "brew"], capture_output=True, text=True)
            if result.returncode == 0:
                return result.stdout.strip()
        except:
            pass

        return None

    async def _run_brew_command(
        self, args: List[str], check: bool = True
    ) -> subprocess.CompletedProcess:
        """Run brew command asynchronously"""
        cmd = [self.brew_path] + args

        try:
            # Run in executor to avoid blocking
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                lambda: subprocess.run(
                    cmd, capture_output=True, text=True, check=check
                ),
            )
            return result
        except subprocess.CalledProcessError as e:
            logging.error(f"Brew command failed: {' '.join(cmd)}\n{e.stderr}")
            raise

    async def install_package(self, package: str, options: List[str] = None) -> bool:
        """Install Homebrew package"""
        try:
            args = ["install"]
            if options:
                args.extend(options)
            args.append(package)

            result = await self._run_brew_command(args)
            logging.info(f"Successfully installed package: {package}")
            return True

        except Exception as e:
            logging.error(f"Failed to install package {package}: {e}")
            return False

    async def uninstall_package(self, package: str, force: bool = False) -> bool:
        """Uninstall Homebrew package"""
        try:
            args = ["uninstall"]
            if force:
                args.append("--force")
            args.append(package)

            result = await self._run_brew_command(args)
            logging.info(f"Successfully uninstalled package: {package}")
            return True

        except Exception as e:
            logging.error(f"Failed to uninstall package {package}: {e}")
            return False

    async def update_package(self, package: str) -> bool:
        """Update specific Homebrew package"""
        try:
            # First update Homebrew itself
            await self._run_brew_command(["update"])

            # Then upgrade the specific package
            result = await self._run_brew_command(["upgrade", package])
            logging.info(f"Successfully updated package: {package}")
            return True

        except Exception as e:
            logging.error(f"Failed to update package {package}: {e}")
            return False

    async def list_packages(self, installed_only: bool = False) -> List[PackageInfo]:
        """List Homebrew packages"""
        try:
            if installed_only:
                # List installed packages with versions
                result = await self._run_brew_command(["list", "--versions"])
                return self._parse_installed_packages(result.stdout)
            else:
                # List all available packages (this can be slow)
                result = await self._run_brew_command(["formulae"])
                return self._parse_available_packages(result.stdout)

        except Exception as e:
            logging.error(f"Failed to list packages: {e}")
            return []

    async def search_packages(self, query: str) -> List[PackageInfo]:
        """Search Homebrew packages"""
        try:
            result = await self._run_brew_command(["search", query])
            return self._parse_search_results(result.stdout)

        except Exception as e:
            logging.error(f"Failed to search packages: {e}")
            return []

    async def get_package_info(self, package: str) -> Optional[PackageInfo]:
        """Get detailed Homebrew package information"""
        try:
            result = await self._run_brew_command(["info", "--json=v1", package])
            data = json.loads(result.stdout)

            if data:
                info = data[0]
                return PackageInfo(
                    name=info.get("name", package),
                    version=info.get("versions", {}).get("stable", "unknown"),
                    description=info.get("desc", ""),
                    homepage=info.get("homepage"),
                    dependencies=info.get("dependencies", []),
                    installed=bool(info.get("installed")),
                )

            return None

        except Exception as e:
            logging.error(f"Failed to get package info for {package}: {e}")
            return None

    def _parse_installed_packages(self, output: str) -> List[PackageInfo]:
        """Parse brew list --versions output"""
        packages = []
        for line in output.strip().split("\n"):
            if line:
                parts = line.split()
                if len(parts) >= 2:
                    name = parts[0]
                    version = parts[1]
                    packages.append(
                        PackageInfo(
                            name=name,
                            version=version,
                            description="",
                            installed=True,
                        )
                    )
        return packages

    def _parse_available_packages(self, output: str) -> List[PackageInfo]:
        """Parse brew formulae output"""
        packages = []
        for line in output.strip().split("\n"):
            if line:
                packages.append(
                    PackageInfo(
                        name=line.strip(),
                        version="unknown",
                        description="",
                        installed=False,
                    )
                )
        return packages

    def _parse_search_results(self, output: str) -> List[PackageInfo]:
        """Parse brew search output"""
        packages = []
        for line in output.strip().split("\n"):
            line = line.strip()
            if line and not line.startswith("="):
                # Handle different search result formats
                if " " in line:
                    name = line.split()[0]
                else:
                    name = line

                packages.append(
                    PackageInfo(
                        name=name,
                        version="unknown",
                        description="",
                        installed=False,
                    )
                )
        return packages

    async def create_formula(self, request: FormulaRequest) -> bool:
        """Create a new Homebrew formula"""
        try:
            # Generate formula Ruby code
            formula_content = self._generate_formula_ruby(request)

            # Create local tap if it doesn't exist
            tap_path = Path.home() / ".homebrew" / "taps" / "aican"
            tap_path.mkdir(parents=True, exist_ok=True)

            # Write formula file
            formula_file = tap_path / f"{request.name}.rb"
            with open(formula_file, "w") as f:
                f.write(formula_content)

            logging.info(f"Created Homebrew formula: {formula_file}")
            return True

        except Exception as e:
            logging.error(f"Failed to create formula: {e}")
            return False

    def _generate_formula_ruby(self, request: FormulaRequest) -> str:
        """Generate Ruby formula code"""
        formula = f"""class {request.name.capitalize()} < Formula
  desc "{request.description}"
  homepage "{request.homepage}"
  url "{request.url}"
  sha256 "{request.sha256}"
  version "{request.version}"

"""

        if request.dependencies:
            formula += (
                "  depends_on "
                + ", ".join(f'"{dep}"' for dep in request.dependencies)
                + "\n\n"
            )

        formula += """  def install
    # Installation logic here
    bin.install "executable_name"
  end

  test do
    system "#{bin}/executable_name", "--version"
  end
end
"""

        return formula


# Service Manager Interface (Interface Segregation)
class IServiceManager(ABC):
    """Abstract interface for macOS service management"""

    @abstractmethod
    async def start_service(self, service: str) -> bool:
        """Start a service"""
        pass

    @abstractmethod
    async def stop_service(self, service: str) -> bool:
        """Stop a service"""
        pass

    @abstractmethod
    async def restart_service(self, service: str) -> bool:
        """Restart a service"""
        pass

    @abstractmethod
    async def get_service_status(self, service: str) -> Optional[ServiceInfo]:
        """Get service status"""
        pass

    @abstractmethod
    async def list_services(self) -> List[ServiceInfo]:
        """List all services"""
        pass


class LaunchctlManager(IServiceManager):
    """macOS launchctl service manager"""

    async def start_service(self, service: str) -> bool:
        """Start service using launchctl"""
        try:
            result = await self._run_launchctl(["bootstrap", "gui/501", service])
            return result.returncode == 0
        except Exception as e:
            logging.error(f"Failed to start service {service}: {e}")
            return False

    async def stop_service(self, service: str) -> bool:
        """Stop service using launchctl"""
        try:
            result = await self._run_launchctl(["bootout", "gui/501", service])
            return result.returncode == 0
        except Exception as e:
            logging.error(f"Failed to stop service {service}: {e}")
            return False

    async def restart_service(self, service: str) -> bool:
        """Restart service"""
        stopped = await self.stop_service(service)
        if stopped:
            await asyncio.sleep(1)  # Brief pause
            return await self.start_service(service)
        return False

    async def get_service_status(self, service: str) -> Optional[ServiceInfo]:
        """Get service status"""
        try:
            result = await self._run_launchctl(
                ["print", f"gui/501/{service}"], check=False
            )
            if result.returncode == 0:
                return ServiceInfo(
                    name=service,
                    service_type=ServiceType.LAUNCHD,
                    status="loaded",
                    pid=self._extract_pid(result.stdout),
                )
            else:
                return ServiceInfo(
                    name=service,
                    service_type=ServiceType.LAUNCHD,
                    status="unloaded",
                )
        except Exception as e:
            logging.error(f"Failed to get status for service {service}: {e}")
            return None

    async def list_services(self) -> List[ServiceInfo]:
        """List all launchctl services"""
        try:
            result = await self._run_launchctl(["list"])
            return self._parse_service_list(result.stdout)
        except Exception as e:
            logging.error(f"Failed to list services: {e}")
            return []

    async def _run_launchctl(
        self, args: List[str], check: bool = True
    ) -> subprocess.CompletedProcess:
        """Run launchctl command"""
        cmd = ["launchctl"] + args

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            lambda: subprocess.run(cmd, capture_output=True, text=True, check=check),
        )
        return result

    def _extract_pid(self, output: str) -> Optional[int]:
        """Extract PID from launchctl output"""
        pid_match = re.search(r"pid = (\d+)", output)
        return int(pid_match.group(1)) if pid_match else None

    def _parse_service_list(self, output: str) -> List[ServiceInfo]:
        """Parse launchctl list output"""
        services = []
        lines = output.strip().split("\n")[1:]  # Skip header

        for line in lines:
            parts = line.split("\t")
            if len(parts) >= 3:
                pid_str = parts[0]
                status = parts[1]
                name = parts[2]

                services.append(
                    ServiceInfo(
                        name=name,
                        service_type=ServiceType.LAUNCHD,
                        status=status,
                        pid=int(pid_str) if pid_str.isdigit() else None,
                    )
                )

        return services


# System Information Provider
class SystemInfoProvider:
    """macOS system information provider"""

    @staticmethod
    async def get_system_info() -> SystemInfo:
        """Get comprehensive system information"""
        try:
            # Get OS version
            result = await SystemInfoProvider._run_command(
                ["sw_vers", "-productVersion"]
            )
            os_version = result.stdout.strip()

            # Get hardware info
            result = await SystemInfoProvider._run_command(["uname", "-m"])
            hardware = result.stdout.strip()

            # Get Homebrew version
            homebrew_version = None
            try:
                result = await SystemInfoProvider._run_command(["brew", "--version"])
                homebrew_version = result.stdout.split("\n")[0].split()[-1]
            except:
                pass

            # Get Xcode version
            xcode_version = None
            try:
                result = await SystemInfoProvider._run_command(
                    ["xcodebuild", "-version"]
                )
                xcode_version = result.stdout.split("\n")[0].split()[-1]
            except:
                pass

            # Get disk space
            result = await SystemInfoProvider._run_command(["df", "-h", "/"])
            disk_info = result.stdout.split("\n")[1].split()
            available_space = disk_info[3]
            available_space_gb = SystemInfoProvider._parse_size_to_gb(available_space)

            # Get memory info
            result = await SystemInfoProvider._run_command(
                ["system_profiler", "SPHardwareDataType"]
            )
            memory_match = re.search(r"Memory: (\d+) GB", result.stdout)
            total_memory_gb = float(memory_match.group(1)) if memory_match else 0.0

            return SystemInfo(
                os_version=os_version,
                hardware=hardware,
                homebrew_version=homebrew_version,
                xcode_version=xcode_version,
                available_space_gb=available_space_gb,
                total_memory_gb=total_memory_gb,
            )

        except Exception as e:
            logging.error(f"Failed to get system info: {e}")
            return SystemInfo(os_version="unknown", hardware="unknown")

    @staticmethod
    async def _run_command(args: List[str]) -> subprocess.CompletedProcess:
        """Run system command"""
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            lambda: subprocess.run(args, capture_output=True, text=True, check=True),
        )
        return result

    @staticmethod
    def _parse_size_to_gb(size_str: str) -> float:
        """Parse size string to GB"""
        size_str = size_str.replace("i", "").upper()
        if size_str.endswith("G"):
            return float(size_str[:-1])
        elif size_str.endswith("T"):
            return float(size_str[:-1]) * 1024
        elif size_str.endswith("M"):
            return float(size_str[:-1]) / 1024
        else:
            return 0.0


# Main macOS Automation Agent
class MacOSAutomationAgent(EnhancedBaseAgent):
    """
    macOS Automation Agent for Homebrew Ecosystem Integration

    Features:
    - Homebrew package management automation
    - macOS service management (launchctl)
    - Development environment setup
    - System information gathering
    - Formula creation and validation
    - Automated dependency management
    """

    def __init__(
        self,
        package_managers: Dict[str, IPackageManager] = None,
        service_managers: Dict[str, IServiceManager] = None,
    ):
        super().__init__(
            agent_id="macos_automation_agent",
            agent_type="specialized",
            capabilities=[
                "package_management",
                "service_management",
                "environment_setup",
                "system_monitoring",
                "formula_creation",
            ],
            approval_level=ApprovalLevel.AUTOMATIC,
        )

        # Initialize default managers
        try:
            self.package_managers = package_managers or {"homebrew": HomebrewManager()}
        except Exception as e:
            logging.warning(f"Failed to initialize Homebrew: {e}")
            self.package_managers = {}

        self.service_managers = service_managers or {"launchctl": LaunchctlManager()}

    async def setup_development_environment(
        self,
        packages: List[str],
        services: List[str] = None,
        context: Optional[ExecutionContext] = None,
    ) -> AgentResponse[Dict[str, Any]]:
        """Set up complete development environment"""
        if not context:
            context = ExecutionContext()

        results = {
            "packages_installed": [],
            "packages_failed": [],
            "services_started": [],
            "services_failed": [],
            "system_info": None,
        }

        try:
            # Get system information
            results["system_info"] = await SystemInfoProvider.get_system_info()

            # Install packages
            if "homebrew" in self.package_managers:
                homebrew = self.package_managers["homebrew"]

                for package in packages:
                    success = await homebrew.install_package(package)
                    if success:
                        results["packages_installed"].append(package)
                    else:
                        results["packages_failed"].append(package)

            # Start services if specified
            if services and "launchctl" in self.service_managers:
                launchctl = self.service_managers["launchctl"]

                for service in services:
                    success = await launchctl.start_service(service)
                    if success:
                        results["services_started"].append(service)
                    else:
                        results["services_failed"].append(service)

            success = (
                len(results["packages_failed"]) == 0
                and len(results["services_failed"]) == 0
            )

            return AgentResponse(
                success=success,
                data=results,
                message=f"Environment setup {'completed' if success else 'completed with errors'}",
                agent_id=self.agent_id,
                execution_time=context.get_execution_time(),
            )

        except Exception as e:
            error_msg = f"Environment setup failed: {str(e)}"
            logging.error(error_msg)

            return AgentResponse(
                success=False,
                data=results,
                message=error_msg,
                agent_id=self.agent_id,
                error=str(e),
                execution_time=context.get_execution_time(),
            )

    async def manage_package(
        self,
        action: str,  # install, uninstall, update, info
        package: str,
        options: List[str] = None,
        manager: str = "homebrew",
        context: Optional[ExecutionContext] = None,
    ) -> AgentResponse[Any]:
        """Manage individual package"""
        if not context:
            context = ExecutionContext()

        try:
            if manager not in self.package_managers:
                raise ValueError(f"Unknown package manager: {manager}")

            pkg_manager = self.package_managers[manager]

            if action == "install":
                result = await pkg_manager.install_package(package, options)
                message = f"Package {'installed' if result else 'installation failed'}: {package}"
            elif action == "uninstall":
                result = await pkg_manager.uninstall_package(package)
                message = f"Package {'uninstalled' if result else 'uninstallation failed'}: {package}"
            elif action == "update":
                result = await pkg_manager.update_package(package)
                message = (
                    f"Package {'updated' if result else 'update failed'}: {package}"
                )
            elif action == "info":
                result = await pkg_manager.get_package_info(package)
                message = f"Package info retrieved: {package}"
            else:
                raise ValueError(f"Unknown action: {action}")

            return AgentResponse(
                success=bool(result),
                data=result,
                message=message,
                agent_id=self.agent_id,
                execution_time=context.get_execution_time(),
            )

        except Exception as e:
            error_msg = f"Package management failed: {str(e)}"
            logging.error(error_msg)

            return AgentResponse(
                success=False,
                data=None,
                message=error_msg,
                agent_id=self.agent_id,
                error=str(e),
                execution_time=context.get_execution_time(),
            )

    async def create_homebrew_formula(
        self,
        request: FormulaRequest,
        context: Optional[ExecutionContext] = None,
    ) -> AgentResponse[bool]:
        """Create new Homebrew formula"""
        if not context:
            context = ExecutionContext()

        try:
            if "homebrew" not in self.package_managers:
                raise ValueError("Homebrew not available")

            homebrew = self.package_managers["homebrew"]
            success = await homebrew.create_formula(request)

            return AgentResponse(
                success=success,
                data=success,
                message=f"Formula {'created successfully' if success else 'creation failed'}: {request.name}",
                agent_id=self.agent_id,
                execution_time=context.get_execution_time(),
            )

        except Exception as e:
            error_msg = f"Formula creation failed: {str(e)}"
            logging.error(error_msg)

            return AgentResponse(
                success=False,
                data=False,
                message=error_msg,
                agent_id=self.agent_id,
                error=str(e),
                execution_time=context.get_execution_time(),
            )

    async def get_system_status(
        self,
        context: Optional[ExecutionContext] = None,
    ) -> AgentResponse[Dict[str, Any]]:
        """Get comprehensive system status"""
        if not context:
            context = ExecutionContext()

        try:
            status = {
                "system_info": await SystemInfoProvider.get_system_info(),
                "installed_packages": [],
                "running_services": [],
            }

            # Get installed packages
            if "homebrew" in self.package_managers:
                homebrew = self.package_managers["homebrew"]
                status["installed_packages"] = await homebrew.list_packages(
                    installed_only=True
                )

            # Get running services
            if "launchctl" in self.service_managers:
                launchctl = self.service_managers["launchctl"]
                all_services = await launchctl.list_services()
                status["running_services"] = [s for s in all_services if s.pid]

            return AgentResponse(
                success=True,
                data=status,
                message="System status retrieved successfully",
                agent_id=self.agent_id,
                execution_time=context.get_execution_time(),
            )

        except Exception as e:
            error_msg = f"System status retrieval failed: {str(e)}"
            logging.error(error_msg)

            return AgentResponse(
                success=False,
                data=None,
                message=error_msg,
                agent_id=self.agent_id,
                error=str(e),
                execution_time=context.get_execution_time(),
            )


# Usage example
if __name__ == "__main__":

    async def test_macos_automation():
        """Test macOS automation agent"""
        agent = MacOSAutomationAgent()

        # Test system status
        status_response = await agent.get_system_status()
        print(f"System status: {status_response.success}")

        if status_response.success and status_response.data:
            system_info = status_response.data["system_info"]
            print(f"macOS version: {system_info.os_version}")
            print(f"Hardware: {system_info.hardware}")
            print(f"Homebrew: {system_info.homebrew_version}")

        # Test development environment setup
        dev_packages = ["git", "node", "python3", "rust"]
        env_response = await agent.setup_development_environment(dev_packages)
        print(f"Environment setup: {env_response.success}")

        if env_response.success and env_response.data:
            results = env_response.data
            print(f"Packages installed: {results['packages_installed']}")
            print(f"Packages failed: {results['packages_failed']}")

    # Run test
    asyncio.run(test_macos_automation())
