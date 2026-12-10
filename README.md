# Catalogue 3D

Catalogue 3D runs on CPU. Give it a product photo to see the original, an estimated relative-depth heatmap, and an overlay together in your terminal. A local HTTP service also processes photos asynchronously or builds a bounding-box STL from dimensions in saved catalogue HTML.

## Install

Use Python 3.12 or newer on Linux. Pillow decodes images and writes PNGs. The geometry algorithms run locally without model weights or a network connection.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
```

For offline installation, copy a compatible Pillow wheel into a directory such as `wheels/` and run `python -m pip install --no-index --find-links wheels -r requirements.txt` inside the virtual environment.

## Display a photo in the terminal

From the repository root, try the included synthetic ring to check that all three panels render:

```sh
python -m catalogue3d preview examples/ring.png --save comparison.png
```

Then substitute a local product photo:

```sh
python -m catalogue3d preview /path/to/product.jpg
```

The panels appear left to right:

1. **Photo** shows the oriented input, with transparent pixels displayed on white.
2. **Depth heatmap** colours the estimated relief from shallow purple to raised yellow.
3. **Overlay** blends the heatmap into the photo at 55% opacity inside the product outline.

Use a UTF-8 terminal that supports ANSI 24-bit colour and the upper-half block character `▀`. Each cell displays two vertical pixels. The preview adapts to the terminal's width and height. It needs at least 43 columns. Resize the window for more detail or set an explicit column budget with `--width 100`. Redirecting stdout writes ANSI text. Use `--save comparison.png` for a labelled PNG at the processing resolution. Its parent directory must exist. The preview command runs directly without the server or a database.

### Choosing and interpreting a photo

Use one still JPEG or PNG, up to 8 MiB and 16 megapixels. Keep the whole product visible against a plain, contrasting backdrop, or supply a PNG cutout with transparency. The decoder applies EXIF orientation, limits the longest edge to 640 pixels, and discards metadata. The original file stays untouched.

The estimator uses alpha or the colour along the image border to isolate the foreground. It measures the distance inside the silhouette to the nearest edge, including holes, and maps that distance to a rounded profile. Colours are relative to each image. The output has no physical distance scale. A flat disc and a dome with the same outline produce the same estimate. Surface details within the outline remain visible in the overlay but do not contribute geometry.

## Run the HTTP service

```sh
python -m catalogue3d
# Or choose a port and database directory
python -m catalogue3d --port 8081 --data-dir ./catalogue-jobs
```

The default address is `http://127.0.0.1:8080` and the default database lives in `data/`. One process owns each data directory. Stop the server with Ctrl-C. A queued job survives restart, and the worker retries an interrupted job. Existing bounding-box databases are migrated when opened.

### Queue a photo and download its heatmap

In a second terminal, run:

```sh
base=http://127.0.0.1:8080
job=$(curl -fsS "$base/jobs" -H 'Content-Type: image/png' --data-binary @examples/ring.png |
  python3 -c 'import json,sys; print(json.load(sys.stdin)["status_url"])')
curl -fsS "$base$job"
```

For JPEG, send `Content-Type: image/jpeg`. The MIME type must match the bytes. POST returns HTTP 202 and a status URL. Poll that URL until the state is `ready`, then download:

```sh
curl -fsS "$base$job/heatmap.png" -o heatmap.png
```

The response is a standalone RGBA heatmap with a transparent background. The three-panel view uses the CLI above. The worker stores processed input pixels while the job is pending and clears its input field when the job finishes. This is logical deletion, not secure erasure from SQLite files or backups.

### Queue a page and download its STL

```sh
base=http://127.0.0.1:8080
job=$(curl -fsS "$base/jobs" -H 'Content-Type: text/html' --data-binary @examples/block.html |
  python3 -c 'import json,sys; print(json.load(sys.stdin)["status_url"])')
curl -fsS "$base$job"
# After the status says ready
curl -fsS "$base$job/model.stl" -o block.stl
```

The block fixture produces a closed twelve-triangle mesh measuring 60 × 40 × 25 mm. STL stores triangles and carries no standard unit metadata. The job status reports millimetres. This path models the overall bounding box.

### Combine catalogue pages

A JSON request can contain one to three complete UTF-8 HTML strings for the same item and variant. Each request has an 8 MiB combined limit. For a successful two-page example:

```sh
python3 -c 'import json,pathlib,sys; print(json.dumps({"pages":[pathlib.Path(p).read_text(encoding="utf-8") for p in sys.argv[1:]]}))' \
  examples/ninja-af400uk/argos.html examples/ninja-af400uk/currys.html |
  curl -fsS http://127.0.0.1:8080/jobs -H 'Content-Type: application/json' --data-binary @-
```

The parser reads numeric width, depth and height from one Schema.org Product per page. It recognises mm, cm, m and inches and their supported unit codes. Pages can supply complementary dimensions. The caller groups pages by product. Intake stores only the supported measurements. It never fetches remote photos or executes scripts.

| Included catalogue pages | Expected result |
| --- | --- |
| [Logitech M185](examples/logitech-m185) | Amazon length and Currys depth disagree. The three-page job requests better input. |
| [Sony WH-CH520](examples/sony-wh-ch520) | The extracts contain driver diameter and weight but lack overall dimensions. |
| [Ninja AF400UK](examples/ninja-af400uk) | Argos and Currys together produce a 415 × 270 × 325 mm preview. Amazon's dimensions conflict. |

Each directory contains sanitised Argos, Amazon UK, and Currys Business HTML fixtures with retailer and photo links. Use PII-free files that you have permission to process.

## Offline product websites

Open [the catalogue index](catalogues/index.html) in a browser from the extracted repository. Five example sites present the same ten household products in different layouts. Each page includes three local CC0 photographs and structured dimensions for the catalogue pipeline. The [catalogue guide](catalogues/README.md) covers browsing, CPU photo previews, HTML submissions and rebuilding each stack. [Photo credits and licence](catalogues/images/ATTRIBUTION.md) accompany the image files.

## Status and troubleshooting

| Result | Meaning |
| --- | --- |
| `queued`, `running` | Poll the status URL again. |
| `ready` | Follow `heatmap_url` or `model_url` from the response. |
| `needs_input` | Read `reason`, correct the input, and submit a new job. For photos, try a transparent cutout or a clearer backdrop. |
| `failed` | An unexpected worker error occurred. Consult the local server log using the job ID. |
| HTTP 400, 411, 413, 415 | Check the encoding or image, Content-Length, upload size, and Content-Type respectively. |
| HTTP 404 or 409 on download | Check the job and artifact URL, then check the state. An unfinished job has no downloadable artifact. |

## Source layout and tests

The application source lives in `catalogue3d/`. The entry point handles command-line arguments.

| Package | Responsibility |
| --- | --- |
| `api/` | Local HTTP listener, request validation, and artifact downloads |
| `catalogue/` | Product JSON-LD and physical dimension extraction |
| `geometry/` | Bounding-box mesh generation and binary STL encoding |
| `depth/` | Photo decoding, foreground segmentation, and relative-depth estimation |
| `preview/` | Photo, heatmap, and overlay composition and terminal display |
| `jobs/` | Job types, SQLite persistence, recovery, and background execution |

```sh
python -m unittest discover -s tests -v
python -m catalogue3d --help
python -m catalogue3d preview --help
```
