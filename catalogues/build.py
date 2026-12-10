"""Build the five offline product catalogues from a shared, licensed collection."""
import argparse
import json
import subprocess
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITES = {
    "loom-house": "Loom House",
    "bench-index": "Bench Index",
    "stillroom": "Stillroom",
    "common-shelf": "Common Shelf",
    "fold-journal": "Fold Journal",
}


def page(title, stylesheet, body, schema=None):
    metadata = ""
    if schema:
        safe_json = json.dumps(schema, ensure_ascii=False).replace("<", r"\u003c")
        metadata = f'<script type="application/ld+json">{safe_json}</script>'
    viewer = '<script src="../viewer.js" defer></script>' if schema else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<link rel="stylesheet" href="{stylesheet}">{metadata}{viewer}
</head><body>{body}</body></html>
"""


def context(products, i):
    p = products[i]
    views = p["views"]
    first = views[0]
    img = f'<img id="product-photo" alt="{escape(first["label"])} of {escape(p["name"])}" src="../images/{first["file"]}">'
    links = []
    for j, view in enumerate(views):
        label = escape(view["label"])
        url = f'../images/{view["file"]}'
        current = ' aria-current="true"' if j == 0 else ""
        links.append(f'<a href="{url}" data-view="{label}"{current}><img src="{url}" alt=""><span>{label}</span></a>')
    return {**p, "hero": img, "gallery": '<nav class="views" aria-label="Photographic views">' + "".join(links) + "</nav>",
            "previous": products[i - 1]["slug"] + ".html",
            "next": products[(i + 1) % len(products)]["slug"] + ".html"}


def render(site, product):
    folder = ROOT / site
    if site == "loom-house":
        from jinja2 import Environment, FileSystemLoader, StrictUndefined
        env = Environment(loader=FileSystemLoader(folder), autoescape=True, undefined=StrictUndefined)
        return env.get_template("product.jinja").render(product)
    if site == "fold-journal":
        from lxml import etree
        data = etree.Element("product")
        for key, value in product.items():
            if isinstance(value, (str, int)):
                etree.SubElement(data, key).text = str(value)
        transform = etree.XSLT(etree.parse(str(folder / "product.xsl")))
        return str(transform(data))
    commands = {"bench-index": ["node", "product.mjs"], "stillroom": ["php", "product.php"],
                "common-shelf": ["ruby", "render.rb"]}
    return subprocess.run(commands[site], cwd=folder, input=json.dumps(product), text=True,
                          capture_output=False, stdout=subprocess.PIPE, check=True).stdout


def schema_for(p):
    obj = {"@context": "https://schema.org", "@type": "Product", "name": p["name"],
           "sku": p["sku"], "material": p["material"],
           "image": ["../images/" + v["file"] for v in p["views"]]}
    for axis in ("width", "depth", "height"):
        obj[axis] = {"@type": "QuantitativeValue", "unitCode": "MMT", "value": p[axis]}
    return obj


def build_index(products):
    sections = []
    for site, title in SITES.items():
        links = "".join(f'<li><a href="{site}/{p["slug"]}.html">{escape(p["name"])}</a></li>' for p in products)
        sections.append(f'<section><h2>{title}</h2><ul>{links}</ul></section>')
    body = '<main><h1>The catalogues</h1><p>Choose a product to open its page in one of the five collections.</p><div>' + "".join(sections) + '</div></main>'
    (ROOT / "index.html").write_text(page("The catalogues", "index.css", body), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", choices=SITES, help="rebuild only one catalogue")
    args = parser.parse_args()
    products = json.loads((ROOT / "products.json").read_text(encoding="utf-8"))
    for site in ([args.site] if args.site else SITES):
        for i, product in enumerate(products):
            body = render(site, context(products, i))
            html = page(f'{product["name"]} | {SITES[site]}', "style.css", body, schema_for(product))
            (ROOT / site / (product["slug"] + ".html")).write_text(html, encoding="utf-8")
    build_index(products)
