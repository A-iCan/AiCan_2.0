#!/usr/bin/env python3
"""
Generate Redis TLS Certificates - Fixed with proper extensions
Adding key usage and basic constraints for proper SSL verification
"""
import os
import subprocess
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def generate_redis_certificates_with_extensions():
    """Generate Redis TLS certificates with proper SSL extensions"""
    devage_root = "/Users/nguythe/AiCan_2.0/.devage"
    certs_dir = f"{devage_root}/certs"
    openssl_path = "/opt/homebrew/bin/openssl"
    
    os.makedirs(certs_dir, exist_ok=True)
    
    try:
        logger.info("🔐 Generating Redis TLS certificates with SSL extensions")
        
        # Create OpenSSL configuration file for proper extensions
        openssl_config = f"""[req]
distinguished_name = req_distinguished_name
req_extensions = v3_req
prompt = no

[req_distinguished_name]
C = US
ST = CA
L = San Francisco
O = DevAge Enterprise
OU = Security
CN = DevAge CA

[v3_req]
basicConstraints = CA:FALSE
keyUsage = nonRepudiation, digitalSignature, keyEncipherment

[v3_ca]
basicConstraints = critical, CA:TRUE, pathlen:0
keyUsage = critical, keyCertSign, cRLSign
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid:always,issuer:always

[v3_server]
basicConstraints = CA:FALSE
keyUsage = critical, digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = @alt_names
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid,issuer

[alt_names]
DNS.1 = localhost
IP.1 = 127.0.0.1
IP.2 = ::1
"""
        
        config_path = f"{certs_dir}/openssl.conf"
        with open(config_path, 'w') as f:
            f.write(openssl_config)
        logger.info("✅ OpenSSL configuration created")
        
        # 1. Generate CA private key
        logger.info("Generating CA private key...")
        subprocess.run([
            openssl_path, "genpkey",
            "-algorithm", "RSA",
            "-out", f"{certs_dir}/ca.key",
            "-aes256",
            "-pass", "pass:devage_ca_2024"
        ], check=True, capture_output=True)
        logger.info("✅ CA private key generated")
        
        # 2. Generate CA certificate with proper extensions
        logger.info("Generating CA certificate with extensions...")
        subprocess.run([
            openssl_path, "req", "-new", "-x509",
            "-key", f"{certs_dir}/ca.key",
            "-out", f"{certs_dir}/ca.crt",
            "-days", "3650",
            "-passin", "pass:devage_ca_2024",
            "-config", config_path,
            "-extensions", "v3_ca"
        ], check=True, capture_output=True)
        logger.info("✅ CA certificate with extensions generated")
        
        # 3. Generate Redis server private key
        logger.info("Generating Redis server private key...")
        subprocess.run([
            openssl_path, "genpkey",
            "-algorithm", "RSA",
            "-out", f"{certs_dir}/redis.key"
        ], check=True, capture_output=True)
        logger.info("✅ Redis server private key generated")
        
        # 4. Generate Redis server certificate request with extensions
        logger.info("Generating Redis server certificate request...")
        subprocess.run([
            openssl_path, "req", "-new",
            "-key", f"{certs_dir}/redis.key",
            "-out", f"{certs_dir}/redis.csr",
            "-config", config_path,
            "-subj", "/C=US/ST=CA/L=San Francisco/O=DevAge Enterprise/OU=Redis/CN=localhost"
        ], check=True, capture_output=True)
        logger.info("✅ Redis server certificate request generated")
        
        # 5. Sign Redis server certificate with CA and proper extensions
        logger.info("Signing Redis server certificate with extensions...")
        subprocess.run([
            openssl_path, "x509", "-req",
            "-in", f"{certs_dir}/redis.csr",
            "-CA", f"{certs_dir}/ca.crt",
            "-CAkey", f"{certs_dir}/ca.key",
            "-out", f"{certs_dir}/redis.crt",
            "-days", "365",
            "-CAcreateserial",
            "-passin", "pass:devage_ca_2024",
            "-extensions", "v3_server",
            "-extfile", config_path
        ], check=True, capture_output=True)
        logger.info("✅ Redis server certificate signed with extensions")
        
        # 6. Clean up
        os.remove(f"{certs_dir}/redis.csr")
        logger.info("✅ Certificate request cleaned up")
        
        # 7. Set proper permissions
        os.chmod(f"{certs_dir}/ca.key", 0o600)
        os.chmod(f"{certs_dir}/redis.key", 0o600)
        os.chmod(f"{certs_dir}/ca.crt", 0o644)
        os.chmod(f"{certs_dir}/redis.crt", 0o644)
        logger.info("✅ Certificate permissions set")
        
        # 8. Verify certificates with extensions
        logger.info("Verifying certificates with extensions...")
        
        # Verify CA certificate extensions
        ca_verify = subprocess.run([
            openssl_path, "x509", "-in", f"{certs_dir}/ca.crt",
            "-text", "-noout"
        ], capture_output=True, text=True)
        
        if ca_verify.returncode == 0 and "CA:TRUE" in ca_verify.stdout:
            logger.info("✅ CA certificate verified with CA extensions")
        else:
            logger.error("❌ CA certificate verification failed")
            
        # Verify Redis certificate extensions
        redis_verify = subprocess.run([
            openssl_path, "x509", "-in", f"{certs_dir}/redis.crt",
            "-text", "-noout"
        ], capture_output=True, text=True)
        
        if redis_verify.returncode == 0 and "Subject Alternative Name" in redis_verify.stdout:
            logger.info("✅ Redis certificate verified with server extensions")
        else:
            logger.error("❌ Redis certificate verification failed")
        
        # Test certificate chain
        chain_verify = subprocess.run([
            openssl_path, "verify",
            "-CAfile", f"{certs_dir}/ca.crt",
            f"{certs_dir}/redis.crt"
        ], capture_output=True, text=True)
        
        if chain_verify.returncode == 0:
            logger.info("✅ Certificate chain verification passed")
        else:
            logger.error(f"❌ Certificate chain verification failed: {chain_verify.stdout}")
        
        logger.info("✅ Redis TLS certificates generated successfully with proper extensions")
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
    success = generate_redis_certificates_with_extensions()
    print(f"\nCertificate generation with extensions: {'✅ SUCCESS' if success else '❌ FAILED'}")
    exit(0 if success else 1)