# 05_TILE_EXTRACTION.md — Tile Extraction Pipeline Specification
> **Brain / Work System** | AI Tile Visualization Platform  
> Domain: Python Pipeline, OCR, PDF Processing, Catalog Generation  
> Last Updated: 2026-07-03

---

## Objective

Define the complete specification, acceptance criteria, quality standards, and improvement roadmap for the Python tile extraction pipeline. This pipeline converts physical PDF tile catalogs into the `catalog.json` and texture image files that power the digital platform.

---

## Pipeline Overview

```
INPUT: Physical PDF Tile Catalog(s)
       (Manufacturer catalogs: JPM, Somany, Asian Granito, etc.)

STEP 1  →  pdf_reader.py        Convert PDF → high-res page images
STEP 2  →  page_classifier.py  Classify: tile_page | index | decorative | blank
STEP 3  →  extract_raw.py      Detect tile grid layout, crop tiles
STEP 4  →  ocr_engine.py       Extract text (name, code, size, finish)
STEP 5  →  metadata_extractor.py  Normalize + combine image + text
STEP 6  →  preview_generator.py  Generate texture thumbnails
STEP 7  →  auto_audit.py       Automated quality validation
STEP 8  →  manual_audit_ui.py  Human review of low-confidence tiles
STEP 9  →  json_builder.py     Generate catalog.json + organize images

OUTPUT: 
  audited_output/catalog.json
  audited_output/images/[design_id].jpg

POST-PROCESSING (manual):
  Copy to: public/extracted/catalog.json
  Copy to: public/extracted/[texture].jpg
```

---

## Requirements

### REQ-E-001: PDF Input Support

The pipeline MUST support:
- Single PDF file input
- Batch processing of multiple PDFs in a directory
- PDF page sizes: A4, A3, letter, custom catalog sizes
- Color and grayscale PDFs
- PDFs with embedded fonts (text-selectable) and image-only PDFs

Minimum DPI for page extraction: **300 DPI** (lower produces OCR errors)

### REQ-E-002: Page Classification

The classifier MUST correctly identify:
- **Tile page**: Contains a grid of tile images with codes/descriptions
- **Cover page**: First page with brand logo/name (skip)
- **Index page**: Table of contents with page numbers (skip)
- **Decorative page**: Full-bleed lifestyle image (skip)
- **Blank page**: Empty or near-empty (skip)

**Minimum accuracy**: 95% on test catalog set

Classification heuristics:
1. Number of rectangular image regions detected (tile pages have > 4)
2. Presence of alphanumeric codes in defined positions (tile pages)
3. Presence of size information (e.g., "600x600") (tile pages)
4. Color histogram (decorative pages are more colorful)
5. Text density (index pages have high text density)

### REQ-E-003: Tile Extraction

For each tile page:
1. Detect tile image grid (rows and columns)
2. Crop each tile image individually
3. Extract text block adjacent to each tile
4. Associate text with corresponding tile image

**Grid detection algorithm**:
```python
def detect_tile_grid(image: np.ndarray) -> list[BoundingBox]:
    """
    Detect tile grid by finding repeated rectangular regions.
    Uses edge detection + Hough lines to find grid structure.
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=100, 
                             minLineLength=100, maxLineGap=10)
    
    # Cluster horizontal and vertical lines
    h_lines = [l for l in lines if abs(l[0][1] - l[0][3]) < 10]
    v_lines = [l for l in lines if abs(l[0][0] - l[0][2]) < 10]
    
    # Find intersections → tile grid cells
    cells = find_grid_cells(h_lines, v_lines)
    return cells
```

### REQ-E-004: OCR Accuracy

Required fields per tile (minimum to include in catalog):
- `design_id`: alphanumeric code (e.g., "JH-6001", "SRM-WALL-001")
- `size`: dimensions string (e.g., "600x600mm", "30x60cm")

Optional but important:
- `name`: product name (may be omitted in some catalogs)
- `finish`: surface finish (Polished, Matte, Glossy, Textured, etc.)
- `catalog`: catalog/brand name (inferred from filename if not found)

**OCR engine**: EasyOCR (preferred) or Tesseract as fallback
- Language: English (`en`)
- Character whitelist: alphanumeric + common symbols (`x`, `×`, `.`, `-`, `/`, `mm`, `cm`)

**Text normalization rules**:
```python
def normalize_size(raw: str) -> str:
    """Normalize size string to standard format."""
    # "600 X 600 MM" → "600x600mm"
    # "30 x 60 cm" → "300x600mm" (convert cm to mm)
    # "24" x 48"" → "600x1200mm" (convert inches to mm)
    raw = raw.lower().strip()
    raw = re.sub(r'\s+x\s+|\s*×\s*', 'x', raw)
    raw = raw.replace(' mm', 'mm').replace(' cm', 'cm')
    return raw

def normalize_finish(raw: str) -> str:
    """Map OCR finish text to canonical values."""
    finish_map = {
        'pol': 'Polished', 'polished': 'Polished',
        'mat': 'Matte', 'matte': 'Matte',
        'gls': 'Glossy', 'glossy': 'Glossy', 'gloss': 'Glossy',
        'tex': 'Textured', 'textured': 'Textured', 'structured': 'Textured',
        'nat': 'Natural', 'natural': 'Natural',
        'sat': 'Satin', 'satin': 'Satin',
    }
    for key, value in finish_map.items():
        if key in raw.lower():
            return value
    return 'Unknown'
```

### REQ-E-005: Image Quality

Generated texture images must meet:
- **Minimum resolution**: 512×512 pixels
- **Preferred resolution**: 1024×1024 pixels
- **Format**: JPEG (quality 90+) or PNG
- **Color space**: sRGB
- **File size**: < 500KB per texture
- **Aspect ratio**: Approximately square (tile textures)

If source crop is non-square (OCR extracted differently):
- Center-crop to square
- Do NOT stretch or distort

### REQ-E-006: Catalog JSON Schema

```typescript
interface CatalogJSON {
  tiles: RawTile[];
  metadata: {
    generated_at: string;   // ISO timestamp
    total_tiles: number;
    source_files: string[]; // PDF filenames
    pipeline_version: string;
  };
}

interface RawTile {
  design_id: string;        // Required, unique
  name: string;             // Optional (falls back to humanized design_id)
  texture: string;          // Filename only (e.g., "JH6001.jpg")
  finish: string;           // Polished | Matte | Glossy | Textured | Unknown
  size: string;             // "600x600mm" format
  catalog: string;          // Catalog/brand name
  confidence: number;       // 0.0–1.0 (OCR confidence)
  page_number: number;      // Source PDF page
  source_file: string;      // Source PDF filename
}
```

### REQ-E-007: Audit Quality Thresholds

**Auto-pass** (no manual review needed):
- confidence >= 0.90
- design_id present and unique
- size present and normalized
- texture image exists and is >= 512px

**Manual review required** (flagged in manual_audit_ui.py):
- confidence < 0.90
- name = "Unknown" (OCR failed to extract name)
- size = "Unknown"
- finish = "Unknown"
- design_id contains unexpected characters
- texture image < 512px or corrupted

**Auto-reject** (never included in catalog):
- No design_id
- No texture image
- Texture image dimensions < 128px

---

## Catalog.json Update Workflow

When new PDF catalogs are received:

```bash
# 1. Place new PDF in extractor/input/
# 2. Run the pipeline
cd extractor
python extract_raw.py --input input/new_catalog.pdf --output output/

# 3. Review the audit report
python auto_audit.py --input output/ --report

# 4. Manual review of flagged tiles
python manual_audit_ui.py --input output/ --flagged-only

# 5. Build final JSON
python json_builder.py --input output/approved/ --output audited_output/

# 6. Copy to public
copy audited_output\catalog.json ..\public\extracted\catalog.json
copy audited_output\images\*.jpg ..\public\extracted\

# 7. Verify in app
# Open /catalog page and verify new tiles appear
```

---

## Screen Agent Inspection (Extraction Validation)

After running the pipeline on a new catalog, the Screen Agent must verify:

- [ ] New tiles appear in `/catalog` page
- [ ] Tile textures load without 404 errors
- [ ] Tile names are human-readable (not garbled OCR output)
- [ ] Tile sizes display in correct format (e.g., "600x600mm")
- [ ] Tile finish is one of the canonical values
- [ ] Tile texture is visually correct (matches original catalog page)
- [ ] Tile does NOT appear stretched or distorted
- [ ] Slug-based URL works for each tile (`/catalog/[slug]`)
- [ ] Search finds tiles by name and size

---

## Dummy Images for Testing

Located in `dummy images/` folder in project root.

When testing the pipeline on these images:
1. Run each image through the classification step (treat as a single "page")
2. If classified as tile_page: attempt tile detection and OCR
3. Save intermediate outputs to `dummy images/outputs/[timestamp]/`
4. Generate per-image validation report
5. Compare quality metrics to previous run (regression check)

---

## Expected Behaviour

### Successful Pipeline Run
```
[pdf_reader] Processing: JPM_Catalog_2024.pdf (48 pages)
[page_classifier] Page 01: cover — SKIP
[page_classifier] Page 02: index — SKIP
[page_classifier] Page 03: tile_page — PROCESS
[page_classifier] Page 04: tile_page — PROCESS
...
[extract_raw] Page 03: Found 6 tiles
[ocr_engine] Tile JH-6001: name="Jasper Beige", size="600x600mm", finish="Polished" (confidence=0.94)
[ocr_engine] Tile JH-6002: name="Unknown", size="600x600mm", finish="Matte" (confidence=0.72) → FLAGGED
...
[auto_audit] 24 tiles pass, 3 flagged for review, 0 rejected
[manual_audit_ui] Showing 3 flagged tiles for review...
[json_builder] Generating catalog.json with 27 tiles
[json_builder] Done. Output: audited_output/catalog.json
```

---

## Success Criteria

- [ ] Pipeline processes PDF without crashing
- [ ] Page classifier achieves > 95% accuracy on test set
- [ ] Design IDs extracted correctly in > 90% of tile pages
- [ ] Sizes extracted and normalized in > 90% of tile pages
- [ ] Auto-audit correctly flags tiles with confidence < 0.90
- [ ] Manual audit UI allows reviewing, correcting, and approving/rejecting tiles
- [ ] Final catalog.json is valid JSON matching the schema
- [ ] All approved tile textures are >= 512px
- [ ] No duplicate design_ids in output catalog
- [ ] New tiles appear correctly in web app after copying files
- [ ] Pipeline is idempotent (re-running produces same output)

---

## Failure Conditions

- ❌ Pipeline crashes on valid PDF
- ❌ OCR produces HTML/XML tags in text output (EasyOCR artifact)
- ❌ Same design_id assigned to two different tiles
- ❌ Tile image contains text overlay burned in from OCR process
- ❌ Catalog.json schema invalid (missing required fields)
- ❌ Tiles with confidence < 0.90 auto-included without review
- ❌ Texture images in catalog.json that don't exist in /extracted/ folder

---

## Performance Targets

| Operation | Target |
|-----------|--------|
| PDF page extraction (per page) | < 2s |
| Page classification (per page) | < 500ms |
| Tile crop detection (per page) | < 1s |
| OCR per tile | < 2s |
| Preview generation (per tile) | < 500ms |
| Full pipeline (100-page catalog) | < 30 minutes |

---

## Known Risks

| Risk | Impact | Mitigation |
|------|--------|-----------|
| OCR fails on stylized catalog fonts | Wrong metadata | Manual review catches |
| Grid detection fails on custom layouts | Missed tiles | Manual fallback in audit UI |
| Duplicate design_ids across catalogs | Catalog corruption | Unique constraint + prefix by catalog |
| Low-res source images | Poor texture quality | Minimum resolution validation |
| Catalog changes format year-over-year | Pipeline breaks | Version detection + multiple classifiers |

---

## Completion Checklist

- [ ] Pipeline processes all existing PDFs without errors
- [ ] Auto-audit identifies all low-confidence tiles
- [ ] Manual audit UI functional and user-friendly
- [ ] Catalog.json schema validation implemented
- [ ] Texture resolution check in auto_audit.py
- [ ] Duplicate design_id detection
- [ ] Catalog update workflow documented
- [ ] Regression test: re-run on test catalog produces same output
- [ ] New catalog instructions documented in README
- [ ] brain/PIPELINE.md updated with any changes

---

## Future Improvements

- Machine learning classifier (fine-tuned for tile catalog pages)
- Automatic color extraction from tile textures
- Category classification from tile image (marble, wood, concrete)
- GPT-4 Vision for more accurate OCR on complex catalog layouts
- Automated pipeline trigger when new PDF added to folder
- Web-based audit UI (replace Tkinter)
- Version control for catalog.json (track additions/removals)
- Automatic deployment: pipeline → Supabase (skip manual copy step)
