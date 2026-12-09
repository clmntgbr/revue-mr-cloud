# Pré-revue de MR et de PR dans le cloud

Ce dépôt ne contient pas de code. Il sert d'amorce à une session Claude Code dans le cloud d'Anthropic, qui relit des merge requests de GitLab (BigOne) et des pull requests de Bitbucket (DOSI). Le code relu reste chez Nanotera : la session le lit par les API, au moment de la revue.

## Les règles

- La session est en lecture seule. Elle ne publie rien, n'approuve rien, ne résout aucun fil et ne pousse rien, ni sur GitLab, ni sur Bitbucket, ni sur Jira. Sur ce dépôt GitHub, elle pousse seulement la branche de livraison décrite plus bas. Le jeton GitLab n'a que des droits de lecture.
- La revue est une pré-revue. Les 2 validations humaines restent obligatoires pour fusionner, et c'est le relecteur qui décide de ce qu'il publie.
- Lis les API avec `bash outils/api gitlab|bitbucket|jira <chemin>`, qui ne fait que des GET et ajoute lui-même les identifiants de l'environnement. N'affiche pas la valeur d'un jeton dans la revue.
- Si une API répond 401 ou 403, ou si un hôte ne répond pas, dis-le en une phrase et arrête-toi. Ne contourne pas.
- Écris chaque revue dans `revues/<dépôt>-<numéro>.md`, en français. Ce dossier n'est jamais commité.
- Pour lire le code en entier et lancer les tests, clone la branche de la MR avec `bash outils/cloner gitlab <chemin du projet> <branche> /tmp/<dossier>` ou `bash outils/cloner bitbucket <dépôt> <branche> /tmp/<dossier>`.
- Pour OnePac, utilise Node 24 (`export PATH=/opt/node24/bin:$PATH`) et installe avec `NPM_TOKEN="$GITLAB_TOKEN" yarn install --frozen-lockfile`. Si le paquet privé `@maracuja/editor-sdk` répond 404, retire-le de `libs/ui/package.json` dans le clone puis installe avec `yarn install --ignore-scripts`, et dis-le dans la revue. Sans ce paquet, jest et tsc ne tournent pas sur OnePac : lance seulement eslint sur les fichiers de la MR et dis en une ligne que les tests n'ont pas pu tourner.

## L'outillage chargé au lancement

Au lancement, un hook télécharge l'outillage dans `.outillage/` et te dit ce qu'il a pu charger.

- BigOne : `.outillage/bigone/` est le dossier `.claude` du dépôt `tools/claude_code` de l'équipe (branche `develop`). La méthode de revue est `.outillage/bigone/commands/bigone/review-mr.md`, et les fiches de convention sont sous `.outillage/bigone/skills/`.
- DOSI : `.outillage/golang-handbook/` est le guide Go de l'équipe, quand il a pu être chargé.

Si le hook dit que l'outillage BigOne n'est pas chargé, lis toi-même la méthode : `bash outils/api gitlab "/projects/21/repository/files/.claude%2Fcommands%2Fbigone%2Freview-mr.md/raw?ref=develop"`.

## Relire une MR de BigOne (GitLab)

Lis `.outillage/bigone/commands/bigone/review-mr.md` et applique sa méthode (mode 1, revue complète), avec deux changements.

1. Les outils `mcp__gitlab__*` et `mcp__atlassian__*` n'existent pas ici. Remplace chaque appel de lecture par l'API REST :

| Outil de la méthode | Appel |
|---|---|
| `get_current_user` | ne l'appelle pas : la session n'a pas d'identité de relecteur, considère que c'est une première revue |
| `list_merge_requests` | `bash outils/api gitlab "/projects/<projet>/merge_requests?state=opened&per_page=50"` |
| `get_merge_request` | `bash outils/api gitlab "/projects/<projet>/merge_requests/<iid>"` |
| `get_merge_request_changes` | `bash outils/api gitlab "/projects/<projet>/merge_requests/<iid>/diffs?per_page=100"` (page suivante avec `&page=2`) |
| `list_merge_request_discussions` | `bash outils/api gitlab "/projects/<projet>/merge_requests/<iid>/discussions?per_page=100"` |
| lire un fichier entier | `bash outils/api gitlab "/projects/<projet>/repository/files/<chemin encodé>/raw?ref=<branche>"` |
| `getJiraIssue` | `bash outils/api jira "/issue/<clé>?fields=summary,description,status,issuetype"` |

`<projet>` est le chemin encodé, par exemple `nanotera%2Fbigone%2Fbigdata`, et `<iid>` le numéro de la MR. Filtre les réponses avec `jq`.

2. Là où la méthode publie (`create_merge_request_note`, `create_merge_request_discussion`, `resolve_merge_request_discussion`, `approve`), n'appelle rien. Écris à la place, dans le fichier de revue, le résumé général puis chaque commentaire avec le fichier, la ligne, la sévérité et le texte exact que le relecteur pourra coller dans GitLab.

## Vérifier OnePac sans app de revue

Les apps de revue de BigOne passent par la connexion Microsoft de Nanotera, et les tests ne s'installent pas sans le paquet privé `@maracuja/editor-sdk`. Le pipeline de la MR a déjà fait ce travail, alors sers-t'en.

1. Lis les jobs du dernier pipeline de la MR (`/projects/<projet>/pipelines/<id>/jobs`). Les journaux de `test-mr`, `lint-mr` et `build-web-mr` se lisent par `/projects/<projet>/jobs/<id>/trace` : cite les résultats des tests que la MR ajoute ou touche, avec leur nom.
2. Récupère les artefacts avec `bash outils/artefact <projet encodé> <id du job> /tmp/<nom>.zip`. Celui de `generate_interfaces` contient `src/utils/codeGen/generatedEnums.ts` et `generatedInterfaces.ts`, à copier dans le clone. Celui de `build-web-mr` contient le front compilé de la MR, dans `apps/onepac-web/build/`.
3. Ouvre ce front compilé dans Chromium avec Playwright (navigateurs dans `/opt/pw-browsers`, installe le paquet `playwright` dans `/tmp` si besoin). Sers ses fichiers avec `page.route` sous l'adresse de l'app de revue (`https://<branche en minuscules, non alphanumériques remplacés par ->-v2-opw.dev.bigone.one`), et réponds toi-même à `/env.js` (`window.env = {...}` avec `REACT_APP_API_ENDPOINT` et `REACT_APP_BIG_DATA_API`). Simule les réponses de ces deux API avec `page.route`, en lisant dans le code du clone la forme exacte de l'utilisateur connecté, de son rôle et de ses permissions, et laisse le reste répondre vide.
4. Pour chaque rôle de la matrice d'accès (admin, integrator, pac, shop, avec et sans les permissions en jeu), ouvre la page touchée par la MR, fais une capture d'écran et note ce qui s'affiche. Range les captures dans `revues/<dépôt>-<numéro>/` et dis dans la revue que l'API était simulée.

## Relire une PR de la DOSI (Bitbucket)

- Liste des PR ouvertes d'un dépôt : `bash outils/api bitbucket "/repositories/elpev-dev/<dépôt>/pullrequests?state=OPEN"`
- Description de la PR : `bash outils/api bitbucket "/repositories/elpev-dev/<dépôt>/pullrequests/<id>"`
- Diff : `bash outils/api bitbucket "/repositories/elpev-dev/<dépôt>/pullrequests/<id>/diff"`
- Fichier entier : `bash outils/api bitbucket "/repositories/elpev-dev/<dépôt>/src/<commit>/<chemin>"`
- Ticket Jira cité dans la PR : même appel que pour BigOne.

Relis avec le guide Go de `.outillage/golang-handbook/` quand il est là, et avec le `CLAUDE.md` ou le `CONTRIBUTING.md` du dépôt relu, lus par l'API. Compare le diff à la description de la PR et au ticket. Préfixe chaque remarque par `bloquant:`, `probleme:`, `suggestion:` ou `nit:`, avec le fichier et la ligne, et termine par un verdict en une phrase.

## La visite guidée et la livraison

À la fin de chaque revue, applique le skill `visite-de-revue`, avec une différence : écris le CodeTour et la page HTML dans `revues/<dépôt>-<numéro>/` (par exemple `revues/onepac-4604/mr-4604.tour` et `revues/onepac-4604/visite-mr-4604.html`) au lieu du dossier `.tours/` du clone, que la session efface en se terminant. Le gabarit est `.claude/skills/visite-de-revue/gabarit.html` à la racine de ce dépôt.

Ensuite, livre la revue sur ce dépôt GitHub, qui est privé et appartient à la personne qui lance la session : crée la branche `claude/revue-<dépôt>-<numéro>`, ajoute le compte rendu et son dossier avec `git add -f revues/<dépôt>-<numéro>.md revues/<dépôt>-<numéro>/`, committe et pousse cette branche seulement. Donne à la fin le lien de la page HTML sur GitHub, construit avec le propriétaire et le nom du dépôt lus dans `git remote get-url origin` (`https://github.com/<propriétaire>/<nom du dépôt>/blob/<branche>/revues/<dépôt>-<numéro>/visite-<numéro>.html`), et dis qu'elle s'ouvre dans le navigateur une fois téléchargée.

## La forme de chaque revue

En tête du fichier : le lien de la MR ou de la PR, le ticket, la branche, le commit relu et la date. Ensuite : ce que la MR fait selon le ticket, la confrontation de chaque critère du ticket au diff, les remarques classées de la plus grave à la plus légère, puis le verdict. Termine ta réponse dans la conversation par un tableau court qui donne, pour chaque MR relue, le nombre de remarques bloquantes, le verdict et le fichier de revue.
