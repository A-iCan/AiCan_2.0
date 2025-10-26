# URR Bundle Archival Process

This document describes how to archive and sign URR (Universal Repository Reference) bundles for immutable provenance tracking.

## Overview

The `archive_and_sign.py` script creates tamper-evident archives of URR bundles by:
1. Collecting specified artifact files
2. Creating a compressed tar.gz archive
3. Computing a SHA256 hash of the archive
4. Optionally signing the hash with an RSA private key
5. Generating a manifest with metadata

## Prerequisites

### Required
- Python 3.7 or higher
- Standard Python libraries (hashlib, tarfile, subprocess)

### Optional
- OpenSSL (for cryptographic signing)
- RSA private key in PEM format (for signing)

## Usage

### Basic Usage (Hash Only)

Archive artifacts without signing:

```bash
python scripts/archive_and_sign.py artifact1.json artifact2.json
```

This will:
- Create `artifacts/archives/urr_bundle_<timestamp>.tar.gz`
- Generate `urr_bundle_<timestamp>.tar.gz.sha256` (hash file)
- Create `artifacts/archive_manifest.json` (metadata)

### With Custom Archive Name

```bash
python scripts/archive_and_sign.py artifact1.json artifact2.json --name my_bundle_v1.0
```

### With Cryptographic Signing

Set the `ORCHESTRATOR_PRIVATE_KEY` environment variable to enable signing:

```bash
export ORCHESTRATOR_PRIVATE_KEY=/path/to/private_key.pem
python scripts/archive_and_sign.py artifact1.json artifact2.json
```

This will additionally create:
- `urr_bundle_<timestamp>.tar.gz.sig` (cryptographic signature)

### Custom Output Directory

```bash
python scripts/archive_and_sign.py artifact1.json --output-dir custom/path
```

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `ORCHESTRATOR_PRIVATE_KEY` | Path to PEM-encoded RSA private key for signing | No |

## Output Files

The script generates the following files:

### 1. Archive File
- **Location**: `artifacts/archives/<archive_name>.tar.gz`
- **Contents**: Compressed tar archive of all specified artifacts
- **Format**: gzip-compressed tar

### 2. Hash File
- **Location**: `artifacts/archives/<archive_name>.tar.gz.sha256`
- **Contents**: SHA256 hash of the archive in standard format
- **Format**: `<hash>  <filename>`

### 3. Signature File (Optional)
- **Location**: `artifacts/archives/<archive_name>.tar.gz.sig`
- **Contents**: Base64-encoded RSA signature of the SHA256 hash
- **Format**: Base64 text
- **Created only when**: `ORCHESTRATOR_PRIVATE_KEY` is set and valid

### 4. Manifest File
- **Location**: `artifacts/archive_manifest.json`
- **Contents**: JSON metadata about the archive
- **Format**: JSON

Example manifest:
```json
{
  "archive": "/absolute/path/to/urr_bundle_20251026_123456.tar.gz",
  "archive_name": "urr_bundle_20251026_123456.tar.gz",
  "sha256": "abc123...",
  "signed": true,
  "signature": "base64encodedstring...",
  "created_at": "2025-10-26T12:34:56Z",
  "artifacts": [
    "/path/to/artifact1.json",
    "/path/to/artifact2.json"
  ],
  "artifact_count": 2
}
```

## Storing Archives as Release Assets

### GitHub Releases

To attach archives to a GitHub release:

1. Create the archive:
   ```bash
   export ORCHESTRATOR_PRIVATE_KEY=~/.ssh/orchestrator_key.pem
   python scripts/archive_and_sign.py workflow_output.json metrics.json --name release_v1.0
   ```

2. Upload to GitHub release using `gh` CLI:
   ```bash
   gh release create v1.0.0 \
     artifacts/archives/release_v1.0.tar.gz \
     artifacts/archives/release_v1.0.tar.gz.sha256 \
     artifacts/archives/release_v1.0.tar.gz.sig
   ```

3. Or upload via GitHub web interface:
   - Go to repository Releases
   - Click "Draft a new release"
   - Attach the `.tar.gz`, `.sha256`, and `.sig` files

### Verification

Users can verify the archive integrity:

```bash
# Verify SHA256 hash
sha256sum -c release_v1.0.tar.gz.sha256

# Verify signature (requires public key)
openssl dgst -sha256 -verify public_key.pem \
  -signature <(base64 -d release_v1.0.tar.gz.sig) \
  release_v1.0.tar.gz
```

## Generating RSA Key Pair

If you need to generate a new RSA key pair for signing:

```bash
# Generate private key (keep secure!)
openssl genrsa -out orchestrator_private.pem 4096

# Extract public key (can be shared)
openssl rsa -in orchestrator_private.pem -pubout -out orchestrator_public.pem

# Set environment variable
export ORCHESTRATOR_PRIVATE_KEY=/path/to/orchestrator_private.pem
```

**Security Note**: Store the private key securely (e.g., GitHub Secrets, environment variables, key management system). Never commit private keys to version control.

## CI/CD Integration

### GitHub Actions Example

```yaml
name: Archive and Sign Release

on:
  release:
    types: [created]

jobs:
  archive:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Archive URR bundle
        env:
          ORCHESTRATOR_PRIVATE_KEY: ${{ secrets.ORCHESTRATOR_PRIVATE_KEY }}
        run: |
          python scripts/archive_and_sign.py \
            workflow_output.json \
            metrics.json \
            --name release_${{ github.ref_name }}
      
      - name: Upload to release
        uses: softprops/action-gh-release@v1
        with:
          files: |
            artifacts/archives/*.tar.gz
            artifacts/archives/*.sha256
            artifacts/archives/*.sig
```

## Troubleshooting

### OpenSSL Not Found
If signing fails with "OpenSSL not found":
- Install OpenSSL: `apt-get install openssl` (Debian/Ubuntu) or `brew install openssl` (macOS)
- Verify installation: `which openssl`

### Private Key Errors
If signing fails with key errors:
- Verify the key is in PEM format: `openssl rsa -in key.pem -check`
- Check file permissions: `chmod 600 key.pem`
- Ensure the environment variable points to the correct path

### Missing Artifacts
If artifacts are not found:
- Use absolute paths: `python scripts/archive_and_sign.py /full/path/to/artifact.json`
- Or run from repository root: `cd /path/to/repo && python scripts/archive_and_sign.py relative/path/artifact.json`

## Best Practices

1. **Version Archives**: Use semantic versioning in archive names (`--name bundle_v1.2.3`)
2. **Sign Production Releases**: Always sign archives for production releases
3. **Verify Before Distribution**: Test archive extraction and verification before publishing
4. **Secure Key Storage**: Store private keys in secure secret management systems
5. **Document Verification**: Include verification instructions with releases
6. **Automate in CI/CD**: Integrate archiving into your release pipeline

## Example Workflow

Complete example of creating and distributing a signed archive:

```bash
# 1. Set up environment
export ORCHESTRATOR_PRIVATE_KEY=~/.ssh/orchestrator_key.pem

# 2. Create archive
python scripts/archive_and_sign.py \
  workflow_results.json \
  test_outputs.json \
  build_artifacts/* \
  --name production_release_v2.1.0

# 3. Verify locally
sha256sum -c artifacts/archives/production_release_v2.1.0.tar.gz.sha256

# 4. Create GitHub release and upload
gh release create v2.1.0 \
  --title "Production Release v2.1.0" \
  --notes "See archive_manifest.json for details" \
  artifacts/archives/production_release_v2.1.0.tar.gz \
  artifacts/archives/production_release_v2.1.0.tar.gz.sha256 \
  artifacts/archives/production_release_v2.1.0.tar.gz.sig \
  artifacts/archive_manifest.json

# 5. Share verification instructions
echo "Verify with: sha256sum -c production_release_v2.1.0.tar.gz.sha256"
```

## Support

For issues or questions:
- Check the troubleshooting section above
- Review the script output for error messages
- Verify all prerequisites are installed
- Ensure artifact paths exist and are readable
