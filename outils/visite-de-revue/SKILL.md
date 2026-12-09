---
name: visite-de-revue
description: Écrit la visite guidée d'une revue de PR ou de MR en deux formats à la fois, un CodeTour pour VS Code (.tours/<numéro>.tour) et une page HTML qui s'ouvre dans n'importe quel navigateur (.tours/visite-<numéro>.html), avec la carte des fichiers, le code commenté remarque par remarque et le bilan. À utiliser à la fin de toute revue ou lecture de PR ou de MR, même si on ne l'a pas demandé, et quand on demande « fais-moi un CodeTour », « une visite guidée », « présente-moi la revue », « montre-moi la PR pas à pas ».
---

À la fin d'une revue ou d'une lecture de PR ou de MR, écris les deux fichiers de la visite sans attendre qu'on te le demande : le CodeTour sert à qui a VS Code ou Cursor, et la page HTML à tous les autres, ou pour projeter la revue en réunion. Les deux racontent les mêmes étapes.

## Où écrire

Écris dans le dossier `.tours/` à la racine du dépôt relu, ou du dossier courant s'il n'y a pas de dépôt :

- `.tours/<numéro>.tour`, par exemple `.tours/pr-318.tour` ou `.tours/mr-4604.tour` ;
- `.tours/visite-<numéro>.html`, avec le même numéro.

Ce sont les seuls fichiers que tu écris. Ne les commite pas, ne les publie pas sur la PR ou la MR, et dis au relecteur où ils sont. Si la session est en mode plan, écris-les dès la sortie du mode plan.

## Les étapes

Reprends la revue que tu viens de faire, sans en inventer :

1. une étape par remarque (bloquante, problème, suggestion, détail), au fichier et à la ligne où elle porte ;
2. une étape « À lire » pour chaque endroit qui aide à comprendre la PR, dans l'ordre où elle se lit (l'intention, l'entrée du changement, puis ce qui en découle) ;
3. une étape « Conforme » quand un critère du ticket est vérifié dans le code, si la revue a confronté le ticket au diff.

Range les étapes dans l'ordre de lecture de la PR, pas par gravité, car le bilan de la page HTML les regroupe déjà par gravité. Vise de 5 à 15 étapes.

Pour chaque étape avec un fichier, prends le vrai code dans la version relue (la tête de la PR) : `git show <tête>:<chemin>` dans un clone, ou l'API de GitLab ou de Bitbucket. Garde de 8 à 25 lignes autour de la ligne visée. Ne recopie jamais du code de mémoire.

## La page HTML

La page se construit à partir du gabarit `${CLAUDE_PROJECT_DIR}/.claude/skills/visite-de-revue/gabarit.html`, dans lequel tu ne changes rien d'autre que les données.

1. Écris les données dans `.tours/visite-<numéro>.json`, au format ci-dessous.
2. Assemble la page avec Bash (Git Bash sous Windows, ou le terminal sous macOS et Linux) :

```bash
sed -e 's#</#<\\/#g' -e 's#<!--#<\\u0021--#g' .tours/visite-<numéro>.json > .tours/visite-<numéro>.sur.json
sed -e '/@@VISITE@@/{' -e 'r .tours/visite-<numéro>.sur.json' -e 'd' -e '}' "${CLAUDE_PROJECT_DIR}/.claude/skills/visite-de-revue/gabarit.html" > .tours/visite-<numéro>.html
```

3. Vérifie que la ligne `@@VISITE@@` a disparu (`grep -c @@VISITE@@ .tours/visite-<numéro>.html` doit donner 0), puis supprime les deux fichiers JSON. La première commande protège les balises du code (un `</script>` de Svelte, par exemple), qui couperaient sinon la page.

Si la commande `sed` n'est pas disponible, lis le gabarit et écris la page entière en remplaçant la seule ligne `@@VISITE@@` par les données, où chaque `</` devient `<\/`.

Le format des données :

```json
{
  "titre": "Ce que change la PR, en une phrase",
  "sousTitre": "Revue de la PR 318 de <dépôt>",
  "plateforme": "bitbucket",
  "lien": "https://bitbucket.org/<espace>/<dépôt>/pull-requests/318",
  "libelle": "PR 318 de <dépôt>",
  "ticket": {"cle": "<clé>", "lien": "https://<site>.atlassian.net/browse/<clé>", "resume": "Résumé du ticket"},
  "branche": "<branche de la PR>",
  "commit": "3f2a91c",
  "date": "09/12/2026",
  "resume": "Ce que fait la PR, en 2 ou 3 phrases.",
  "verdict": "Le verdict de la revue, en une phrase",
  "conclusion": "Facultatif : ce qui reste à faire avant de fusionner.",
  "couches": [
    {"nom": "Lecture du fichier client", "fichiers": ["internal/import/reader.go"]},
    {"nom": "Tests", "fichiers": ["internal/import/reader_test.go"]}
  ],
  "etapes": [
    {
      "gravite": "probleme",
      "titre": "La remarque, dite comme un fait, en une phrase",
      "fichier": "internal/import/reader.go",
      "ligne": 142,
      "debut": 130,
      "lignes": ["141-143"],
      "code": "les lignes du fichier, à partir de la ligne 130, séparées par \n",
      "explication": "Ce qui se passe, pourquoi c'est un problème et ce qu'il faut faire, en 2 à 4 phrases.",
      "commentaire": "Facultatif : le texte exact que le relecteur peut coller sur la PR.",
      "lien": "Facultatif : l'adresse de la ligne dans le diff de la PR"
    }
  ]
}
```

`plateforme` vaut `gitlab`, `bitbucket` ou `github`. `gravite` vaut `bloquant`, `probleme`, `suggestion`, `nit`, `lecture` ou `ok`. `couches` range les fichiers de la PR par rôle (par exemple l'API, le métier, l'interface, les tests, la configuration), dans l'ordre de lecture. Pour montrer un morceau du diff plutôt que le fichier, mets `"diff": true` et commence chaque ligne de `code` par `+`, `-` ou une espace. Une étape sans fichier (une remarque d'ensemble) garde seulement `gravite`, `titre` et `explication`.

## Le CodeTour

Écris `.tours/<numéro>.tour` avec les mêmes étapes :

```json
{
  "$schema": "https://aka.ms/codetour-schema",
  "title": "<titre>",
  "description": "<résumé et verdict>",
  "ref": "<commit complet de la tête de la PR>",
  "isPrimary": false,
  "steps": [
    {"title": "Présentation", "description": "<résumé, ticket, verdict>"},
    {"title": "<Gravité> : <titre>", "file": "<chemin depuis la racine du dépôt>", "line": 142, "description": "<explication en Markdown, puis le commentaire à publier>"}
  ]
}
```

La première étape n'a pas de fichier et présente la PR. Écris le chemin avec des `/`, depuis la racine du dépôt, et la ligne dans la version relue.

## Ce que tu dis à la fin

Termine en donnant les deux chemins et la façon de les ouvrir :

- la page HTML s'ouvre d'un double-clic dans le navigateur, et se parcourt avec les flèches, un clic ou la touche F pour le plein écran ;
- le CodeTour demande l'extension CodeTour de VS Code (ou de Cursor) et le dépôt ouvert sur la branche de la PR, puis la commande « CodeTour: Start Tour ».
