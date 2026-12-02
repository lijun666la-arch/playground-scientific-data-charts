#!/usr/bin/env python3
"""Generate a source-mapped bar, line, or scatter chart from CSV.

Requires Python, NumPy, and Matplotlib. All values come from the explicit CSV
input; missing columns and invalid numeric values are fatal by default.
"""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys
import xml.etree.ElementTree as ET

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


DEFAULT_COLORS = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9"]


def load_json(path):
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path, value):
    with Path(path).open("w", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def slug(value):
    result = re.sub(r"[^A-Za-z0-9_-]+", "_", str(value)).strip("_")
    return result or "series"


def finite_number(value, locator):
    if value is None or str(value).strip() == "":
        raise ValueError(f"Missing numeric value at {locator}")
    try:
        number = float(value)
    except ValueError as exc:
        raise ValueError(f"Non-numeric value at {locator}: {value!r}") from exc
    if not math.isfinite(number):
        raise ValueError(f"Non-finite numeric value at {locator}: {value!r}")
    return number


def read_table(input_path, spec):
    with input_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames
        if not fields:
            raise ValueError("CSV input has no header")
        x_column = spec["x_column"]
        y_columns = spec["y_columns"]
        error_columns = spec.get("error_columns", {})
        required = [x_column, *y_columns, *error_columns.values()]
        missing = sorted({name for name in required if name not in fields})
        if missing:
            raise ValueError(f"Missing required CSV columns: {', '.join(missing)}")
        records = []
        for row_number, row in enumerate(reader, start=2):
            if None in row:
                raise ValueError(f"CSV row {row_number} has more values than header columns")
            x_raw = row[x_column]
            if x_raw is None or str(x_raw).strip() == "":
                raise ValueError(f"Missing x value at CSV row {row_number}, column {x_column}")
            series_values = {}
            for series in y_columns:
                series_values[series] = finite_number(
                    row[series], f"CSV row {row_number}, column {series}"
                )
            errors = {}
            for series, column in error_columns.items():
                if series not in y_columns:
                    raise ValueError(f"Error column configured for unknown series: {series}")
                error = finite_number(row[column], f"CSV row {row_number}, column {column}")
                if error < 0:
                    raise ValueError(f"Negative error value at CSV row {row_number}, column {column}")
                errors[series] = error
            records.append({
                "source_row": row_number,
                "x_raw": str(x_raw),
                "values": series_values,
                "errors": errors,
            })
    if not records:
        raise ValueError("CSV input contains no data rows")
    return records


def png_dimensions(path):
    with path.open("rb") as handle:
        header = handle.read(24)
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Invalid PNG export: {path}")
    return {"width_px": struct.unpack(">I", header[16:20])[0],
            "height_px": struct.unpack(">I", header[20:24])[0]}


def inspect_exports(svg_path, pdf_path, png_path, dpi, visual_status="not_performed_by_script"):
    svg_root = ET.parse(svg_path).getroot()
    text_count = sum(1 for node in svg_root.iter() if node.tag.endswith("text"))
    image_count = sum(1 for node in svg_root.iter() if node.tag.endswith("image"))
    svg_ids = {node.attrib["id"] for node in svg_root.iter() if "id" in node.attrib}
    with pdf_path.open("rb") as handle:
        pdf_valid = handle.read(5) == b"%PDF-"
    if not pdf_valid:
        raise ValueError(f"Invalid PDF export: {pdf_path}")
    dimensions = png_dimensions(png_path)
    files = {}
    for path in (svg_path, pdf_path, png_path):
        files[path.name] = {"bytes": path.stat().st_size, "sha256": sha256(path)}
    return {
        "svg": {"xml_parse": "passed", "text_elements": text_count,
                "embedded_images": image_count, "editable_text": text_count > 0},
        "pdf": {"signature": "passed"},
        "png": {**dimensions, "requested_dpi": dpi, "signature": "passed"},
        "files": files,
        "visual_inspection": visual_status,
        "requires_agent_visual_review": visual_status != "passed",
        "_svg_ids": sorted(svg_ids),
    }


def build_chart(case, input_path, spec, output_dir, visual_reviewed=False, visual_notes=""):
    chart_type = spec.get("chart_type")
    if chart_type not in {"bar", "line", "scatter"}:
        raise ValueError("chart_type must be one of: bar, line, scatter")
    for key in ("x_column", "y_columns"):
        if key not in spec:
            raise ValueError(f"Missing chart specification field: {key}")
    if not isinstance(spec["y_columns"], list) or not spec["y_columns"]:
        raise ValueError("y_columns must be a non-empty array")
    if len(set(spec["y_columns"])) != len(spec["y_columns"]):
        raise ValueError("y_columns must not contain duplicates")
    stem = slug(spec.get("stem", "figure"))
    dpi = int(spec.get("dpi", 300))
    if dpi <= 0:
        raise ValueError("dpi must be positive")
    width = float(spec.get("width_in", 6.4))
    height = float(spec.get("height_in", 4.0))
    if width <= 0 or height <= 0:
        raise ValueError("Figure dimensions must be positive")

    records = read_table(input_path, spec)
    x_column = spec["x_column"]
    y_columns = spec["y_columns"]
    error_columns = spec.get("error_columns", {})
    labels = spec.get("series_labels", {})
    colors = spec.get("colors", DEFAULT_COLORS)
    if len(colors) < len(y_columns):
        raise ValueError("Not enough colors for configured series")

    matplotlib.rcParams.update({
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "font.family": spec.get("font_family", "DejaVu Sans"),
        "axes.unicode_minus": False,
        "font.size": float(spec.get("font_size", 9)),
        "axes.linewidth": 0.8,
    })
    fig, ax = plt.subplots(figsize=(width, height), layout="constrained")
    mappings = []

    if chart_type == "bar":
        x_positions = np.arange(len(records), dtype=float)
        bar_width = 0.8 / len(y_columns)
        for series_index, series in enumerate(y_columns):
            offset = (series_index - (len(y_columns) - 1) / 2) * bar_width
            values = [record["values"][series] for record in records]
            yerr = ([record["errors"][series] for record in records]
                    if series in error_columns else None)
            bars = ax.bar(x_positions + offset, values, bar_width,
                          label=labels.get(series, series), color=colors[series_index],
                          yerr=yerr, error_kw={"capsize": 3, "linewidth": 0.8})
            for record, bar in zip(records, bars):
                glyph_id = f"bar_{slug(series)}_row_{record['source_row']}"
                bar.set_gid(glyph_id)
                mappings.append({
                    "series": series, "legend_label": labels.get(series, series),
                    "glyph_id": glyph_id, "mapping_scope": "mark",
                    "source_row": record["source_row"], "x_column": x_column,
                    "x_value": record["x_raw"], "y_column": series,
                    "y_value": record["values"][series],
                    "error_column": error_columns.get(series),
                    "error_value": record["errors"].get(series),
                })
        ax.set_xticks(x_positions, [record["x_raw"] for record in records])
    else:
        x_values = [finite_number(record["x_raw"],
                    f"CSV row {record['source_row']}, column {x_column}") for record in records]
        for series_index, series in enumerate(y_columns):
            values = [record["values"][series] for record in records]
            yerr = ([record["errors"][series] for record in records]
                    if series in error_columns else None)
            if chart_type == "line":
                artist = ax.errorbar(x_values, values, yerr=yerr,
                                     label=labels.get(series, series), color=colors[series_index],
                                     marker="o", linewidth=1.2, capsize=3)
                glyph_id = f"line_{slug(series)}"
                artist.lines[0].set_gid(glyph_id)
                for record, x_value in zip(records, x_values):
                    mappings.append({
                        "series": series, "legend_label": labels.get(series, series),
                        "glyph_id": glyph_id, "mapping_scope": "series",
                        "source_row": record["source_row"], "x_column": x_column,
                        "x_value": x_value, "y_column": series,
                        "y_value": record["values"][series],
                        "error_column": error_columns.get(series),
                        "error_value": record["errors"].get(series),
                    })
            else:
                for point_index, (record, x_value) in enumerate(zip(records, x_values)):
                    glyph_id = f"point_{slug(series)}_row_{record['source_row']}"
                    artist = ax.errorbar([x_value], [record["values"][series]],
                                         yerr=([record["errors"][series]] if series in error_columns else None),
                                         fmt="o", color=colors[series_index], capsize=3,
                                         label=(labels.get(series, series) if point_index == 0 else None))
                    artist.lines[0].set_gid(glyph_id)
                    mappings.append({
                        "series": series, "legend_label": labels.get(series, series),
                        "glyph_id": glyph_id, "mapping_scope": "mark",
                        "source_row": record["source_row"], "x_column": x_column,
                        "x_value": x_value, "y_column": series,
                        "y_value": record["values"][series],
                        "error_column": error_columns.get(series),
                        "error_value": record["errors"].get(series),
                    })

    ax.set_xlabel(spec.get("x_label", x_column))
    ax.set_ylabel(spec.get("y_label", ", ".join(y_columns)))
    if spec.get("title"):
        ax.set_title(spec["title"])
    if spec.get("show_legend", True):
        ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    if spec.get("y_zero", chart_type == "bar"):
        ax.set_ylim(bottom=0)

    output_dir.mkdir(parents=True, exist_ok=True)
    svg_path = output_dir / f"{stem}.svg"
    pdf_path = output_dir / f"{stem}.pdf"
    png_path = output_dir / f"{stem}.png"
    fig.savefig(svg_path, format="svg", facecolor=spec.get("facecolor", "white"))
    fig.savefig(pdf_path, format="pdf", facecolor=spec.get("facecolor", "white"))
    fig.savefig(png_path, format="png", dpi=dpi, facecolor=spec.get("facecolor", "white"))
    plt.close(fig)

    source_hash = sha256(input_path)
    source_info = {
        "path": str(input_path), "sha256": source_hash,
        "version": spec.get("source_version", case.get("source_version", "unspecified")),
    }
    mapping_path = output_dir / f"{stem}.mapping.json"
    mapping_document = {
        "case_id": case["case_id"], "example": bool(spec.get("example", case.get("example", False))),
        "source": source_info, "chart_type": chart_type,
        "error_meaning": spec.get("error_meaning", "unspecified" if error_columns else None),
        "statistical_transformation": "none", "mappings": mappings,
    }
    write_json(mapping_path, mapping_document)

    checks = inspect_exports(
        svg_path, pdf_path, png_path, dpi,
        visual_status="passed" if visual_reviewed else "not_performed_by_script",
    )
    if visual_reviewed:
        checks["visual_inspection_notes"] = visual_notes
    svg_ids = set(checks.pop("_svg_ids"))
    missing_ids = sorted({row["glyph_id"] for row in mappings} - svg_ids)
    if missing_ids:
        raise ValueError(f"Mapped SVG IDs absent from export: {', '.join(missing_ids)}")
    checks["mapped_svg_ids"] = {"expected": len({row["glyph_id"] for row in mappings}),
                                "found": len({row["glyph_id"] for row in mappings}),
                                "status": "passed"}
    checks_path = output_dir / f"{stem}.export-checks.json"
    write_json(checks_path, checks)

    changes = [{
        "operation": "generated_from_source",
        "source": str(input_path), "chart_type": chart_type,
        "data_transformation": "none", "manual_edits": [],
        "outputs": [svg_path.name, pdf_path.name, png_path.name],
    }]
    write_json(output_dir / "change_log.json", changes)

    artifacts = [
        {"path": svg_path.name, "format": "svg", "editable": True, "role": "editable_source"},
        {"path": pdf_path.name, "format": "pdf", "editable": False, "role": "vector_export"},
        {"path": png_path.name, "format": "png", "editable": False, "role": "rendered_preview"},
        {"path": mapping_path.name, "format": "json", "editable": True, "role": "data_mapping"},
        {"path": checks_path.name, "format": "json", "editable": True, "role": "export_checks"},
        {"path": "change_log.json", "format": "json", "editable": True, "role": "change_log"},
    ]
    uncertainties = ["Automated structural checks do not replace scientific review."]
    if not visual_reviewed:
        uncertainties.append("Rendered visual review has not been recorded; result remains partial.")
    if spec.get("example", case.get("example", False)):
        uncertainties.append("Synthetic example; no scientific inference is intended.")
    result = {
        "case_id": case["case_id"], "status": "success" if visual_reviewed else "partial",
        "main_result": {"figure": svg_path.name, "chart_type": chart_type,
                        "record_count": len(records), "mapped_elements": len(mappings)},
        "artifacts": artifacts, "sources": [source_info], "uncertainty": uncertainties,
        "change_records": changes, "changes": changes,
        "editable_source": svg_path.name, "exports": [pdf_path.name, png_path.name],
        "data_mapping": mapping_path.name, "export_checks": checks_path.name,
        "example": bool(spec.get("example", case.get("example", False))),
    }
    contract = case.get("output_contract", {})
    if isinstance(contract, dict):
        for field in contract:
            if field not in result:
                result[field] = None
                result["status"] = "partial"
                uncertainties.append(f"Original output_contract field {field!r} requires case-specific population.")
    result_path = output_dir / "result.json"
    write_json(result_path, result)
    return {
        "status": result["status"], "case_id": case["case_id"],
        "result": str(result_path), "artifacts": [row["path"] for row in artifacts],
        "mapped_elements": len(mappings), "svg_text_elements": checks["svg"]["text_elements"],
        "png": checks["png"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case-json", required=True)
    parser.add_argument("--input", required=True)
    parser.add_argument("--spec", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--visual-reviewed", action="store_true",
                        help="Assert that the caller inspected the actual rendered output.")
    parser.add_argument("--visual-notes", default="",
                        help="Observed visual-review notes; required with --visual-reviewed.")
    args = parser.parse_args()
    try:
        case = load_json(args.case_json)
        if not isinstance(case, dict) or not case.get("case_id"):
            raise ValueError("case JSON must be an object containing case_id")
        spec = load_json(args.spec)
        if not isinstance(spec, dict):
            raise ValueError("Chart specification must be a JSON object")
        if args.visual_reviewed and not args.visual_notes.strip():
            raise ValueError("--visual-reviewed requires non-empty --visual-notes")
        summary = build_chart(case, Path(args.input), spec, Path(args.output_dir),
                              visual_reviewed=args.visual_reviewed,
                              visual_notes=args.visual_notes.strip())
    except (OSError, ValueError, KeyError, csv.Error, json.JSONDecodeError, ET.ParseError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
