import json
from html.parser import HTMLParser


class ProductScripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts = []
        self.parts = None

    def handle_starttag(self, tag, attrs):
        media_type = (dict(attrs).get("type") or "").split(";")[0].strip().lower()
        if tag == "script" and media_type == "application/ld+json":
            self.parts = []

    def handle_data(self, data):
        if self.parts is not None:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.parts is not None:
            self.scripts.append("".join(self.parts))
            self.parts = None


def single_product(html: str) -> dict:
    parser = ProductScripts()
    parser.feed(html)
    parser.close()
    products = []
    for script in parser.scripts:
        try:
            value = json.loads(script)
        except (ValueError, RecursionError):
            continue
        pending = [value]
        while pending:
            node = pending.pop()
            if isinstance(node, list):
                pending.extend(node)
            elif isinstance(node, dict):
                types = node.get("@type", [])
                types = types if isinstance(types, list) else [types]
                if any(t in ("Product", "https://schema.org/Product", "http://schema.org/Product") for t in types):
                    products.append(node)
                if "@graph" in node:
                    pending.append(node["@graph"])
    if len(products) > 1:
        raise ValueError("Provide a page describing a single product.")
    return products[0] if products else {}
