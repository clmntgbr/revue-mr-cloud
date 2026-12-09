# Pré-revue de MR et de PR dans le cloud de Claude Code

Claude Code peut travailler dans une machine d'Anthropic, depuis claude.ai/code, sans que l'ordinateur reste allumé. Ces sessions démarrent depuis un dépôt GitHub, alors que le code de Nanotera est sur GitLab et sur Bitbucket. Ce dépôt GitHub sert donc seulement d'amorce : il apporte les consignes, deux petits outils de lecture des API et de clonage, et un hook qui charge l'outillage des équipes au lancement. La session lit ensuite les MR et les PR par les API de GitLab, de Bitbucket et de Jira, avec vos propres jetons, rangés dans l'environnement cloud.

## Ce que fait une session

1. La machine démarre avec ce dépôt (Ubuntu, environ 4 processeurs, 16 Go de RAM et 30 Go de disque, avec git, curl, jq, Go, PHP et Node déjà installés).
2. Au lancement, un hook télécharge depuis GitLab le dossier `.claude` de `tools/claude_code`, donc la commande `review-mr` de l'équipe telle qu'elle est aujourd'hui sur `develop`, et le guide Go de la DOSI depuis Bitbucket.
3. Claude relit la MR avec la méthode de `review-mr`, en remplaçant les appels au connecteur GitLab par l'API, et il écrit la revue dans un fichier au lieu de la publier.
4. Le relecteur lit la revue dans claude.ai/code, garde ce qu'il veut et le publie lui-même. Les 2 validations humaines restent.

L'outil `outils/api` ne fait que des lectures, et `outils/cloner` clone la branche d'une MR sans écrire le jeton dans le dépôt cloné.

## Préparer le dépôt et le compte (une fois)

1. Copiez ce dépôt dans votre compte GitHub, en privé.
2. Reliez GitHub à votre compte Claude : dans un terminal où `gh` est connecté à ce compte GitHub, lancez `claude` puis tapez `/web-setup`. Le cloud lit GitHub avec un seul compte à la fois.

## Créer l'environnement (environ 10 minutes)

Dans claude.ai/code, ouvrez le sélecteur d'environnement, sous la zone de message, et créez un environnement nommé `Revue MR Nanotera`.

1. Dans **Network access**, choisissez **Limited**, laissez **Allow package managers** coché et ajoutez dans **Allowed domains**, un par ligne :
   ```text
   gitlab.bigone.one
   api.bitbucket.org
   bitbucket.org
   bbuseruploads.s3.amazonaws.com
   elpev.atlassian.net
   ```
2. Dans **Environment variables**, collez ces lignes avec vos valeurs :
   ```text
   GITLAB_URL=https://gitlab.bigone.one
   GITLAB_TOKEN=<jeton GitLab personnel, portées read_api et read_repository>
   ATLASSIAN_URL=https://elpev.atlassian.net
   ATLASSIAN_EMAIL=<votre adresse Atlassian>
   ATLASSIAN_TOKEN=<jeton d'API Atlassian>
   BITBUCKET_TOKEN=<jeton d'API Bitbucket, portées read: seulement>
   ```
   La machine voit ces valeurs. C'est pour cela que les jetons n'ont que des droits de lecture quand l'outil le permet.
3. Laissez le script d'installation vide, puis enregistrez.

## Vérifier l'environnement (1 minute)

Avant la première revue, lancez une session sur votre copie du dépôt, dans l'environnement `Revue MR Nanotera`, avec cette consigne :

```text
Vérifie l'environnement sans rien modifier. Recopie ce que le hook de lancement a dit
sur l'outillage chargé, puis donne le résultat de ces appels :
bash outils/api gitlab /version
bash outils/api bitbucket "/repositories/elpev-dev?pagelen=3" | jq -r '.values[].slug'
bash outils/api jira /myself | jq -r .displayName
```

Si les 3 appels répondent et que le hook dit avoir chargé l'outillage BigOne et le guide Go, tout est prêt. Une erreur sur un seul hôte désigne son jeton à refaire, et l'absence de réponse un domaine qui manque dans la liste.

## Lancer une revue ponctuelle

Dans claude.ai/code, choisissez votre copie du dépôt et l'environnement `Revue MR Nanotera`, puis demandez par exemple :

```text
Relis la MR !<numéro> de nanotera/bigone/onepac avec la méthode de review-mr.
Écris la revue dans revues/onepac-<numéro>.md sans rien publier.
```

```text
Relis la PR <numéro> du dépôt <dépôt> de l'espace Bitbucket elpev-dev, avec le ticket Jira qu'elle cite.
Écris la revue dans revues/<dépôt>-<numéro>.md sans rien publier.
```

## Programmer la pré-revue du matin

Dans claude.ai/code, ouvrez les tâches planifiées (ou tapez `/schedule` dans Claude Code) et créez une tâche sur votre copie du dépôt et l'environnement `Revue MR Nanotera`, à 7 h du lundi au vendredi, avec cette consigne :

```text
Liste les MR ouvertes du groupe nanotera/bigone qui ne sont pas en brouillon et qui ont été
mises à jour depuis 24 heures :
bash outils/api gitlab "/groups/nanotera%2Fbigone/merge_requests?state=opened&wip=no&updated_after=<hier>&per_page=50"
Garde les 3 plus récentes. Relis chacune avec la méthode de review-mr, en suivant CLAUDE.md,
et écris chaque revue dans revues/. Ne publie rien. Termine par le tableau récapitulatif.
```

La tâche tourne sous le compte de la personne qui l'a créée et compte dans son forfait. Chaque matin, la session et ses revues apparaissent dans claude.ai/code.

## Les limites à connaître

- La session lit par les API et ne modifie rien chez Nanotera. Elle ne clone pas les dépôts GitLab ou Bitbucket.
- Les tâches planifiées tournent au plus une fois par heure, et aucune ne se déclenche sur un événement GitLab ou Bitbucket.
- La revue reste dans la session. Pour la publier sur la MR, le relecteur la colle lui-même dans GitLab ou Bitbucket.
