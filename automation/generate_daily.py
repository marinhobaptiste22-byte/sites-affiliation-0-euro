#!/usr/bin/env python3
"""Génère exactement 1 article par jour, en rotation sur les 5 sites.

Le projet avance seul jusqu'à création du fichier automation/STOP.
Aucun prix, aucun faux test, aucun lien affilié inventé.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import unicodedata
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STOP_FILE = ROOT / "automation" / "STOP"
SITES = ["coach", "physique-chimie", "maison-bricolage", "tech-ia", "animaux"]

TOPICS = {
    "coach": ["haltères réglables", "bandes de résistance", "rouleau de massage", "corde à sauter", "montre sport", "chaussures d'entraînement", "tapis d'entraînement", "kit mobilité", "programme débutant", "récupération après match", "sac de sport", "gourde isotherme", "ceinture cardio", "pistolet de massage", "banc de musculation pliable"],
    "physique-chimie": ["radioactivité alpha bêta gamma", "demi-vie radioactive", "compteur Geiger", "atome ion isotope", "pH acides et bases", "kit d'expériences chimie", "microscope débutant", "télescope débutant", "énergie puissance kWh", "calculatrice scientifique", "spectre lumineux", "pression atmosphérique", "conductivité électrique", "densité des matériaux", "ondes sonores"],
    "maison-bricolage": ["perceuse-visseuse sans fil", "batterie portable solaire", "wattmètre prise", "boîte à outils", "déshumidificateur", "prise connectée énergie", "lampe de chantier", "rangement garage", "kit réparation vélo", "panneau solaire balcon", "aspirateur d'atelier", "niveau laser", "détecteur de matériaux", "serre-joints", "échelle télescopique"],
    "tech-ia": ["outils IA résumé de cours", "casque antibruit", "clavier mécanique silencieux", "souris ergonomique", "support PC portable", "SSD externe", "webcam visio", "transcription automatique", "chargeur GaN", "lampe de bureau", "micro USB", "hub USB-C", "tablette graphique", "enregistreur vocal", "caméra de bureau"],
    "animaux": ["harnais chien", "fontaine à eau chat", "litière chat", "jouets d'occupation chien", "brosse anti-poils", "cage de transport", "gamelle anti-glouton", "arbre à chat", "coupe-griffes animaux", "traceur GPS chien", "panier orthopédique", "distributeur de croquettes", "shampoing animaux", "barrière de sécurité", "sac de transport chat"],
}
ANGLES = [
    "critères de choix avant d'acheter",
    "erreurs fréquentes à éviter",
    "guide simple pour débuter",
    "ce qu'il faut vérifier avant de choisir",
    "usages réels et limites",
    "comparatif des critères importants",
    "checklist pratique",
    "questions fréquentes et réponses claires",
    "budget, entretien et durée de vie",
    "sécurité et précautions d'usage",
]
AUDIENCES = ["débutants", "petits budgets", "usage quotidien", "familles", "usage intensif", "personnes pressées", "premier achat", "remplacement", "usage occasionnel", "choix durable"]

def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")[:95]

def existing_slugs() -> set[str]:
    slugs = set()
    for path in (ROOT / "sites").glob("*/articles/*.md"):
        slugs.add(path.stem)
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("slug:"):
                slugs.add(line.split(":", 1)[1].strip())
    return slugs

def choose(today: date) -> tuple[str, str, str, str]:
    site = SITES[today.toordinal() % len(SITES)]
    seed = int(hashlib.sha256(today.isoformat().encode()).hexdigest()[:12], 16)
    topics = TOPICS[site]
    # Parcours déterministe large : sujet, angle et public changent chaque cycle.
    cycle = today.toordinal() // len(SITES)
    topic = topics[cycle % len(topics)]
    angle = ANGLES[(cycle // len(topics) + seed) % len(ANGLES)]
    audience = AUDIENCES[(cycle // (len(topics) * len(ANGLES)) + seed // 7) % len(AUDIENCES)]
    return site, topic, angle, audience

def article(site: str, topic: str, angle: str, audience: str, today: date, slug: str) -> str:
    title = f"{topic.capitalize()} : {angle} pour {audience}"
    return f"""---
title: {title}
slug: {slug}
description: Guide pratique sur {topic}, avec critères, limites et erreurs à éviter pour {audience}.
date: {today.isoformat()}
status: pret
source: quotidien
category: Guides
product_query: {topic}
---

## Réponse rapide

Pour {topic}, le bon choix dépend de l'usage réel, du budget et des limites à accepter. Cet article se concentre sur {angle}, sans prix inventé, sans faux test et sans promesse marketing.

## Critères à vérifier

- **Usage principal** : fréquence, contexte et niveau de la personne qui utilise.
- **Caractéristiques vérifiables** : dimensions, compatibilité, entretien et accessoires nécessaires.
- **Coût total** : produit, consommables, remplacement et temps d'entretien.
- **Limites** : cas où le produit ou la méthode ne convient pas.

## Méthode simple

- Définir le besoin en une phrase.
- Comparer seulement les critères qui changent l'usage.
- Vérifier la disponibilité et le prix sur la page du vendeur au moment de l'achat.
- Choisir l'option la plus simple qui couvre le besoin.

## Erreurs à éviter

- Acheter uniquement sur une promesse ou une note moyenne.
- Oublier les accessoires et l'entretien.
- Prendre le modèle le plus cher sans usage correspondant.
- Ignorer les consignes de sécurité du fabricant ou des professionnels compétents.

## FAQ

### Faut-il choisir le modèle le plus cher ?

Non. Il n'est utile que si ses fonctions supplémentaires servent vraiment au quotidien.

### Les prix sont-ils indiqués ici ?

Non, car ils changent. Vérifier le prix et la disponibilité au moment de l'achat.

## Conclusion

Commencer par le besoin, vérifier les critères, puis choisir sans se laisser guider uniquement par le marketing. Si aucune option ne couvre le besoin proprement, mieux vaut attendre que d'acheter au hasard.
"""

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", default=date.today().isoformat())
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if STOP_FILE.exists():
        print("STOP présent : aucun article généré")
        return
    today = date.fromisoformat(args.date)
    site, topic, angle, audience = choose(today)
    base_slug = slugify(f"{topic}-{angle}-{audience}")
    slug = base_slug
    slugs = existing_slugs()
    suffix = 2
    while slug in slugs:
        slug = f"{base_slug}-{suffix}"
        suffix += 1
    path = ROOT / "sites" / site / "articles" / f"{slug}.md"
    print(f"{today.isoformat()} · {site} · {topic} · {angle} · {audience} -> {path.relative_to(ROOT)}")
    if not args.dry_run:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(article(site, topic, angle, audience, today, slug), encoding="utf-8")

if __name__ == "__main__":
    main()
