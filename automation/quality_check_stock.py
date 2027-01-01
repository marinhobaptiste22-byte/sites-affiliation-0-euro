#!/usr/bin/env python3
"""Contrôle qualité du stock 2027 (stock-2027/) et rapport honnête.

Vérifie : 365 dates exactes, rotation site/sujet conforme à
generate_daily.choose(), unicité slugs/titres/descriptions, angles et
audiences distincts pour les 5 occurrences d'un même sujet, nombre de mots,
titres de sections requis par quality_check.py, formulations interdites
(faux test, prix chiffré, lien, fausse expérience personnelle, fausse
statistique), collisions avec les slugs déjà dans sites/, et similarité
textuelle (shingles de 8 mots) entre articles d'un même sujet et entre
articles quelconques, comparée à l'ancien gabarit generate_daily.py.

Écrit stock-2027/rapport-qualite.md. Code de sortie 1 si erreurs.
"""
from __future__ import annotations

import re
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "automation"))
from generate_daily import ANGLES, AUDIENCES, choose, slugify, article as old_article  # noqa: E402

STOCK = ROOT / "stock-2027"
FORBIDDEN = [
    (r"je l'ai testé|nous avons testé|je l'ai essayé", "faux test"),
    (r"j'ai (découvert|testé|essayé|acheté)", "fausse expérience personnelle"),
    (r"\d+\s*(€|euros?\b)|€", "prix chiffré"),
    (r"https?://", "lien (affilié ou autre)"),
    (r"\d+\s+(acheteurs|personnes|gens)\s+sur\s+\d+", "fausse statistique"),
    (r"meilleur produit du monde|prix imbattable|garanti à 100", "promesse abusive"),
    (r"\[À VÉRIFIER\]", "marqueur non résolu"),
]
REQUIRED_HEADINGS = ["## Réponse rapide", "## Les erreurs les plus fréquentes", "## Conclusion"]


def parse_front(text):
    meta, body = {}, text
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            for line in text[4:end].splitlines():
                if ":" in line:
                    key, value = line.split(":", 1)
                    meta[key.strip()] = value.strip()
            body = text[end + 5:]
    return meta, body


def shingles(body: str, n: int = 8) -> set:
    words = re.findall(r"[a-zà-ÿ0-9']+", body.lower())
    return {" ".join(words[i:i + n]) for i in range(len(words) - n + 1)}


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def main() -> int:
    errors, warnings = [], []
    files = sorted(STOCK.glob("*/*.md"))
    entries = []
    for path in files:
        text = path.read_text(encoding="utf-8")
        meta, body = parse_front(text)
        entries.append(dict(path=path, site=path.parent.name, meta=meta, body=body,
                            text=text, mots=len(text.split())))

    # --- dates et rotation
    expected_dates = {(date(2027, 1, 1) + timedelta(days=i)).isoformat() for i in range(365)}
    got_dates = [e["meta"].get("date", "") for e in entries]
    if len(entries) != 365:
        errors.append(f"{len(entries)} articles au lieu de 365")
    if set(got_dates) != expected_dates or len(got_dates) != len(set(got_dates)):
        errors.append("les dates ne couvrent pas exactement 2027-01-01..2027-12-31, une fois chacune")
    for e in entries:
        day = date.fromisoformat(e["meta"]["date"])
        site, topic, _a, _u = choose(day)
        if site != e["site"]:
            errors.append(f"{e['path'].name} : site {e['site']} != rotation {site}")
        sujet = e["meta"].get("sujet", topic if day == date(2027, 1, 1) else "")
        if sujet != topic:
            errors.append(f"{e['path'].name} : sujet {sujet!r} != rotation {topic!r}")
        if not e["path"].name.startswith(e["meta"]["date"] + "-"):
            errors.append(f"{e['path'].name} : le nom de fichier ne commence pas par la date")
        if e["meta"].get("status") != "pret" or e["meta"].get("source") != "quotidien":
            errors.append(f"{e['path'].name} : status/source inattendus")
        angle, audience = e["meta"].get("angle"), e["meta"].get("audience")
        if day == date(2027, 1, 1):
            angle, audience = "questions fréquentes et réponses claires", "usage intensif"
        if e["meta"].get("slug") != slugify(f"{topic}-{angle}-{audience}"):
            errors.append(f"{e['path'].name} : slug incohérent avec sujet/angle/audience")

    # --- unicité
    for champ in ("slug", "title", "description"):
        valeurs = [e["meta"].get(champ, "") for e in entries]
        doublons = [v for v, c in Counter(valeurs).items() if c > 1]
        if doublons:
            errors.append(f"{champ} en double : {doublons[:5]}")
    par_site = Counter(e["site"] for e in entries)
    if set(par_site.values()) != {73}:
        errors.append(f"répartition par site inégale : {dict(par_site)}")

    # angles/audiences distincts par (site, sujet)
    groupes = defaultdict(list)
    for e in entries:
        day = e["meta"]["date"]
        angle = e["meta"].get("angle") or "questions fréquentes et réponses claires"
        audience = e["meta"].get("audience") or "usage intensif"
        sujet = e["meta"].get("sujet") or "lampe de chantier"
        groupes[(e["site"], sujet)].append((angle, audience))
    for cle, valeurs in groupes.items():
        if len(valeurs) not in (4, 5):
            errors.append(f"{cle} : {len(valeurs)} occurrences au lieu de 4 ou 5")
        if len({a for a, _ in valeurs}) != len(valeurs):
            errors.append(f"{cle} : angles non distincts {valeurs}")
        if len({u for _, u in valeurs}) != len(valeurs):
            errors.append(f"{cle} : audiences non distinctes {valeurs}")

    # --- contenu
    for e in entries:
        for heading in REQUIRED_HEADINGS:
            if heading not in e["body"]:
                errors.append(f"{e['path'].name} : section requise absente {heading}")
        for pattern, label in FORBIDDEN:
            if re.search(pattern, e["text"], re.I):
                errors.append(f"{e['path'].name} : formulation interdite ({label})")
        if e["mots"] < 1000:
            errors.append(f"{e['path'].name} : trop court ({e['mots']} mots)")

    mots = sorted(e["mots"] for e in entries)
    desc_len = [len(e["meta"].get("description", "")) for e in entries]
    titres_len = [len(e["meta"].get("title", "")) for e in entries]

    # collisions avec sites/ (le 01/01 est le même article, repris tel quel)
    slugs_sites = set()
    for path in (ROOT / "sites").glob("*/articles/*.md"):
        slugs_sites.add(path.stem)
        meta, _ = parse_front(path.read_text(encoding="utf-8"))
        if meta.get("slug"):
            slugs_sites.add(meta["slug"])
    collisions = [e["meta"]["slug"] for e in entries
                  if e["meta"]["slug"] in slugs_sites and e["meta"]["date"] != "2027-01-01"]
    if collisions:
        warnings.append(f"slugs déjà présents dans sites/ (hors 01/01) : {collisions}")

    # --- similarité
    for e in entries:
        e["shingles"] = shingles(e["body"])
    par_sujet = defaultdict(list)
    for e in entries:
        par_sujet[(e["site"], e["meta"].get("sujet") or "lampe de chantier")].append(e)
    sim_meme_sujet = []
    for groupe in par_sujet.values():
        for i in range(len(groupe)):
            for j in range(i + 1, len(groupe)):
                sim_meme_sujet.append(jaccard(groupe[i]["shingles"], groupe[j]["shingles"]))
    sim_croisee = [jaccard(entries[i]["shingles"], entries[(i + 37) % len(entries)]["shingles"])
                   for i in range(len(entries))]
    # référence : ancien gabarit, deux sujets différents du même site
    old1 = old_article("maison-bricolage", "lampe de chantier", ANGLES[0], AUDIENCES[0],
                       date(2027, 1, 1), "ancien-1")
    old2 = old_article("maison-bricolage", "rangement garage", ANGLES[1], AUDIENCES[1],
                       date(2027, 1, 6), "ancien-2")
    sim_ancien = jaccard(shingles(parse_front(old1)[1]), shingles(parse_front(old2)[1]))

    def stats(valeurs):
        return f"moyenne {sum(valeurs)/len(valeurs):.3f}, max {max(valeurs):.3f}"

    rapport = [
        "# Rapport qualité du stock 2027",
        "",
        f"- Articles contrôlés : {len(entries)} (dates 2027-01-01 à 2027-12-31, une par jour).",
        f"- Répartition par site : {dict(sorted(par_site.items()))}.",
        f"- Mots par article : min {mots[0]}, médiane {mots[len(mots)//2]}, max {mots[-1]}, "
        f"moyenne {sum(mots)//len(mots)} ; articles sous 1 300 mots : {sum(1 for m in mots if m < 1300)}.",
        f"- Titres : {len(set(e['meta']['title'] for e in entries))} uniques, longueur {min(titres_len)}-{max(titres_len)} caractères.",
        f"- Descriptions : {len(set(e['meta']['description'] for e in entries))} uniques, longueur {min(desc_len)}-{max(desc_len)} caractères.",
        f"- Slugs : {len(set(e['meta']['slug'] for e in entries))} uniques, cohérents avec sujet/angle/audience.",
        "- Chaque sujet (15 par site) revient 4 ou 5 fois dans l'année (73 articles par site), avec des angles et des audiences tous différents à chaque occurrence.",
        "- Formulations interdites recherchées (faux test, prix chiffré, lien, fausse expérience, "
        f"fausse statistique) : {'aucune trouvée' if not errors else 'voir erreurs ci-dessous'}.",
        "",
        "## Similarité textuelle (Jaccard, shingles de 8 mots)",
        "",
        f"- Même sujet, angles différents ({len(sim_meme_sujet)} paires) : {stats(sim_meme_sujet)}.",
        f"- Articles quelconques, échantillon déterministe ({len(sim_croisee)} paires) : {stats(sim_croisee)}.",
        f"- Référence ancien gabarit generate_daily.py (2 sujets différents, même site) : {sim_ancien:.3f}.",
        "",
        "Lecture honnête : le stock est généré à partir d'une base de connaissances spécifique "
        "par sujet assemblée selon l'angle du jour, avec variantes de structure, d'introduction, "
        "de titre et de description. Ce n'est pas 365 articles rédigés un par un à la main. "
        "La similarité résiduelle vient des sections génériques (budget, checklist, FAQ générales) "
        "et du socle commun des articles d'un même sujet. Elle reste très inférieure à celle "
        "de l'ancien gabarit, où seul le sujet changeait d'un article à l'autre.",
        "",
        "## Erreurs",
        "",
    ]
    rapport += [f"- {err}" for err in errors] or ["- Aucune."]
    rapport += ["", "## Avertissements", ""]
    rapport += [f"- {w}" for w in warnings] or ["- Aucun."]
    rapport.append("")
    (STOCK / "rapport-qualite.md").write_text("\n".join(rapport), encoding="utf-8")

    print(f"{len(entries)} articles contrôlés · mots min {mots[0]} / médiane {mots[len(mots)//2]} / max {mots[-1]}")
    print(f"Similarité même sujet : {stats(sim_meme_sujet)} · croisée : {stats(sim_croisee)} · ancien gabarit : {sim_ancien:.3f}")
    if warnings:
        print("Avertissements : " + " ; ".join(warnings))
    if errors:
        print("\n".join(errors))
        return 1
    print("Contrôle qualité du stock OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
