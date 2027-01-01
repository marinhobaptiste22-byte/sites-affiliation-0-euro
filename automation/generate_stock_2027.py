#!/usr/bin/env python3
"""Génère le stock d'articles 2027 (365 dates, rotation 5 sites) dans stock-2027/.

Principe :
- Rotation site + sujet identique à generate_daily.choose() (continuité avec
  l'existant : 01/01 maison/lampe de chantier, 02/01 tech/webcam, etc.).
- Angle et audience assignés de façon systématique (pas le hash de
  generate_daily, qui produirait 8 slugs en double et 56 doublons
  sujet+angle sur l'année) : pour un même sujet, les 4 ou 5 occurrences de
  l'année ont des angles et des audiences tous différents.
- Contenu : base de connaissances spécifique par sujet
  (automation/connaissances/, 75 sujets) assemblée selon l'angle du jour,
  avec variantes d'intro, d'ordre de sections, de titres et de descriptions
  choisies de façon déterministe (hash du slug).
- Aucun prix, aucun faux test, aucun lien affilié inventé, aucun titre
  suggérant une expérience personnelle.
- Le stock vit hors de sites/ : build.py ne lit que sites/*/articles, et
  filtre en plus par date (status pret + source quotidien + date arrivée).
  La publication quotidienne se fait par automation/publish_from_stock.py.
- L'article du 2027-01-01 déjà rédigé à la main est repris tel quel.

Usage : python3 automation/generate_stock_2027.py [--force]
Sans --force, refuse d'écraser un stock existant non vide.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "automation"))

from generate_daily import ANGLES, AUDIENCES, SITES, TOPICS, choose, slugify  # noqa: E402
from connaissances import animaux, coach, maison, physique_chimie, tech_ia  # noqa: E402

DATA = {
    "coach": coach.DATA,
    "physique-chimie": physique_chimie.DATA,
    "maison-bricolage": maison.DATA,
    "tech-ia": tech_ia.DATA,
    "animaux": animaux.DATA,
}
STOCK = ROOT / "stock-2027"
EXISTING_0101 = ROOT / "sites/maison-bricolage/articles/lampe-de-chantier-questions-frequentes-et-reponses-claires-usage-intensif.md"
SITE_OFFSET = {"coach": 0, "physique-chimie": 2, "maison-bricolage": 4, "tech-ia": 6, "animaux": 8}
CATEGORY = {
    "coach": "Entraînement",
    "physique-chimie": "Sciences",
    "maison-bricolage": "Maison et bricolage",
    "tech-ia": "Tech et IA",
    "animaux": "Animaux",
}
CONTEXT = {
    "coach": ("à l'entraînement", "la régularité, le confort pendant l'effort et la facilité à tenir la routine semaine après semaine"),
    "physique-chimie": ("à la maison ou en classe", "la précision des notions, la sécurité et la capacité à expliquer ce qu'on observe"),
    "maison-bricolage": ("à la maison", "la solidité, la simplicité d'entretien et le coût réel sur plusieurs années"),
    "tech-ia": ("au quotidien, au travail ou pour les cours", "la fiabilité, la compatibilité avec ce que vous avez déjà et le temps réellement gagné"),
    "animaux": ("à la maison avec votre animal", "le confort de l'animal, la sécurité et la facilité de nettoyage"),
}

# Phrases d'audience selon que le sujet est un produit ou une notion.
AUD_PHRASE_PRODUIT = {
    "débutants": "quand on débute",
    "petits budgets": "avec un budget serré",
    "usage quotidien": "pour un usage quotidien",
    "familles": "pour un usage en famille",
    "usage intensif": "en usage intensif",
    "personnes pressées": "quand on est pressé",
    "premier achat": "pour un premier achat",
    "remplacement": "quand il faut remplacer l'ancien",
    "usage occasionnel": "pour un usage occasionnel",
    "choix durable": "pour un choix qui dure",
}
AUD_PHRASE_NOTION = {
    "débutants": "quand on découvre le sujet",
    "petits budgets": "sans matériel coûteux",
    "usage quotidien": "dans la vie de tous les jours",
    "familles": "à expliquer en famille",
    "usage intensif": "pour aller au fond du sujet",
    "personnes pressées": "quand on veut l'essentiel vite",
    "premier achat": "avant d'aller plus loin",
    "remplacement": "pour mettre à jour ce qu'on croyait savoir",
    "usage occasionnel": "pour un besoin ponctuel",
    "choix durable": "pour retenir durablement",
}

# Libellé d'angle adapté aux notions (les angles « achat » ne s'y appliquent pas).
ANGLE_NOTION = {
    0: "les points clés à comprendre",
    1: "les erreurs fréquentes à éviter",
    2: "un guide simple pour débuter",
    3: "ce qu'il faut vérifier pour bien comprendre",
    4: "les usages réels et les limites",
    5: "le comparatif des notions importantes",
    6: "une checklist pratique",
    7: "les questions fréquentes et leurs réponses",
    8: "ce que ça demande vraiment, et comment le retenir",
    9: "la sécurité et les précautions à connaître",
}


def pick(pool, seed: str):
    return pool[int(hashlib.sha256(seed.encode()).hexdigest()[:8], 16) % len(pool)]


def pick_rot(pool, seed: str, occurrence: int, step: int = 1):
    """Variante garantie différente d'une occurrence à l'autre d'un même sujet."""
    base = int(hashlib.sha256(seed.encode()).hexdigest()[:8], 16) % len(pool)
    return pool[(base + occurrence * step) % len(pool)]


def cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def low(text: str) -> str:
    return text[:1].lower() + text[1:]


# ---------------------------------------------------------------- planning
def plan_year():
    """Retourne la liste des 365 entrées du stock 2027."""
    entries = []
    topic_count = Counter()          # (site, sujet) -> occurrences déjà placées
    used_angles = defaultdict(set)   # (site, sujet) -> indices d'angle utilisés
    used_audiences = defaultdict(set)
    # Article du 01/01 déjà rédigé : angle et audience imposés.
    used_angles[("maison-bricolage", "lampe de chantier")].add(ANGLES.index("questions fréquentes et réponses claires"))
    used_audiences[("maison-bricolage", "lampe de chantier")].add(AUDIENCES.index("usage intensif"))

    day = date(2027, 1, 1)
    for _ in range(365):
        site, topic, _angle_hash, _aud_hash = choose(day)
        t = TOPICS[site].index(topic)
        k = topic_count[(site, topic)]
        topic_count[(site, topic)] += 1
        if day == date(2027, 1, 1):
            angle_idx = ANGLES.index("questions fréquentes et réponses claires")
            aud_idx = AUDIENCES.index("usage intensif")
            entries.append(dict(date=day, site=site, topic=topic, angle_idx=angle_idx,
                                aud_idx=aud_idx, occurrence=k, existant=True))
            day += timedelta(days=1)
            continue
        off = SITE_OFFSET[site]
        angle_idx = (t + 7 * k + off) % len(ANGLES)
        while angle_idx in used_angles[(site, topic)]:
            angle_idx = (angle_idx + 1) % len(ANGLES)
        used_angles[(site, topic)].add(angle_idx)
        aud_idx = (3 * t + 7 * k + off) % len(AUDIENCES)
        while aud_idx in used_audiences[(site, topic)]:
            aud_idx = (aud_idx + 1) % len(AUDIENCES)
        used_audiences[(site, topic)].add(aud_idx)
        entries.append(dict(date=day, site=site, topic=topic, angle_idx=angle_idx,
                            aud_idx=aud_idx, occurrence=k, existant=False))
        day += timedelta(days=1)
    return entries


# ---------------------------------------------------------------- titres
def make_title(e, data, facet):
    topic, Topic = e["topic"], cap(e["topic"])
    aud = (AUD_PHRASE_PRODUIT if data["produit"] else AUD_PHRASE_NOTION)[AUDIENCES[e["aud_idx"]]]
    n_crit = len(data["criteres"])
    n_err = 3
    f = low(facet)
    if data["produit"]:
        patterns = {
            0: [f"{Topic} : les {n_crit} critères qui comptent vraiment {aud}",
                f"Avant d'acheter {topic} : ce qu'il faut regarder en premier {aud}",
                f"{Topic} {aud} : le critère que presque tout le monde oublie",
                f"Choisir {topic} sans se tromper : par où commencer {aud}"],
            1: [f"{Topic} : les {n_err} erreurs qui coûtent le plus cher {aud}",
                f"L'erreur silencieuse qui ruine votre choix de {topic}",
                f"{Topic} : ce que les acheteurs regrettent le plus souvent {aud}",
                f"Évitez ces {n_err} pièges avant de choisir {topic}"],
            2: [f"{Topic} pour débuter : le guide simple, sans jargon {aud}",
                f"Débuter avec {topic} : l'essentiel à savoir avant de se lancer",
                f"{Topic} expliqué simplement : par où commencer {aud}",
                f"Premier pas avec {topic} : ce qui compte, ce qui peut attendre"],
            3: [f"{Topic} : la vérification à faire avant de commander {aud}",
                f"Avant de choisir {topic}, vérifiez ce point précis : {f}",
                f"{Topic} : ce que la fiche produit ne vous dit pas {aud}",
                f"Choisir {topic} : les questions à poser avant de payer"],
            4: [f"{Topic} au quotidien : ce que ça change vraiment {aud}",
                f"{Topic} : usages réels, limites honnêtes {aud}",
                f"À quoi sert vraiment {topic} {aud} ? Réponse sans promesses",
                f"{Topic} : ce qu'on peut en attendre, et ce qu'il ne faut pas espérer"],
            5: [f"{Topic} : comparer les critères qui font la différence {aud}",
                f"{Topic} : le comparatif des points qui comptent, pas des gadgets",
                f"{Topic} : mettre les options côte à côte, la méthode {aud}",
                f"{Topic} : quels critères départagent vraiment les modèles {aud}"],
            6: [f"{Topic} : la checklist complète avant de décider {aud}",
                f"{Topic} en {n_crit} points de contrôle {aud}",
                f"Avant {topic} : cochez ces cases, dans cet ordre",
                f"La liste de vérification {topic} à garder sous la main {aud}"],
            7: [f"{Topic} : les questions que tout le monde se pose {aud}",
                f"{Topic} : réponses claires aux doutes les plus fréquents",
                f"Tout ce que vous n'osez pas demander sur {topic} {aud}",
                f"{Topic} : 4 questions, 4 réponses sans détour {aud}"],
            8: [f"{Topic} : le vrai coût sur la durée, entretien compris {aud}",
                f"{Topic} qui dure : budget, entretien et durée de vie {aud}",
                f"Combien coûte vraiment {topic} sur plusieurs années {aud} ?",
                f"{Topic} : payer juste, entretenir simple, garder longtemps"],
            9: [f"{Topic} en sécurité : les précautions à ne pas sauter {aud}",
                f"{Topic} : ce qu'il ne faut surtout pas faire {aud}",
                f"Sécurité et {topic} : les règles simples qui évitent les accidents",
                f"{Topic} : les limites à respecter pour l'utiliser sereinement"],
        }
    else:
        patterns = {
            0: [f"{Topic} : les {n_crit} points clés à comprendre {aud}",
                f"Comprendre {topic} : par où commencer {aud}",
                f"{Topic} : l'essentiel, sans jargon inutile {aud}",
                f"Ce qu'il faut retenir sur {topic} {aud}"],
            1: [f"{Topic} : les {n_err} confusions les plus fréquentes {aud}",
                f"L'erreur classique sur {topic}, et comment l'éviter",
                f"{Topic} : ce que presque tout le monde comprend de travers {aud}",
                f"Évitez ces {n_err} pièges en parlant de {topic}"],
            2: [f"{Topic} pour débuter : le guide simple, pas à pas {aud}",
                f"Découvrir {topic} sans prérequis : l'essentiel d'abord",
                f"{Topic} expliqué simplement {aud}",
                f"Premier pas dans {topic} : ce qui compte, ce qui peut attendre"],
            3: [f"{Topic} : ce qu'il faut vérifier avant de conclure {aud}",
                f"Avant d'affirmer quoi que ce soit sur {topic}, vérifiez ce point : {f}",
                f"{Topic} : les questions à se poser pour ne pas se tromper",
                f"Comprendre {topic} : les contrôles qui évitent les contresens"],
            4: [f"{Topic} dans la vraie vie : à quoi ça sert vraiment {aud}",
                f"{Topic} : usages réels et limites honnêtes {aud}",
                f"Pourquoi {topic} compte au quotidien {aud}",
                f"{Topic} : ce que ça explique, et ce que ça n'explique pas"],
            5: [f"{Topic} : comparer les notions qui se ressemblent {aud}",
                f"{Topic} : le comparatif pour ne plus confondre l'essentiel",
                f"Mettre les notions de {topic} côte à côte : la méthode {aud}",
                f"{Topic} : quelles différences font vraiment la différence {aud}"],
            6: [f"{Topic} : la checklist pour vérifier qu'on a compris {aud}",
                f"{Topic} en {n_crit} points de contrôle {aud}",
                f"Avant de passer à la suite : la liste {topic} à cocher",
                f"La liste de vérification {topic} à garder sous la main {aud}"],
            7: [f"{Topic} : les questions que tout le monde se pose {aud}",
                f"{Topic} : réponses claires aux doutes les plus fréquents",
                f"Tout ce que vous n'osez pas demander sur {topic} {aud}",
                f"{Topic} : 4 questions, 4 réponses sans détour {aud}"],
            8: [f"{Topic} : ce que ça demande vraiment pour être retenu {aud}",
                f"Retenir {topic} durablement : la méthode simple {aud}",
                f"{Topic} sans y passer des heures : l'investissement utile {aud}",
                f"Comprendre {topic} une fois, s'en souvenir longtemps"],
            9: [f"{Topic} : les précautions à connaître {aud}",
                f"{Topic} : ce qu'il ne faut surtout pas confondre ni négliger",
                f"Sécurité et {topic} : les règles simples à retenir",
                f"{Topic} : les limites à respecter pour rester juste et prudent"],
        }
    return pick(patterns[e["angle_idx"]], e["slug"] + "-titre")


def make_description(e, data, facet):
    topic = e["topic"]
    aud = (AUD_PHRASE_PRODUIT if data["produit"] else AUD_PHRASE_NOTION)[AUDIENCES[e["aud_idx"]]]
    angle_phrase = ANGLES[e["angle_idx"]] if data["produit"] else ANGLE_NOTION[e["angle_idx"]]
    f = low(facet)
    patterns = [
        f"{cap(topic)} {aud} : {angle_phrase}, avec un zoom sur le critère « {f} ». Erreurs à éviter et limites, sans prix inventé ni faux test.",
        f"Tout sur {topic} {aud} : {angle_phrase}, le point clé « {f} », les pièges fréquents et les questions qui reviennent le plus.",
        f"{cap(topic)} {aud} : {angle_phrase}. Ce qu'il faut vérifier, à commencer par « {f} », et ce qu'il vaut mieux éviter.",
        f"Guide concret sur {topic} {aud} : {angle_phrase}, zoom sur « {f} », entretien, limites et questions fréquentes.",
        f"{cap(topic)} {aud} : {angle_phrase} expliqué simplement, le rôle du critère « {f} » et les limites à connaître.",
        f"{cap(topic)} {aud} : {angle_phrase}, attention au critère « {f} » et aux erreurs qui coûtent cher.",
        f"{cap(topic)} {aud} : {angle_phrase}, erreurs à éviter et limites à connaître.",
    ]
    start = int(hashlib.sha256((e["slug"] + "-description").encode()).hexdigest()[:8], 16) % len(patterns)
    for i in range(len(patterns)):
        desc = patterns[(start + i) % len(patterns)]
        if len(desc) <= 185:
            return desc
    return min(patterns, key=len)


# ---------------------------------------------------------------- variantes
INTROS = [
    "On tombe vite sur des dizaines d'options, des avis contradictoires et des promesses impossibles à vérifier. Pourtant, pour {topic}, la décision devient beaucoup plus simple quand on part de l'usage réel {lieu}, plutôt que des arguments mis en avant.",
    "Le piège classique avec {topic}, c'est de choisir pour un usage imaginaire. On se projette dans le meilleur scénario, puis l'usage réel raconte autre chose. Mieux vaut regarder comment cela servira vraiment {lieu}, semaine après semaine.",
    "Entre l'option simple qui semble suffire et celle qui promet tout, {topic} pose toujours la même question : qu'est-ce qui change concrètement au quotidien ? C'est exactement ce que ce guide trie, sans prix inventé et sans faux test.",
    "Si vous cherchez une réponse rapide sur {topic} {aud}, la voici d'abord, puis le détail. L'idée n'est pas de tout savoir, mais de savoir quoi regarder en premier et quoi laisser de côté sans regret.",
    "Beaucoup de déceptions avec {topic} viennent d'un critère regardé trop tard, souvent le critère « {facet} ». Ce guide remet les priorités dans l'ordre, {aud}, pour décider en connaissance de cause.",
    "Avant de vous lancer dans {topic}, prenez quelques minutes pour cadrer le besoin. C'est le meilleur investissement possible : il évite la plupart des erreurs décrites plus bas.",
    "Il y a deux façons d'aborder {topic} : accumuler les informations au hasard, ou suivre un ordre simple, besoin, critères, limites, vérifications. Ce guide suit la seconde, {aud}.",
    "Ce guide sur {topic} ne prétend pas tout régler. Il donne les critères qui changent vraiment l'usage {lieu}, les erreurs qui coûtent cher et les limites à connaître avant de décider.",
]
VERDICTS = [
    "Si vous ne devez retenir qu'une chose : les priorités sont {priorites}. Tout le reste ne vient qu'après, et c'est particulièrement vrai pour le critère « {facet} ».",
    "Le fil conducteur de ce guide tient en une phrase : {priorites} d'abord, le reste ensuite. Le zoom sur le critère « {facet} », plus bas, montre pourquoi.",
    "En résumé avant le détail : regardez d'abord {priorites}. C'est là que se joue la différence entre un bon choix et un regret, surtout {aud}.",
    "La réponse courte : {priorites} passent avant tout le reste. Les sections qui suivent expliquent comment les évaluer concrètement, critère par critère.",
]
BESOIN = [
    "Avant de comparer quoi que ce soit, écrivez noir sur blanc à quoi cela servira concrètement. Pas une liste de dix usages possibles : le principal, celui qui représentera l'essentiel de l'utilisation. C'est ce besoin-là qui doit guider le choix, parce qu'une solution pensée pour tout faire finit souvent moyenne partout. Dans les faits, les usages les plus fréquents sont {usages}. Si le vôtre n'est pas dans cette liste, c'est lui qu'il faut écrire en premier.",
    "Tout commence par une phrase simple : je veux {usage1}. Si cette phrase est claire, la moitié des options s'élimine d'elle-même. Les autres usages courants, {usage2} ou {usage3}, ne doivent pas écraser le besoin principal, surtout {aud}. C'est aussi le moment d'être honnête sur la fréquence réelle : un usage quotidien et un usage trois fois par an ne demandent pas la même exigence.",
    "Posez-vous trois questions avant d'aller plus loin. À quelle fréquence allez-vous vraiment vous en servir ? Dans quelles conditions, {lieu}, avec quelles contraintes de place, de bruit ou de temps ? Et qu'est-ce qui vous ferait renoncer à l'utiliser : trop compliqué, trop long à préparer, trop pénible à entretenir ? Ces réponses valent plus que n'importe quel comparatif, parce qu'elles décrivent votre vie réelle. Les usages typiques, {usages}, donnent un point de départ pour y répondre.",
    "Le besoin se définit {aud} comme ailleurs : par l'usage dominant. Pour {topic}, on retrouve le plus souvent {usages}. Classez-les selon votre situation, puis gardez le premier comme boussole pour tout le reste du guide. Un choix excellent pour un autre usage que le vôtre reste un mauvais choix.",
]
CRITERES_INTRO = [
    "Voici les critères qui changent vraiment l'usage, dans un ordre qui va du plus structurant au plus fin. Tous ne pèseront pas du même poids selon votre situation, mais aucun ne devrait être découvert après coup.",
    "Plutôt que de suivre l'ordre des fiches techniques, voici l'ordre qui compte en pratique. Chaque critère est formulé pour pouvoir être vérifié avant de décider, pas seulement lu.",
    "Ces critères sont ceux qui reviennent dans les retours d'usage et les regrets les plus fréquents. Prenez-les comme une grille de lecture, à pondérer selon votre besoin principal.",
    "On entre dans le détail. Pour chaque critère, la question à se poser est simple : est-ce que ce point change mon usage réel {lieu}, ou seulement la fiche de présentation ?",
]
FOCUS_EXPANSION = [
    "Pourquoi insister sur ce point {aud} ? Parce que c'est souvent lui qui fait la différence entre un usage fluide et une contrainte quotidienne. Quand ce critère est mal adapté à votre situation, on compense, on contourne, puis on finit par moins utiliser, voire par abandonner. À l'inverse, quand ce critère est bien traité, le reste paraît presque secondaire.",
    "Concrètement, avant de décider, confrontez ce critère à votre situation réelle : vos contraintes, votre fréquence d'usage, votre environnement {lieu}. Si l'information n'est pas claire là où vous comptez choisir, demandez-la ou passez votre chemin : un critère essentiel sans réponse est déjà une réponse.",
    "C'est aussi le critère à tester ou à vérifier en premier quand c'est possible, plutôt qu'à découvrir après coup. Les retours d'utilisateurs après plusieurs mois sont ici plus précieux que les impressions du premier jour, parce qu'ils racontent l'usure, les habitudes et les petits agacements qui comptent.",
    "Retenez la logique plutôt que le détail : ce critère conditionne une partie de votre satisfaction future. Le traiter sérieusement maintenant coûte quelques minutes ; le corriger après coup coûte souvent un remplacement complet.",
]
ERREURS_INTRO = [
    "Ces erreurs reviennent sans cesse, chez les débutants comme chez les utilisateurs expérimentés. Les connaître à l'avance est le moyen le plus simple de les éviter.",
    "La plupart des regrets liés à {topic} tiennent en quelques erreurs prévisibles. Les voici, avec la raison pour laquelle chacune coûte plus cher qu'elle n'en a l'air.",
    "Avant de décider, passez cette liste en revue : si l'une de ces situations vous ressemble, c'est là qu'il faut ralentir et vérifier.",
    "On apprend beaucoup des erreurs des autres, surtout quand elles sont aussi régulières. Voici celles qui reviennent le plus souvent pour {topic}.",
]
BUDGET_PRODUIT = [
    "Le prix affiché n'est qu'une partie de l'histoire. Ajoutez les accessoires indispensables, les consommables d'une année et le temps d'entretien : vous obtenez le coût réel, celui qui permet de comparer honnêtement. En règle générale, l'entrée de gamme convient aux usages occasionnels, le milieu de gamme offre souvent le meilleur équilibre pour un usage régulier, et le haut de gamme ne se justifie que si une fonction précise change votre quotidien. Cet article n'affiche aucun tarif, volontairement : les prix bougent selon les vendeurs et les promotions, et un chiffre figé serait faux dès demain.",
    "Raisonnez en coût total plutôt qu'en prix d'achat. Accessoires, consommables, pièces de rechange et durée de vie probable font la différence entre une bonne affaire et un achat à renouveler sans cesse. Un modèle un peu plus cher mais réparable et bien suivi peut coûter moins sur cinq ans qu'un modèle bon marché irréparable. Vérifiez le prix le jour même, sans urgence artificielle, et méfiez-vous des promotions qui poussent à décider avant d'avoir vérifié les critères.",
    "Trois zones de budget se dessinent presque toujours. L'option simple, suffisante si l'usage est occasionnel et les compromis acceptés. L'option équilibrée, souvent la plus rentable pour un usage régulier. Et l'option premium, qui ne vaut le coup que pour une fonction ou une solidité dont vous avez réellement besoin {aud}. Dans tous les cas, gardez une marge pour les accessoires indispensables, presque jamais inclus.",
]
BUDGET_NOTION = [
    "Comprendre {topic} ne demande pas un gros investissement, mais un investissement régulier : quelques notions bien ancrées valent mieux qu'une longue lecture unique. Le vrai coût, ici, c'est le temps passé à défaire des confusions installées. Mieux vaut avancer par petites étapes vérifiées, avec des exemples, que survoler tout le chapitre d'un coup.",
    "L'effort utile se concentre sur les notions qui servent souvent. Pour {topic}, ce sont les critères de ce guide et leurs exemples. Le reste peut attendre le moment où un problème concret l'exigera. Cette économie d'attention est ce qui rend l'apprentissage durable {aud}.",
    "Ne cherchez pas à tout retenir d'un bloc. Une notion comprise, testée sur un exemple, puis revue quelques jours plus tard, s'ancre durablement. C'est la régularité des retours, pas l'intensité d'une seule session, qui fait la différence sur la durée.",
]
LIMITES_INTRO = [
    "Aucune solution n'est universelle, et {topic} ne fait pas exception. Connaître ses limites avant de décider évite les déceptions et, parfois, les situations dangereuses.",
    "Cette partie est la moins vendeuse du guide, et l'une des plus importantes. Les limites ci-dessous doivent faire partie de la décision, pas être découvertes après.",
    "Savoir ce que {topic} ne fera pas pour vous est aussi utile que savoir ce qu'il fera. Voici les bornes à garder en tête {aud}.",
]
QUAND_ATTENDRE_PRODUIT = [
    "Il y a des cas où la bonne décision est d'attendre : besoin encore flou, aucun modèle qui coche les critères essentiels, budget qui ne permet que l'entrée de gamme alors que l'usage sera intensif, ou temps d'entretien que vous savez ne pas avoir. Attendre quelques semaines, tester chez un proche, emprunter quand c'est possible : ce sont souvent les meilleurs moyens d'éviter un achat regretté.",
    "Si après ce guide aucun choix ne vous convainc vraiment, c'est une information, pas un échec. Repousser la décision, préciser le besoin et revenir avec des critères tranchés coûte toujours moins cher qu'un achat fait dans le doute.",
]
QUAND_ATTENDRE_NOTION = [
    "Si une notion résiste, ce n'est pas un échec : revenez aux définitions, refaites un exemple simple, puis reprenez. Les blocages sur {topic} viennent presque toujours d'une confusion de base, pas d'un manque de capacité.",
    "Mieux vaut une compréhension partielle mais juste qu'une formule récitée sans sens. Si un point reste flou après ce guide, notez la question précise et cherchez-y une réponse ciblée plutôt que de tout relire.",
]
FAQ_GENERIQUES_PRODUIT = [
    ("Faut-il prendre le modèle le plus cher ?",
     "Non, pas par principe. Le haut de gamme vaut le coup quand une fonction précise vous sert vraiment, ou quand l'usage est intensif et que la solidité fera la différence sur des années. Sinon, le milieu de gamme bien choisi couvre l'immense majorité des besoins."),
    ("Les prix sont-ils indiqués dans cet article ?",
     "Non, volontairement. Les prix changent selon les vendeurs et les promotions, et un tarif affiché ici serait vite faux. Vérifiez le prix et la disponibilité sur la page du vendeur au moment de l'achat, en incluant les accessoires indispensables."),
    ("Combien de temps ça dure en général ?",
     "Cela dépend de l'usage, de l'entretien et de la qualité de fabrication. Plutôt que de croire une durée annoncée, regardez les avis après plusieurs mois, la garantie proposée et la disponibilité des pièces de rechange : ce sont les meilleurs indicateurs."),
    ("Et si ça ne convient pas après l'achat ?",
     "Vérifiez les conditions de retour avant de commander : délai, état exigé, frais éventuels. Gardez l'emballage quelques jours et testez dans vos conditions réelles dès la réception, pas trois semaines plus tard."),
    ("Par où commencer si on n'y connaît rien ?",
     "Par le besoin en une phrase, puis le tableau de critères de ce guide, appliqué à deux ou trois options maximum. Si un point reste flou, cherchez un retour d'utilisateur qui décrit un usage proche du vôtre."),
]
FAQ_GENERIQUES_NOTION = [
    ("Par où commencer si on n'y connaît rien ?",
     "Par les définitions de base et un exemple simple, puis les critères de ce guide dans l'ordre. Si un point reste flou, notez la question précise plutôt que de tout relire : la réponse ciblée ancre mieux la notion."),
    ("Faut-il tout retenir d'un coup ?",
     "Non. Les notions clés et leurs exemples d'abord, le reste au fil des besoins. Revenir sur le sujet après quelques jours consolide bien mieux qu'une seule longue session."),
    ("Comment vérifier qu'on a vraiment compris ?",
     "Expliquez la notion à voix haute, sans regarder le texte, avec un exemple de votre cru. Si l'explication tient, la compréhension aussi ; sinon, le point qui bloque est exactement celui à retravailler."),
    ("Les formules suffisent-elles ?",
     "Non, une formule sans le sens des grandeurs qu'elle relie produit des résultats absurdes sans alerte. Vérifiez toujours l'ordre de grandeur et les unités du résultat obtenu."),
]
CONCLUSIONS = [
    "Pour {topic}, le bon choix n'est ni le plus simple ni le plus impressionnant : c'est celui qui correspond à votre usage réel {lieu}, en commençant par le critère « {facet} ». Prenez le temps de remplir le tableau, relisez les erreurs fréquentes, et si rien ne vous convainc vraiment, attendez. Une décision repoussée coûte toujours moins cher qu'une décision regrettée.",
    "Retenez l'ordre de ce guide : besoin d'abord, critères ensuite, limites toujours. Pour {topic} {aud}, c'est le critère « {facet} » qui mérite votre attention en premier. Le reste se décidera presque tout seul une fois ce point tranché.",
    "Vous avez maintenant de quoi décider sans vous fier aux promesses. Appliquez la checklist à votre situation, gardez les limites en tête, et choisissez en fonction de votre usage réel {lieu}, pas d'un usage imaginaire. C'est valable pour {topic} comme pour le reste.",
    "En une phrase : {topic} se choisit sur {priorites}, avec une vigilance particulière sur le critère « {facet} ». Si ces points sont au clair {aud}, la décision devient simple, et elle a de bonnes chances de rester bonne longtemps.",
]
HEADINGS = {
    "besoin": ["D'abord, définir le besoin en une phrase", "Le besoin avant tout", "Commencer par l'usage réel", "Ce que vous cherchez vraiment"],
    "criteres": ["Les critères qui changent vraiment l'usage", "Les critères à passer en revue", "Ce qu'il faut regarder, critère par critère", "La grille de critères complète"],
    "tableau": ["Tableau pour comparer sans se perdre", "Le tableau de comparaison", "Comparer en un coup d'œil", "La synthèse en tableau"],
    "budget": ["Budget, entretien et durée de vie", "Le coût réel sur la durée", "Entretien : ce qui fait durer", "Budget et entretien, sans illusions"],
    "budget_notion": ["Ce que ça demande vraiment, et comment le retenir", "Investir juste, retenir durablement", "L'effort utile, et comment il dure"],
    "limites": ["Limites et précautions à connaître", "Ce qu'il faut savoir avant de décider", "Les limites honnêtes", "Précautions et cas particuliers"],
    "faq": ["Questions fréquentes", "Les questions qui reviennent", "Questions fréquentes et réponses claires"],
    "checklist": ["Checklist avant de décider", "La liste de vérification finale", "Checklist pratique", "Avant de trancher : la checklist"],
}
ORDERS = {
    0: ["reponse", "besoin", "criteres", "tableau", "focus", "erreurs", "budget", "limites", "faq", "checklist", "conclusion"],
    1: ["reponse", "erreurs", "besoin", "criteres", "focus", "tableau", "limites", "budget", "faq", "checklist", "conclusion"],
    2: ["reponse", "besoin", "focus", "criteres", "tableau", "erreurs", "budget", "limites", "faq", "checklist", "conclusion"],
    3: ["reponse", "checklist", "besoin", "criteres", "tableau", "focus", "erreurs", "limites", "budget", "faq", "conclusion"],
    4: ["reponse", "besoin", "focus", "criteres", "limites", "tableau", "erreurs", "budget", "faq", "checklist", "conclusion"],
    5: ["reponse", "tableau", "criteres", "focus", "besoin", "erreurs", "budget", "limites", "faq", "checklist", "conclusion"],
    6: ["reponse", "besoin", "checklist", "criteres", "focus", "tableau", "erreurs", "budget", "limites", "faq", "conclusion"],
    7: ["reponse", "faq", "besoin", "criteres", "focus", "tableau", "erreurs", "budget", "limites", "checklist", "conclusion"],
    8: ["reponse", "budget", "besoin", "criteres", "tableau", "focus", "erreurs", "limites", "faq", "checklist", "conclusion"],
    9: ["reponse", "limites", "besoin", "criteres", "focus", "erreurs", "tableau", "budget", "faq", "checklist", "conclusion"],
}


# ---------------------------------------------------------------- article
def build_article(e):
    data = DATA[e["site"]][e["topic"]]
    k = e["occurrence"]
    criteres = data["criteres"]
    facet_idx = k % len(criteres)
    facet_name, facet_text = criteres[facet_idx]
    autres_criteres = [criteres[(facet_idx + i) % len(criteres)] for i in range(1, 4)]
    criteres_secondaires = [criteres[(facet_idx + i) % len(criteres)] for i in range(4, len(criteres))]
    erreurs = [data["erreurs"][(2 * k + i) % len(data["erreurs"])] for i in range(3)]
    faq_spec = [data["faq"][(k + i) % len(data["faq"])] for i in range(2)]
    lieu, priorites = CONTEXT[e["site"]]
    aud = (AUD_PHRASE_PRODUIT if data["produit"] else AUD_PHRASE_NOTION)[AUDIENCES[e["aud_idx"]]]
    usages = data["usages"]
    ctx = dict(topic=e["topic"], facet=low(facet_name), aud=aud, lieu=lieu,
               priorites=priorites, usages=", ".join(usages),
               usage1=usages[0], usage2=usages[1], usage3=usages[2])
    slug = e["slug"]
    subheadings = int(hashlib.sha256((slug + "-style").encode()).hexdigest()[:4], 16) % 2 == 0

    def heading(key):
        return "## " + pick_rot(HEADINGS[key], e["topic"] + "-h-" + key, k, 1)

    sections = {}

    sections["reponse"] = (
        "## Réponse rapide\n\n"
        + pick_rot(INTROS, e["topic"] + "-intro", k, 3).format(**ctx) + "\n\n"
        + data["quoi"] + "\n\n"
        + pick_rot(VERDICTS, e["topic"] + "-verdict", k, 1).format(**ctx)
    )
    sections["besoin"] = heading("besoin") + "\n\n" + pick_rot(BESOIN, e["topic"] + "-besoin", k, 1).format(**ctx)

    crit_parts = [heading("criteres"), "", pick_rot(CRITERES_INTRO, e["topic"] + "-crit-intro", k, 1).format(**ctx), ""]
    for nom, texte in autres_criteres:
        if subheadings:
            crit_parts += [f"### {nom}", "", texte, ""]
        else:
            crit_parts += [f"**{nom}.** {texte}", ""]
    sec_titres = ["Deux points secondaires à ne pas oublier", "À garder aussi en tête",
                  "Deux critères de second rang, mais réels"]
    crit_parts += ["### " + pick_rot(sec_titres, e["topic"] + "-sec", k), ""]
    for nom, texte in criteres_secondaires:
        premiere = texte.split(". ")[0].rstrip(".") + "."
        crit_parts += [f"- **{nom}.** {premiere}"]
    sections["criteres"] = "\n".join(crit_parts).strip()

    focus_titres = [
        f"Zoom sur le critère décisif : {low(facet_name)}",
        f"Le point à ne pas rater : {low(facet_name)}",
        f"En détail : {low(facet_name)}",
        f"Pourquoi {low(facet_name)} mérite votre attention",
    ]
    exp = [pick_rot(FOCUS_EXPANSION, e["topic"] + "-focus", k, 1).format(**ctx),
           pick_rot(FOCUS_EXPANSION, e["topic"] + "-focus", k + 2, 1).format(**ctx)]
    sections["focus"] = ("## " + pick(focus_titres, slug + "-focus-titre") + "\n\n"
                         + facet_text + "\n\n" + exp[0] + "\n\n" + exp[1])

    questions_tableau = [
        "Est-ce adapté à mon usage le plus fréquent ?",
        "Qu'est-ce que ça change concrètement au quotidien ?",
        "L'information est-elle claire et vérifiable ?",
        "Que disent les retours après plusieurs mois ?",
        "Est-ce compatible avec ma situation réelle ?",
        "Quel est le coût ou l'effort sur la durée ?",
    ]
    rows = ["| Critère | Question à se poser | Signal d'alerte |", "| --- | --- | --- |"]
    for i, (nom, _texte) in enumerate(criteres):
        alerte = (data["erreurs"][(k + i) % len(data["erreurs"])][0] if i < len(data["erreurs"])
                  else "Information absente ou floue sur ce point")
        rows.append(f"| {nom} | {questions_tableau[(i + k) % len(questions_tableau)]} | {alerte} |")
    tableau_intro = pick([
        "Ce tableau sert à comparer deux ou trois options maximum, ou à vérifier un choix déjà presque fait. Au-delà, on ne compare plus, on se noie.",
        "Remplissez ce tableau pour vos options réelles. Si un critère essentiel n'a pas de réponse claire, c'est déjà une information.",
        "Gardez ce tableau sous les yeux pendant vos comparaisons : il empêche de se laisser distraire par les arguments secondaires.",
    ], slug + "-tableau-intro")
    sections["tableau"] = heading("tableau") + "\n\n" + tableau_intro + "\n\n" + "\n".join(rows)

    err_parts = ["## Les erreurs les plus fréquentes", "",
                 pick_rot(ERREURS_INTRO, e["topic"] + "-err-intro", k, 1).format(**ctx), ""]
    for titre, texte in erreurs:
        err_parts.append(f"- **{titre}.** {texte}")
    sections["erreurs"] = "\n".join(err_parts)

    budget_pool = BUDGET_PRODUIT if data["produit"] else BUDGET_NOTION
    sections["budget"] = (
        heading("budget" if data["produit"] else "budget_notion") + "\n\n"
        + pick_rot(budget_pool, e["topic"] + "-budget", k, 1).format(**ctx) + "\n\n"
        + data["entretien"]
    )
    sections["limites"] = (
        heading("limites") + "\n\n"
        + pick_rot(LIMITES_INTRO, e["topic"] + "-lim-intro", k, 1).format(**ctx) + "\n\n"
        + data["limites"] + "\n\n"
        + pick_rot(QUAND_ATTENDRE_PRODUIT if data["produit"] else QUAND_ATTENDRE_NOTION,
               e["topic"] + "-attendre", k, 1).format(**ctx)
    )

    faq_pool = FAQ_GENERIQUES_PRODUIT if data["produit"] else FAQ_GENERIQUES_NOTION
    faq_gen = [pick_rot(faq_pool, e["topic"] + "-faq", k + 2 * i, 1) for i in range(2)]
    faq_all = faq_spec + faq_gen if k % 2 == 0 else faq_gen[:1] + faq_spec + faq_gen[1:]
    faq_parts = [heading("faq"), ""]
    for q, r in faq_all:
        faq_parts += [f"### {q}", "", r, ""]
    sections["faq"] = "\n".join(faq_parts).strip()

    check_items = [f"Vérifier : {low(nom)}" for nom, _ in criteres]
    check_items += [
        "Besoin principal écrit en une phrase",
        "Erreurs fréquentes relues une à une",
        "Limites et précautions comprises avant de décider",
    ]
    if data["produit"]:
        check_items += ["Accessoires et consommables listés", "Conditions de retour et garantie vérifiées",
                        "Prix vérifié le jour même, sans urgence artificielle"]
    else:
        check_items += ["Définitions de base revérifiées", "Un exemple refait sans regarder le texte"]
    sections["checklist"] = heading("checklist") + "\n\n" + "\n".join(f"- {item}" for item in check_items)

    sections["conclusion"] = "## Conclusion\n\n" + pick_rot(CONCLUSIONS, e["topic"] + "-conclusion", k, 1).format(**ctx)

    body = "\n\n".join(sections[key] for key in ORDERS[e["angle_idx"]])
    title = make_title(e, data, facet_name)
    description = make_description(e, data, facet_name)
    front = [
        "---",
        f"title: {title}",
        f"slug: {slug}",
        f"description: {description}",
        f"date: {e['date'].isoformat()}",
        "status: pret",
        "source: quotidien",
        f"category: {CATEGORY[e['site']]}",
    ]
    if data["produit"]:
        front.append(f"product_query: {e['topic']}")
    front += [
        f"sujet: {e['topic']}",
        f"angle: {ANGLES[e['angle_idx']]}",
        f"audience: {AUDIENCES[e['aud_idx']]}",
        "---",
        "",
        "",
    ]
    return "\n".join(front) + body + "\n", title, description


def parse_front(text):
    meta = {}
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        for line in text[4:end].splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                meta[key.strip()] = value.strip()
    return meta


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="régénérer même si le stock existe")
    args = parser.parse_args()
    existing = list(STOCK.glob("*/*.md")) if STOCK.exists() else []
    if existing and not args.force:
        print(f"Stock déjà présent ({len(existing)} articles) : relancer avec --force pour régénérer.")
        return 1
    if args.force and STOCK.exists():
        for site_dir in STOCK.iterdir():
            if site_dir.is_dir():
                shutil.rmtree(site_dir)

    entries = plan_year()
    rows = []
    titles_seen = {}
    for e in entries:
        e["slug"] = slugify(f"{e['topic']}-{ANGLES[e['angle_idx']]}-{AUDIENCES[e['aud_idx']]}")
        out_dir = STOCK / e["site"]
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"{e['date'].isoformat()}-{e['slug']}.md"
        if e["existant"]:
            text = EXISTING_0101.read_text(encoding="utf-8")
            meta = parse_front(text)
            title, description = meta["title"], meta["description"]
            assert meta["slug"] == e["slug"] and meta["date"] == "2027-01-01", meta
        else:
            text, title, description = build_article(e)
        if title in titles_seen:
            raise SystemExit(f"Titre en double : {title} ({e['date']} et {titles_seen[title]})")
        titles_seen[title] = e["date"]
        out_path.write_text(text, encoding="utf-8")
        rows.append({
            "date": e["date"].isoformat(), "site": e["site"], "sujet": e["topic"],
            "angle": ANGLES[e["angle_idx"]], "audience": AUDIENCES[e["aud_idx"]],
            "slug": e["slug"], "titre": title, "description": description,
            "mots": len(text.split()),
            "chemin": str(out_path.relative_to(ROOT)),
            "origine": "rédigé à la main (repris tel quel)" if e["existant"] else "généré (base spécifique + angle)",
        })

    with open(STOCK / "inventaire-2027.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    par_site = Counter(r["site"] for r in rows)
    par_mois = Counter(r["date"][:7] for r in rows)
    mots = [r["mots"] for r in rows]
    lignes = [
        "# Inventaire du stock d'articles 2027",
        "",
        f"- Articles : **{len(rows)}** (du {rows[0]['date']} au {rows[-1]['date']}, 1 par jour, rotation sur 5 sites).",
        "- Détail complet, article par article : `inventaire-2027.csv`.",
        "- Mécanisme de publication quotidienne : `README.md` de ce dossier et `automation/publish_from_stock.py`.",
        f"- Mots par article : min {min(mots)}, max {max(mots)}, moyenne {sum(mots)//len(mots)}.",
        "",
        "## Par site",
        "",
    ]
    lignes += [f"- {site} : {par_site[site]} articles" for site in SITES]
    lignes += ["", "## Par mois", ""]
    lignes += [f"- {mois} : {par_mois[mois]} articles" for mois in sorted(par_mois)]
    lignes += ["", "## Contrôles", "",
               "Voir `rapport-qualite.md` (généré par `automation/quality_check_stock.py`).", ""]
    (STOCK / "inventaire-2027.md").write_text("\n".join(lignes), encoding="utf-8")
    print(f"{len(rows)} articles écrits dans {STOCK.relative_to(ROOT)}/ "
          f"(mots : min {min(mots)}, max {max(mots)}, moyenne {sum(mots)//len(mots)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
