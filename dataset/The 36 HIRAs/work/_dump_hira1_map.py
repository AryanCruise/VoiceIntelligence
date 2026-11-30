# -*- coding: utf-8 -*-
import yaml
from pathlib import Path
from collections import Counter

p = Path(__file__).resolve().parent.parent / "output" / "hira_1" / "partA_part1.yaml"
d = yaml.safe_load(p.open(encoding="utf-8"))
km = d["knowledge_map"]
print("assumed_reader:", km["assumed_reader"])
print("max_depth:", km["max_depth"])
print("n_items:", len(km["items"]))
print("n_topic_docs:", len(d["topic_docs"]))
print("n_glossary:", len(d["glossary"]))
print("depths:", dict(Counter(i["depth"] for i in km["items"])))
print("types:", dict(Counter(i["type"] for i in km["items"])))
print("--- items ---")
for i in km["items"]:
    print(f"{i['id']}: {i['term'][:60]} | {i['type']} | {i['depth']} | {i['origin']}")
