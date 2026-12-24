# OpenThermalPrint labels

Label template gallery for [OpenThermalPrint](../OpenThermalPrint). The app reads the
static `index.json` from the **Labels** tab.

Unlike plugins, labels have no official/community split: every entry is one reviewed
`*.otptemplate.json` template.

## Layout

```text
filters.json
index.json
labels/templates/<id>/meta.json
labels/templates/<id>/<file>.otptemplate.json
labels/borders/<id>/...
labels/icons/<id>/...
labels/shapes/<id>/...
tools/build_index.py
```

`filters.json` declares the filter menus shown in the app: `categories`, `shapes`,
`sizes` (`widthDots`, `heightDots`, optional display `label`) and `tags`. Running
`tools/build_index.py` copies these declarations into `index.json`, so editing
`filters.json` and refreshing the catalog in the app updates the filters without
reinstalling the app. Values used by individual labels are merged in automatically.

`meta.json` holds catalog metadata: `version`, `author`, `description`, optional
`minAppVersion`, `category`, `shape` (for example `Landscape`, `Portrait`, `Square`),
`tags` (list of search keywords), `widthDots` and `heightDots` (label size in printer
dots, used to scale the preview and filter by size). When `shape` is omitted it is
derived from the dot dimensions (`Landscape`, `Portrait` or `Square`). The template file
provides the display `name` and the design itself (`schema: 2`). A `preview.png` next
to the template is published as `preview`.

## Adding or updating a template

The easiest way is the
[Submit a label](https://github.com/OLEGator-Screb/OpenThermalPrint-labels/issues/new?template=submit-label.yml)
issue form, also linked from the **Propose a label** button on the **Labels** tab in the
app. Fill in the metadata, paste or attach the exported `*.otptemplate.json`, and
drop in a preview image. A maintainer reviews the issue and publishes the label through a
pull request.

Prefer to open the pull request yourself? Anyone can contribute a label through a pull
request on [GitHub](https://github.com/OLEGator-Screb/OpenThermalPrint-labels). No app
release is needed: merged entries reach the app through **Labels → Refresh catalog**.

1. Fork this repository and create `labels/<folder>/<id>/` (for example
   `labels/templates/christmas_gift_tag/`, `labels/borders/floral_frame/`,
   `labels/icons/cat/` or `labels/shapes/heart_outline/`).
2. Export a design from the app (**Templates → Export**) or write the
   `*.otptemplate.json` by hand. Put exactly one template file in the directory.
3. Add `meta.json`:

   ```json
   {
     "version": "1.0.0",
     "author": "OpenThermalPrint",
     "description": "Large price with a small caption. Fits 384-dot (48 mm) paper.",
     "minAppVersion": "1.0.2",
     "category": "Retail",
     "shape": "Landscape",
     "tags": ["price", "retail", "sale"],
     "widthDots": 384,
     "heightDots": 162
   }
   ```

4. Optionally add the category, shape, size and tags to `filters.json` so the filter
   menus list them even before a matching label is published.
5. Run `python3 tools/build_index.py` to update `index.json` (size, SHA-256, name and
   declared filters).
6. Commit everything and open a pull request. A maintainer reviews the template, preview
   and metadata before merging.

Templates are plain JSON data: text, QR, barcode, image and font blocks. Embedded images
and fonts are base64 assets; importing checks and extracts them like any locally imported
template. No code is executed.

## Local development

```bash
python3 -m http.server 8001 --bind 0.0.0.0
```

The app uses this repository's raw GitHub URL as its default label catalog source:
`https://raw.githubusercontent.com/OLEGator-Screb/OpenThermalPrint-labels/main/`.
Both debug and release builds can combine several label sources, edited in
**Settings → Catalog sources → Labels catalog sources**. To test local changes, add
`http://10.0.2.2:8001/` (Android emulator → host) or `http://127.0.0.1:8001/` with
`adb reverse tcp:8001 tcp:8001` as an additional source. Debug builds allow cleartext
HTTP; release builds require HTTPS. Sources are merged in order, so the first source wins
duplicate label ids.

## Index format (schema 1)

```json
{
  "schema": 1,
  "generatedAt": "2026-12-20T00:00:00Z",
  "categories": ["Drinks", "Retail"],
  "shapes": ["Landscape"],
  "sizes": [
    {
      "widthDots": 384,
      "heightDots": 224,
      "label": "48 × 28 mm"
    }
  ],
  "tags": ["cafe", "coffee", "cup", "price", "retail", "sale"],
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
      "url": "labels/cafe_cup/cafe_cup-1.0.0.otptemplate.json",
      "preview": "labels/cafe_cup/preview.png",
      "category": "Drinks",
      "shape": "Landscape",
      "tags": ["coffee", "cafe", "cup"],
      "widthDots": 384,
      "heightDots": 224
    }
  ]
}
```

`url` is relative to the repository root. The app verifies `size` and `sha256` before
importing and rejects unsafe or duplicate entries. The top-level `categories`,
`shapes`, `sizes` and `tags` lists are optional; the app merges them with values from
the entries.
