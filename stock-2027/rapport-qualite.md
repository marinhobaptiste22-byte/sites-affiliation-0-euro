# Rapport qualité du stock 2027

- Articles contrôlés : 365 (dates 2027-01-01 à 2027-12-31, une par jour).
- Répartition par site : {'animaux': 73, 'coach': 73, 'maison-bricolage': 73, 'physique-chimie': 73, 'tech-ia': 73}.
- Mots par article : min 1253, médiane 1377, max 1841, moyenne 1378 ; articles sous 1 300 mots : 21.
- Titres : 365 uniques, longueur 49-115 caractères.
- Descriptions : 365 uniques, longueur 94-185 caractères.
- Slugs : 365 uniques, cohérents avec sujet/angle/audience.
- Chaque sujet (15 par site) revient 4 ou 5 fois dans l'année (73 articles par site), avec des angles et des audiences tous différents à chaque occurrence.
- Formulations interdites recherchées (faux test, prix chiffré, lien, fausse expérience, fausse statistique) : aucune trouvée.

## Similarité textuelle (Jaccard, shingles de 8 mots)

- Même sujet, angles différents (710 paires) : moyenne 0.226, max 0.472.
- Articles quelconques, échantillon déterministe (365 paires) : moyenne 0.080, max 0.211.
- Référence ancien gabarit generate_daily.py (2 sujets différents, même site) : 0.942.

Lecture honnête : le stock est généré à partir d'une base de connaissances spécifique par sujet assemblée selon l'angle du jour, avec variantes de structure, d'introduction, de titre et de description. Ce n'est pas 365 articles rédigés un par un à la main. La similarité résiduelle vient des sections génériques (budget, checklist, FAQ générales) et du socle commun des articles d'un même sujet. Elle reste très inférieure à celle de l'ancien gabarit, où seul le sujet changeait d'un article à l'autre.

## Erreurs

- Aucune.

## Avertissements

- Aucun.
