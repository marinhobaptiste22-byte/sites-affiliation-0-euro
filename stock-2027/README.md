# Stock d'articles 2027 — 365 articles, publication quotidienne

Stock complet de l'année 2027 pour les 5 sites d'affiliation : **365 articles
datés du 2027-01-01 au 2027-12-31, 1 par jour, en rotation sur les 5 sites**
(73 articles par site). Budget 0 €, AdSense uniquement sur ces sites, aucun
lien avec Sentelva, aucun prix, aucun faux test, aucun lien affilié inventé.

## Contenu du dossier

- `<site>/AAAA-MM-JJ-<slug>.md` : les 365 articles, un dossier par site
  (`coach`, `physique-chimie`, `maison-bricolage`, `tech-ia`, `animaux`).
- `inventaire-2027.csv` : inventaire complet, article par article
  (date, site, sujet, angle, audience, slug, titre, description, mots, chemin).
- `inventaire-2027.md` : synthèse de l'inventaire.
- `rapport-qualite.md` : contrôles effectués et limites qualité honnêtes
  (régénéré par `python3 automation/quality_check_stock.py`).

L'article du 2027-01-01 (maison-bricolage, lampe de chantier) est celui déjà
rédigé à la main, repris tel quel. Les 364 autres sont générés par
`automation/generate_stock_2027.py` à partir d'une base de connaissances
spécifique par sujet (`automation/connaissances/`, 75 sujets = 15 par site)
assemblée selon l'angle du jour. Ce n'est pas 365 articles rédigés un par un
à la main : voir le rapport qualité pour la similarité mesurée et ses limites.

Rotation : site et sujet suivent exactement `generate_daily.choose()`
(continuité avec l'existant). Angle et audience, eux, sont assignés de façon
systématique et non par le hash de l'ancien générateur, qui aurait produit
8 slugs en double et 56 doublons sujet+angle sur l'année. Chaque sujet
revient 4 ou 5 fois dans l'année, avec des angles et des audiences tous
différents à chaque occurrence.

## Mécanisme de publication quotidienne (gratuit)

Le stock vit **hors de `sites/`** : rien n'est publié d'avance, et les
365 articles ne partent pas en ligne d'un coup.

Chaque matin, le workflow GitHub Actions existant
(`.github/workflows/publication-matinale.yml`, 05h15 UTC) :

1. lance `python3 automation/publish_from_stock.py` : copie **uniquement**
   l'article daté du jour (Europe/Paris) de `stock-2027/<site>/` vers
   `sites/<site>/articles/<slug>.md`. Jamais un article futur, jamais
   d'écrasement : si le slug existe déjà avec un contenu différent, échec
   explicite (collision à trancher à la main) ; si l'article est déjà
   publié à l'identique, rien à faire. Respecte `automation/STOP`.
   Les articles en retard éventuels (runs manqués) sont signalés en
   avertissement et ne sont rattrapés, un par jour, que les jours sans
   article daté du jour.
2. lance `python3 automation/quality_check.py` (contrôle existant).
3. committe et pousse `sites/` ; Cloudflare Pages déploie comme avant.
4. `build.py` filtre en plus par date (`status: pret` + `source: quotidien`
   + date arrivée, Europe/Paris) : même copié d'avance dans `sites/`, un
   article futur ne serait pas publié avant sa date. Vérifié en local le
   2027-01-01 avec l'article du 02/01 et un article de décembre 2027 copiés
   dans `sites/` : absents du `dist/` généré.

Repli : si le stock n'a aucun article dû (code de sortie 3, par exemple
après le 2027-12-31 une fois les retards rattrapés), le workflow retombe sur
l'ancien `generate_daily.py`. En cas d'erreur réelle (code 1, collision),
aucun repli : le workflow échoue visiblement.

## Activation — ce qui reste à faire (non fait ici)

Rien n'a été poussé ni publié depuis ce stock. Pour activer :

1. **Resynchroniser d'abord la copie locale avec le dépôt GitHub**
   (les articles quotidiens du 27 au 31/12/2026 doivent être présents en
   local, sinon risque de conflit ou de doublon au push).
2. Committer dans le dépôt : `stock-2027/`, `automation/`
   (dont `connaissances/`, `generate_stock_2027.py`,
   `publish_from_stock.py`, `quality_check_stock.py`) et
   `.github/workflows/publication-matinale.yml` mis à jour.
3. Pousser. Le workflow du lendemain matin publiera l'article du jour
   depuis le stock au lieu de générer un article de gabarit.

Attention : si le dépôt GitHub est **public**, le stock committé y est
lisible avant les dates de publication (les sites, eux, ne publient qu'à la
date prévue). Si cette visibilité pose problème, il faut un dépôt privé ou
un autre hébergement du stock, ce qui sort du mécanisme gratuit actuel.

## Régénération et continuation

- Régénérer le stock (avant activation uniquement) :
  `python3 automation/generate_stock_2027.py --force` puis
  `python3 automation/quality_check_stock.py`.
  Après le début des publications, ne pas régénérer : les articles déjà
  publiés différeraient du stock et `publish_from_stock.py` signalerait des
  collisions au lieu d'écraser.
- Pour 2028 : enrichir `automation/connaissances/` (nouveaux sujets ou
  nouveaux angles), adapter l'année dans `generate_stock_2027.py`
  (planning, dossier `stock-2028/`) et pointer `publish_from_stock.py` sur
  le nouveau stock, ou laisser le repli `generate_daily.py` prendre le
  relais en sachant qu'il réintroduit l'ancien gabarit.
- Arrêt complet : créer `automation/STOP` (comme avant).
