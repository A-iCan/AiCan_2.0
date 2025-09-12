#!/usr/bin/env python3
"""
Generate Redis TLS Certificates - Fixed for OpenSSL 3.x
Using correct OpenSSL 3.x command syntax
"""
import os
import subprocess
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def generate_redis_certificates():
    """Generate Redis TLS certificates with correct OpenSSL 3.x syntax"""
    devage_root = "/Users/nguythe/AiCan_2.0/.devage"
    certs_dir = f"{devage_root}/certs"
    openssl_path = "/opt/homebrew/bin/openssl"
    
    os.makedirs(certs_dir, exist_ok=True)
    
    try:
        logger.info("🔐 Generating Redis TLS certificates (OpenSSL 3.x)")
        
        # 1. Generate CA private key (fixed syntax)
        logger.info("Generating CA private key...")
        subprocess.run([
            openssl_path, "genpkey", 
            "-algorithm", "RSA",
            "-out", f"{certs_dir}/ca.key",
            "-aes256",
            "-pass", "pass:devage_ca_2024"
        ], check=True, capture_output=True)
        logger.info("✅ CA private key generated")
        
        # 2. Generate CA certificate
        logger.info("Generating CA certificate...")
        subprocess.run([
            openssl_path, "req", "-new", "-x509",
            "-key", f"{certs_dir}/ca.key",
            "-out", f"{certs_dir}/ca.crt",
            "-days", "3650",
            "-passin", "pass:devage_ca_2024",
            "-subj", "/C=US/ST=CA/L=San Francisco/O=DevAge Enterprise/OU=Security/CN=DevAge CA"
        ], check=True, capture_output=True)
        logger.info("✅ CA certificate generated")
        
        # 3. Generate Redis server private key (no password for server key)
        logger.info("Generating Redis server private key...")
        subprocess.run([
            openssl_path, "genpkey",
            "-algorithm", "RSA",
            "-out", f"{certs_dir}/redis.key"
        ], check=True, capture_output=True)
        logger.info("✅ Redis server private key generated")
        
        # 4. Generate Redis server certificate request
        logger.info("Generating Redis server certificate request...")
        subprocess.run([
            openssl_path, "req", "-new",
            "-key", f"{certs_dir}/redis.key",
            "-out", f"{certs_dir}/redis.csr",
            "-subj", "/C=US/ST=CA/L=San Francisco/O=DevAge Enterprise/OU=Redis/CN=localhost"
        ], check=True, capture_output=True)
        logger.info("✅ Redis server certificate request generated")
        
        # 5. Sign Redis server certificate with CA
        logger.info("Signing Redis server certificate...")
        subprocess.run([
            openssl_path, "x509", "-req",
            "-in", f"{certs_dir}/redis.csr",
            "-CA", f"{certs_dir}/ca.crt",
            "-CAkey", f"{certs_dir}/ca.key",
            "-out", f"{certs_dir}/redis.crt",
            "-days", "365",
            "-CAcreateserial",
            "-passin", "pass:devage_ca_2024"
        ], check=True, capture_output=True)
        logger.info("✅ Redis server certificate signed")
        
        # 6. Clean up certificate request
        os.remove(f"{certs_dir}/redis.csr")
        logger.info("✅ Certificate request cleaned up")
        
        # 7. Set proper permissions
        os.chmod(f"{certs_dir}/ca.key", 0o600)     # CA private key - owner only
        os.chmod(f"{certs_dir}/redis.key", 0o600)  # Redis private key - owner only
        os.chmod(f"{certs_dir}/ca.crt", 0o644)     # CA certificate - readable
        os.chmod(f"{certs_dir}/redis.crt", 0o644)  # Redis certificate - readable
        logger.info("✅ Certificate permissions set")
        
        # 8. Verify certificates
        logger.info("Verifying certificates...")
        
        # Verify CA certificate
        ca_verify = subprocess.run([
            openssl_path, "x509", "-in", f"{certs_dir}/ca.crt", 
            "-text", "-noout"
        ], capture_output=True, text=True)
        
        if ca_verify.returncode == 0:
            logger.info("✅ CA certificate verified")
        else:
            logger.error("❌ CA certificate verification failed")
        
        # Verify Redis certificate
        redis_verify = subprocess.run([
            openssl_path, "x509", "-in", f"{certs_dir}/redis.crt",
            "-text", "-noout"
        ], capture_output=True, text=True)
        
        if redis_verify.returncode == 0:
            logger.info("✅ Redis certificate verified")
        else:
            logger.error("❌ Redis certificate verification failed")
        
        # List generated files
        cert_files = os.listdir(certs_dir)
        logger.info(f"Generated certificate files: {cert_files}")
        
        return True
        
    except subprocess.CalledProcessError as e:
        logger.error(f"❌ Certificate generation failed: {e}")
        if e.stderr:
            logger.error(f"Error output: {e.stderr.decode()}")
        return False
    except Exception as e:
        logger.error(f"❌ Certificate generation error: {e}")
        return False

if __name__ == "__main__":
    success = generate_redis_certificates()
    print(f"\nCertificate generation: {'✅ SUCCESS' if success else '❌ FAILED'}")
    exit(0 if success else 1)