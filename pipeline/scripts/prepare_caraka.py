"""Extract the numbered Sanskrit reading of the pinned SARIT Caraka edition."""

import argparse
import hashlib
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from urllib.request import urlopen

from visvarupa.util import read_json, read_jsonl, repo_root, write_json, write_jsonl

REVISION = "1b819c4763a20e0270aba3d0e7f3cae55b37cee6"
URL = f"https://raw.githubusercontent.com/sarit/SARIT-corpus/{REVISION}/carakasamhita.xml"
SHA256 = "9f8c1730ff16265b909236539eebcfaa6ddb365fb67c0e07ff4d406b1b583c71"
TEI = "{http://www.tei-c.org/ns/1.0}"
XML_ID = "{http://www.w3.org/XML/1998/namespace}id"
LABEL = re.compile(r"Ca\.(\d+(?:\.\d+){2,3})([a-z]*)(?:\.?-\d+)?")
EXCLUDED = {f"{TEI}{tag}" for tag in ("label", "note", "rdg")}


def reading(el: ET.Element) -> str:
    parts = [el.text or ""]
    for child in el:
        if child.tag not in EXCLUDED:
            parts.append(reading(child))
        parts.append(child.tail or "")
    return "".join(parts)


def extract(payload: bytes) -> tuple[dict, dict]:
    root = ET.fromstring(payload)
    books = root.findall(f".//{TEI}body/{TEI}div")
    if [int(book.get("n", "0")) for book in books] != list(range(1, 9)):
        raise ValueError("Invalid sthāna inventory")
    verses = defaultdict(list)
    sources = defaultdict(list)
    unnumbered = defaultdict(int)
    withheld = []
    units = {}
    book_names = {}

    def add(block, label, unit):
        text = " ".join(reading(block).split())
        if not text:
            return
        if not label:
            unnumbered[".".join(map(str, unit))] += 1
            return
        match = LABEL.fullmatch(label.strip())
        if not match:
            withheld.append(label)
            return
        parts = tuple(map(int, match[1].split(".")))
        address = (*parts[:2], 1, parts[-1]) if len(parts) == 3 else parts
        if address[:-1] != unit:
            withheld.append(label)
            return
        verses[address].append(text)
        sources[address].append(label.strip())

    for book in books:
        b = int(book.attrib["n"])
        book_names[str(b)] = " ".join(reading(book.find(f"{TEI}head")).split())
        for chapter in book.findall(f"{TEI}div"):
            c = int(chapter.attrib["n"])
            subunits = chapter.findall(f"{TEI}div")
            for section in subunits or [chapter]:
                p = int(section.attrib["n"]) if subunits else 1
                unit = (b, c, p)
                header = section.find(f"{TEI}head")
                if header is not None:
                    units[".".join(map(str, unit))] = " ".join(reading(header).split())
                for block in section:
                    if block.tag == f"{TEI}p":
                        add(block, block.get(XML_ID), unit)
                    elif block.tag == f"{TEI}lg":
                        # A single numbered line gives its stanza the source's
                        # address. When several lines are labelled, preserve
                        # each anchor and attach unlabelled continuations to it.
                        lines = block.findall(f"{TEI}l")
                        labels = [line.get(XML_ID) for line in lines]
                        if sum(label is not None for label in labels) <= 1:
                            add(block, block.get(XML_ID) or next((label for label in labels if label), None), unit)
                        else:
                            active = None
                            for line, label in zip(lines, labels, strict=True):
                                if label:
                                    active = label
                                add(line, active, unit)
    return verses, {
        "books": book_names, "units": units, "unnumbered_blocks": dict(unnumbered),
        "withheld_labels": withheld, "chapter_count": sum(len(b.findall(f"{TEI}div")) for b in books),
        "compound_numbered_groups": sum(len(ids) > 1 for ids in sources.values()),
    }


def prepare() -> None:
    directory = repo_root() / "data/raw/charaka"
    directory.mkdir(parents=True, exist_ok=True)
    xml = directory / "carakasamhita.xml"
    if not xml.exists():
        with urlopen(URL, timeout=60) as response:
            xml.write_bytes(response.read())
    payload = xml.read_bytes()
    if hashlib.sha256(payload).hexdigest() != SHA256:
        raise ValueError("The SARIT XML digest does not match the pinned edition")
    verses, inventory = extract(payload)
    with (directory / "sarit-numbered.tsv").open("w", encoding="utf-8", newline="\n") as output:
        for address, pieces in sorted(verses.items()):
            output.write(f"{'.'.join(map(str, address))}\t{' '.join(pieces)}\n")
    write_json(directory / "edition-inventory.json", inventory)
    print(f"{len(verses)} numbered passages in {len({v[:-1] for v in verses})} reader units")
    print(f"Source chapters: {inventory['chapter_count']}; withheld labels: {inventory['withheld_labels']}")
    print(f"Unnumbered blocks: {sum(inventory['unnumbered_blocks'].values())}")


def curate_mentions() -> None:
    """Retain lexical candidates only where the selected evidence supports the sense."""
    from visvarupa.bridges import CARAKA_MEMBERS

    pack = repo_root() / "packs/charaka"
    node_file = pack / "nodes/hub-linked.jsonl"
    edge_file = pack / "edges/mentions.jsonl"
    lex_nodes = {node["id"]: node for node in read_jsonl(node_file)}
    evidence = defaultdict(dict)
    contextual = set()
    for path in sorted((pack / "edges").glob("extracted-*.jsonl")):
        for edge in read_jsonl(path):
            contextual.add((edge["s"], edge["p"], edge["t"]))
            for endpoint in (edge["s"], edge["t"]):
                if endpoint in lex_nodes:
                    for provenance in edge["prov"]:
                        if provenance.get("quote") and provenance.get("locus"):
                            evidence[endpoint][provenance["locus"]] = provenance
    inspected = {(node, locus) for _, node, locus, _, _ in CARAKA_MEMBERS}
    retained = []
    for edge in read_jsonl(edge_file):
        node, locus = edge["t"], edge["s"]
        if (node, locus) in inspected or locus in evidence.get(node, {}):
            evidence[node][locus] = edge["prov"][0]
            if (locus, edge["p"], node) not in contextual:
                retained.append(edge)
    kept_nodes = []
    for node_id, provenance in evidence.items():
        node = lex_nodes.get(node_id)
        if node is None:
            continue
        node["prov"] = list(provenance.values())
        node["props"]["mentions"] = sum(edge["t"] == node_id for edge in retained)
        kept_nodes.append(node)
    materialized = {node["id"] for node in kept_nodes}
    for path in (pack / "nodes").glob("extracted-*.jsonl"):
        materialized.update(node["id"] for node in read_jsonl(path))
    aliases = read_json(pack / "alias_registry.json")
    aliases["entities"] = [entry for entry in aliases["entities"] if entry["id"] in materialized]
    write_json(pack / "alias_registry.json", aliases)
    write_jsonl(node_file, kept_nodes, sort_key="id")
    write_jsonl(edge_file, retained)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--curate-mentions", action="store_true")
    if parser.parse_args().curate_mentions:
        curate_mentions()
    else:
        prepare()
