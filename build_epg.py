"""Bouwt een EPG die past op de zender-ID's (tvg-id) van de IPTV-afspeellijst.

Haalt de Nederlandse gids van epgshare01 op, hernoemt de zenders volgens
mapping.json (ID in afspeellijst -> ID in epgshare) en schrijft epg.xml.gz.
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
for doel, bron in mapping.items():
    per_bron.setdefault(bron, []).append(doel)

req = urllib.request.Request(BRON, headers={"User-Agent": "Mozilla/5.0 (epg-nl)"})
with urllib.request.urlopen(req, timeout=180) as r:
    ruw = r.read()
data = gzip.decompress(ruw) if ruw[:2] == b"\x1f\x8b" else ruw
root = ET.fromstring(data)

uit = ET.Element("tv", root.attrib)
zenders = {c.get("id"): c for c in root.findall("channel")}

for bron, doelen in per_bron.items():
    c = zenders.get(bron)
    if c is None:
        continue
    for doel in doelen:
        n = copy.deepcopy(c)
        n.set("id", doel)
        uit.append(n)

aantal = 0
for p in root.findall("programme"):
    for doel in per_bron.get(p.get("channel"), []):
        n = copy.deepcopy(p)
        n.set("channel", doel)
        uit.append(n)
        aantal += 1

xml = ET.tostring(uit, encoding="utf-8", xml_declaration=True)
with open("epg.xml.gz", "wb") as f:
    with gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as gz:
        gz.write(xml)

ontbreekt = sorted(b for b in per_bron if b not in zenders)
print(f"Zenders gekoppeld: {len(mapping) - sum(len(per_bron[b]) for b in ontbreekt)} van {len(mapping)}")
print(f"Programma's: {aantal}")
if ontbreekt:
    print("Niet gevonden in bron:", ", ".join(ontbreekt))
if aantal == 0:
    sys.exit("Geen programma's gevonden, epg.xml.gz niet bruikbaar")
