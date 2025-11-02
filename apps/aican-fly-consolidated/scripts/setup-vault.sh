#!/bin/bash
# HashiCorp Vault Setup Script for Flight Booking System
# Initializes vault and configures secrets for secure API access

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
VAULT_ADDR="${VAULT_ADDR:-http://localhost:8200}"
VAULT_CONFIG_PATH="${VAULT_CONFIG_PATH:-./vault-config.yaml}"
VAULT_DATA_PATH="${VAULT_DATA_PATH:-./vault-data}"

echo -e "${BLUE}🔐 Flight Booking System - Vault Setup${NC}"
echo "=================================================="

# Check if vault is installed
if ! command -v vault &> /dev/null; then
    echo -e "${RED}❌ HashiCorp Vault not found. Installing...${NC}"

    # Install vault based on OS
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        if command -v brew &> /dev/null; then
            brew tap hashicorp/tap
            brew install hashicorp/tap/vault
        else
            echo -e "${RED}❌ Homebrew not found. Please install Vault manually${NC}"
            exit 1
        fi
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        # Linux
        curl -fsSL https://apt.releases.hashicorp.com/gpg | sudo apt-key add -
        sudo apt-add-repository "deb [arch=amd64] https://apt.releases.hashicorp.com $(lsb_release -cs) main"
        sudo apt-get update && sudo apt-get install vault
    else
        echo -e "${RED}❌ Unsupported OS. Please install Vault manually${NC}"
        exit 1
    fi
fi

# Create vault directories
echo -e "${YELLOW}📁 Creating vault directories...${NC}"
mkdir -p "${VAULT_DATA_PATH}"
mkdir -p ./vault-logs
mkdir -p ./vault-certs

# Generate self-signed certificates for development
echo -e "${YELLOW}🔒 Generating development certificates...${NC}"
if [ ! -f "./vault-certs/vault.crt" ]; then
    openssl req -new -newkey rsa:4096 -days 365 -nodes -x509 \
        -subj "/C=US/ST=CA/L=San Francisco/O=Flight Booking/CN=vault.flightbooking.internal" \
        -keyout ./vault-certs/vault.key \
        -out ./vault-certs/vault.crt

    # Set proper permissions
    chmod 600 ./vault-certs/vault.key
    chmod 644 ./vault-certs/vault.crt
fi

# Start Vault server in background
echo -e "${YELLOW}🚀 Starting Vault server...${NC}"
vault server -config="${VAULT_CONFIG_PATH}" &
VAULT_PID=$!

# Wait for vault to start
sleep 5

# Export vault address
export VAULT_ADDR="${VAULT_ADDR}"

# Initialize vault if not already initialized
echo -e "${YELLOW}🔧 Initializing Vault...${NC}"
if ! vault status &>/dev/null; then
    echo -e "${BLUE}🔑 Vault not initialized. Initializing now...${NC}"

    # Initialize with 5 key shares and 3 threshold
    vault operator init -key-shares=5 -key-threshold=3 -format=json > vault-init.json

    echo -e "${GREEN}✅ Vault initialized successfully${NC}"
    echo -e "${YELLOW}⚠️  IMPORTANT: Save the keys and root token from vault-init.json${NC}"

    # Extract unseal keys and root token
    UNSEAL_KEY_1=$(cat vault-init.json | jq -r '.unseal_keys_b64[0]')
    UNSEAL_KEY_2=$(cat vault-init.json | jq -r '.unseal_keys_b64[1]')
    UNSEAL_KEY_3=$(cat vault-init.json | jq -r '.unseal_keys_b64[2]')
    ROOT_TOKEN=$(cat vault-init.json | jq -r '.root_token')

    # Unseal vault
    echo -e "${YELLOW}🔓 Unsealing Vault...${NC}"
    vault operator unseal "$UNSEAL_KEY_1"
    vault operator unseal "$UNSEAL_KEY_2"
    vault operator unseal "$UNSEAL_KEY_3"

    # Login with root token
    vault auth "$ROOT_TOKEN"

else
    echo -e "${GREEN}✅ Vault already initialized${NC}"
    echo -e "${YELLOW}💡 Use: vault auth <root_token> to login${NC}"
fi

# Enable KV secrets engine
echo -e "${YELLOW}🔧 Configuring secrets engines...${NC}"
vault secrets enable -version=2 -path=flight-booking kv || echo "KV engine already enabled"

# Create secrets structure
echo -e "${YELLOW}📝 Creating secrets structure...${NC}"

# Flight API secrets
vault kv put flight-booking/apis/amadeus \
    api_key="YOUR_AMADEUS_API_KEY" \
    api_secret="YOUR_AMADEUS_API_SECRET" \
    endpoint="https://api.amadeus.com"

vault kv put flight-booking/apis/sabre \
    api_key="YOUR_SABRE_API_KEY" \
    api_secret="YOUR_SABRE_API_SECRET" \
    endpoint="https://api.sabre.com"

# Database secrets
vault kv put flight-booking/database/primary \
    host="localhost" \
    port="5432" \
    database="flight_booking_db" \
    username="flight_user" \
    password="$(openssl rand -base64 32)"

vault kv put flight-booking/database/redis \
    host="localhost" \
    port="6379" \
    password="$(openssl rand -base64 32)" \
    database="0"

# JWT secrets
vault kv put flight-booking/auth/jwt \
    secret="$(openssl rand -base64 64)" \
    expires_in="24h" \
    refresh_expires_in="7d"

# Payment processor secrets
vault kv put flight-booking/payments/stripe \
    public_key="pk_test_YOUR_STRIPE_PUBLIC_KEY" \
    secret_key="sk_test_YOUR_STRIPE_SECRET_KEY" \
    webhook_secret="whsec_YOUR_WEBHOOK_SECRET"

vault kv put flight-booking/payments/paypal \
    client_id="YOUR_PAYPAL_CLIENT_ID" \
    client_secret="YOUR_PAYPAL_CLIENT_SECRET" \
    mode="sandbox"

# External service secrets
vault kv put flight-booking/services/email \
    provider="sendgrid" \
    api_key="YOUR_SENDGRID_API_KEY" \
    from_email="noreply@flightbooking.com"

vault kv put flight-booking/services/sms \
    provider="twilio" \
    account_sid="YOUR_TWILIO_ACCOUNT_SID" \
    auth_token="YOUR_TWILIO_AUTH_TOKEN" \
    from_number="+1234567890"

# Monitoring secrets
vault kv put flight-booking/monitoring/sentry \
    dsn="YOUR_SENTRY_DSN"

vault kv put flight-booking/monitoring/newrelic \
    license_key="YOUR_NEWRELIC_LICENSE_KEY"

# Create policy for flight booking application
echo -e "${YELLOW}📋 Creating access policies...${NC}"
cat > flight-booking-policy.hcl << EOF
# Flight Booking Application Policy
path "flight-booking/*" {
  capabilities = ["read", "list"]
}

path "flight-booking/apis/*" {
  capabilities = ["read"]
}

path "flight-booking/database/*" {
  capabilities = ["read"]
}

path "flight-booking/auth/*" {
  capabilities = ["read"]
}

path "flight-booking/payments/*" {
  capabilities = ["read"]
}

path "flight-booking/services/*" {
  capabilities = ["read"]
}

path "flight-booking/monitoring/*" {
  capabilities = ["read"]
}
EOF

vault policy write flight-booking-app flight-booking-policy.hcl

# Enable AppRole auth method
echo -e "${YELLOW}🔐 Configuring application authentication...${NC}"
vault auth enable approle || echo "AppRole already enabled"

# Create role for flight booking app
vault write auth/approle/role/flight-booking-app \
    token_policies="flight-booking-app" \
    token_ttl=24h \
    token_max_ttl=48h \
    bind_secret_id=true

# Get role ID and secret ID
ROLE_ID=$(vault read -field=role_id auth/approle/role/flight-booking-app/role-id)
SECRET_ID=$(vault write -field=secret_id auth/approle/role/flight-booking-app/secret-id)

# Create environment file with vault configuration
echo -e "${YELLOW}📄 Creating local environment configuration...${NC}"
cat > .env.vault << EOF
# Vault Configuration
VAULT_ADDR=${VAULT_ADDR}
VAULT_ROLE_ID=${ROLE_ID}
VAULT_SECRET_ID=${SECRET_ID}
VAULT_MOUNT_PATH=flight-booking

# Generated at: $(date)
EOF

echo -e "${GREEN}✅ Vault setup completed successfully!${NC}"
echo ""
echo -e "${BLUE}📋 Next Steps:${NC}"
echo "1. Update the secrets in Vault with your actual API keys:"
echo "   vault kv put flight-booking/apis/amadeus api_key=\"YOUR_REAL_KEY\""
echo ""
echo "2. Source the vault environment:"
echo "   source .env.vault"
echo ""
echo "3. Test the setup:"
echo "   ./scripts/test-vault-connection.sh"
echo ""
echo -e "${YELLOW}⚠️  Security Notes:${NC}"
echo "- Keep vault-init.json secure and backup the unseal keys"
echo "- Change default passwords in production"
echo "- Use proper SSL certificates in production"
echo "- Rotate secrets regularly"
echo ""
echo -e "${GREEN}🔐 Vault is running at: ${VAULT_ADDR}${NC}"
echo -e "${GREEN}🎯 Process ID: ${VAULT_PID}${NC}"

# Save PID for easy cleanup
echo $VAULT_PID > vault.pid

echo ""
echo -e "${BLUE}To stop vault: kill \$(cat vault.pid)${NC}"