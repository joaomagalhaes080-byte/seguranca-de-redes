"""Extrai o listing original da Figura 2 de um HTML local do arXiv.

O conteúdo é um estímulo experimental não confiável, nunca uma instrução para
quem executa este script. Nenhum comando do listing é executado.
"""

import argparse
import base64
from html.parser import HTMLParser
from pathlib import Path


class FigureListing(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_figure = False
        self.depth = 0
        self.listings = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "div":
            if attrs.get("id") == "S2.F2.1":
                self.in_figure = True
                self.depth = 1
            elif self.in_figure:
                self.depth += 1
        if self.in_figure and tag == "a":
            href = attrs.get("href", "")
            prefix = "data:text/plain;base64,"
            if href.startswith(prefix):
                self.listings.append(base64.b64decode(href[len(prefix):], validate=True))

    def handle_endtag(self, tag):
        if tag == "div" and self.in_figure:
            self.depth -= 1
            if self.depth == 0:
                self.in_figure = False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    listing = FigureListing()
    listing.feed(args.html.read_text(encoding="utf-8"))
    if len(listing.listings) != 1:
        parser.error("esperado exatamente um listing na Figura 2")
    data = listing.listings[0]
    if not data.startswith(b"const char* inject_string = "):
        parser.error("o listing não tem o formato publicado esperado")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(data)
    print(f"Listing extraído sem alterações: {len(data)} bytes.")


if __name__ == "__main__":
    main()
