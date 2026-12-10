# Catalogue 3D

A local, CPU-only Python service that accepts saved catalogue HTML, queues a job in SQLite, and serves the resulting binary STL. One job takes one to three pages describing the same product variant. The caller groups the pages.

The included geometry stage produces a **bounding-box preview** from Schema.org Product dimensions. A 60 × 40 × 25 mm block produces a closed, twelve-triangle mesh of that size. A curved product with the same dimensions produces the same box. Recovering shape from photographs is future work.

## Run locally

Use Linux and Python 3.12 or newer. The service uses only the standard library.

```sh
python3 -m catalogue3d
```

The default listener is `127.0.0.1:8080`. Use `--port` and `--data-dir` to override the defaults. One service process owns each data directory. Jobs and completed models survive restarts. The worker retries an interrupted job on startup.

## Submit a page and download its STL

From another terminal, run the following commands from the repository root.

```sh
base=http://127.0.0.1:8080
job=$(curl --fail --silent --show-error "$base/jobs" \
  -H 'Content-Type: text/html' --data-binary @examples/block.html |
  python3 -c 'import json, sys; print(json.load(sys.stdin)["status_url"])')
curl --fail "$base$job"
```

Poll the status URL until the state is `ready`. Then download the binary model.

```sh
curl --fail "$base$job/model.stl" -o block.stl
```

The STL has millimetre coordinates. STL stores triangles only and carries no standard unit or texture metadata. The status response includes `units` and `model_kind`.

## Submit three pages as one job

Use PII-free pages you have permission to process, all for the same item. Supply the saved HTML itself. Try the three included Logitech M185 listings from the repository root.

```sh
python3 -c 'import json, pathlib, sys; print(json.dumps({"pages": [pathlib.Path(p).read_text(encoding="utf-8") for p in sys.argv[1:]]}))' \
  examples/logitech-m185/argos.html examples/logitech-m185/amazon.html examples/logitech-m185/currys.html |
  curl --fail --silent --show-error http://127.0.0.1:8080/jobs \
    -H 'Content-Type: application/json' --data-binary @-
```

Nine standalone, normalised HTML fixtures cover three products. Each directory contains `argos.html`, `amazon.html`, and `currys.html`.

| Product | What the three pages exercise |
| --- | --- |
| [Logitech M185, grey](examples/logitech-m185) | Item length and retailer depth disagree. |
| [Sony WH-CH520, black](examples/sony-wh-ch520) | Driver diameter and weight are available. Overall dimensions are missing from the retained facts. |
| [Ninja AF400UK, black](examples/ninja-af400uk) | Argos and Currys agree after unit conversion and together generate a 415 × 270 × 325 mm preview. The Amazon title agrees on AF400UK but its detail table says AF400ME and gives conflicting dimensions. The three-page job flags the conflict. |
 Each links to the original retailer listing and product photographs. The HTML and JSON-LD are fixture markup. The files retain only product facts and catalog identifiers and open offline without making external requests. Photos are linked rather than bundled. The Amazon listing gives a length of 9.9 cm, while Currys Business gives a depth of 14.8 cm. The fixture maps length to depth and preserves this disagreement, so submitting all three should produce `needs_input`. Use the synthetic block above for a successful STL download.

 Uploads are limited to 8 MiB combined. The parser reads embedded Product JSON-LD with numeric width, depth, and height values and explicit units (mm, cm, m, or inches). It converts them to millimetres. Pages may supply complementary dimensions. Missing or conflicting dimensions produce `needs_input` with a reason. Submit corrected pages as a new job. Pages containing multiple Product records are rejected to avoid selecting a variant implicitly.

## Pipeline

1. HTTP intake parses UTF-8 HTML in memory. It discards raw HTML after the request and stores only allowlisted numeric observations. The service never fetches remote resources or executes page scripts. Input sanitisation remains the caller's responsibility.
2. A background worker claims queued jobs and calls `build_preview` in `catalogue3d/geometry.py`.
3. The worker atomically stores the resulting STL and final state in SQLite. `GET /jobs/{id}` returns status. `GET /jobs/{id}/model.stl` serves ready models.

For photo reconstruction, extend intake to accept local product images as explicit inputs and pass their job-scoped references to the geometry stage. The current adapter uses measurements only. No retailer-specific extraction or live retailer access is included.

## Verify

```sh
python3 -m unittest discover -s tests -v
```
