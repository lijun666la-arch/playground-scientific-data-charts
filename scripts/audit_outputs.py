#!/usr/bin/env python3
"""Audit structural and file consistency for source-bound figure outputs."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import xml.etree.ElementTree as ET


def load_json(path):
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def safe_artifact(output_dir, relative):
    path = Path(relative)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"Artifact path must be relative without traversal: {relative}")
    resolved = (output_dir / path).resolve()
    resolved.relative_to(output_dir.resolve())
    return resolved


def png_dimensions(path):
    with path.open("rb") as handle:
        header = handle.read(24)
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Invalid PNG signature or truncated header")
    return struct.unpack(">I", header[16:20])[0], struct.unpack(">I", header[20:24])[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case-json", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--source")
    parser.add_argument("--report", required=True)
    args = parser.parse_args()
    output_dir = Path(args.output_dir)
    report_path = Path(args.report)
    checks = []

    def check(name, passed, detail):
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    try:
        case = load_json(Path(args.case_json))
        result = load_json(output_dir / "result.json")
        expected_case_id = case["case_id"]
        check("case_id", result.get("case_id") == expected_case_id,
              {"expected": expected_case_id, "observed": result.get("case_id")})
        contract = case.get("output_contract", {})
        contract_keys = list(contract) if isinstance(contract, dict) else []
        missing_keys = [key for key in contract_keys if key not in result]
        check("output_contract_keys", not missing_keys,
              {"expected": contract_keys, "missing": missing_keys})
        check("status", result.get("status") in {"success", "partial", "failed"},
              {"observed": result.get("status")})
        for field in ("main_result", "sources", "uncertainty"):
            check(f"field_{field}", field in result, {"present": field in result})
        if not any(field in result for field in ("change_records", "changes")):
            check("change_records", False, "Expected change_records or changes")
        else:
            check("change_records", True, "Change record field present")

        artifacts = result.get("artifacts", [])
        if not isinstance(artifacts, list):
            raise ValueError("result.artifacts must be an array")
        svg_paths = []
        for index, artifact in enumerate(artifacts):
            relative = artifact["path"]
            path = safe_artifact(output_dir, relative)
            exists = path.is_file() and not path.is_symlink() and path.stat().st_size > 0
            check(f"artifact_{index}", exists, {"path": relative, "exists_non_empty_regular_file": exists})
            if not exists:
                continue
            suffix = path.suffix.lower()
            if suffix == ".svg":
                svg_paths.append(path)
                root = ET.parse(path).getroot()
                text_count = sum(1 for node in root.iter() if node.tag.endswith("text"))
                image_count = sum(1 for node in root.iter() if node.tag.endswith("image"))
                check(f"svg_text_{index}", text_count > 0,
                      {"path": relative, "text_elements": text_count, "embedded_images": image_count})
            elif suffix == ".pdf":
                with path.open("rb") as handle:
                    valid = handle.read(5) == b"%PDF-"
                check(f"pdf_signature_{index}", valid, {"path": relative})
            elif suffix == ".png":
                width, height = png_dimensions(path)
                check(f"png_signature_{index}", width > 0 and height > 0,
                      {"path": relative, "width_px": width, "height_px": height})

        mapping_name = result.get("data_mapping")
        if mapping_name:
            mapping_path = safe_artifact(output_dir, mapping_name)
            mapping = load_json(mapping_path)
            rows = mapping.get("mappings", [])
            check("mapping_rows", isinstance(rows, list) and len(rows) > 0,
                  {"path": mapping_name, "rows": len(rows) if isinstance(rows, list) else None})
            required = {"series", "glyph_id", "source_row", "x_column", "y_column", "y_value"}
            incomplete = [index for index, row in enumerate(rows) if not required.issubset(row)]
            check("mapping_fields", not incomplete, {"incomplete_row_indexes": incomplete})
            if args.source:
                observed_hash = sha256(Path(args.source))
                expected_hash = mapping.get("source", {}).get("sha256")
                check("mapping_source_hash", observed_hash == expected_hash,
                      {"expected": expected_hash, "observed": observed_hash})
            if svg_paths:
                svg_root = ET.parse(svg_paths[0]).getroot()
                svg_ids = {node.attrib["id"] for node in svg_root.iter() if "id" in node.attrib}
                expected_ids = {row["glyph_id"] for row in rows if row.get("glyph_id")}
                missing_ids = sorted(expected_ids - svg_ids)
                check("mapped_svg_ids", not missing_ids,
                      {"expected_ids": len(expected_ids), "missing": missing_ids})

        export_name = result.get("export_checks")
        if export_name:
            export_path = safe_artifact(output_dir, export_name)
            export_checks = load_json(export_path)
            check("export_visual_review_disclosed", "visual_inspection" in export_checks,
                  {"path": export_name,
                   "visual_inspection": export_checks.get("visual_inspection")})
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError, ET.ParseError) as exc:
        check("audit_exception", False, str(exc))

    report = {"ok": bool(checks) and all(row["passed"] for row in checks),
              "output_dir": str(output_dir), "checks": checks,
              "scope": "Structural and file consistency only; scientific and visual review remain separate."}
    write_json(report_path, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
