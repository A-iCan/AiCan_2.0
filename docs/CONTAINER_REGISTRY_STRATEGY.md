# Container Registry Strategy
## AiCan 2.0 Image Management and Deployment

**Version:** 1.0  
**Date:** 2025-11-07  
**Authority:** SOP v24.1  
**Correlation ID:** `cursor-1-registry-strategy-20251107T084500Z`

---

## Executive Summary

AiCan 2.0 uses **GitHub Container Registry (GHCR)** as the primary container registry for all production images. This document defines the image naming, tagging, and deployment strategy.

---

## Primary Registry: GitHub Container Registry (GHCR)

### Registry URL
```
ghcr.io/A-iCan/{image-name}:{tag}
```

### Why GHCR?
- ✅ **Integrated with GitHub:** Seamless CI/CD integration
- ✅ **Free for public repositories:** No additional cost
- ✅ **Fine-grained permissions:** GitHub Actions token-based authentication
- ✅ **Vulnerability scanning:** Built-in security scanning
- ✅ **Rate limits:** Generous limits for automated workflows

---

## Image Naming Convention

### Format
```
ghcr.io/A-iCan/{service-name}:{tag}
```

### Service Names
| Service | Image Name | Description |
|---------|-----------|-------------|
| Core Application | `aican-core` | Main AiCan orchestrator |
| Agent | `aican-agent` | Individual agent containers |
| Manager | `aican-manager` | Agent manager/orchestrator |
| Bridge | `trusted-bridge` | Trusted Bridge Flask service |
| Web App | `aikara-web-app` | Next.js web application |
| Karaoke | `vietnamese-karaoke` | Vietnamese karaoke service |
| Advanced Karaoke | `advanced-karaoke` | Advanced karaoke with professional processing |

---

## Image Tagging Strategy

### Tag Format
```
{type}-{value}
```

### Tag Types

#### 1. Semantic Versioning (Production)
```
ghcr.io/A-iCan/aican-core:v2.0.0
ghcr.io/A-iCan/aican-core:v2.0.1
ghcr.io/A-iCan/aican-core:v2.1.0
```

**Use Case:** Production releases, major/minor/patch versions

#### 2. Git SHA (CI/CD)
```
ghcr.io/A-iCan/aican-core:main-abc1234
ghcr.io/A-iCan/aican-core:develop-def5678
```

**Format:** `{branch}-{short-sha}`  
**Use Case:** Automated builds from CI/CD pipelines

#### 3. Branch Names (Development)
```
ghcr.io/A-iCan/aican-core:main
ghcr.io/A-iCan/aican-core:develop
ghcr.io/A-iCan/aican-core:feature-x
```

**Use Case:** Latest build from specific branch

#### 4. Pull Request (Preview)
```
ghcr.io/A-iCan/aican-core:pr-123
```

**Use Case:** Preview environments for pull requests

#### 5. Latest Tag
```
ghcr.io/A-iCan/aican-core:latest
```

**Use Case:** Latest stable production release  
**Restriction:** Only updated on `main` branch merges

---

## Authentication

### GitHub Actions (Automated)

**Method:** GitHub Token (automatic)

```yaml
- name: Log in to GitHub Container Registry
  uses: docker/login-action@v3
  with:
    registry: ghcr.io
    username: ${{ github.actor }}
    password: ${{ secrets.GITHUB_TOKEN }}
```

**Permissions Required:**
- `packages:write` (to push images)
- `packages:read` (to pull images)

### Local Development (Manual)

**Method:** Personal Access Token (PAT)

```bash
# Login
echo $GITHUB_TOKEN | docker login ghcr.io -u USERNAME --password-stdin

# Build and tag
docker build -t ghcr.io/A-iCan/aican-core:latest .

# Push
docker push ghcr.io/A-iCan/aican-core:latest
```

**Token Requirements:**
- Scope: `write:packages` (to push)
- Scope: `read:packages` (to pull)

---

## CI/CD Integration

### GitHub Actions Workflow Pattern

```yaml
name: Build and Push Docker Image

on:
  push:
    branches: [main, develop]
  pull_request:

jobs:
  build:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    
    steps:
      - name: Checkout code
        uses: actions/checkout@v4
      
      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3
      
      - name: Log in to GitHub Container Registry
        uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      
      - name: Extract metadata
        id: meta
        uses: docker/metadata-action@v5
        with:
          images: ghcr.io/A-iCan/aican-core
          tags: |
            type=ref,event=branch
            type=ref,event=pr
            type=sha,prefix={{branch}}-
            type=semver,pattern={{version}}
            type=semver,pattern={{major}}.{{minor}}
            type=raw,value=latest,enable={{is_default_branch}}
      
      - name: Build and push
        uses: docker/build-push-action@v5
        with:
          context: .
          push: ${{ github.event_name != 'pull_request' }}
          tags: ${{ steps.meta.outputs.tags }}
          labels: ${{ steps.meta.outputs.labels }}
          cache-from: type=gha
          cache-to: type=gha,mode=max
```

---

## Image Lifecycle Management

### Retention Policy

| Tag Type | Retention Period | Cleanup |
|----------|-----------------|---------|
| `latest` | Permanent | Manual |
| Semantic versions | 1 year | Automated |
| Git SHA tags | 90 days | Automated |
| Branch tags | 30 days | Automated |
| PR tags | 7 days | Automated |

### Cleanup Strategy

**Automated Cleanup:**
- GitHub Actions workflow runs monthly
- Removes tags older than retention period
- Preserves `latest` and semantic versions

**Manual Cleanup:**
- Review quarterly for unused images
- Archive old versions before deletion

---

## Security Scanning

### Automated Scanning

**Tool:** Trivy (via GitHub Actions)

```yaml
- name: Run Trivy vulnerability scanner
  uses: aquasecurity/trivy-action@master
  with:
    image-ref: ghcr.io/A-iCan/aican-core:latest
    format: 'sarif'
    output: 'trivy-results.sarif'
```

**Integration:**
- Results uploaded to GitHub Security tab
- Fails build on CRITICAL vulnerabilities
- Warns on HIGH vulnerabilities

### Manual Scanning

```bash
# Scan image
trivy image ghcr.io/A-iCan/aican-core:latest

# Scan with specific severity
trivy image --severity HIGH,CRITICAL ghcr.io/A-iCan/aican-core:latest
```

---

## Fallback Registries

### Staging Registry (Optional)
```
staging-registry.aican.dev/{service-name}:{tag}
```

**Use Case:** Internal staging environments  
**Authentication:** Separate credentials required

### Docker Hub (Legacy)
```
docker.io/aican/{service-name}:{tag}
```

**Status:** Deprecated, migration to GHCR in progress  
**Timeline:** Complete migration by Q1 2026

---

## Best Practices

### 1. Always Tag Images
- ✅ DO: Tag with semantic version, Git SHA, and branch name
- ❌ DON'T: Push untagged images

### 2. Use Multi-Stage Builds
- ✅ DO: Use builder stage to reduce final image size
- ❌ DON'T: Include build tools in production images

### 3. Scan Before Push
- ✅ DO: Run Trivy scan before pushing to registry
- ❌ DON'T: Push images with known vulnerabilities

### 4. Document Changes
- ✅ DO: Include CHANGELOG in image labels
- ❌ DON'T: Push images without version information

### 5. Test Before Production
- ✅ DO: Test images in staging before production
- ❌ DON'T: Push directly to production without validation

---

## Migration Guide

### From Docker Hub to GHCR

**Step 1:** Update authentication
```bash
# Old
docker login docker.io -u username

# New
echo $GITHUB_TOKEN | docker login ghcr.io -u username --password-stdin
```

**Step 2:** Retag images
```bash
docker tag docker.io/aican/core:latest ghcr.io/A-iCan/aican-core:latest
```

**Step 3:** Push to GHCR
```bash
docker push ghcr.io/A-iCan/aican-core:latest
```

**Step 4:** Update references
- Update docker-compose files
- Update Kubernetes manifests
- Update CI/CD workflows

---

## Troubleshooting

### Authentication Failures

**Error:** `unauthorized: authentication required`

**Solution:**
1. Verify GitHub token has `packages:write` scope
2. Check token expiration
3. Verify repository permissions

### Rate Limiting

**Error:** `429 Too Many Requests`

**Solution:**
1. Implement exponential backoff
2. Use image caching
3. Reduce build frequency

### Image Not Found

**Error:** `manifest unknown`

**Solution:**
1. Verify image name and tag
2. Check image visibility (public/private)
3. Verify authentication

---

## References

- [GitHub Container Registry Documentation](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry)
- [Docker Metadata Action](https://github.com/docker/metadata-action)
- [Trivy Scanner](https://github.com/aquasecurity/trivy-action)

---

**Document Maintained By:** Cursor 1  
**Last Updated:** 2025-11-07T08:45:00Z  
**SOP Version:** v24.1

