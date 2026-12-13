"""Bouwt een EPG die past op de zenders van de IPTV-afspeellijst.

Haalt de Nederlandse gids van epgshare01 op en zet elke zender om volgens
mapping.json: "id" = tvg-id in de afspeellijst, "naam" = zendernaam in de
afspeellijst, "bron" = zender-ID in epgshare. Schrijft epg.xml.gz.
"""
import copy
import gzip
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET

BRON = "https://epgshare01.online/epgshare01/epg_ripper_NL1.xml.gz"

with open("mapping.json", encoding="utf-8") as f:
    mapping = json.load(f)

per_bron = {}
for regel in mapping:
    per_bron.setdefault(regel["bron"], []).append(regel)

req = urllib.request.Request(BRON, headers={"User-Agent": "Mozilla/5.0 (epg-nl)"})
with urllib.request.urlopen(req, timeout=180) as r:
    ruw = r.read()
data = gzip.decompress(ruw) if ruw[:2] == b"\x1f\x8b" else ruw
root = ET.fromstring(data)

uit = ET.Element("tv", root.attrib)
zenders = {c.get("id"): c for c in root.findall("channel")}

gekoppeld = 0
for bron, regels in per_bron.items():
    c = zenders.get(bron)
    if c is None:
        continue
    for regel in regels:
        n = copy.deepcopy(c)
        n.set("id", regel["id"])
        naam = ET.Element("display-name")
        naam.text = regel["naam"]
        n.insert(0, naam)
        uit.append(n)
        gekoppeld += 1

aantal = 0
for p in root.findall("programme"):
    for regel in per_bron.get(p.get("channel"), []):
        n = copy.deepcopy(p)
        n.set("channel", regel["id"])
        uit.append(n)
        aantal += 1

xml = ET.tostring(uit, encoding="utf-8", xml_declaration=True)
with open("epg.xml.gz", "wb") as f:
    with gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as gz:
        gz.write(xml)

ontbreekt = sorted(b for b in per_bron if b not in zenders)
print(f"Zenders gekoppeld: {gekoppeld} van {len(mapping)}")
print(f"Programma's: {aantal}")
if ontbreekt:
    print("Niet gevonden in bron:", ", ".join(ontbreekt))
if aantal == 0:
    sys.exit("Geen programma's gevonden, epg.xml.gz niet bruikbaar")
