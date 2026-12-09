#!/usr/bin/env bash
# Au lancement d'une session dans le cloud, télécharge l'outillage de revue
# depuis GitLab (BigOne) et Bitbucket (DOSI) dans .outillage/, que git ignore.
set -u

[ "${CLAUDE_CODE_REMOTE:-}" = "true" ] || exit 0

racine="${CLAUDE_PROJECT_DIR:-$(pwd)}"
dest="$racine/.outillage"
mkdir -p "$dest"
etat=""

# Outillage BigOne : dossier .claude du dépôt tools/claude_code (projet 21), branche develop
if bash "$racine/outils/api" gitlab "/projects/21/repository/archive.tar.gz?sha=develop&path=.claude" > "$dest/bigone.tgz" \
  && tar tzf "$dest/bigone.tgz" > /dev/null 2>&1; then
  rm -rf "$dest/bigone" && mkdir -p "$dest/bigone"
  tar xzf "$dest/bigone.tgz" -C "$dest/bigone" --strip-components=2
  # Recopie agents, commandes et skills dans le projet, pour que la session puisse les utiliser
  for d in agents commands skills; do mkdir -p "$racine/.claude/$d"; done
  find "$dest/bigone/agents" -name '*.md' -exec cp {} "$racine/.claude/agents/" \; 2>/dev/null
  find "$dest/bigone/commands" -name '*.md' -exec cp {} "$racine/.claude/commands/" \; 2>/dev/null
  cp -r "$dest/bigone/skills/." "$racine/.claude/skills/" 2>/dev/null
  etat="$etat Outillage BigOne chargé dans .outillage/bigone (méthode de revue : .outillage/bigone/commands/bigone/review-mr.md)."
else
  etat="$etat Outillage BigOne NON chargé : GitLab refuse l'accès ou ne répond pas (variable GITLAB_TOKEN ou secret réseau à vérifier)."
fi
rm -f "$dest/bigone.tgz"

# Guide Go de la DOSI : dépôt golang-handbook de l'espace Bitbucket elpev-dev
if [ -n "${BITBUCKET_TOKEN:-}" ]; then auth=(-u "${ATLASSIAN_EMAIL}:${BITBUCKET_TOKEN}"); else auth=(); fi
if curl -sfL --max-time 60 "${auth[@]}" -o "$dest/handbook.tgz" "https://bitbucket.org/elpev-dev/golang-handbook/get/HEAD.tar.gz" \
  && tar tzf "$dest/handbook.tgz" > /dev/null 2>&1; then
  rm -rf "$dest/golang-handbook" && mkdir -p "$dest/golang-handbook"
  tar xzf "$dest/handbook.tgz" -C "$dest/golang-handbook" --strip-components=1
  etat="$etat Guide Go de la DOSI chargé dans .outillage/golang-handbook."
else
  etat="$etat Guide Go de la DOSI NON chargé : Bitbucket refuse l'accès ou ne répond pas (variable BITBUCKET_TOKEN à vérifier)."
fi
rm -f "$dest/handbook.tgz"

# Plugins de la DOSI : marketplace claudecode de l'espace Bitbucket elpev-dev, agents et skills recopiés dans le projet
if curl -sfL --max-time 60 "${auth[@]}" -o "$dest/dosi.tgz" "https://bitbucket.org/elpev-dev/claudecode/get/HEAD.tar.gz" \
  && tar tzf "$dest/dosi.tgz" > /dev/null 2>&1; then
  rm -rf "$dest/dosi" && mkdir -p "$dest/dosi"
  tar xzf "$dest/dosi.tgz" -C "$dest/dosi" --strip-components=1
  for d in agents commands skills; do mkdir -p "$racine/.claude/$d"; done
  for pl in "$dest/dosi/plugins/"*/; do
    find "$pl/agents" -name '*.md' -exec cp {} "$racine/.claude/agents/" \; 2>/dev/null
    find "$pl/commands" -name '*.md' -exec cp {} "$racine/.claude/commands/" \; 2>/dev/null
    [ -d "$pl/skills" ] && cp -r "$pl/skills/." "$racine/.claude/skills/"
  done
  etat="$etat Plugins de la DOSI ($(ls "$dest/dosi/plugins" | tr '\n' ' ')) chargés dans .outillage/dosi, agents et skills recopiés dans le projet."
else
  etat="$etat Plugins de la DOSI NON chargés : Bitbucket refuse l'accès ou ne répond pas."
fi
rm -f "$dest/dosi.tgz"

# Skill de visite guidée (CodeTour et page HTML), le même que dans les plugins bigone et dosi des ateliers
mkdir -p "$racine/.claude/skills/visite-de-revue"
cp "$racine/outils/visite-de-revue/"* "$racine/.claude/skills/visite-de-revue/" && etat="$etat Skill visite-de-revue chargé."

msg="Session cloud de revue.${etat} Applique les règles de CLAUDE.md : lecture seule, rien n'est publié, et les API se lisent avec outils/api."
python3 -c 'import json,sys; print(json.dumps({"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":sys.argv[1]}}))' "$msg"
exit 0
