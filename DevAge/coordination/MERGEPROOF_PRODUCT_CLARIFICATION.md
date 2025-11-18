# MergeProof Product Clarification

**Date**: 2025-01-27  
**Status**: CRITICAL - Resolving Product Definition Contradiction

---

## 🔴 CONTRADICTION IDENTIFIED

The repo contains references to **TWO DIFFERENT PRODUCTS** both called "MergeProof":

1. **MergeProof Design System Audit** (from `docs/mergeproof.html`)
   - Lighthouse performance audits
   - Privacy compliance (GDPR/CCPA)
   - Accessibility fixes (WCAG 2.1)
   - Delivered as PRs

2. **MergeProof Record Deduplication** (from user directive)
   - CRM record merging
   - Duplicate detection
   - Entity resolution

---

## ✅ AUTHORITATIVE DEFINITION

**MergeProof = Record Deduplication / Entity Resolution System**

Based on user directive and best practices analysis:
- **Function**: Deduplicate and merge CRM records (leads/contacts)
- **Architecture**: Blocking + ML scoring → Graph clustering → Merge plans
- **Use Case**: B2B CRM leads deduplication

**The design system audit service should be renamed** (e.g., "AuditProof" or "DesignSystemAudit") to avoid confusion.

---

## 🎯 VALIDATION TARGET

This validation infrastructure is for **MergeProof Record Deduplication**, NOT design system audits.

---

## 📋 ACTION ITEMS

1. **Immediate**: Proceed with record deduplication validation (this plan)
2. **Follow-up**: Rename design system audit service to avoid confusion
3. **Documentation**: Update all docs to clarify product boundaries

