# Offline product catalogues

Open [index.html](index.html) in a browser after extracting the whole ZIP. Choose a product under any of the five site names. Each page has three photographs. Select a thumbnail to change the main view, or open its link directly to inspect the JPEG. Navigation, styling, product data and photography all work from disk.

| Catalogue | Page stack | Layout |
| --- | --- | --- |
| [Loom House](loom-house/side-chair.html) | Python and Jinja2 | Split portrait and product description |
| [Bench Index](bench-index/side-chair.html) | Node.js and ES modules | Technical data sheet with a section rail |
| [Stillroom](stillroom/side-chair.html) | PHP CLI templates | Dark lightbox with a vertical filmstrip |
| [Common Shelf](common-shelf/side-chair.html) | Ruby and ERB | Colour-blocked hero and measurement cards |
| [Fold Journal](fold-journal/side-chair.html) | XSLT 1.0 via Python and libxslt/lxml | Journal masthead and three editorial columns |

## Inputs for the pipeline

The sites share ten products and use the same slug for each product. For example, each site's `side-chair.html` describes the same chair. The 50 pages reference 30 local photographs. The HTML includes a single Schema.org Product with a stable SKU, three image paths and physical width, depth and height in millimetres. The sizes come from the museum records. For the round lamp and bowl the diameter supplies both horizontal dimensions. [products.json](products.json) preserves the source measurements and photo labels.

Run these commands from the repository root. The first sends a finished product page to the running Catalogue3D service. The second processes a photograph directly on the CPU.

```sh
curl -fsS http://127.0.0.1:8080/jobs -H 'Content-Type: text/html' \
  --data-binary @catalogues/bench-index/side-chair.html
python3 -m catalogue3d preview catalogues/images/side-chair-3.jpg --save chair-depth.png
```

The chair's dimensions are 461 mm wide, 495 mm deep and 965 mm high. The catalogue job uses those dimensions to build a bounding box. The photo preview processes one camera view at a time. The three museum photographs for an item may include a detail or a disassembled view. Camera poses, focal lengths and fixed camera spacing are unavailable.

## Photography and attribution

The Cleveland Museum of Art published the selected photographs under CC0. [images/](images/) contains the JPEGs, the [full licence](images/CC0-1.0.txt) and [per-photo attribution](images/ATTRIBUTION.md), with links back to each source image and museum record. The five catalogues are fictional product sites for testing. The museum supplies the photographs and collection data. The repository's [MIT licence](../LICENSE) covers the site code.

## Rebuild the pages

The rendered pages are committed. Viewing them or submitting them to Catalogue3D requires no site toolchain. To regenerate all five, provide Python 3 with Jinja2 and lxml, Node.js, PHP CLI 8+, and Ruby with ERB, CGI and JSON. The build reads only local files. Install build dependencies before moving to a disconnected machine if you plan to edit the templates there.

```sh
python3 catalogues/build.py
python3 -m unittest discover -s tests -v
```

For a single site, run e.g. `python3 catalogues/build.py --site stillroom`. This requires Python and only the renderer for that site. Edit the template and stylesheet inside each site's folder. Product records and local view paths are shared in `products.json`.
