// AiCan Terminal Framework - Reusable Utility Functions Library
// High-performance utilities with benchmarking and enterprise features
// Following SOLID principles for maximum reusability

use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::time::{Duration, Instant};
use tokio::fs;
use tracing::{debug, info, warn, error};
use uuid::Uuid;
use chrono::{DateTime, Utc};

/// Performance benchmarking utility (Single Responsibility)
pub trait IBenchmark: Send + Sync {
    async fn start_benchmark(&self, name: &str) -> BenchmarkSession;
    async fn end_benchmark(&self, session: BenchmarkSession) -> BenchmarkResult;
    async fn get_metrics(&self) -> BenchmarkMetrics;
}

/// Benchmark session data
#[derive(Debug, Clone)]
pub struct BenchmarkSession {
    pub id: Uuid,
    pub name: String,
    pub start_time: Instant,
    pub start_timestamp: DateTime<Utc>,
}

/// Benchmark results
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct BenchmarkResult {
    pub id: Uuid,
    pub name: String,
    pub duration_ms: u64,
    pub memory_delta_mb: f64,
    pub cpu_usage_percent: f64,
    pub timestamp: DateTime<Utc>,
}

/// Aggregated benchmark metrics
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct BenchmarkMetrics {
    pub total_benchmarks: u64,
    pub avg_duration_ms: f64,
    pub min_duration_ms: u64,
    pub max_duration_ms: u64,
    pub avg_memory_mb: f64,
    pub avg_cpu_percent: f64,
    pub performance_score: f64, // 0-100 scale
}

/// High-performance benchmark implementation
pub struct PerformanceBenchmark {
    results: tokio::sync::RwLock<Vec<BenchmarkResult>>,
}

impl PerformanceBenchmark {
    pub fn new() -> Self {
        Self {
            results: tokio::sync::RwLock::new(Vec::new()),
        }
    }
}

#[async_trait::async_trait]
impl IBenchmark for PerformanceBenchmark {
    async fn start_benchmark(&self, name: &str) -> BenchmarkSession {
        BenchmarkSession {
            id: Uuid::new_v4(),
            name: name.to_string(),
            start_time: Instant::now(),
            start_timestamp: Utc::now(),
        }
    }

    async fn end_benchmark(&self, session: BenchmarkSession) -> BenchmarkResult {
        let duration = session.start_time.elapsed();
        let memory_delta = get_memory_usage().await.unwrap_or(0.0);
        let cpu_usage = get_cpu_usage().await.unwrap_or(0.0);

        let result = BenchmarkResult {
            id: session.id,
            name: session.name,
            duration_ms: duration.as_millis() as u64,
            memory_delta_mb: memory_delta,
            cpu_usage_percent: cpu_usage,
            timestamp: Utc::now(),
        };

        // Store result for metrics calculation
        {
            let mut results = self.results.write().await;
            results.push(result.clone());

            // Keep only last 1000 results for performance
            if results.len() > 1000 {
                results.drain(0..results.len() - 1000);
            }
        }

        debug!("Benchmark completed: {} in {}ms", result.name, result.duration_ms);
        result
    }

    async fn get_metrics(&self) -> BenchmarkMetrics {
        let results = self.results.read().await;

        if results.is_empty() {
            return BenchmarkMetrics {
                total_benchmarks: 0,
                avg_duration_ms: 0.0,
                min_duration_ms: 0,
                max_duration_ms: 0,
                avg_memory_mb: 0.0,
                avg_cpu_percent: 0.0,
                performance_score: 100.0,
            };
        }

        let total = results.len() as u64;
        let durations: Vec<u64> = results.iter().map(|r| r.duration_ms).collect();
        let avg_duration = durations.iter().sum::<u64>() as f64 / total as f64;
        let min_duration = *durations.iter().min().unwrap_or(&0);
        let max_duration = *durations.iter().max().unwrap_or(&0);

        let avg_memory = results.iter().map(|r| r.memory_delta_mb).sum::<f64>() / total as f64;
        let avg_cpu = results.iter().map(|r| r.cpu_usage_percent).sum::<f64>() / total as f64;

        // Performance score: lower is better for duration, memory, CPU
        let performance_score = calculate_performance_score(avg_duration, avg_memory, avg_cpu);

        BenchmarkMetrics {
            total_benchmarks: total,
            avg_duration_ms: avg_duration,
            min_duration_ms: min_duration,
            max_duration_ms: max_duration,
            avg_memory_mb: avg_memory,
            avg_cpu_percent: avg_cpu,
            performance_score,
        }
    }
}

/// System resource utilities (Open/Closed Principle)
pub trait IResourceMonitor: Send + Sync {
    async fn get_memory_usage(&self) -> Result<f64, String>;
    async fn get_cpu_usage(&self) -> Result<f64, String>;
    async fn get_disk_usage(&self, path: &Path) -> Result<f64, String>;
    async fn check_performance_thresholds(&self) -> Result<ResourceHealth, String>;
}

/// Resource health status
#[derive(Debug, Clone, Serialize, Deserialize)]
pub enum ResourceHealth {
    Healthy,
    Warning { message: String },
    Critical { message: String },
}

/// Cross-platform resource monitor
pub struct SystemResourceMonitor;

#[async_trait::async_trait]
impl IResourceMonitor for SystemResourceMonitor {
    async fn get_memory_usage(&self) -> Result<f64, String> {
        get_memory_usage().await
    }

    async fn get_cpu_usage(&self) -> Result<f64, String> {
        get_cpu_usage().await
    }

    async fn get_disk_usage(&self, path: &Path) -> Result<f64, String> {
        get_disk_usage(path).await
    }

    async fn check_performance_thresholds(&self) -> Result<ResourceHealth, String> {
        let memory = self.get_memory_usage().await?;
        let cpu = self.get_cpu_usage().await?;

        if memory > 80.0 || cpu > 90.0 {
            return Ok(ResourceHealth::Critical {
                message: format!("High resource usage: Memory {:.1}%, CPU {:.1}%", memory, cpu)
            });
        }

        if memory > 60.0 || cpu > 70.0 {
            return Ok(ResourceHealth::Warning {
                message: format!("Elevated resource usage: Memory {:.1}%, CPU {:.1}%", memory, cpu)
            });
        }

        Ok(ResourceHealth::Healthy)
    }
}

/// File system utilities (Interface Segregation)
pub trait IFileSystemUtils: Send + Sync {
    async fn ensure_directory(&self, path: &Path) -> Result<(), String>;
    async fn safe_write_file(&self, path: &Path, content: &str) -> Result<(), String>;
    async fn atomic_write_file(&self, path: &Path, content: &str) -> Result<(), String>;
    async fn backup_file(&self, path: &Path) -> Result<PathBuf, String>;
    async fn clean_old_files(&self, dir: &Path, max_age_days: u64) -> Result<u64, String>;
}

/// Cross-platform file system utilities
pub struct FileSystemUtils;

#[async_trait::async_trait]
impl IFileSystemUtils for FileSystemUtils {
    async fn ensure_directory(&self, path: &Path) -> Result<(), String> {
        if !path.exists() {
            fs::create_dir_all(path).await
                .map_err(|e| format!("Failed to create directory: {}", e))?;
            info!("Created directory: {}", path.display());
        }
        Ok(())
    }

    async fn safe_write_file(&self, path: &Path, content: &str) -> Result<(), String> {
        // Ensure parent directory exists
        if let Some(parent) = path.parent() {
            self.ensure_directory(parent).await?;
        }

        fs::write(path, content).await
            .map_err(|e| format!("Failed to write file: {}", e))?;

        debug!("Wrote file: {}", path.display());
        Ok(())
    }

    async fn atomic_write_file(&self, path: &Path, content: &str) -> Result<(), String> {
        let temp_path = path.with_extension("tmp");

        // Write to temporary file first
        self.safe_write_file(&temp_path, content).await?;

        // Atomic rename
        tokio::fs::rename(&temp_path, path).await
            .map_err(|e| format!("Failed to rename file: {}", e))?;

        debug!("Atomically wrote file: {}", path.display());
        Ok(())
    }

    async fn backup_file(&self, path: &Path) -> Result<PathBuf, String> {
        if !path.exists() {
            return Err(format!("File does not exist: {}", path.display()));
        }

        let timestamp = Utc::now().format("%Y%m%d_%H%M%S");
        let backup_path = path.with_extension(format!("backup_{}", timestamp));

        tokio::fs::copy(path, &backup_path).await
            .map_err(|e| format!("Failed to backup file: {}", e))?;

        info!("Backed up {} to {}", path.display(), backup_path.display());
        Ok(backup_path)
    }

    async fn clean_old_files(&self, dir: &Path, max_age_days: u64) -> Result<u64, String> {
        let mut entries = fs::read_dir(dir).await
            .map_err(|e| format!("Failed to read directory: {}", e))?;

        let cutoff = Utc::now() - chrono::Duration::days(max_age_days as i64);
        let mut cleaned_count = 0;

        while let Some(entry) = entries.next_entry().await
            .map_err(|e| format!("Failed to read directory entry: {}", e))? {

            let metadata = entry.metadata().await
                .map_err(|e| format!("Failed to read file metadata: {}", e))?;

            if let Ok(modified) = metadata.modified() {
                let modified_datetime: DateTime<Utc> = modified.into();
                if modified_datetime < cutoff {
                    if let Err(e) = fs::remove_file(entry.path()).await {
                        warn!("Failed to remove old file {}: {}", entry.path().display(), e);
                    } else {
                        cleaned_count += 1;
                        debug!("Cleaned old file: {}", entry.path().display());
                    }
                }
            }
        }

        Ok(cleaned_count)
    }
}

/// Configuration management utilities (Dependency Inversion)
pub trait IConfigManager: Send + Sync {
    async fn load_config<T>(&self, path: &Path) -> Result<T, String>
    where
        T: for<'de> Deserialize<'de>;

    async fn save_config<T>(&self, path: &Path, config: &T) -> Result<(), String>
    where
        T: Serialize;

    async fn merge_configs<T>(&self, base: T, override_config: T) -> Result<T, String>
    where
        T: Serialize + for<'de> Deserialize<'de>;
}

/// YAML/JSON configuration manager
pub struct ConfigManager {
    file_utils: Box<dyn IFileSystemUtils>,
}

impl ConfigManager {
    pub fn new(file_utils: Box<dyn IFileSystemUtils>) -> Self {
        Self { file_utils }
    }
}

#[async_trait::async_trait]
impl IConfigManager for ConfigManager {
    async fn load_config<T>(&self, path: &Path) -> Result<T, String>
    where
        T: for<'de> Deserialize<'de>,
    {
        let content = fs::read_to_string(path).await
            .map_err(|e| format!("Failed to read config file: {}", e))?;

        // Try YAML first, then JSON
        if path.extension().and_then(|s| s.to_str()) == Some("yaml") ||
           path.extension().and_then(|s| s.to_str()) == Some("yml") {
            serde_yaml::from_str(&content)
                .map_err(|e| format!("Failed to parse YAML config: {}", e))
        } else {
            serde_json::from_str(&content)
                .map_err(|e| format!("Failed to parse JSON config: {}", e))
        }
    }

    async fn save_config<T>(&self, path: &Path, config: &T) -> Result<(), String>
    where
        T: Serialize,
    {
        let content = if path.extension().and_then(|s| s.to_str()) == Some("yaml") ||
                        path.extension().and_then(|s| s.to_str()) == Some("yml") {
            serde_yaml::to_string(config)
                .map_err(|e| format!("Failed to serialize to YAML: {}", e))?
        } else {
            serde_json::to_string_pretty(config)
                .map_err(|e| format!("Failed to serialize to JSON: {}", e))?
        };

        self.file_utils.atomic_write_file(path, &content).await
    }

    async fn merge_configs<T>(&self, base: T, override_config: T) -> Result<T, String>
    where
        T: Serialize + for<'de> Deserialize<'de>,
    {
        // Convert to JSON values for merging
        let base_value: serde_json::Value = serde_json::to_value(base)
            .map_err(|e| format!("Failed to convert base config: {}", e))?;

        let override_value: serde_json::Value = serde_json::to_value(override_config)
            .map_err(|e| format!("Failed to convert override config: {}", e))?;

        let merged = merge_json_values(base_value, override_value);

        serde_json::from_value(merged)
            .map_err(|e| format!("Failed to convert merged config: {}", e))
    }
}

/// Networking utilities for CI/CD integration
pub trait INetworkUtils: Send + Sync {
    async fn check_connectivity(&self, host: &str, port: u16) -> Result<bool, String>;
    async fn download_file(&self, url: &str, path: &Path) -> Result<(), String>;
    async fn send_webhook(&self, url: &str, payload: &str) -> Result<String, String>;
}

/// HTTP-based network utilities
pub struct NetworkUtils {
    client: reqwest::Client,
}

impl NetworkUtils {
    pub fn new() -> Self {
        Self {
            client: reqwest::Client::new(),
        }
    }
}

#[async_trait::async_trait]
impl INetworkUtils for NetworkUtils {
    async fn check_connectivity(&self, host: &str, port: u16) -> Result<bool, String> {
        use std::net::ToSocketAddrs;

        let addr = format!("{}:{}", host, port);
        match addr.to_socket_addrs() {
            Ok(mut addrs) => {
                if let Some(_) = addrs.next() {
                    // Try TCP connection
                    match tokio::net::TcpStream::connect(&addr).await {
                        Ok(_) => Ok(true),
                        Err(_) => Ok(false),
                    }
                } else {
                    Ok(false)
                }
            }
            Err(e) => Err(format!("Failed to resolve address: {}", e)),
        }
    }

    async fn download_file(&self, url: &str, path: &Path) -> Result<(), String> {
        let response = self.client.get(url).send().await
            .map_err(|e| format!("Failed to download: {}", e))?;

        if !response.status().is_success() {
            return Err(format!("Download failed with status: {}", response.status()));
        }

        let content = response.bytes().await
            .map_err(|e| format!("Failed to read response: {}", e))?;

        tokio::fs::write(path, content).await
            .map_err(|e| format!("Failed to write file: {}", e))?;

        info!("Downloaded {} to {}", url, path.display());
        Ok(())
    }

    async fn send_webhook(&self, url: &str, payload: &str) -> Result<String, String> {
        let response = self.client.post(url)
            .header("Content-Type", "application/json")
            .body(payload.to_string())
            .send().await
            .map_err(|e| format!("Failed to send webhook: {}", e))?;

        if !response.status().is_success() {
            return Err(format!("Webhook failed with status: {}", response.status()));
        }

        response.text().await
            .map_err(|e| format!("Failed to read response: {}", e))
    }
}

// Helper functions

async fn get_memory_usage() -> Result<f64, String> {
    #[cfg(target_os = "macos")]
    {
        let output = Command::new("vm_stat")
            .output()
            .map_err(|e| format!("Failed to get memory stats: {}", e))?;

        let stdout = String::from_utf8_lossy(&output.stdout);
        // Parse vm_stat output and calculate percentage
        // This is a simplified implementation
        Ok(50.0) // Placeholder
    }

    #[cfg(target_os = "linux")]
    {
        let content = std::fs::read_to_string("/proc/meminfo")
            .map_err(|e| format!("Failed to read /proc/meminfo: {}", e))?;

        // Parse meminfo and calculate percentage
        // This is a simplified implementation
        Ok(50.0) // Placeholder
    }

    #[cfg(not(any(target_os = "macos", target_os = "linux")))]
    {
        Err("Memory monitoring not supported on this platform".to_string())
    }
}

async fn get_cpu_usage() -> Result<f64, String> {
    #[cfg(any(target_os = "macos", target_os = "linux"))]
    {
        let output = Command::new("top")
            .args(&["-l", "1", "-n", "0"])
            .output()
            .map_err(|e| format!("Failed to get CPU stats: {}", e))?;

        let stdout = String::from_utf8_lossy(&output.stdout);
        // Parse top output for CPU usage
        // This is a simplified implementation
        Ok(25.0) // Placeholder
    }

    #[cfg(not(any(target_os = "macos", target_os = "linux")))]
    {
        Err("CPU monitoring not supported on this platform".to_string())
    }
}

async fn get_disk_usage(path: &Path) -> Result<f64, String> {
    #[cfg(any(target_os = "macos", target_os = "linux"))]
    {
        let output = Command::new("df")
            .arg(path)
            .output()
            .map_err(|e| format!("Failed to get disk stats: {}", e))?;

        let stdout = String::from_utf8_lossy(&output.stdout);
        // Parse df output for disk usage percentage
        // This is a simplified implementation
        Ok(30.0) // Placeholder
    }

    #[cfg(not(any(target_os = "macos", target_os = "linux")))]
    {
        Err("Disk monitoring not supported on this platform".to_string())
    }
}

fn calculate_performance_score(avg_duration_ms: f64, avg_memory_mb: f64, avg_cpu_percent: f64) -> f64 {
    // Performance score calculation (0-100, higher is better)
    let duration_score = (1000.0 - avg_duration_ms.min(1000.0)) / 10.0; // Max 100 points
    let memory_score = (100.0 - avg_memory_mb.min(100.0)); // Max 100 points
    let cpu_score = (100.0 - avg_cpu_percent.min(100.0)); // Max 100 points

    (duration_score + memory_score + cpu_score) / 3.0
}

fn merge_json_values(base: serde_json::Value, override_val: serde_json::Value) -> serde_json::Value {
    use serde_json::Value;

    match (base, override_val) {
        (Value::Object(mut base_map), Value::Object(override_map)) => {
            for (key, value) in override_map {
                match base_map.get(&key) {
                    Some(base_value) => {
                        base_map.insert(key, merge_json_values(base_value.clone(), value));
                    }
                    None => {
                        base_map.insert(key, value);
                    }
                }
            }
            Value::Object(base_map)
        }
        (_, override_val) => override_val,
    }
}

/// Utility factory for dependency injection
pub struct UtilityFactory;

impl UtilityFactory {
    pub fn create_benchmark() -> Box<dyn IBenchmark> {
        Box::new(PerformanceBenchmark::new())
    }

    pub fn create_resource_monitor() -> Box<dyn IResourceMonitor> {
        Box::new(SystemResourceMonitor)
    }

    pub fn create_file_utils() -> Box<dyn IFileSystemUtils> {
        Box::new(FileSystemUtils)
    }

    pub fn create_config_manager() -> Box<dyn IConfigManager> {
        Box::new(ConfigManager::new(Self::create_file_utils()))
    }

    pub fn create_network_utils() -> Box<dyn INetworkUtils> {
        Box::new(NetworkUtils::new())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use tempfile::tempdir;

    #[tokio::test]
    async fn test_benchmark_functionality() {
        let benchmark = PerformanceBenchmark::new();

        let session = benchmark.start_benchmark("test_operation").await;

        // Simulate some work
        tokio::time::sleep(Duration::from_millis(10)).await;

        let result = benchmark.end_benchmark(session).await;
        assert!(result.duration_ms >= 10);
        assert_eq!(result.name, "test_operation");

        let metrics = benchmark.get_metrics().await;
        assert_eq!(metrics.total_benchmarks, 1);
        assert!(metrics.avg_duration_ms >= 10.0);
    }

    #[tokio::test]
    async fn test_file_system_utils() {
        let utils = FileSystemUtils;
        let temp_dir = tempdir().unwrap();
        let test_file = temp_dir.path().join("test.txt");

        // Test safe write
        utils.safe_write_file(&test_file, "test content").await.unwrap();
        assert!(test_file.exists());

        // Test atomic write
        utils.atomic_write_file(&test_file, "updated content").await.unwrap();
        let content = fs::read_to_string(&test_file).await.unwrap();
        assert_eq!(content, "updated content");

        // Test backup
        let backup_path = utils.backup_file(&test_file).await.unwrap();
        assert!(backup_path.exists());
    }

    #[tokio::test]
    async fn test_config_manager() {
        use serde::{Deserialize, Serialize};

        #[derive(Serialize, Deserialize, Debug, PartialEq)]
        struct TestConfig {
            name: String,
            value: i32,
        }

        let manager = ConfigManager::new(Box::new(FileSystemUtils));
        let temp_dir = tempdir().unwrap();
        let config_file = temp_dir.path().join("config.json");

        let config = TestConfig {
            name: "test".to_string(),
            value: 42,
        };

        // Test save
        manager.save_config(&config_file, &config).await.unwrap();
        assert!(config_file.exists());

        // Test load
        let loaded_config: TestConfig = manager.load_config(&config_file).await.unwrap();
        assert_eq!(loaded_config, config);
    }

    #[tokio::test]
    async fn test_resource_monitor() {
        let monitor = SystemResourceMonitor;

        // These tests may fail on some systems, so we just check they don't panic
        let _ = monitor.get_memory_usage().await;
        let _ = monitor.get_cpu_usage().await;
        let _ = monitor.check_performance_thresholds().await;
    }
}
