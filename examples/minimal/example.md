# Synthetic minimal example

This example uses invented numerical values solely to demonstrate the interface. It is not a formal test case, a scientific result, a whiteboard, or a benchmark score.

## Input

- `case.json`: synthetic `case_id` and an illustrative `output_contract`.
- `task.md`: synthetic work order corresponding to the runtime input interface.
- `data.csv`: three conditions, two series, and supplied synthetic SD columns.
- `chart_spec.json`: grouped-bar mapping, labels, error meaning, and export settings.

## Invocation

Run from the Skill directory with an available Python environment containing Matplotlib and NumPy:

```bash
python scripts/source_value_chart.py \
  --case-json examples/minimal/case.json \
  --input examples/minimal/data.csv \
  --spec examples/minimal/chart_spec.json \
  --output-dir /tmp/source-bound-minimal-output

python scripts/audit_outputs.py \
  --case-json examples/minimal/case.json \
  --output-dir /tmp/source-bound-minimal-output \
  --source examples/minimal/data.csv \
  --report /tmp/source-bound-minimal-audit.json
```

The first chart run returns `status: partial` because no visual review has yet been recorded. Inspect the actual `/tmp/source-bound-minimal-output/figure.png`. Only after that inspection, rerun the same chart command with the following additional arguments to record what was observed and finalize the example:

```bash
  --visual-reviewed \
  --visual-notes "Actual PNG inspected: labels, legend and error bars are visible; no clipping or overlap observed."
```

Then run the audit command shown above. Never use `--visual-reviewed` without inspecting the rendered output.

The chart command exits nonzero if a required source column is missing, a numeric value is empty/non-finite, or an error value is negative. It does not impute data.

## Expected structural output

A successful run writes real `figure.svg`, `figure.pdf`, and `figure.png` files, plus `figure.mapping.json`, `figure.export-checks.json`, `change_log.json`, and `result.json`. The SVG has one stable ID per bar and retains text labels. The mapping links every bar to its CSV row, x/y columns, series, value, and optional error column. The audit report has `ok: true` only when its structural checks pass.

Expected key fields (abridged and explicitly illustrative):

```json
{
  "case_id": "synthetic-minimal-001",
  "status": "success",
  "main_result": {"figure": "figure.svg", "chart_type": "bar", "record_count": 3},
  "uncertainty": ["Synthetic example; no scientific inference is intended."]
}
```

Actual file sizes, hashes, pixel dimensions, and export checks must come from the run and must not be copied from this illustration.
