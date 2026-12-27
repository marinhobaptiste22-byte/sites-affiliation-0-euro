#!/usr/bin/env python3
"""Contrôle automatique avant publication. Échoue si un article est dangereux ou incomplet."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = [
    r"je l'ai testé", r"nous avons testé", r"meilleur produit du monde",
    r"guérit", r"garanti à 100", r"prix imbattable", r"\[À VÉRIFIER\]",
]
errors = []
count = 0
for path in sorted((ROOT / "sites").glob("*/articles/*.md")):
    text = path.read_text(encoding="utf-8")
    if "source: quotidien" not in text:
        continue
    count += 1
    for required in ["title:", "slug:", "description:", "date:", "status: pret", "## Réponse rapide", "## Les erreurs les plus fréquentes", "## Conclusion"]:
        if required not in text:
            errors.append(f"{path}: manque {required}")
    for pattern in FORBIDDEN:
        if re.search(pattern, text, re.I):
            errors.append(f"{path}: formulation interdite {pattern}")
    minimum = 1000
    if len(text.split()) < minimum:
        errors.append(f"{path}: article trop court")
print(f"{count} articles contrôlés")
if errors:
    print("\n".join(errors))
    sys.exit(1)
print("Contrôle qualité OK")
