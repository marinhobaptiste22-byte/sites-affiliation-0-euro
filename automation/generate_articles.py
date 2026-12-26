#!/usr/bin/env python3
"""Génère et programme les articles des 5 sites, sans relecture obligatoire.

Principe de sécurité : articles evergreen, aucun prix, aucun produit précis présenté
comme testé, aucun lien affilié inventé. Les liens affiliés seront ajoutés seulement
quand les identifiants réels des programmes seront fournis.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START = date(2026, 12, 28)  # premier lundi après le setup
# Un site par jour ouvré, deux articles par semaine et par site via deux vagues.
SITE_DAYS = {
    "coach": 0,
    "physique-chimie": 1,
    "maison-bricolage": 2,
    "tech-ia": 3,
    "animaux": 4,
}

# title, angle, critères, erreurs
ARTICLES = {
"coach": [
("Programme débutant 3 séances par semaine sans salle","La régularité compte plus que l'intensité au départ.",["Trois séances courtes et notées","Mouvements simples, technique propre","Progression par répétitions avant la charge"],["Copier un programme avancé","Chercher la douleur","Négliger le sommeil"]),
("Haltères réglables : choisir selon place et niveau","Le gain de place est réel, mais le mécanisme et la prise en main comptent autant que le poids maximal.",["Plage de poids adaptée au niveau","Changement rapide et verrouillage net","Encombrement et protection du sol"],["Viser trop lourd dès le départ","Ignorer la longueur des haltères","Oublier le rangement"]),
("Bandes de résistance : quelle force pour quel exercice ?","La couleur ne suffit pas : la force dépend de l'allongement et de l'exercice.",["Force annoncée et longueur","Ancrage de porte stable","État du latex et coutures"],["Choisir uniquement à la couleur","Ancrer sur une porte fragile","Utiliser une bande abîmée"]),
("Rouleau de massage : densité et longueur selon la zone","Un rouleau moyen suffit pour la plupart des sportifs amateurs.",["Densité tolérée sans douleur vive","Longueur selon dos ou voyage","Surface lisse ou texturée"],["Forcer sur une douleur","Rouler directement sur une blessure","Croire aux promesses miracles"]),
("Corde à sauter : réglage, rythme et erreurs fréquentes","La longueur et le rythme font la différence avant la vitesse.",["Longueur réglée à la taille","Poignées qui tournent librement","Surface adaptée aux articulations"],["Corde trop longue","Sauts trop hauts","Commencer trop vite"]),
("Montre sport entrée de gamme : mesures utiles et limites","GPS et cardio aident à suivre, mais ne donnent pas une vérité médicale.",["GPS et autonomie réelle","Cardio optique et limites","Export des données"],["Croire chaque chiffre au battement près","Ignorer l'autonomie GPS","Acheter pour des fonctions inutilisées"]),
("Chaussures d'entraînement maison : stabilité avant style","Pour soulever et bouger chez soi, une semelle stable vaut mieux qu'un amorti de running.",["Semelle plate et adhérente","Maintien latéral","Usage mixte ou spécialisé"],["Faire des squats lourds en chaussures très molles","Choisir trop serré","Ignorer le sol de la maison"]),
("Récupération après match : sommeil, hydratation, matériel utile","Le matériel vient après les bases : dormir, boire, manger, bouger légèrement.",["Sommeil et heure de coucher","Hydratation et repas","Rouleau ou mobilité douce"],["Compter sur un gadget","Sauter le repas","Forcer une séance dure le lendemain"]),
("Tapis d'entraînement : épaisseur, adhérence et bruit","Le bon tapis protège le sol sans rendre les appuis instables.",["Épaisseur selon haltères ou yoga","Adhérence pieds et sol","Taille et rangement"],["Trop épais pour les charges","Trop petit pour les mouvements","Ignorer le bruit pour les voisins"]),
("Kit mobilité cheville et hanche pour sportif amateur","Dix minutes régulières valent mieux qu'une grosse séance rare.",["Bandes et balle de massage","Mouvements contrôlés","Douleur comme signal d'arrêt"],["Forcer les amplitudes","Promettre de guérir une blessure","Travailler un seul côté"]),
],
"physique-chimie": [
("Radioactivité : alpha, bêta, gamma expliqués simplement","Alpha, bêta et gamma ne traversent pas la matière de la même façon.",["Pouvoir de pénétration","Temps, distance, écran","Risque interne contre externe"],["Expérimenter avec une source réelle","Confondre irradiation et contamination","Ignorer les autorités compétentes"]),
("Demi-vie radioactive : comprendre avec des exemples chiffrés","La demi-vie est le temps au bout duquel la moitié des noyaux instables se sont désintégrés.",["Exemple 100, 50, 25","Unité de temps adaptée","Activité restante"],["Croire que tout disparaît après deux demi-vies","Confondre masse et activité","Oublier les descendants radioactifs"]),
("Compteur Geiger grand public : ce qu'il mesure et ses limites","Un compteur Geiger détecte des événements, il ne donne pas automatiquement une dose fiable.",["Type de tube et sensibilité","Unités affichées","Étalonnage et bruit de fond"],["Prendre l'écran pour une mesure officielle","Mesurer sans contexte","Acheter pour se rassurer sans comprendre"]),
("Atome, ion, isotope : différences sans jargon inutile","Même élément, nombre de neutrons ou d'électrons différent : les mots changent.",["Protons et élément","Neutrons et isotopes","Électrons et ions"],["Confondre ion et isotope","Croire qu'un isotope est toujours radioactif","Oublier la charge électrique"]),
("pH, acides et bases : mesurer sans se tromper","Le pH indique l'acidité d'une solution, sur une échelle logarithmique.",["Échelle de 0 à 14 en usage courant","Bandelettes ou pH-mètre","Étalonnage et température"],["Mélanger des produits ménagers","Lire une bandelette trop tard","Confondre pH et dangerosité totale"]),
("Kit d'expériences chimie : sécurité et âge adapté","Un bon kit apprend la méthode autant que les réactions.",["Âge et supervision","Produits et quantités","Lunettes et consignes"],["Laisser un enfant seul","Mélanger hors protocole","Jeter les résidus n'importe où"]),
("Microscope débutant : grossissement réel et usages","Le grossissement affiché ne dit pas tout : lumière, optique et préparation comptent.",["Grossissement utile","Éclairage et platine","Préparations et lames"],["Croire aux grossissements marketing","Ignorer la qualité des lames","Acheter sans échantillons à observer"]),
("Télescope débutant : diamètre, monture et ciel accessible","Le diamètre capte la lumière, la monture décide du confort d'observation.",["Diamètre de l'objectif ou miroir","Monture stable","Pollution lumineuse"],["Choisir uniquement au grossissement","Sous-estimer le poids","Observer depuis un balcon très éclairé"]),
("Énergie, puissance, kWh : ne plus confondre les unités","La puissance est un débit d'énergie, le kWh est une quantité consommée.",["Watt et kilowatt","Heures d'utilisation","Coût selon contrat"],["Confondre W et kWh","Oublier la veille","Comparer sans durée"]),
("Calculatrice scientifique : fonctions utiles au lycée et en BUT","La bonne calculatrice est celle autorisée, lisible et maîtrisée.",["Mode examen si requis","Fonctions trigonométriques et statistiques","Écran et autonomie"],["Acheter un modèle interdit","Ignorer les modes degrés/radians","Ne jamais s'entraîner avec"]),
],
"maison-bricolage": [
("Perceuse-visseuse sans fil : couple, batteries et usages","Pour la maison, la polyvalence et deux batteries comptent souvent plus que la puissance maximale.",["Couple et vitesses","Batteries et chargeur","Mandrin et poids"],["Confondre avec un perforateur béton","Oublier les forets adaptés","Acheter trop lourd"]),
("Batterie portable et panneau solaire : calculer l'autonomie","L'autonomie se calcule en wattheures, avec des pertes.",["Capacité Wh réelle","Puissance des appareils","Recharge solaire selon météo"],["Confondre W et Wh","Croire la production maximale toute la journée","Ignorer les pertes de conversion"]),
("Wattmètre prise : trouver les appareils qui consomment trop","Mesurer vaut mieux que deviner, surtout pour les appareils branchés en permanence.",["Puissance instantanée et kWh","Mesure sur 24 heures","Veille des appareils"],["Mesurer cinq minutes un frigo","Confondre étiquette et usage réel","Oublier le prix du kWh"]),
("Boîte à outils de base : les indispensables sans doublons","Une petite boîte bien pensée couvre la plupart des réparations courantes.",["Tournevis, pinces, marteau","Mètre, niveau, cutter","Clés et douilles utiles"],["Acheter un coffret énorme plein de doublons","Oublier les consommables","Prendre des outils fragiles"]),
("Déshumidificateur : capacité, bruit et pièce adaptée","La capacité doit correspondre à la pièce et à la source d'humidité.",["Litres par jour annoncés","Volume de la pièce","Bruit et vidange"],["Traiter l'air sans chercher la fuite","Sous-dimensionner","Ignorer l'entretien du filtre"]),
("Prise connectée avec mesure d'énergie : économies réelles ?","Elle sert à mesurer et programmer, pas à créer des économies par magie.",["Précision de mesure","Charge maximale","Application et données"],["Brancher un appareil trop puissant","Confondre suivi et économie","Oublier la sécurité du compte"]),
("Lampe de chantier rechargeable : lumens et autonomie","Les lumens impressionnent, l'autonomie à pleine puissance décide sur le terrain.",["Flux lumineux et modes","Batterie et recharge","Trépied ou aimant"],["Croire l'autonomie du mode faible","Ignorer l'indice de protection","Éblouir au lieu d'éclairer"]),
("Rangement garage : étagères, boîtes et organisation","Le rangement marche quand chaque catégorie a une place visible.",["Charge des étagères","Boîtes étiquetées","Accès aux outils fréquents"],["Empiler sans trier","Bloquer les passages","Mettre le lourd en hauteur"]),
("Kit réparation vélo et maison : outils communs utiles","Certains outils servent partout, d'autres sont spécifiques au vélo.",["Clés Allen et tournevis","Démonte-pneus et pompe","Lubrifiant adapté"],["Utiliser n'importe quelle huile","Forcer une vis abîmée","Oublier les rustines"]),
("Panneau solaire balcon : production estimée et limites à vérifier","Orientation, ombre et règles locales décident avant le matériel.",["Orientation et inclinaison","Ombres dans la journée","Déclarations et règles à vérifier"],["Promettre une production fixe","Ignorer le vent et la fixation","Brancher sans vérifier les règles"]),
],
"tech-ia": [
("Outils IA pour résumer des cours : critères et limites","Un résumé IA aide à réviser, mais la source reste le cours original.",["Longs documents et formules","Export propre","Confidentialité"],["Apprendre un résumé faux","Envoyer des documents sensibles sans réfléchir","Ignorer les exceptions du cours"]),
("Casque antibruit pour travailler : réduction réelle et confort","Le confort sur deux heures compte autant que la réduction de bruit annoncée.",["Réduction active et passive","Serrage et chaleur","Micro pour visio"],["Choisir uniquement au prix","Ignorer le poids","Confondre isolation et annulation"]),
("Clavier mécanique silencieux pour bureau et étude","Silencieux ne veut pas dire mou : switches, keycaps et boîtier jouent ensemble.",["Type de switch","Format et pavé numérique","Connexion filaire ou sans fil"],["Prendre des switches clicky pour un bureau partagé","Oublier la disposition AZERTY","Ignorer la hauteur des touches"]),
("Souris ergonomique : posture, taille de main et usages","La forme doit suivre la main et le poste de travail.",["Taille et prise en main","Angle vertical ou classique","Boutons et molette"],["Choisir sans mesurer sa main","Garder un bureau mal réglé","Ignorer le temps d'adaptation"]),
("Support PC portable : hauteur, ventilation et transport","Relever l'écran aide le cou, mais clavier et souris externes deviennent souvent nécessaires.",["Hauteur réglable","Stabilité","Pliage et poids"],["Travailler les poignets cassés","Choisir un support instable","Oublier la ventilation"]),
("Disque SSD externe : vitesse, sauvegarde et fiabilité","Un SSD externe sert à copier vite, pas à remplacer une vraie sauvegarde.",["Interface USB et vitesse réelle","Capacité utile","Chiffrement et boîtier"],["Garder une seule copie","Confondre vitesse théorique et réelle","Débrancher pendant une copie"]),
("Webcam pour cours et visio : image, micro et lumière","La lumière de la pièce change plus l'image qu'un capteur moyen bien éclairé.",["Résolution et champ de vue","Micro et réduction de bruit","Fixation et confidentialité"],["Filmer à contre-jour","Ignorer le cache objectif","Acheter sans vérifier la compatibilité"]),
("Applications de transcription : précision, langues et prix","La précision dépend du bruit, des accents et du vocabulaire technique.",["Langues et ponctuation","Export et horodatage","Confidentialité des audios"],["Envoyer un enregistrement confidentiel sans vérifier","Croire une transcription sans relecture","Ignorer les limites gratuites"]),
("Chargeur GaN multi-ports : puissance réelle par appareil","La puissance totale se partage entre les ports.",["Watts par port et total","Protocoles de charge","Câbles adaptés"],["Additionner les maxima de chaque port","Utiliser un câble faible","Surchauffer dans un sac"]),
("Lampe de bureau anti-fatigue : température de couleur et réglages","Une lumière réglable et sans éblouissement aide plus qu'une puissance brute.",["Température de couleur","Bras et orientation","Variation d'intensité"],["Éclairer directement les yeux","Travailler dans le noir complet","Ignorer les reflets sur l'écran"]),
],
"animaux": [
("Harnais chien : taille, morphologie et erreurs de réglage","La taille se choisit au tour de poitrine et à la liberté des épaules.",["Tour de poitrine et cou","Sangles réglables","Frottements après promenade"],["Choisir au poids seulement","Bloquer les épaules","Serrer trop fort"]),
("Fontaine à eau chat : filtration, bruit et entretien","Une fontaine propre et silencieuse a plus de chances d'être utilisée.",["Filtres et coût de remplacement","Bruit de pompe","Nettoyage facile"],["Oublier de changer l'eau","Ignorer le prix des filtres","Placer la fontaine près de la litière"]),
("Litière chat : agglomérante, silice ou végétale ?","Le meilleur choix dépend du chat, du bac et de l'entretien accepté.",["Absorption et odeurs","Poussière et traces","Élimination et compost selon règles"],["Changer brutalement de litière","Mettre trop peu de litière","Ignorer un refus du chat"]),
("Jouets d'occupation chien : durée, solidité et sécurité","Un jouet d'occupation doit occuper sans être avalé par morceaux.",["Taille et solidité","Surveillance au début","Nettoyage"],["Laisser un jouet abîmé","Choisir trop petit","Confondre occupation et repas complet"]),
("Brosse anti-poils : selon pelage et saison","Le pelage décide de l'outil, pas la publicité.",["Poil court, long ou double","Dents et douceur","Fréquence de brossage"],["Brosser trop fort","Utiliser un outil de tonte comme brosse","Ignorer la peau irritée"]),
("Cage de transport : taille, ventilation et trajets voiture","L'animal doit pouvoir se tenir, se retourner et respirer confortablement.",["Dimensions intérieures","Ventilation et porte","Fixation en voiture"],["Prendre trop petit","Laisser l'animal au soleil","Oublier l'habituation progressive"]),
("Gamelle anti-glouton : utile pour quels chiens ?","Elle ralentit certains chiens, mais ne règle pas toutes les causes de gloutonnerie.",["Profondeur des obstacles","Taille des croquettes","Nettoyage"],["Forcer un chien frustré","Ignorer un problème de santé","Choisir un modèle impossible à laver"]),
("Arbre à chat stable : hauteur, griffades et place","La stabilité et l'emplacement comptent plus que le nombre d'étages.",["Base et fixation","Griffoirs adaptés","Hauteur et couchages"],["Mettre l'arbre dans un coin ignoré","Choisir instable","Oublier les chats âgés"]),
("Coupe-griffes animaux : sécurité et alternatives","Couper peu et souvent vaut mieux que blesser une fois.",["Taille de l'outil","Lumière et maintien","Habituation"],["Couper trop court","Forcer un animal paniqué","Utiliser un outil émoussé"]),
("Traceur GPS chien : abonnement, couverture et autonomie","Le GPS ne sert que si le réseau, la batterie et l'abonnement suivent.",["Couverture mobile locale","Autonomie réelle","Poids au collier"],["Oublier l'abonnement","Croire à une précision parfaite en forêt","Mettre un traceur trop lourd"]),
],
}

def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return text[:90]

def article_markdown(title: str, angle: str, criteria: list[str], mistakes: list[str], publish: date) -> str:
    slug = slugify(title)
    criteria_md = "\n".join(f"- **{c}** : à vérifier avant de choisir, car ce point change l'usage réel." for c in criteria)
    mistakes_md = "\n".join(f"- {m}." for m in mistakes)
    return f"""---
title: {title}
slug: {slug}
description: {angle}
date: {publish.isoformat()}
status: pret
category: Guides
---

## Réponse rapide

{angle} Le bon choix dépend de l'usage réel, du budget et des limites du produit ou de la méthode. Cet article donne les critères à vérifier avant d'acheter ou d'appliquer, sans prix inventé et sans faux test.

## Critères à vérifier

{criteria_md}

## Méthode simple

- Définir l'usage principal et la fréquence.
- Comparer les caractéristiques vérifiables, pas les promesses.
- Vérifier la disponibilité, les accessoires nécessaires et le coût total.
- Choisir l'option la plus simple qui couvre le besoin, puis ajuster après usage.

## Erreurs à éviter

{mistakes_md}

## FAQ

### Faut-il acheter le modèle le plus cher ?

Non. Le plus cher n'est utile que si ses fonctions supplémentaires servent vraiment. Sinon, une option simple et fiable suffit.

### Les prix sont-ils indiqués ici ?

Non, car ils changent. Vérifier le prix et la disponibilité sur la page du vendeur au moment de l'achat.

## Conclusion

Commencer par le besoin, vérifier les critères ci-dessus, puis choisir sans se laisser guider uniquement par le marketing. Si aucun produit ne couvre le besoin proprement, mieux vaut attendre que d'acheter au hasard.
"""

def main() -> None:
    total = 0
    for site, items in ARTICLES.items():
        articles_dir = ROOT / "sites" / site / "articles"
        articles_dir.mkdir(parents=True, exist_ok=True)
        for old in articles_dir.glob("*.md"):
            old.unlink()
        for index, (title, angle, criteria, mistakes) in enumerate(items):
            week = index // 2
            second_wave = index % 2
            publish = START + timedelta(days=SITE_DAYS[site] + week * 7 + second_wave * 3)
            # Évite le week-end pour la deuxième vague du vendredi.
            if publish.weekday() >= 5:
                publish += timedelta(days=7 - publish.weekday())
            path = articles_dir / f"{slugify(title)}.md"
            path.write_text(article_markdown(title, angle, criteria, mistakes, publish), encoding="utf-8")
            total += 1
    print(f"{total} articles générés et programmés à partir du {START.isoformat()}")

if __name__ == "__main__":
    main()
