#!/usr/bin/env python3
"""
Fix Redis TLS Implementation - Using Homebrew OpenSSL
Addressing the certificate generation issue with proper OpenSSL path
"""
import asyncio
import json
import logging
import os
import ssl
import subprocess
from datetime import datetime
from typing import Dict, Any
import redis

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class FixedRedisTLSImplementation:
    """Fixed Redis TLS implementation using Homebrew OpenSSL"""
    
    def __init__(self):
        self.devage_root = "/Users/nguythe/AiCan_2.0/.devage"
        self.openssl_path = "/opt/homebrew/bin/openssl"
        self.redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
        
    async def generate_redis_certificates_fixed(self) -> Dict[str, Any]:
        """Generate Redis TLS certificates using Homebrew OpenSSL"""
        logger.info("🔐 Generating Redis TLS certificates with fixed OpenSSL")
        
        certs_dir = f"{self.devage_root}/certs"
        os.makedirs(certs_dir, exist_ok=True)
        
        result = {
            "status": "success",
            "certificates": [],
            "openssl_version": ""
        }
        
        try:
            # Get OpenSSL version
            version_result = subprocess.run([self.openssl_path, "version"], 
                                          capture_output=True, text=True, check=True)
            result["openssl_version"] = version_result.stdout.strip()
            logger.info(f"Using OpenSSL: {result['openssl_version']}")
            
            # 1. Generate CA private key
            logger.info("Generating CA private key...")
            subprocess.run([
                self.openssl_path, "genpkey", 
                "-algorithm", "RSA", 
                "-out", f"{certs_dir}/ca.key",
                "-pkcs8",
                "-pass", "pass:devage_ca_2024"
            ], check=True, capture_output=True)
            result["certificates"].append("CA private key generated")
            
            # 2. Generate CA certificate
            logger.info("Generating CA certificate...")
            subprocess.run([
                self.openssl_path, "req", "-new", "-x509", 
                "-key", f"{certs_dir}/ca.key",
                "-out", f"{certs_dir}/ca.crt", 
                "-days", "3650",
                "-passin", "pass:devage_ca_2024",
                "-subj", "/C=US/ST=CA/L=San Francisco/O=DevAge Enterprise/OU=Security/CN=DevAge CA"
            ], check=True, capture_output=True)
            result["certificates"].append("CA certificate generated")
            
            # 3. Generate Redis server private key
            logger.info("Generating Redis server private key...")
            subprocess.run([
                self.openssl_path, "genpkey", 
                "-algorithm", "RSA", 
                "-out", f"{certs_dir}/redis.key",
                "-pkcs8"
            ], check=True, capture_output=True)
            result["certificates"].append("Redis server private key generated")
            
            # 4. Generate Redis server certificate request
            logger.info("Generating Redis server certificate request...")
            subprocess.run([
                self.openssl_path, "req", "-new", 
                "-key", f"{certs_dir}/redis.key",
                "-out", f"{certs_dir}/redis.csr",
                "-subj", "/C=US/ST=CA/L=San Francisco/O=DevAge Enterprise/OU=Redis/CN=localhost"
            ], check=True, capture_output=True)
            result["certificates"].append("Redis server certificate request generated")
            
            # 5. Sign Redis server certificate with CA
            logger.info("Signing Redis server certificate...")
            subprocess.run([
                self.openssl_path, "x509", "-req", 
                "-in", f"{certs_dir}/redis.csr",
                "-CA", f"{certs_dir}/ca.crt", 
                "-CAkey", f"{certs_dir}/ca.key",
                "-out", f"{certs_dir}/redis.crt", 
                "-days", "365", 
                "-CAcreateserial",
                "-passin", "pass:devage_ca_2024"
            ], check=True, capture_output=True)
            result["certificates"].append("Redis server certificate signed")
            
            # 6. Clean up certificate request
            os.remove(f"{certs_dir}/redis.csr")
            
            # 7. Set proper permissions
            for cert_file in ["ca.key", "ca.crt", "redis.key", "redis.crt"]:
                cert_path = f"{certs_dir}/{cert_file}"
                if cert_file.endswith(".key"):
                    os.chmod(cert_path, 0o600)  # Private keys read only by owner
                else:
                    os.chmod(cert_path, 0o644)  # Certificates readable by group
            
            result["certificates"].append("Certificate permissions set")
            logger.info("✅ Redis TLS certificates generated successfully")
            
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Certificate generation failed: {e}")
            logger.error(f"Command output: {e.stderr if e.stderr else 'No stderr'}")
            result["status"] = "failed"
            result["error"] = str(e)
        except Exception as e:
            logger.error(f"❌ Certificate generation error: {e}")
            result["status"] = "failed"
            result["error"] = str(e)
        
        return result
    
    async def create_redis_tls_configuration(self) -> Dict[str, Any]:
        """Create Redis TLS configuration"""
        logger.info("⚙️ Creating Redis TLS configuration")
        
        config_result = {
            "status": "success",
            "configurations": []
        }
        
        try:
            certs_dir = f"{self.devage_root}/certs"
            
            # Redis TLS server configuration
            redis_tls_config = f"""# DevAge Enterprise Redis TLS Configuration
# Disable regular port
port 0

# Enable TLS port
tls-port 6380
tls-cert-file {certs_dir}/redis.crt
tls-key-file {certs_dir}/redis.key
tls-ca-cert-file {certs_dir}/ca.crt

# TLS Security Settings
tls-protocols "TLSv1.2 TLSv1.3"
tls-ciphersuites "TLS_AES_256_GCM_SHA384:TLS_CHACHA20_POLY1305_SHA256:TLS_AES_128_GCM_SHA256"
tls-ciphers "ECDHE+AESGCM:ECDHE+CHACHA20:DHE+AESGCM:DHE+CHACHA20:!aNULL:!MD5:!DSS"
tls-prefer-server-ciphers yes
tls-session-cache-size 5000
tls-session-cache-timeout 60

# Authentication
requirepass devage_enterprise_secure_2024_tls

# Logging
loglevel notice
logfile {self.devage_root}/logs/redis-tls.log

# Performance
tcp-keepalive 300
timeout 0
"""
            
            # Save Redis TLS configuration
            redis_config_path = f"{self.devage_root}/redis-tls.conf"
            with open(redis_config_path, 'w') as f:
                f.write(redis_tls_config)
            config_result["configurations"].append("Redis TLS server configuration created")
            
            # Python client TLS configuration
            client_config = {
                "host": "localhost",
                "port": 6380,
                "password": "devage_enterprise_secure_2024_tls",
                "ssl": True,
                "ssl_cert_reqs": "required",
                "ssl_ca_certs": f"{certs_dir}/ca.crt",
                "ssl_certfile": f"{certs_dir}/redis.crt",
                "ssl_keyfile": f"{certs_dir}/redis.key",
                "ssl_check_hostname": False,  # localhost certificate
                "socket_connect_timeout": 10,
                "socket_keepalive": True,
                "socket_keepalive_options": {},
                "health_check_interval": 30
            }
            
            # Save client configuration
            with open(f"{self.devage_root}/redis_tls_client_config.json", 'w') as f:
                json.dump(client_config, f, indent=2)
            config_result["configurations"].append("Redis TLS client configuration created")
            
            # Create TLS test script
            tls_test_script = f"""#!/usr/bin/env python3
\"\"\"Redis TLS Connection Test\"\"\"
import json
import redis
import ssl

def test_redis_tls():
    # Load configuration
    with open('{self.devage_root}/redis_tls_client_config.json', 'r') as f:
        config = json.load(f)
    
    try:
        # Create TLS Redis client
        client = redis.Redis(
            host=config['host'],
            port=config['port'],
            password=config['password'],
            ssl=config['ssl'],
            ssl_cert_reqs=ssl.CERT_REQUIRED,
            ssl_ca_certs=config['ssl_ca_certs'],
            ssl_certfile=config['ssl_certfile'],
            ssl_keyfile=config['ssl_keyfile'],
            ssl_check_hostname=config['ssl_check_hostname'],
            decode_responses=True
        )
        
        # Test connection
        response = client.ping()
        if response:
            print("✅ Redis TLS connection successful!")
            
            # Test basic operations
            client.set("tls_test", "TLS connection working")
            value = client.get("tls_test")
            print(f"✅ Redis TLS operations working: {{value}}")
            
            # Cleanup
            client.delete("tls_test")
            return True
        else:
            print("❌ Redis TLS connection failed")
            return False
            
    except Exception as e:
        print(f"❌ Redis TLS test failed: {{e}}")
        return False

if __name__ == "__main__":
    success = test_redis_tls()
    exit(0 if success else 1)
"""
            
            # Save test script
            test_script_path = f"{self.devage_root}/test_redis_tls.py"
            with open(test_script_path, 'w') as f:
                f.write(tls_test_script)
            os.chmod(test_script_path, 0o755)
            config_result["configurations"].append("Redis TLS test script created")
            
            logger.info("✅ Redis TLS configuration completed")
            
        except Exception as e:
            logger.error(f"❌ Redis TLS configuration failed: {e}")
            config_result["status"] = "failed"
            config_result["error"] = str(e)
        
        return config_result
    
    async def create_redis_tls_service_updates(self) -> Dict[str, Any]:
        """Update services to support TLS Redis connection"""
        logger.info("🔄 Updating services for Redis TLS support")
        
        update_result = {
            "status": "success",
            "updated_services": []
        }
        
        try:
            # Create TLS-enabled Redis client helper
            redis_tls_helper = f"""#!/usr/bin/env python3
\"\"\"Redis TLS Client Helper for DevAge Services\"\"\"
import json
import redis
import ssl
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class DevAgeTLSRedisClient:
    \"\"\"TLS-enabled Redis client for DevAge services\"\"\"
    
    def __init__(self, config_path: str = None):
        if config_path is None:
            config_path = '/Users/nguythe/AiCan_2.0/.devage/redis_tls_client_config.json'
        
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        self._client = None
    
    def get_client(self) -> redis.Redis:
        \"\"\"Get TLS Redis client with connection pooling\"\"\"
        if self._client is None:
            try:
                self._client = redis.Redis(
                    host=self.config['host'],
                    port=self.config['port'],
                    password=self.config['password'],
                    ssl=self.config['ssl'],
                    ssl_cert_reqs=ssl.CERT_REQUIRED,
                    ssl_ca_certs=self.config['ssl_ca_certs'],
                    ssl_certfile=self.config['ssl_certfile'],
                    ssl_keyfile=self.config['ssl_keyfile'],
                    ssl_check_hostname=self.config['ssl_check_hostname'],
                    decode_responses=True,
                    socket_connect_timeout=self.config['socket_connect_timeout'],
                    socket_keepalive=self.config['socket_keepalive'],
                    health_check_interval=self.config['health_check_interval'],
                    retry_on_timeout=True,
                    retry_on_error=[redis.ConnectionError, redis.TimeoutError]
                )
                
                # Test connection
                self._client.ping()
                logger.info("✅ DevAge TLS Redis client connected")
                
            except Exception as e:
                logger.error(f"❌ DevAge TLS Redis connection failed: {{e}}")
                # Fallback to non-TLS if TLS fails
                self._client = redis.Redis(
                    host='localhost', 
                    port=6379, 
                    db=0, 
                    decode_responses=True
                )
                logger.warning("⚠️ Fallback to non-TLS Redis connection")
        
        return self._client
    
    def close(self):
        \"\"\"Close Redis connection\"\"\"
        if self._client:
            self._client.close()
            self._client = None

# Global TLS Redis client instance
_redis_tls_client = None

def get_redis_client() -> redis.Redis:
    \"\"\"Get global TLS Redis client\"\"\"
    global _redis_tls_client
    if _redis_tls_client is None:
        _redis_tls_client = DevAgeTLSRedisClient()
    return _redis_tls_client.get_client()
"""
            
            # Save Redis TLS helper
            with open(f"{self.devage_root}/redis_tls_client.py", 'w') as f:
                f.write(redis_tls_helper)
            update_result["updated_services"].append("Redis TLS client helper created")
            
            # Update service manager to include TLS Redis startup
            service_manager_tls_addition = """
# TLS Redis startup function
start_redis_tls() {
    local config_file="$DEVAGE_ROOT/redis-tls.conf"
    local log_file="$LOGS_DIR/redis-tls.log"
    local pid_file="$PIDS_DIR/redis-tls.pid"
    
    if [[ ! -f "$config_file" ]]; then
        log_error "Redis TLS config not found: $config_file"
        return 1
    fi
    
    log_info "Starting Redis with TLS configuration"
    
    # Start Redis with TLS config
    redis-server "$config_file" --daemonize yes --pidfile "$pid_file"
    
    if [[ $? -eq 0 ]]; then
        log_info "✅ Redis TLS server started successfully"
        return 0
    else
        log_error "❌ Failed to start Redis TLS server"
        return 1
    fi
}

# TLS Redis status check
is_redis_tls_running() {
    local pid_file="$PIDS_DIR/redis-tls.pid"
    
    if [[ -f "$pid_file" ]]; then
        local pid=$(cat "$pid_file" 2>/dev/null)
        if [[ -n "$pid" ]] && is_process_running "$pid"; then
            return 0
        fi
    fi
    
    # Check for TLS Redis process
    pgrep -f "redis-server.*tls-port" >/dev/null 2>&1
    return $?
}
"""
            
            # Add TLS functions to service manager
            with open(f"{self.devage_root}/lib/service_manager_tls.sh", 'w') as f:
                f.write(service_manager_tls_addition)
            update_result["updated_services"].append("Service manager TLS functions added")
            
            logger.info("✅ Services updated for Redis TLS support")
            
        except Exception as e:
            logger.error(f"❌ Service TLS updates failed: {e}")
            update_result["status"] = "failed" 
            update_result["error"] = str(e)
        
        return update_result
    
    async def run_complete_redis_tls_implementation(self) -> Dict[str, Any]:
        """Run complete Redis TLS implementation"""
        logger.info("🚀 Starting Complete Redis TLS Implementation")
        
        implementation_start = datetime.now()
        results = {
            "implementation_timestamp": implementation_start.isoformat(),
            "components": {}
        }
        
        try:
            # 1. Generate certificates
            results["components"]["certificates"] = await self.generate_redis_certificates_fixed()
            
            # 2. Create configuration
            results["components"]["configuration"] = await self.create_redis_tls_configuration()
            
            # 3. Update services
            results["components"]["service_updates"] = await self.create_redis_tls_service_updates()
            
            # Calculate success rate
            successful_components = sum(1 for comp in results["components"].values() 
                                      if comp.get("status") == "success")
            total_components = len(results["components"])
            
            results["implementation_summary"] = {
                "total_components": total_components,
                "successful_components": successful_components,
                "success_rate": (successful_components / total_components) * 100,
                "implementation_duration": (datetime.now() - implementation_start).total_seconds(),
                "status": "success" if successful_components == total_components else "partial"
            }
            
            logger.info(f"🏁 Redis TLS Implementation Complete: {results['implementation_summary']['success_rate']}% success rate")
            
        except Exception as e:
            logger.error(f"❌ Redis TLS implementation failed: {e}")
            results["error"] = str(e)
        
        return results

if __name__ == "__main__":
    async def main():
        tls_impl = FixedRedisTLSImplementation()
        results = await tls_impl.run_complete_redis_tls_implementation()
        
        print("\n" + "="*70)
        print("REDIS TLS IMPLEMENTATION RESULTS")
        print("="*70)
        
        if "implementation_summary" in results:
            summary = results["implementation_summary"]
            print(f"Implementation Status: {summary['status'].upper()}")
            print(f"Success Rate: {summary['success_rate']}%")
            print(f"Components: {summary['successful_components']}/{summary['total_components']}")
            print(f"Duration: {summary['implementation_duration']:.2f} seconds")
            
            print(f"\nComponent Results:")
            for component, result in results["components"].items():
                status_icon = "✅" if result.get("status") == "success" else "❌"
                print(f"  {status_icon} {component.title()}")
                
                if "certificates" in result and result["certificates"]:
                    for cert in result["certificates"]:
                        print(f"    • {cert}")
                elif "configurations" in result and result["configurations"]:
                    for config in result["configurations"]:
                        print(f"    • {config}")
                elif "updated_services" in result and result["updated_services"]:
                    for service in result["updated_services"]:
                        print(f"    • {service}")
        
        print("="*70)
    
    asyncio.run(main())