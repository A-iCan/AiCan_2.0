#!/usr/bin/env python3

"""
Deploy Email Credentials to Agent Accessible Locations
Ensures all agents can access email credentials from standard locations
Supports multiple credential sources and deployment strategies
"""

import os
import sys
import json
import shutil
from pathlib import Path
from datetime import datetime

class CredentialDeployment:
    """Deploy credentials to agent-accessible locations"""

    # Standard locations agents will check for credentials
    AGENT_CREDENTIAL_LOCATIONS = [
        Path.home() / ".aican_credentials",  # User home
        Path.home() / ".env.local",  # Local env file
        Path("/etc/aican/credentials.json"),  # System location (if writable)
        Path("/var/lib/aican/credentials.json"),  # Service location (if writable)
        Path("./.env.local"),  # Project root
    ]

    # Credential keys agents should have access to
    REQUIRED_CREDENTIALS = [
        "GMAIL_SMTP_PASSWORD",
        "SENDGRID_API_KEY",
        "MAILGUN_API_KEY",
        "AWS_ACCESS_KEY_ID",
        "AWS_SECRET_ACCESS_KEY",
        "GOOGLE_APPLICATION_CREDENTIALS",
    ]

    def __init__(self):
        self.deployments = []
        self.errors = []

    def gather_credentials(self):
        """Gather all available credentials from environment"""
        creds = {}
        for key in self.REQUIRED_CREDENTIALS:
            value = os.environ.get(key)
            if value:
                creds[key] = value
        return creds

    def deploy_to_user_location(self, credentials):
        """Deploy credentials to user home directory (primary agent location)"""
        try:
            cred_file = Path.home() / ".aican_credentials"

            # Create backup if exists
            if cred_file.exists():
                backup = Path.home() / f".aican_credentials.backup.{datetime.now().timestamp()}"
                shutil.copy2(cred_file, backup)
                print(f"✅ Created backup: {backup}")

            # Write credentials as shell exports (for bash/zsh sourcing by agents)
            with open(cred_file, 'w') as f:
                f.write("# Email Credentials for AiCan Agents\n")
                f.write(f"# Generated: {datetime.now().isoformat()}\n")
                f.write("# Source this file in agent startup scripts\n\n")

                for key, value in credentials.items():
                    # Escape single quotes in value
                    escaped_value = value.replace("'", "'\\''")
                    f.write(f"export {key}='{escaped_value}'\n")

            # Set restrictive permissions (600 = rw-------)
            os.chmod(cred_file, 0o600)

            self.deployments.append({
                "location": str(cred_file),
                "format": "shell_exports",
                "permissions": "600",
                "credentials": list(credentials.keys()),
            })

            print(f"✅ Deployed to: {cred_file}")
            print(f"   Permissions: 600 (user read/write only)")
            print(f"   Format: Shell exports (source-able)")

            return True
        except Exception as e:
            self.errors.append(f"User location deployment failed: {e}")
            return False

    def deploy_to_env_file(self, credentials):
        """Deploy credentials to .env.local in project root"""
        try:
            env_file = Path(".env.local")

            # Read existing .env.local if it exists
            existing_vars = {}
            if env_file.exists():
                with open(env_file, 'r') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#') and '=' in line:
                            key, value = line.split('=', 1)
                            existing_vars[key.strip()] = value.strip()

            # Merge with new credentials (new credentials override)
            existing_vars.update(credentials)

            # Create backup if exists
            if env_file.exists():
                backup = Path(f".env.local.backup.{datetime.now().timestamp()}")
                shutil.copy2(env_file, backup)
                print(f"✅ Created backup: {backup}")

            # Write merged credentials
            with open(env_file, 'w') as f:
                f.write("# Email Credentials for AiCan Agents\n")
                f.write(f"# Generated: {datetime.now().isoformat()}\n")
                f.write("# DO NOT COMMIT TO GITHUB\n\n")

                for key, value in sorted(existing_vars.items()):
                    f.write(f"{key}={value}\n")

            # Set restrictive permissions
            os.chmod(env_file, 0o600)

            self.deployments.append({
                "location": str(env_file),
                "format": "dotenv",
                "permissions": "600",
                "credentials": list(credentials.keys()),
            })

            print(f"✅ Deployed to: {env_file}")
            print(f"   Permissions: 600 (user read/write only)")
            print(f"   Format: .env (Python/Node.js compatible)")

            return True
        except Exception as e:
            self.errors.append(f".env.local deployment failed: {e}")
            return False

    def deploy_to_json_file(self, credentials):
        """Deploy credentials to JSON file for programmatic agent access"""
        try:
            json_file = Path.home() / ".aican_credentials.json"

            # Create metadata
            cred_data = {
                "generated_at": datetime.now().isoformat(),
                "credentials": credentials,
                "agent_locations": [str(p) for p in self.AGENT_CREDENTIAL_LOCATIONS],
            }

            # Create backup if exists
            if json_file.exists():
                backup = Path.home() / f".aican_credentials.json.backup.{datetime.now().timestamp()}"
                shutil.copy2(json_file, backup)

            # Write JSON
            with open(json_file, 'w') as f:
                json.dump(cred_data, f, indent=2)

            # Set restrictive permissions
            os.chmod(json_file, 0o600)

            self.deployments.append({
                "location": str(json_file),
                "format": "json",
                "permissions": "600",
                "credentials": list(credentials.keys()),
            })

            print(f"✅ Deployed to: {json_file}")
            print(f"   Permissions: 600 (user read/write only)")
            print(f"   Format: JSON (Python/Node.js compatible)")

            return True
        except Exception as e:
            self.errors.append(f"JSON deployment failed: {e}")
            return False

    def generate_agent_loader_code(self):
        """Generate code agents can use to load credentials"""
        loader_python = """
# Add this to agent startup (Python)
import os
import json
from pathlib import Path

def load_email_credentials():
    '''Load email credentials from standard agent locations'''
    locations = [
        Path.home() / '.aican_credentials.json',
        Path.home() / '.aican_credentials',
        Path('.env.local'),
        Path.home() / '.env.local',
    ]

    for location in locations:
        if location.exists():
            if location.suffix == '.json':
                with open(location) as f:
                    data = json.load(f)
                    for key, value in data.get('credentials', {}).items():
                        os.environ[key] = value
                    return True
            else:
                # Parse shell exports
                with open(location) as f:
                    for line in f:
                        if '=' in line and not line.startswith('#'):
                            key, value = line.strip().split('=', 1)
                            os.environ[key] = value.strip(\"'\\\"\")
                return True

    raise FileNotFoundError("Email credentials not found in standard locations")

# Call at agent startup
load_email_credentials()
"""

        loader_bash = """
# Add this to agent startup script (Bash)
load_email_credentials() {
    local cred_file="$HOME/.aican_credentials"

    if [ -f "$cred_file" ]; then
        # shellcheck source=/dev/null
        source "$cred_file"
        return 0
    fi

    # Try JSON file
    local json_file="$HOME/.aican_credentials.json"
    if [ -f "$json_file" ]; then
        # Parse JSON with jq if available
        if command -v jq &> /dev/null; then
            export GMAIL_SMTP_PASSWORD=$(jq -r '.credentials.GMAIL_SMTP_PASSWORD // empty' "$json_file")
            export SENDGRID_API_KEY=$(jq -r '.credentials.SENDGRID_API_KEY // empty' "$json_file")
            return 0
        fi
    fi

    # Try .env.local
    if [ -f ".env.local" ]; then
        export $(grep -v '^#' .env.local | xargs)
        return 0
    fi

    return 1
}

load_email_credentials
"""

        return {
            "python": loader_python,
            "bash": loader_bash,
        }

    def generate_deployment_report(self):
        """Generate deployment report for documentation"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "deployments": self.deployments,
            "errors": self.errors,
            "agent_loader_instructions": {
                "python": "Add load_email_credentials() call to agent __init__.py",
                "bash": "Source credential file in agent startup script",
            },
            "verification_commands": {
                "check_credentials": "python3 scripts/email_credential_validator.py",
                "verify_env": "env | grep -E 'GMAIL|SENDGRID|MAILGUN|AWS|GOOGLE'",
                "verify_files": "ls -la ~/.aican_credentials*",
            },
        }
        return report

    def print_summary(self):
        """Print deployment summary"""
        print("\n" + "=" * 70)
        print("CREDENTIAL DEPLOYMENT SUMMARY")
        print("=" * 70 + "\n")

        if self.deployments:
            print(f"✅ Successfully deployed to {len(self.deployments)} location(s):\n")
            for deploy in self.deployments:
                print(f"  Location: {deploy['location']}")
                print(f"  Format: {deploy['format']}")
                print(f"  Permissions: {deploy['permissions']}")
                print(f"  Credentials: {', '.join(deploy['credentials'])}")
                print()
        else:
            print("❌ No successful deployments\n")

        if self.errors:
            print(f"⚠️  {len(self.errors)} deployment error(s):\n")
            for error in self.errors:
                print(f"  • {error}\n")

        print("=" * 70)
        print("AGENT ACCESS INSTRUCTIONS")
        print("=" * 70 + "\n")

        print("Agents can access credentials from these locations:")
        for location in self.AGENT_CREDENTIAL_LOCATIONS:
            print(f"  • {location}")

        print("\n" + "=" * 70)
        print("NEXT STEPS")
        print("=" * 70 + "\n")
        print("1. Verify credentials were deployed:")
        print("   $ python3 scripts/email_credential_validator.py\n")
        print("2. Add credential loader to agent startup code:")
        print("   • Python agents: Call load_email_credentials()")
        print("   • Bash scripts: Source ~/.aican_credentials\n")
        print("3. Test email send:")
        print("   $ python3 send_mp_2025_11_002_direct.py\n")

def main():
    """Execute credential deployment"""
    print("=" * 70)
    print("CREDENTIAL DEPLOYMENT TOOL")
    print("=" * 70 + "\n")

    # Gather credentials
    deployer = CredentialDeployment()
    credentials = deployer.gather_credentials()

    if not credentials:
        print("❌ No credentials found in environment")
        print("   Run setup first: ./scripts/setup_email_credentials.sh")
        return 1

    print(f"Found {len(credentials)} credential(s):\n")
    for key in credentials.keys():
        print(f"  • {key}")
    print()

    # Deploy to all locations
    deployer.deploy_to_user_location(credentials)
    print()
    deployer.deploy_to_env_file(credentials)
    print()
    deployer.deploy_to_json_file(credentials)

    # Generate loader code
    loaders = deployer.generate_agent_loader_code()

    # Save loader code
    agent_helpers_dir = Path("scripts/agent_credential_loaders")
    agent_helpers_dir.mkdir(exist_ok=True)

    with open(agent_helpers_dir / "loader.py", 'w') as f:
        f.write(loaders['python'])
    print(f"\n✅ Saved Python loader to: {agent_helpers_dir / 'loader.py'}")

    with open(agent_helpers_dir / "loader.sh", 'w') as f:
        f.write(loaders['bash'])
    print(f"✅ Saved Bash loader to: {agent_helpers_dir / 'loader.sh'}")

    # Print summary
    deployer.print_summary()

    return 0 if not deployer.errors else 1

if __name__ == "__main__":
    sys.exit(main())
