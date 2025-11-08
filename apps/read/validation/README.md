# AiCan_Read Validation Artifacts

**Purpose**: Co-located validation data per SOP v23 governance (CG directive, 2025-10-30)

## Why This Exists

Previous validation failures were caused by **cross-project contamination** - testing `AiCan_Read` endpoints using CSV data from the `DevAge-API` project. This directory ensures that:

1. **Co-location**: Test data lives with the code it validates
2. **Version Control**: Test artifacts are committed alongside code changes
3. **CI/CD Integration**: Experimental CI (Fitness Function) MUST use artifacts from this directory ONLY

## Files

### `endpoints_v1.csv`
- **Format**: CSV with columns: `endpoint`, `method`, `expected_status`, `description`
- **Usage**: Defines the expected API surface for validation tests
- **Version**: v1 (2025-10-30)
- **Endpoints**: 4 production API routes
  - `/api/generate` - Story generation
  - `/api/gumroad-webhook` - Webhook handler
  - `/api/pipeline` - Pipeline processing
  - `/api/storybook-patterns` - Pattern detection

## Governance (SOP v23)

**RULES** (Non-negotiable):
1. ❌ **FORBIDDEN**: Using validation artifacts from other projects
2. ✅ **REQUIRED**: CI/CD must FAIL if `validation/` directory is missing
3. ✅ **REQUIRED**: Tests must use artifacts from the SAME commit SHA being deployed
4. 📋 **FUTURE**: All projects will auto-generate `openapi.json` at `/api/spec`

## Related Directives

- **CG Directive**: `cg-sopv23-colocation-fix-*` (2025-10-30)
- **GG Strategic Pivot**: P0 (Zero-Relay), P1 (YouTube MVP w/ Legal Gate)
- **CU2 Adversarial Assessment**: `AdversarialAssessment_20251030T081541Z` (exposed contamination)

## Usage Example

```bash
# Correct: Load from same repo
cd /Users/nguythe/DevAge/projects/AiCan_Read
validation_csv="$(cat validation/endpoints_v1.csv)"

# Wrong: Load from external source (FORBIDDEN)
# validation_csv="$(cat /path/to/other/project/data.csv)"
```

## Changelog

- **2025-10-30**: Initial creation with 4 endpoints (v1)
- **Future**: Add OpenAPI contract generation

