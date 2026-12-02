# Result contract and audit rules

The actual `/input/case.json` is authoritative. Its `output_contract` may define fields beyond the conventional structure below.

## Required behavior

1. Copy `case_id` exactly from the case.
2. Ensure every top-level key in the original `output_contract` is present in `/app/output/result.json`. Do not discard, rename, or replace the contract with a generic schema.
3. Populate each field according to its declared meaning and type. If a required value cannot yet be determined, use a type-appropriate empty/null value only as an honest partial placeholder and add a specific uncertainty; complete it before claiming success whenever the source permits.
4. Include honest status, main result, sources, uncertainty, and change records even when the contract uses different field names. Preserve those original names.
5. Use artifact paths relative to `/app/output`, with no parent-directory traversal and no absolute local paths in artifact references.

## Conventional fields used by the helper scripts

```json
{
  "case_id": "actual-case-id",
  "status": "success",
  "main_result": {"figure": "figure.svg"},
  "artifacts": [
    {"path": "figure.svg", "format": "svg", "editable": true},
    {"path": "figure.pdf", "format": "pdf", "editable": false},
    {"path": "figure.png", "format": "png", "editable": false}
  ],
  "sources": [{"path": "actual input path", "sha256": "observed hash"}],
  "uncertainty": [],
  "change_records": [],
  "data_mapping": "figure.mapping.json",
  "export_checks": "figure.export-checks.json"
}
```

This is a structural illustration, not a formal-case answer. The helper adds any missing original contract keys with `null` and records them as unresolved; the Agent must replace such placeholders with case-specific values whenever possible.

## Audit scope

`scripts/audit_outputs.py` checks:

- JSON readability, exact `case_id`, original contract-key coverage, and recognized status;
- declared artifact existence, relative-path safety, non-empty files, and basic SVG/PDF/PNG signatures;
- editable SVG text and stable mapped SVG IDs when a mapping is declared;
- mapping source hash when `--source` is supplied;
- a machine-readable audit report and nonzero exit on structural failure.

The audit does not prove numerical accuracy, correct scientific relationships, font rendering quality, or compliance with an unstated journal style. Those require source comparison and rendered visual inspection.
