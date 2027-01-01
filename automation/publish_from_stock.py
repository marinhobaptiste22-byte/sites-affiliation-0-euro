#!/usr/bin/env python3
"""Publie l'article du jour depuis le stock stock-2027/ vers sites/.

Mécanisme de publication quotidienne gratuite (remplace la génération par
gabarit de generate_daily.py pour les dates couvertes par le stock) :
- exactement 1 article par exécution, celui daté du jour (Europe/Paris) ;
- l'article daté du jour a priorité (dates alignées) ; les articles en
  retard éventuels (runs manqués) sont signalés en avertissement, jamais
  publiés en rafale, et ne sont rattrapés automatiquement, un par jour,
  que les jours sans article daté du jour (fin de stock ou trou) ;
- ne publie jamais un article daté dans le futur ;
- n'écrase jamais un fichier existant dans sites/ : si le slug existe déjà
  avec un contenu différent, échec explicite (collision à trancher à la
  main, par exemple si l'ancien générateur a déjà créé ce slug côté GitHub) ;
- respecte automation/STOP comme generate_daily.py ;
- code de sortie 3 si aucun article du stock n'est dû (le workflow peut
  alors retomber sur generate_daily.py), 1 en cas d'erreur, 0 sinon.

Le build (build.py) filtre en plus par date : même copié d'avance dans
sites/, un article futur ne serait pas publié avant sa date. Le stock reste
néanmoins hors de sites/ pour garder le dépôt de publication propre.

Usage : python3 automation/publish_from_stock.py [--date AAAA-MM-JJ] [--dry-run]
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
STOCK = ROOT / "stock-2027"
SITES_DIR = ROOT / "sites"
STOP_FILE = ROOT / "automation" / "STOP"


def parse_front(text: str) -> dict:
    meta = {}
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            for line in text[4:end].splitlines():
                if ":" in line:
                    key, value = line.split(":", 1)
                    meta[key.strip()] = value.strip()
    return meta


def stock_entries():
    entries = []
    for path in sorted(STOCK.glob("*/*.md")):
        meta = parse_front(path.read_text(encoding="utf-8"))
        entries.append((path, meta))
    return entries


def published_slugs(site: str) -> dict:
    """slug -> chemin, pour les articles déjà dans sites/<site>/articles/."""
    found = {}
    articles_dir = SITES_DIR / site / "articles"
    if articles_dir.exists():
        for path in articles_dir.glob("*.md"):
            meta = parse_front(path.read_text(encoding="utf-8"))
            found[path.stem] = path
            if meta.get("slug"):
                found.setdefault(meta["slug"], path)
    return found


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=None, help="date de publication (défaut : aujourd'hui, Europe/Paris)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if STOP_FILE.exists():
        print("STOP présent : aucun article publié")
        return 0

    target = date.fromisoformat(args.date) if args.date else datetime.now(ZoneInfo("Europe/Paris")).date()
    entries = stock_entries()
    if not entries:
        print(f"Aucun stock trouvé dans {STOCK.relative_to(ROOT)}/")
        return 3

    due_today, overdue = [], []
    for path, meta in entries:
        raw_date = meta.get("date", "")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw_date):
            print(f"ERREUR : date illisible dans {path.relative_to(ROOT)} : {raw_date!r}")
            return 1
        article_date = date.fromisoformat(raw_date)
        if meta.get("status") != "pret" or meta.get("source") != "quotidien":
            print(f"ERREUR : status/source inattendus dans {path.relative_to(ROOT)}")
            return 1
        if article_date == target:
            due_today.append((path, meta))
        elif article_date < target:
            site = path.parent.name
            if meta.get("slug") not in published_slugs(site):
                overdue.append((article_date, path, meta))

    overdue.sort()
    if len(due_today) > 1:
        print(f"ERREUR : {len(due_today)} articles du stock datés du {target} (rotation cassée) :")
        for path, _ in due_today:
            print(f"  - {path.relative_to(ROOT)}")
        return 1

    if due_today:
        path, meta = due_today[0]
        raison = "article du jour"
        if overdue:
            print(f"AVERTISSEMENT : {len(overdue)} article(s) du stock en retard non publié(s) "
                  f"(plus ancien : {overdue[0][1].relative_to(ROOT)}). "
                  "Ils ne seront pas publiés en rafale ; décision manuelle ou rattrapage en fin de stock.")
    elif overdue:
        _d, path, meta = overdue[0]
        raison = f"rattrapage d'un run manqué (article du {meta['date']}, un seul publié)"
    else:
        print(f"Aucun article du stock dû le {target} (stock épuisé ou pas encore commencé).")
        return 3

    site = path.parent.name
    slug = meta.get("slug", "")
    if not slug:
        print(f"ERREUR : slug absent dans {path.relative_to(ROOT)}")
        return 1
    dest = SITES_DIR / site / "articles" / f"{slug}.md"
    existing = published_slugs(site).get(slug)
    if existing is not None:
        if existing.read_text(encoding="utf-8") == path.read_text(encoding="utf-8"):
            print(f"Déjà publié, rien à faire : {existing.relative_to(ROOT)}")
            return 0
        print(f"ERREUR : collision de slug « {slug} » : {existing.relative_to(ROOT)} existe déjà "
              f"avec un contenu différent du stock ({path.relative_to(ROOT)}). Aucun écrasement.")
        return 1

    print(f"{target} · {raison} · {site} · {slug} -> {dest.relative_to(ROOT)}")
    if args.dry_run:
        print("(dry-run : aucun fichier copié)")
        return 0
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(path, dest)
    print("Article copié dans sites/ ; build.py le publiera (date arrivée).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
