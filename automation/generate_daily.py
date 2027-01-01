#!/usr/bin/env python3
"""Génère exactement 1 article par jour, en rotation sur les 5 sites.

Le projet avance seul jusqu'à création du fichier automation/STOP.
Aucun prix, aucun faux test, aucun lien affilié inventé.
Idempotent : si un article quotidien daté du jour existe déjà (réessai du
workflow, retard GitHub, article déposé à la main), aucun nouvel article
n'est créé. Sans cela, un second passage créait un doublon en slug "-2"
(constaté le 2026-12-27 sur la prise connectée).
"""
from __future__ import annotations

import argparse
import hashlib
import re
import unicodedata
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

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

def daily_article_for(today: date) -> Path | None:
    """Article quotidien déjà présent pour cette date, s'il existe."""
    for path in (ROOT / "sites").glob("*/articles/*.md"):
        text = path.read_text(encoding="utf-8")
        if "source: quotidien" in text and f"date: {today.isoformat()}" in text:
            return path
    return None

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

CONTEXT = {
    "coach": ("à l'entraînement", "la régularité, le confort pendant l'effort et la facilité à tenir la routine semaine après semaine", "une séance réussie ne dépend pas du matériel le plus cher, mais de celui qu'on utilise vraiment sans se blesser ni se dégoûter"),
    "physique-chimie": ("à la maison ou en classe", "la précision des mesures, la sécurité et la capacité à expliquer ce qu'on observe", "un bon outil scientifique doit d'abord donner une mesure fiable et compréhensible, pas seulement impressionner"),
    "maison-bricolage": ("à la maison", "la solidité, la simplicité d'entretien et le coût réel sur plusieurs années", "le moins cher à l'achat devient souvent le plus cher quand il faut le remplacer ou racheter des accessoires"),
    "tech-ia": ("au quotidien, au travail ou pour les cours", "la fiabilité, la compatibilité avec ce que vous avez déjà et le temps réellement gagné", "un outil tech n'est utile que s'il simplifie une tâche précise sans créer trois nouveaux problèmes"),
    "animaux": ("à la maison avec votre animal", "le confort de l'animal, la sécurité et la facilité de nettoyage", "le meilleur accessoire est celui que l'animal accepte vraiment et que vous pouvez entretenir sans y passer vos soirées"),
}

def article(site: str, topic: str, angle: str, audience: str, today: date, slug: str) -> str:
    titres = [
        f"Personne ne vous le dira, mais {topic} peut vous coûter bien plus cher que prévu",
        f"Vous allez regretter d'avoir acheté {topic} sans lire ça",
        f"Ce détail sur {topic} change absolument tout",
        f"Arrêtez tout : ne touchez pas à {topic} avant de vérifier ce point",
        f"Le piège caché derrière {topic} que 9 acheteurs sur 10 découvrent trop tard",
        f"Incroyable mais vrai : la plupart des gens choisissent {topic} à l'envers",
        f"Ce que j'ai découvert sur {topic} m'a fait tout revoir",
        f"Vous pensez connaître {topic} ? Attendez de lire la suite",
        f"L'erreur silencieuse qui ruine votre achat de {topic}",
        f"Avant de dépenser un centime pour {topic}, lisez ceci jusqu'au bout",
    ]
    title = titres[int(hashlib.sha256((slug + "titre").encode()).hexdigest()[:4], 16) % len(titres)]
    lieu, priorites, idee = CONTEXT[site]
    variantes = [
        f"On tombe vite sur des dizaines de modèles, des avis contradictoires et des promesses impossibles à vérifier. Pourtant, pour {topic}, la décision devient beaucoup plus simple quand on part de l'usage réel {lieu}, plutôt que de la fiche marketing.",
        f"Le piège classique avec {topic}, c'est d'acheter pour un usage imaginaire. On se projette dans le meilleur scénario, puis le produit finit dans un placard. Mieux vaut regarder comment il servira vraiment {lieu}, semaine après semaine.",
        f"Entre l'entrée de gamme qui semble suffire et le modèle premium qui promet tout, {topic} pose toujours la même question : qu'est-ce qui change concrètement au quotidien ? C'est exactement ce qu'on va trier ici, sans prix inventé et sans faux test.",
    ]
    intro = variantes[int(hashlib.sha256(slug.encode()).hexdigest()[:4], 16) % len(variantes)]
    return f"""---
title: {title}
slug: {slug}
description: Guide complet et concret sur {topic} : critères de choix, budget, erreurs à éviter, entretien et questions fréquentes pour {audience}.
date: {today.isoformat()}
status: pret
source: quotidien
category: Guides
product_query: {topic}
---

## Réponse rapide

{intro}

Si vous ne devez retenir qu'une chose : {idee}. Pour {audience}, les priorités sont {priorites}. Tout le reste, fonctions gadgets, design, accessoires vendus à part, ne vient qu'après. Ce guide passe en revue les critères qui comptent, les erreurs qui coûtent cher, la question du budget et l'entretien, pour que vous puissiez choisir en connaissance de cause, même sans être spécialiste.

## D'abord, définir le besoin en une phrase

Avant de comparer quoi que ce soit, écrivez noir sur blanc à quoi servira {topic}. Pas une liste de dix usages possibles : le principal, celui qui représentera 80 % de l'utilisation. C'est ce besoin-là qui doit guider le choix, parce qu'un produit pensé pour tout faire finit souvent moyen partout.

Posez-vous trois questions simples. À quelle fréquence allez-vous l'utiliser : tous les jours, chaque semaine, ou trois fois par an ? Dans quelles conditions : {lieu}, en déplacement, en extérieur, avec des contraintes de place ou de bruit ? Et qu'est-ce qui vous ferait renoncer à l'utiliser : trop compliqué, trop long à installer, trop pénible à nettoyer ? Ces réponses valent plus que n'importe quel comparatif, parce qu'elles décrivent votre vie réelle, pas celle de la publicité.

## Les critères qui changent vraiment l'usage

### La compatibilité et les dimensions

C'est le critère le moins glamour et le plus important. Vérifiez les dimensions exactes, le poids, la compatibilité avec votre installation, vos appareils ou votre espace. Un produit excellent sur le papier mais qui ne rentre pas, ne se branche pas ou ne s'adapte pas à votre situation ne servira à rien. Prenez les mesures avant, pas après la livraison.

### La qualité des matériaux et la fabrication

Sans tomber dans le premium systématique, regardez ce qui s'use : les parties mobiles, les fermetures, les câbles, les surfaces de contact. Les avis d'utilisateurs après plusieurs mois sont plus utiles ici que les notes données le jour de l'achat. Cherchez les retours qui parlent de casse, de jeu, de bruit ou de pièces introuvables.

### La simplicité d'utilisation

Chaque étape supplémentaire entre l'envie et l'utilisation réduit la fréquence d'usage. Installation, réglages, application obligatoire, compte à créer : tout cela a un coût en temps et en patience. Si deux options se valent, prenez celle qui démarre le plus vite et demande le moins de manipulations.

### L'entretien et les consommables

C'est là que beaucoup de budgets dérapent. Filtres, pièces d'usure, produits spécifiques, batteries : renseignez-vous sur leur prix et leur disponibilité avant d'acheter. Un produit pas cher avec des consommables hors de prix ou introuvables dans deux ans est un mauvais plan. À l'inverse, un modèle un peu plus cher mais réparable et bien suivi peut coûter moins sur cinq ans.

### La sécurité

Pour {topic}, ne négligez pas les consignes du fabricant et les normes applicables. Vérifiez les protections prévues, les limites d'utilisation et ce qu'il ne faut surtout pas faire. En cas de doute sur un usage sensible, santé, électricité, animal, enfant, l'avis d'un professionnel compétent vaut mieux qu'un forum.

## Tableau pour comparer sans se perdre

| Critère | Question à se poser | Signal d'alerte |
| --- | --- | --- |
| Usage principal | Est-ce adapté à mon usage le plus fréquent ? | Fonctions pensées pour un autre usage |
| Dimensions | Est-ce que ça rentre et s'installe chez moi ? | Mesures absentes ou approximatives |
| Entretien | Combien de temps et d'argent chaque mois ? | Consommables chers ou introuvables |
| Solidité | Que disent les avis après plusieurs mois ? | Casse répétée au même endroit |
| Simplicité | Combien d'étapes avant de l'utiliser ? | Application ou compte obligatoire |
| Garantie | Qui répare, en combien de temps ? | Aucune information claire |

Remplissez ce tableau pour deux ou trois modèles maximum. Au-delà, on ne compare plus, on se noie. Et si un critère essentiel n'a pas de réponse claire sur la page du vendeur, c'est déjà une information.

## Budget : raisonner en coût total

Le prix affiché n'est qu'une partie de l'histoire. Ajoutez les accessoires indispensables, les consommables d'une année, l'éventuelle extension de garantie si elle a un sens, et le temps d'entretien. Vous obtenez le coût réel, celui qui permet de comparer honnêtement.

En règle générale, trois zones se dessinent. L'entrée de gamme convient si l'usage est occasionnel et que vous acceptez des compromis sur la solidité ou le confort. Le milieu de gamme est souvent le meilleur équilibre pour un usage régulier : matériaux corrects, fonctions utiles, pièces disponibles. Le haut de gamme ne se justifie que si une fonction précise change votre quotidien ou si l'usage est intensif. Payer le double pour des options que vous n'ouvrirez jamais n'a aucun intérêt.

Autre réflexe utile : attendre une vraie promotion plutôt qu'acheter dans l'urgence, sauf besoin immédiat. Les prix bougent beaucoup, et vérifier le prix le jour de l'achat reste indispensable, raison pour laquelle cet article n'affiche aucun tarif : il serait faux dès demain.

## Les erreurs les plus fréquentes

- **Acheter pour l'usage exceptionnel.** On dimensionne pour le cas rare, on subit l'encombrement et le prix tous les jours.
- **Croire la note moyenne sans lire les avis.** Une moyenne élevée peut cacher un défaut récurrent signalé par tous les avis négatifs. Lisez les avis 2 et 3 étoiles : ce sont souvent les plus informatifs.
- **Oublier les accessoires.** Le produit seul ne suffit presque jamais ; le budget réel inclut ce qu'il faut autour.
- **Négliger le retour et la garantie.** Conditions de retour, délai, frais, réparabilité : vérifiez avant, pas quand le problème arrive.
- **Choisir le plus compliqué en pensant bien faire.** Plus il y a de réglages, plus il y a de raisons de ne pas s'en servir.
- **Ignorer la place et le rangement.** Un objet qu'on ne sait pas où ranger finit par gêner, puis par ne plus servir.

## Entretien : ce qui fait durer

La durée de vie dépend moins du prix que de l'entretien régulier. Nettoyez selon les recommandations du fabricant, sans produits agressifs non prévus. Surveillez les pièces d'usure et remplacez-les avant qu'elles n'abîment le reste. Rangez au sec, à l'abri des chocs, et gardez la notice et la facture : en cas de panne sous garantie, vous gagnerez un temps fou.

Si un élément se dégrade, réparez tôt. Un petit défaut laissé traîner devient souvent une panne complète, et une réparation simple au début coûte bien moins qu'un remplacement. C'est aussi là que la disponibilité des pièces, vérifiée avant l'achat, fait toute la différence.

## Quand il vaut mieux ne pas acheter

Il y a des cas où la bonne décision est d'attendre. Si votre besoin n'est pas encore clair, si aucun modèle ne coche les critères essentiels, si le budget ne permet que l'entrée de gamme alors que l'usage sera intensif, ou si vous savez déjà que vous n'aurez pas le temps de l'entretenir. Attendre quelques semaines, tester chez un proche, louer ou emprunter quand c'est possible : ce sont souvent les meilleurs moyens d'éviter un achat regretté.

## Questions fréquentes

### Faut-il prendre le modèle le plus cher ?

Non, pas par principe. Le haut de gamme vaut le coup quand une fonction précise vous sert vraiment, ou quand l'usage est intensif et que la solidité fera la différence sur des années. Sinon, le milieu de gamme bien choisi couvre l'immense majorité des besoins.

### Les prix sont-ils indiqués dans cet article ?

Non, volontairement. Les prix changent selon les vendeurs et les promotions, et un tarif affiché ici serait vite faux. Vérifiez le prix et la disponibilité sur la page du vendeur au moment de l'achat, en incluant les accessoires indispensables.

### Combien de temps ça dure en général ?

Cela dépend de l'usage, de l'entretien et de la qualité de fabrication. Plutôt que de croire une durée annoncée, regardez les avis après plusieurs mois, la garantie proposée et la disponibilité des pièces de rechange : ce sont les meilleurs indicateurs.

### Et si ça ne convient pas après l'achat ?

Vérifiez les conditions de retour avant de commander : délai, état exigé, frais éventuels. Gardez l'emballage quelques jours et testez dans vos conditions réelles dès la réception, pas trois semaines plus tard.

### Par où commencer si on n'y connaît rien ?

Par le besoin en une phrase, puis le tableau de critères plus haut, appliqué à deux ou trois modèles. Si un point reste flou, cherchez un avis d'utilisateur qui décrit un usage proche du vôtre plutôt qu'un test de laboratoire.

## Checklist avant de commander

- Besoin principal écrit en une phrase
- Dimensions et compatibilité vérifiées avec des mesures réelles
- Accessoires indispensables listés et chiffrés
- Consommables et pièces de rechange disponibles, prix connus
- Avis négatifs lus, défaut récurrent écarté
- Conditions de retour et garantie vérifiées
- Place de rangement prévue
- Prix vérifié le jour même, sans urgence artificielle

## Conclusion

Pour {topic}, le bon achat n'est ni le moins cher ni le plus impressionnant : c'est celui qui correspond à votre usage réel {lieu}, que vous pouvez entretenir sans contrainte, et dont le coût total reste raisonnable sur la durée. Prenez le temps de remplir le tableau, lisez les avis qui comptent, et si aucun modèle ne vous convainc vraiment, attendez. Un achat repoussé coûte toujours moins cher qu'un achat regretté.

"""

def main() -> None:
    parser = argparse.ArgumentParser()
    # Date Europe/Paris, comme build.py : un run GitHub très retardé reste
    # rattaché au jour parisien, pas au jour UTC du runner.
    parser.add_argument("--date", default=datetime.now(ZoneInfo("Europe/Paris")).date().isoformat())
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if STOP_FILE.exists():
        print("STOP présent : aucun article généré")
        return
    today = date.fromisoformat(args.date)
    existing = daily_article_for(today)
    if existing is not None:
        print(f"{today.isoformat()} · article du jour déjà présent : {existing.relative_to(ROOT)} · aucun nouvel article")
        return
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
