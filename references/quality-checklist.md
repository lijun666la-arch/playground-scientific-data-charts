# Quality checklist

Apply the checks relevant to the actual work order. Record observed evidence and limitations in the case outputs.

## Source and scientific content

- Confirm `case_id`, input versions, filenames, and hashes from actual files.
- Copy entity names exactly from the primary source; distinguish genes, proteins, species, compounds, and experimental groups without inventing nomenclature.
- For PDFs, retain page and figure/table locators. Read surrounding captions and methods when they define symbols, units, error bars, sample sizes, or abbreviations.
- For diagrams, list each entity and directed relation before drawing. Arrow direction, inhibition, activation, containment, and panel placement must follow the source or the explicit work order.
- Label inferred layout or unresolved scientific interpretation as such; never present an inference as a source fact.

## Data-to-mark mapping

- Read machine-readable values directly from the source. Record source row number and column name for every value.
- Check series-to-legend assignment, category order, x/y mapping, units, scale and tick labels, axis range, and any logarithmic or normalized transformation.
- For bar charts, verify that bar heights correspond to the mapped values after axis scaling. For line/scatter charts, verify point coordinates and series identity.
- Use only supplied error values and record whether they represent SD, SEM, confidence intervals, or another defined quantity. If the source does not define the meaning, mark it unresolved.
- Do not invent sample sizes, significance markers, statistical tests, units, or missing values.
- Keep a bidirectional mapping: each plotted mark or series has source references, and each included source record can be traced to a mark or series.

## Editable source and source-preserving edits

- SVG must contain real vector geometry and editable `<text>` labels with stable group or mark IDs. Do not deliver an SVG wrapper around a single raster image.
- For existing SVG/Office/diagram input, edit a copy of that source and preserve unrelated objects and structure. Compare the input and output source, not only their previews.
- Record all requested, performed, skipped, and manually adjusted operations. A redraw is not a source-preserving edit.
- Keep working scripts and configurations needed to reproduce generated figures under `/app/work`; identify them from `result.json` when the case contract permits.

## Export and visual inspection

- Open or parse every declared artifact. Check SVG/XML validity, PDF signature/renderability, PNG signature and pixel dimensions, and requested output naming.
- Record actual canvas size, requested and observed DPI where available, color/background settings, font family and fallback, and any font embedding limitation.
- Inspect real rendered previews for missing glyphs, tofu boxes, garbled Chinese, clipped labels, overlapping marks or legends, connector errors, panel misalignment, and unintended rasterization.
- Do not claim journal compliance unless the case supplies concrete requirements and all corresponding checks have been performed.

## Result status

- `success`: required scientific content, editable source, exports, mapping, and checks are complete; any residual uncertainty is stated.
- `partial`: a usable artifact exists but one or more requirements remain incomplete or unverified; name them explicitly.
- `failed`: the requested main result could not be produced; retain valid evidence and diagnostics.

Structural validation cannot establish scientific correctness. Native scientific judgement and visual review remain required.
