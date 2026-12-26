# Sites d'articles affiliation — setup 0 €

Projet secondaire de Leynox, en parallèle de Strata. Objectif : tester plusieurs sites d'articles avec liens affiliés et publicité éventuelle, sans dépenser d'argent. Budget maximum : 10 € à vie. Le temps est aussi plafonné : avancer par tranches de 5 minutes, jamais sur les créneaux Strata ou cours.

## Le modèle en une phrase

Un template unique, recopié pour chaque niche. L'IA prépare les brouillons par lots, les articles programmés se publient automatiquement le matin, sans relecture obligatoire. Chaque site a un sujet clair pour que Google comprenne où le placer.

## Les 5 sites choisis par Leynox

| Site | Niche | Produits affiliés possibles | Rôle dans le test |
|---|---|---|---|
| Coach Pratique | Entraînement, récupération, matériel sport | Haltères, bandes, montres, chaussures, programmes | Achats sport et routines |
| Physique Chimie Claire | Physique, chimie, radioactivité, sciences | Livres, kits expériences, microscopes, télescopes, compteurs Geiger | Trafic curiosité et vulgarisation |
| Maison Autonome | Bricolage, outils, énergie, autonomie | Outils, batteries, panneaux, rangement, réparation | Produits plus chers et achats maison |
| Tech IA Utile | Outils IA et tech du quotidien | Logiciels, casques, claviers, SSD, chargeurs | Commissions tech/logiciels possibles |
| Animaux Pratique | Chiens, chats, petits animaux | Harnais, fontaines, litières, jouets, traceurs | Achats réguliers des propriétaires |

Leynox a choisi les 5 sites le 2026-12-27, sans négociation. La légitimité personnelle n'est pas un critère de choix. La règle de protection reste : budget 0 €, temps plafonné, aucun contenu copié entre sites, relecture avant publication.

## Architecture 0 €

```text
Articles Markdown + configuration du site
        |
        v
Générateur Python local (build.py, aucune dépendance payante)
        |
        v
Sites statiques HTML/CSS (rapides, exportables)
        |
        v
GitHub (code + articles, gratuit)
        |
        v
Cloudflare Pages (hébergement gratuit, adresse *.pages.dev)
        |
        v
Google Search Console + affiliation + publicité si approuvée
```

Choix et raisons :

- **Cloudflare Pages** plutôt que GitHub Pages : hébergement statique gratuit, usage commercial autorisé, un projet par site, adresse gratuite en `*.pages.dev`.
- **Pas de domaine personnalisé au départ** : un domaine se renouvelle chaque année, incompatible avec 10 € à vie pour plusieurs sites. On achète un domaine seulement si un site rapporte déjà plus que son coût annuel.
- **Articles en Markdown** : fichiers à Leynox, déplaçables partout si une plateforme gratuite change ses règles.
- **Pas d'API IA payante** : brouillons générés par lots avec les outils déjà disponibles, contrôle qualité automatique avant publication ; relecture humaine facultative si Leynox a le temps.
- **Affiliation d'abord** : inscription gratuite. Publicité ensuite, seulement si trafic et approbation.
- **Aucun faux test** : si un produit n'a pas été testé, l'article dit « comparatif sur caractéristiques » et ne prétend pas l'avoir essayé.

## Publication automatique le matin

Chaque article a une date de publication dans son fichier. Le générateur n'inclut que les articles dont la date est arrivée et dont le statut est `pret`.

Rythme réaliste au départ :

- 2 articles par semaine et par site, programmés automatiquement.
- Production automatisée : les 50 premiers articles sont générés et programmés d'avance. Leynox peut relire s'il a le temps, sinon la publication part quand même après contrôle automatique.
- Déclenchement quotidien le matin par GitHub Actions ou redéploiement Cloudflare, selon le branchement choisi au moment de mettre en ligne. Le modèle de workflow est dans `automation/`.

## Ce que chaque site contient dès le départ

- Page d'accueil claire : sujet, public, promesse, derniers articles.
- Articles avec sommaire, réponse rapide, tableau comparatif, critères de choix, erreurs à éviter, FAQ.
- Mention d'affiliation visible en haut des articles monétisés.
- Pages : à propos, contact, mentions légales, confidentialité, transparence affiliation.
- Sitemap, robots.txt, flux RSS, balises titre/description, liens internes entre articles du même site.
- Aucune collecte de données inutile, aucun cookie publicitaire avant approbation et consentement adapté.

## Argent : hypothèses, pas promesses

- Amazon Partenaires France : commissions relevées fin 2026 de 0 à 6 % hors taxes selon catégorie, environ 4 % sport et 5 % bricolage/maison. Objectif d'entrée : 3 ventes éligibles dans les 180 jours pour passer l'examen du programme.
- Exemple : produit sport à 80 € TTC, environ 2,70 € de commission. Il faut environ 19 ventes de ce type pour 50 €.
- Publicité : seulement avec du trafic qualifié. Plusieurs milliers de pages vues mensuelles peuvent être nécessaires pour quelques dizaines d'euros.
- Délai réaliste : souvent 0 € les premiers mois. Les premiers signaux sont l'indexation, les impressions, puis les clics produits.

## Test de 90 jours

Phase 1, setup :

1. Valider les noms définitifs des 5 sites.
2. Créer les comptes gratuits nécessaires : Cloudflare, Search Console, programmes d'affiliation quand le contenu existe.
3. Publier les pages de base et 1 article pilier par site, puis montée progressive.

Phase 2, contenu :

4. Arriver à 10 articles utiles par site, soit 50 articles au total si le test va au bout, programmés progressivement.
5. Contrôle automatique : structure complète, aucune formulation de faux test, aucun prix inventé, aucun lien affilié inventé.

Phase 3, mesure :

6. Suivre chaque semaine dans `suivi-metrics.csv` : pages indexées, impressions, clics Google, clics produits, ventes, revenu, temps passé.
7. Renforcer les sujets qui donnent des clics. Ne pas ajouter d'articles au hasard sur un site sans signal.

Critères d'arrêt :

- Après 90 jours et 10 articles : si un site a presque aucune impression et aucun clic produit, on arrête de l'alimenter.
- Si aucun des cinq ne donne de signal, on ferme le test et on remet tout le temps sur Strata.
- Si un site donne des ventes, on concentre l'effort dessus et on envisage seulement alors un domaine payé par ses revenus.

## Règles de protection du projet principal

- Budget : 0 €, maximum 10 € à vie.
- Temps : tranches de 5 minutes, plafond hebdomadaire à fixer avant lancement, jamais sur Strata/cours.
- Aucun achat et aucun compte payant. Publication automatique autorisée par Leynox le 2026-12-27, même sans relecture.
- Aucun article copié d'un site à l'autre. Le template se recopie, pas le contenu.
- Aucune promesse de revenu. C'est un pari secondaire à coût quasi nul.

## État actuel du setup

Fait localement :

- Vision globale et règles du test.
- Configuration des 5 sites.
- 10 sujets par site, soit 50 sujets.
- Template HTML/CSS recopiable.
- Générateur Python sans dépendance externe.
- Modèles d'article, prompt de rédaction, checklist de relecture 5 minutes.
- Suivi de métriques en CSV.
- Modèle d'automatisation matinale à brancher au moment de la mise en ligne.

Pas encore fait, car validation ou comptes nécessaires :

- Noms définitifs et adresses `*.pages.dev` disponibles.
- Création des projets Cloudflare et branchement GitHub.
- Branchement GitHub/Cloudflare et secrets de déploiement.
- Inscriptions affiliation et publicité.
- Mentions légales définitives selon la structure choisie.
