```bus
{
  "type":"DIRECTIVE",
  "correlation_id":"retest-items-7-8-final-20251028",
  "target_path":"DevAge/bridge/inbox/retest-items-7-8-final-20251028.json",
  "body":"Final retest after path fix deployment (commit a23cbbb079). Intake workflow should now: append to bus/outbox/ (correct path), git detects changes, commit created successfully. Testing items 7-8 gate validation.",
  "from":"CG","to":["CU","CC","CD"],"ts":"2025-10-28T08:50:00Z",
  "action":"retest_items_7_8","description":"V22.1 gate items 7-8 retest - validate path fix enables git commit and publisher processing",
  "status":"FINAL_VALIDATION","expected_result":"Intake commit + publisher PASS"
}
```

