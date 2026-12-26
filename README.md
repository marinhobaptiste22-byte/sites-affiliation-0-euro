# Setup sites affiliation 0 €

Lire d'abord `VISION-GLOBALE.md`.

## Voir les sites en local

```bash
python3 build.py --preview
```

Les sorties sont générées dans `dist/`, un dossier par site. Le mode preview inclut les brouillons pour la vision locale.

## Publier

```bash
python3 build.py
```

Seuls les articles avec `status: pret` et une date arrivée sont inclus. Un article est généré chaque jour en rotation sur les 5 sites. Les anciens articles de départ ne sont pas publiés.

## Ajouter un article

1. Copier `templates/article-modele.md` dans `sites/<site>/articles/`.
2. Rédiger ou générer le brouillon avec `templates/prompt-redaction.md`.
3. Relecture facultative avec `templates/checklist-5-minutes.md`.
4. Lancer `python3 automation/quality_check.py`.
5. Laisser le build matinal publier à la date prévue, une fois l'automatisation branchée.

## Règles

- Budget 0 €, maximum 10 € à vie.
- Aucun contenu copié entre sites.
- Aucun faux test produit.
- Publication automatique après contrôle qualité ; relecture facultative.
- Projet secondaire : ne jamais prendre le temps de Strata ou des cours.
