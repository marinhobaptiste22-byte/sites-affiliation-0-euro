#!/usr/bin/env python3
"""Générateur statique 0 € pour les sites d'articles affiliation.

Usage:
  python3 build.py            # publie les articles status=pret dont la date est arrivée
  python3 build.py --preview  # inclut aussi les brouillons, pour vision locale
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import urllib.parse
from datetime import date, datetime
from zoneinfo import ZoneInfo
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITES_DIR = ROOT / "sites"
DIST_DIR = ROOT / "dist"


def parse_front_matter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text
    meta: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip()
    return meta, text[end + 5 :].strip()


def inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\[(.+?)\]\((https?://[^)]+)\)", r'<a href="\2" rel="nofollow sponsored noopener">\1</a>', text)
    return text


def markdown_to_html(md: str) -> str:
    lines = md.splitlines()
    out: list[str] = []
    in_list = False
    in_table = False

    def close_list() -> None:
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    def close_table() -> None:
        nonlocal in_table
        if in_table:
            out.append("</tbody></table>")
            in_table = False

    for raw in lines:
        line = raw.strip()
        if not line:
            close_list()
            close_table()
            continue
        if line.startswith("|") and line.endswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if all(set(c) <= {"-", ":", " "} for c in cells):
                continue
            if not in_table:
                close_list()
                out.append("<table><tbody>")
                in_table = True
                out.append("<tr>" + "".join(f"<th>{inline(c)}</th>" for c in cells) + "</tr>")
            else:
                out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in cells) + "</tr>")
            continue
        close_table()
        if line.startswith("### "):
            close_list(); out.append(f"<h3>{inline(line[4:])}</h3>")
        elif line.startswith("## "):
            close_list(); out.append(f"<h2>{inline(line[3:])}</h2>")
        elif line.startswith("# "):
            close_list(); out.append(f"<h1>{inline(line[2:])}</h1>")
        elif line.startswith("- "):
            if not in_list:
                out.append("<ul>"); in_list = True
            out.append(f"<li>{inline(line[2:])}</li>")
        else:
            close_list(); out.append(f"<p>{inline(line)}</p>")
    close_list(); close_table()
    return "\n".join(out)


CSS = """
:root{--accent:ACCENT;--ink:#17202a;--muted:#5b6b7a;--line:#dbe4ec;--bg:#f7fafc}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,sans-serif;color:var(--ink);background:var(--bg);line-height:1.65}
header{background:#fff;border-bottom:1px solid var(--line)}nav,main,footer{max-width:880px;margin:auto;padding:20px}
nav{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}.brand{font-weight:800;color:var(--accent);text-decoration:none}
nav a{color:var(--ink);text-decoration:none;margin-left:14px}.hero{padding:42px 0 18px}.hero h1{font-size:2.3rem;line-height:1.15;margin:.2em 0}
.muted{color:var(--muted)}.card{background:#fff;border:1px solid var(--line);border-radius:14px;padding:20px;margin:16px 0}
.card a{color:var(--accent);font-weight:700}.disclosure{background:#fff7e6;border:1px solid #f0d48a;border-radius:10px;padding:12px 14px}
table{width:100%;border-collapse:collapse;background:#fff}th,td{border:1px solid var(--line);padding:9px;text-align:left;vertical-align:top}
footer{color:var(--muted);font-size:.92rem}footer a{color:var(--muted)}
"""


def page(site: dict, title: str, description: str, body: str, path: str = "/", article: dict | None = None) -> str:
    canonical = site["base_url"] + path
    structured = ""
    if article:
        data = {"@context":"https://schema.org","@type":"Article","headline":article.get("title",""),"description":description,"datePublished":article.get("date",""),"dateModified":article.get("date",""),"mainEntityOfPage":canonical,"author":{"@type":"Organization","name":site["name"]},"publisher":{"@type":"Organization","name":site["name"],"url":site["base_url"]}}
        structured = '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False) + "</script>"
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} | {html.escape(site['name'])}</title>
<meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="{"article" if article else "website"}">
<meta property="og:title" content="{html.escape(title)} | {html.escape(site['name'])}">
<meta property="og:description" content="{html.escape(description)}">
<meta property="og:url" content="{canonical}">
<meta name="twitter:card" content="summary">
{structured}
<meta name="google-adsense-account" content="ca-pub-9466926680829573">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-9466926680829573" crossorigin="anonymous"></script>
<style>{CSS.replace('ACCENT', site['accent'])}</style>
</head>
<body>
<header><nav><a class="brand" href="/">{html.escape(site['name'])}</a><span><a href="/articles/">Articles</a><a href="/a-propos/">À propos</a><a href="/transparence/">Transparence</a></span></nav></header>
<main>{body}</main>
<footer><p>{html.escape(site['disclosure'])}</p><p><a href="/mentions-legales/">Mentions légales</a> · <a href="/confidentialite/">Confidentialité</a> · <a href="/contact/">Contact</a></p></footer>
</body>
</html>
"""


def write_page(out: Path, relative: str, content: str) -> None:
    target = out / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def build_site(site_dir: Path, preview: bool) -> dict:
    site = json.loads((site_dir / "site.json").read_text(encoding="utf-8"))
    out = DIST_DIR / site["slug"]
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    today = datetime.now(ZoneInfo("Europe/Paris")).date().isoformat()
    articles = []
    for path in sorted((site_dir / "articles").glob("*.md")):
        meta, body = parse_front_matter(path.read_text(encoding="utf-8"))
        status = meta.get("status", "brouillon")
        publish_date = meta.get("date", "9999-12-31")
        if not preview and (status != "pret" or meta.get("source") != "quotidien" or publish_date > today):
            continue
        meta["body"] = body
        articles.append(meta)
    articles.sort(key=lambda a: a.get("date", ""), reverse=True)

    cards = []
    for a in articles:
        cards.append(
            f'<article class="card"><p class="muted">{html.escape(a.get("category", ""))} · {html.escape(a.get("date", ""))}</p>'
            f'<h2><a href="/{html.escape(a["slug"])}/">{html.escape(a["title"])}</a></h2>'
            f'<p>{html.escape(a.get("description", ""))}</p></article>'
        )
        affiliate_box = ""
        config_path = ROOT / "automation" / "affiliation.json"
        if config_path.exists() and a.get("product_query"):
            config = json.loads(config_path.read_text(encoding="utf-8"))
            tag = config.get("amazon_partner_tag", "").strip()
            if tag:
                query = urllib.parse.quote_plus(a["product_query"])
                url = f"https://www.amazon.fr/s?k={query}&tag={urllib.parse.quote(tag)}"
                affiliate_box = f'<div class="card"><h2>Voir les options</h2><p><a href="{url}" rel="nofollow sponsored noopener">Comparer les produits liés à ce guide</a></p><p class="muted">Lien affilié : le site peut recevoir une commission, sans coût supplémentaire pour vous.</p></div>'
        related = [x for x in articles if x["slug"] != a["slug"]][:3]
        related_html = ""
        if related:
            related_html = '<section class="card"><h2>À lire aussi sur ' + html.escape(site["name"]) + '</h2><ul>' + "".join(f'<li><a href="/{html.escape(x["slug"])}/">{html.escape(x["title"])}</a></li>' for x in related) + '</ul></section>'
        body = (
            f'<p class="disclosure">{html.escape(site["disclosure"])}</p>'
            f'<h1>{html.escape(a["title"])}</h1><p class="muted">{html.escape(a.get("description", ""))}</p>'
            + markdown_to_html(a["body"]) + affiliate_box + related_html
        )
        write_page(out, f'{a["slug"]}/index.html', page(site, a["title"], a.get("description", ""), body, f'/{a["slug"]}/', a))

    home = (
        f'<section class="hero"><p class="muted">{html.escape(site["audience"])}</p>'
        f'<h1>{html.escape(site["name"])}</h1><p>{html.escape(site["tagline"])}</p></section>'
        + ("".join(cards) if cards else '<div class="card">Premiers articles en préparation.</div>')
    )
    write_page(out, "index.html", page(site, site["tagline"], site["tagline"], home, "/"))
    index_body = "<h1>Tous les articles</h1>" + ("".join(cards) if cards else '<div class="card">Premiers articles en préparation.</div>')
    write_page(out, "articles/index.html", page(site, "Articles", site["tagline"], index_body, "/articles/"))
    (out / "ads.txt").write_text("google.com, pub-9466926680829573, DIRECT, f08c47fec0942fa0\n", encoding="utf-8")

    static_pages = {
        "a-propos": ("À propos", f"{site['name']} aide {site['audience'].lower()} à choisir avec des critères concrets, des limites explicites et des guides pratiques. {site['tagline']}\n\nChaque guide part de l'usage réel, puis passe en revue les critères qui changent vraiment le choix, les erreurs fréquentes, l'entretien et le coût total sur la durée. Les prix ne sont pas affichés dans les articles, parce qu'ils changent vite selon les vendeurs et les promotions : un tarif figé serait faux dès le lendemain. Aucun produit n'est présenté comme testé s'il ne l'a pas été.\n\nL'objectif est simple : vous aider à acheter moins souvent, mais mieux, en sachant quelles questions poser avant de commander et quels signaux d'alerte repérer sur une fiche produit."),
        "transparence": ("Transparence affiliation", site["disclosure"] + "\n\nCette mention est affichée en haut de chaque article et en bas de chaque page. Les recommandations doivent rester utiles même sans lien affilié : les critères, les limites et les erreurs à éviter sont les mêmes, qu'un lien soit présent ou non.\n\nAucun produit n'est présenté comme testé s'il ne l'a pas été, aucun prix n'est inventé, et aucune caractéristique n'est affirmée sans source vérifiable. Si un programme d'affiliation est ajouté un jour, les liens concernés seront signalés comme tels."),
        "mentions-legales": ("Mentions légales", "Éditeur : à compléter (nom, statut, adresse de contact). Hébergeur : Cloudflare Pages. Directeur de la publication : à compléter.\n\nLes contenus sont des guides d'information générale. Ils ne remplacent pas l'avis d'un professionnel compétent pour les sujets de santé, de sécurité, d'électricité ou réglementés. Vérifiez toujours les consignes du fabricant et les normes applicables avant un achat ou une utilisation."),
        "confidentialite": ("Confidentialité", "Ce site statique ne propose pas de formulaire et ne collecte pas directement de données personnelles.\n\nDes services tiers peuvent déposer des cookies ou traiter des données techniques : Google AdSense pour la publicité, et les sites marchands affiliés lorsque vous cliquez sur un lien affilié. Vous pouvez gérer ou refuser les cookies dans les réglages de votre navigateur et consulter les politiques de confidentialité de ces services pour le détail des données traitées."),
        "contact": ("Contact", "Adresse de contact à compléter.\n\nPour signaler une correction sur un article, indiquez le titre de l'article et le passage concerné : les erreurs factuelles sont corrigées et la date de mise à jour de l'article est alors actualisée."),
    }
    for slug, (title, text) in static_pages.items():
        paragraphs = "".join(f"<p>{html.escape(p)}</p>" for p in text.split("\n\n"))
        write_page(out, f"{slug}/index.html", page(site, title, text[:155], f"<h1>{title}</h1>{paragraphs}", f"/{slug}/"))

    urls = ["/", "/articles/"] + [f'/{a["slug"]}/' for a in articles] + [f"/{s}/" for s in static_pages]
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    dates = {f'/{a["slug"]}/': a.get("date","") for a in articles}
    sitemap += "".join(f"<url><loc>{site['base_url']}{u}</loc>" + (f"<lastmod>{dates[u]}</lastmod>" if dates.get(u) else "") + "</url>\n" for u in urls) + "</urlset>\n"
    (out / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site['base_url']}/sitemap.xml\n", encoding="utf-8")
    return {"site": site["slug"], "articles": len(articles), "output": str(out)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true", help="inclure les brouillons pour vision locale")
    args = parser.parse_args()
    results = [build_site(p, args.preview) for p in sorted(SITES_DIR.iterdir()) if p.is_dir()]
    for r in results:
        print(f"{r['site']}: {r['articles']} article(s) -> {r['output']}")


if __name__ == "__main__":
    main()
