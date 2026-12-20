# OpenThermalPrint labels

Label template gallery for [OpenThermalPrint](../OpenThermalPrint). The app reads the
static `index.json` from **Print → Labels & templates → Catalog**.

Unlike plugins, labels have no official/community split: every entry is one reviewed
`*.otptemplate.json` template.

## Layout

```text
index.json
labels/<id>/meta.json
labels/<id>/<file>.otptemplate.json
tools/build_index.py
```

`meta.json` holds catalog metadata: `version`, `author`, `description`, optional
`minAppVersion`. The template file provides the display `name` and the design itself
(`schema: 2`).

## Adding or updating a template

1. Create `labels/<id>/`.
2. Export a design from the app (**Templates → Export**) or write the
   `*.otptemplate.json` by hand. Put exactly one template file in the directory.
3. Add `meta.json`:

   ```json
   {
     "version": "1.0.0",
     "author": "OpenThermalPrint",
     "description": "Large price with a small caption. Fits 384-dot (48 mm) paper.",
     "minAppVersion": "1.0.2"
   }
   ```

4. Run `python3 tools/build_index.py` to update `index.json` (size, SHA-256, name).
5. Commit everything.

Templates are plain JSON data: text, QR, barcode, image and font blocks. Embedded images
and fonts are base64 assets; importing checks and extracts them like any locally imported
template. No code is executed.

## Local development

```bash
python3 -m http.server 8001 --bind 0.0.0.0
```

Debug builds default to `http://10.0.2.2:8001/` for labels. The URL is editable in the
app: **Plugins → Plugin catalog → gear icon → Labels repository URL**.

## Index format (schema 1)

```json
{
  "schema": 1,
  "generatedAt": "2026-12-20T00:00:00Z",
  "items": [
    {
      "id": "cafe_cup",
      "name": "Cup label · Latte",
      "version": "1.0.0",
      "author": "OpenThermalPrint",
      "description": "…",
      "minAppVersion": "1.0.2",
      "size": 849,
      "sha256": "…",
      "url": "labels/cafe_cup/cafe_cup-1.0.0.otptemplate.json"
    }
  ]
}
```

`url` is relative to the repository root. The app verifies `size` and `sha256` before
importing and rejects unsafe or duplicate entries.
