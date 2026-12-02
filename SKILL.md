---
name: source-bound-scientific-figures
description: Generate or edit scientific charts, biological diagrams, mechanisms, and workflows from supplied source files while preserving editable SVG/Office sources, source-to-element mappings, honest result.json records, and real PDF/PNG exports. Use for source_value_chart, figure03 source-bound biological drawings, and source-preserving figure edits. Do not use to choose statistical methods, invent significance results, or design experiments.
---

# Source-bound scientific figures

Produce the actual figure requested by the current case, not a generic demonstration. The original inputs and papers are the factual authority. Never infer data from a label, filename, screenshot, or expected answer.

## Inputs and runtime

1. Read `/input/case.json`, `/input/task.md`, every supplied material, and `environment/resources.yaml` when present. Inspect actual PDFs, tables, images, and editable sources; do not assume that a pre-extracted answer exists.
2. Record `case_id`, the complete original `output_contract`, input filenames, versions stated in the case, and SHA-256 hashes. Work under `/app/work`; write final deliverables under `/app/output`.
3. Create `/app/output/result.json` early with `case_id`, every original `output_contract` field, honest `status`, available sources, uncertainty, and change records. Save partial work before attempting optional improvements. The case contract and requested filenames override the conventional names below.
4. Respect the case budget and installed-resource limits. Use installed tools; if a required renderer, font, or source is unavailable, preserve completed artifacts and report the exact limitation rather than claiming success.

Read [references/quality-checklist.md](references/quality-checklist.md) before drawing or editing. Read [references/result-contract.md](references/result-contract.md) before creating or auditing `result.json`.

## Execution workflow

### A. Establish the evidence and drawing contract

- Extract the requested entities, labels, relationships, data fields, units, scales, panel layout, annotations, target dimensions, formats, and edit operations into a working checklist under `/app/work`.
- For each scientific statement or visible element, retain a source locator: input path plus table row/column, PDF page/figure/table region, or source-object identifier. Distinguish direct source content from layout choices and inference.
- Never copy numeric values into plotting code by hand when a machine-readable source is available. Read the source table programmatically and retain its hash and row/column mapping.
- Use supplied statistical summaries as supplied. Do not choose a new test, recompute significance, impute missing values, change units, or silently filter observations unless the work order explicitly requests it.

### B. Choose the matching branch

**Source-value charts.** For a compatible CSV grouped-bar, line, or scatter work order, use `scripts/source_value_chart.py`; its specification and minimal invocation are in [examples/minimal/example.md](examples/minimal/example.md). Resolve the script from this Skill's directory, not the process working directory. The generator returns `partial` until the caller has inspected the actual rendered figure and reruns it with `--visual-reviewed` plus observed `--visual-notes`; never assert that flag without performing the review. For other charts or multi-panel figures, implement equivalent source-driven plotting under `/app/work`, using the installed scientific Python stack. Give each mark or series a stable SVG `gid` and record the corresponding source row and fields.

**Biological, mechanism, and process figures (including figure03).** Read the primary biological source and actual task material before drawing. Build an entity–relation table with exact source names and page/figure locators. Create layered SVG with named groups for entities, connectors, labels, and annotations; connectors must encode only supported relations. Do not substitute a decorative generated image for an editable scientific diagram.

**Source-preserving edits.** Locate and copy the original editable source into `/app/work`, then modify that source rather than recreating it from a flattened preview. Preserve untouched objects, data mappings, layers, and labels. Record every requested and actual change, including any object that could not be preserved. If only a bitmap exists, mark the source-preserving requirement as unmet and provide an honest partial result.

### C. Export real editable and rendered artifacts

- Unless the case states otherwise, deliver `figure.svg` as the editable vector source, `figure.pdf` as the vector export, and `figure.png` as a real rendered preview at the requested DPI. Also deliver any specifically requested Office or presentation source with rendered PDF/PNG previews.
- Keep SVG labels as `<text>` elements; do not replace labels with paths or embed only a raster screenshot. Use Matplotlib `svg.fonttype='none'` and TrueType PDF font settings where applicable.
- Discover fonts from the actual runtime. Check Chinese and special-character rendering in the exported preview; do not claim font embedding or color compliance without inspecting the output.
- Produce `data_mapping.json`, `change_log.json`, and `export_checks.json` (or the case-specific equivalents). Record actual export parameters and observed file properties, not intended settings alone.
- Inspect the rendered PNG/PDF visually for clipping, overlap, panel alignment, units, legends, error-bar meaning, and scientific-name spelling. A successful file write is not a visual check.

### D. Audit and finalize

From the Skill directory, run:

```bash
python scripts/audit_outputs.py \
  --case-json /input/case.json \
  --output-dir /app/output \
  --report /app/work/output-audit.json
```

Add `--source PATH` when a primary machine-readable data source should be hash-checked against `data_mapping.json`. Review the report and rendered preview, fix substantiated errors, and rerun the audit. Complete `result.json` using [references/result-contract.md](references/result-contract.md); the audit checks structure and file consistency, not scientific judgement.

## Output and evidence

The conventional successful output contains:

- editable `figure.svg`, vector `figure.pdf`, and rendered `figure.png`;
- `data_mapping.json` linking marks or series to source rows, columns, values, and SVG IDs;
- `change_log.json` distinguishing source content, automated operations, and manual edits;
- `export_checks.json` with observed format, dimensions, fonts/text editability, and export limitations;
- `result.json` with the original contract fields, `case_id`, status, main result, artifact paths, sources, uncertainty, and change records.

Use case-specific filenames and additional fields when required. Artifact paths in JSON must be relative to `/app/output`. A partial result must name exactly what is missing or unverified.

## Failure handling

- **Missing material:** identify the absent file or field; do not reconstruct its scientific content from labels.
- **Conflicting evidence:** preserve both locators, state the conflict, and do not silently select a convenient value.
- **Missing or invalid data columns:** stop the affected chart branch; do not impute or fabricate values. The supplied chart generator exits nonzero for this condition.
- **Missing font or renderer:** retain editable source and other valid outputs, mark export or visual verification incomplete, and lower `status` to `partial` or `failed` as appropriate.
- **Failed audit or visual inspection:** record the failed check and correction. Never convert a failure into success by deleting the check.

## Minimal example

The self-contained synthetic example and expected structural result are under `examples/minimal/`. They demonstrate the interface only and are not formal case inputs, answers, whiteboards, or benchmark results.
