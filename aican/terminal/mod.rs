// AiCan Terminal Framework - Core Rust Module
// High-performance terminal automation with CI/CD integration
// Following SOLID principles and enterprise-grade patterns

use std::collections::HashMap;
use std::process::{Command, Stdio};
use std::time::{Duration, Instant};
use std::sync::{Arc, Mutex};
use tokio::sync::RwLock;
use serde::{Deserialize, Serialize};
use thiserror::Error;

/// Core errors for terminal operations
#[derive(Error, Debug)]
pub enum TerminalError {
    #[error("Command execution failed: {0}")]
    ExecutionFailed(String),
    #[error("Shell compatibility issue: {0}")]
    ShellCompatibility(String),
    #[error("Performance threshold exceeded: {actual}ms > {limit}ms")]
    PerformanceThreshold { actual: u64, limit: u64 },
    #[error("Security violation: {0}")]
    SecurityViolation(String),
}

/// Performance metrics for monitoring
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PerformanceMetrics {
    pub startup_time_ms: u64,
    pub memory_usage_mb: f64,
    pub command_count: u64,
    pub success_rate: f64,
    pub error_count: u64,
}

impl PerformanceMetrics {
    pub fn new() -> Self {
        Self {
            startup_time_ms: 0,
            memory_usage_mb: 0.0,
            command_count: 0,
            success_rate: 100.0,
            error_count: 0,
        }
    }
}

/// Shell compatibility abstraction (Single Responsibility)
pub trait IShellInterface: Send + Sync {
    async fn execute_command(&self, cmd: &str, args: &[&str]) -> Result<CommandResult, TerminalError>;
    async fn get_shell_type(&self) -> ShellType;
    async fn validate_compatibility(&self) -> Result<(), TerminalError>;
}

/// Command execution results
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CommandResult {
    pub stdout: String,
    pub stderr: String,
    pub exit_code: i32,
    pub execution_time_ms: u64,
    pub command: String,
}

/// Supported shell types
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub enum ShellType {
    Bash,
    Zsh,
    Fish,
    PowerShell,
    Cmd,
}

/// Bash shell implementation (Open/Closed Principle)
pub struct BashShell {
    metrics: Arc<RwLock<PerformanceMetrics>>,
}

impl BashShell {
    pub fn new() -> Self {
        Self {
            metrics: Arc::new(RwLock::new(PerformanceMetrics::new())),
        }
    }
}

#[async_trait::async_trait]
impl IShellInterface for BashShell {
    async fn execute_command(&self, cmd: &str, args: &[&str]) -> Result<CommandResult, TerminalError> {
        let start_time = Instant::now();

        // Security validation
        if cmd.contains("rm -rf /") || cmd.contains("sudo") {
            return Err(TerminalError::SecurityViolation(
                format!("Dangerous command blocked: {}", cmd)
            ));
        }

        let output = Command::new("bash")
            .arg("-c")
            .arg(format!("{} {}", cmd, args.join(" ")))
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .output()
            .map_err(|e| TerminalError::ExecutionFailed(e.to_string()))?;

        let execution_time = start_time.elapsed().as_millis() as u64;

        // Performance monitoring
        {
            let mut metrics = self.metrics.write().await;
            metrics.command_count += 1;
            if output.status.success() {
                metrics.success_rate = (metrics.success_rate * (metrics.command_count - 1) as f64 + 100.0) / metrics.command_count as f64;
            } else {
                metrics.error_count += 1;
                metrics.success_rate = (metrics.success_rate * (metrics.command_count - 1) as f64) / metrics.command_count as f64;
            }
        }

        Ok(CommandResult {
            stdout: String::from_utf8_lossy(&output.stdout).to_string(),
            stderr: String::from_utf8_lossy(&output.stderr).to_string(),
            exit_code: output.status.code().unwrap_or(-1),
            execution_time_ms: execution_time,
            command: format!("{} {}", cmd, args.join(" ")),
        })
    }

    async fn get_shell_type(&self) -> ShellType {
        ShellType::Bash
    }

    async fn validate_compatibility(&self) -> Result<(), TerminalError> {
        match Command::new("bash").arg("--version").output() {
            Ok(output) if output.status.success() => Ok(()),
            Ok(_) => Err(TerminalError::ShellCompatibility("Bash not available".to_string())),
            Err(e) => Err(TerminalError::ShellCompatibility(e.to_string())),
        }
    }
}

/// Zsh shell implementation (Liskov Substitution Principle)
pub struct ZshShell {
    metrics: Arc<RwLock<PerformanceMetrics>>,
}

impl ZshShell {
    pub fn new() -> Self {
        Self {
            metrics: Arc::new(RwLock::new(PerformanceMetrics::new())),
        }
    }
}

#[async_trait::async_trait]
impl IShellInterface for ZshShell {
    async fn execute_command(&self, cmd: &str, args: &[&str]) -> Result<CommandResult, TerminalError> {
        let start_time = Instant::now();

        // Security validation
        if cmd.contains("rm -rf /") || cmd.contains("sudo") {
            return Err(TerminalError::SecurityViolation(
                format!("Dangerous command blocked: {}", cmd)
            ));
        }

        let output = Command::new("zsh")
            .arg("-c")
            .arg(format!("{} {}", cmd, args.join(" ")))
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .output()
            .map_err(|e| TerminalError::ExecutionFailed(e.to_string()))?;

        let execution_time = start_time.elapsed().as_millis() as u64;

        // Performance monitoring
        {
            let mut metrics = self.metrics.write().await;
            metrics.command_count += 1;
            if output.status.success() {
                metrics.success_rate = (metrics.success_rate * (metrics.command_count - 1) as f64 + 100.0) / metrics.command_count as f64;
            } else {
                metrics.error_count += 1;
                metrics.success_rate = (metrics.success_rate * (metrics.command_count - 1) as f64) / metrics.command_count as f64;
            }
        }

        Ok(CommandResult {
            stdout: String::from_utf8_lossy(&output.stdout).to_string(),
            stderr: String::from_utf8_lossy(&output.stderr).to_string(),
            exit_code: output.status.code().unwrap_or(-1),
            execution_time_ms: execution_time,
            command: format!("{} {}", cmd, args.join(" ")),
        })
    }

    async fn get_shell_type(&self) -> ShellType {
        ShellType::Zsh
    }

    async fn validate_compatibility(&self) -> Result<(), TerminalError> {
        match Command::new("zsh").arg("--version").output() {
            Ok(output) if output.status.success() => Ok(()),
            Ok(_) => Err(TerminalError::ShellCompatibility("Zsh not available".to_string())),
            Err(e) => Err(TerminalError::ShellCompatibility(e.to_string())),
        }
    }
}

/// Shell factory for creating appropriate shell instances (Interface Segregation)
pub trait IShellFactory: Send + Sync {
    async fn create_shell(&self, shell_type: ShellType) -> Result<Box<dyn IShellInterface>, TerminalError>;
    async fn detect_shell(&self) -> Result<ShellType, TerminalError>;
}

/// Concrete shell factory implementation (Dependency Inversion)
pub struct ShellFactory;

#[async_trait::async_trait]
impl IShellFactory for ShellFactory {
    async fn create_shell(&self, shell_type: ShellType) -> Result<Box<dyn IShellInterface>, TerminalError> {
        match shell_type {
            ShellType::Bash => Ok(Box::new(BashShell::new())),
            ShellType::Zsh => Ok(Box::new(ZshShell::new())),
            _ => Err(TerminalError::ShellCompatibility(
                format!("Unsupported shell type: {:?}", shell_type)
            )),
        }
    }

    async fn detect_shell(&self) -> Result<ShellType, TerminalError> {
        // Try to detect current shell from environment
        if let Ok(shell) = std::env::var("SHELL") {
            if shell.contains("zsh") {
                return Ok(ShellType::Zsh);
            } else if shell.contains("bash") {
                return Ok(ShellType::Bash);
            }
        }

        // Default to bash if detection fails
        Ok(ShellType::Bash)
    }
}

/// Main terminal framework manager
pub struct TerminalFramework {
    shell: Box<dyn IShellInterface>,
    metrics: Arc<RwLock<PerformanceMetrics>>,
    commands_registry: Arc<Mutex<HashMap<String, String>>>,
}

impl TerminalFramework {
    pub async fn new() -> Result<Self, TerminalError> {
        let start_time = Instant::now();

        let factory = ShellFactory;
        let shell_type = factory.detect_shell().await?;
        let shell = factory.create_shell(shell_type).await?;

        // Validate shell compatibility
        shell.validate_compatibility().await?;

        let startup_time = start_time.elapsed().as_millis() as u64;

        // Performance validation (<500ms startup requirement)
        if startup_time > 500 {
            return Err(TerminalError::PerformanceThreshold {
                actual: startup_time,
                limit: 500,
            });
        }

        let mut metrics = PerformanceMetrics::new();
        metrics.startup_time_ms = startup_time;

        Ok(Self {
            shell,
            metrics: Arc::new(RwLock::new(metrics)),
            commands_registry: Arc::new(Mutex::new(HashMap::new())),
        })
    }

    /// Execute command with performance monitoring
    pub async fn execute(&self, cmd: &str, args: &[&str]) -> Result<CommandResult, TerminalError> {
        self.shell.execute_command(cmd, args).await
    }

    /// Register custom command alias
    pub async fn register_command(&self, alias: &str, command: &str) -> Result<(), TerminalError> {
        let mut registry = self.commands_registry.lock().unwrap();
        registry.insert(alias.to_string(), command.to_string());
        Ok(())
    }

    /// Get current performance metrics
    pub async fn get_metrics(&self) -> PerformanceMetrics {
        self.metrics.read().await.clone()
    }

    /// CI/CD integration helper
    pub async fn run_ci_pipeline(&self, pipeline_config: &str) -> Result<CommandResult, TerminalError> {
        // Execute CI/CD pipeline commands
        self.execute("bash", &["-c", pipeline_config]).await
    }
}

/// GitHub Actions integration
pub struct GitHubActionsConnector {
    framework: Arc<TerminalFramework>,
}

impl GitHubActionsConnector {
    pub fn new(framework: Arc<TerminalFramework>) -> Self {
        Self { framework }
    }

    pub async fn trigger_workflow(&self, workflow_name: &str) -> Result<CommandResult, TerminalError> {
        let command = format!("gh workflow run {}", workflow_name);
        self.framework.execute("gh", &["workflow", "run", workflow_name]).await
    }

    pub async fn get_workflow_status(&self, run_id: &str) -> Result<CommandResult, TerminalError> {
        self.framework.execute("gh", &["run", "view", run_id]).await
    }
}

/// Homebrew ecosystem integration
pub struct HomebrewManager {
    framework: Arc<TerminalFramework>,
}

impl HomebrewManager {
    pub fn new(framework: Arc<TerminalFramework>) -> Self {
        Self { framework }
    }

    pub async fn install_package(&self, package: &str) -> Result<CommandResult, TerminalError> {
        self.framework.execute("brew", &["install", package]).await
    }

    pub async fn create_formula(&self, formula_path: &str) -> Result<CommandResult, TerminalError> {
        self.framework.execute("brew", &["create", formula_path]).await
    }

    pub async fn validate_formula(&self, formula: &str) -> Result<CommandResult, TerminalError> {
        self.framework.execute("brew", &["audit", formula]).await
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn test_bash_shell_creation() {
        let shell = BashShell::new();
        assert_eq!(shell.get_shell_type().await, ShellType::Bash);
    }

    #[tokio::test]
    async fn test_shell_factory() {
        let factory = ShellFactory;
        let shell = factory.create_shell(ShellType::Bash).await.unwrap();
        assert_eq!(shell.get_shell_type().await, ShellType::Bash);
    }

    #[tokio::test]
    async fn test_performance_requirements() {
        let start = Instant::now();
        let framework = TerminalFramework::new().await.unwrap();
        let elapsed = start.elapsed().as_millis() as u64;

        // Should meet <500ms startup requirement
        assert!(elapsed < 500, "Startup time {} exceeds 500ms limit", elapsed);

        let metrics = framework.get_metrics().await;
        assert!(metrics.startup_time_ms < 500);
    }

    #[tokio::test]
    async fn test_security_validation() {
        let shell = BashShell::new();
        let result = shell.execute_command("rm -rf /", &[]).await;
        assert!(matches!(result, Err(TerminalError::SecurityViolation(_))));
    }
}
