#!/usr/bin/env python3
"""Crée ou met à jour l'environnement cloud « Revue MR Nanotera » du compte Claude de ce poste.

Le script appelle l'API interne qu'utilise l'écran de claude.ai/code, avec la connexion
de Claude Code sur ce poste. Cette API n'est pas documentée et peut changer.
Les jetons ne s'affichent jamais : le script montre seulement le nom des variables.

Usage :
  python outils/creer-environnement.py                   # jetons pris sur le poste, vérifiés, puis environnement créé
  python outils/creer-environnement.py --essai           # vérifie les jetons sans rien créer
  python outils/creer-environnement.py --github          # relie aussi le compte GitHub de gh au cloud
  python outils/creer-environnement.py --variables f.env # complète ou remplace les jetons par ceux du fichier
"""
import argparse, base64, json, os, platform, subprocess, sys, urllib.error, urllib.request

NOM = "Revue MR Nanotera"
DOMAINES = [
    "gitlab.bigone.one", "api.bitbucket.org", "bitbucket.org", "bbuseruploads.s3.amazonaws.com",
    "elpev.atlassian.net", "*.dev.bigone.one", "dev.bigone.one",
    "cdn.playwright.dev", "playwright.download.prss.microsoft.com", "playwright.azureedge.net",
]
# Variable de l'environnement cloud -> noms possibles sur le poste, dans l'ordre de préférence
SOURCES = {
    "GITLAB_TOKEN": ["GITLAB_TOKEN", "GITLAB_PERSONAL_ACCESS_TOKEN", "FORMATION_GITLAB_TOKEN"],
    "BITBUCKET_TOKEN": ["BITBUCKET_TOKEN", "BITBUCKET_API_TOKEN", "FORMATION_BITBUCKET_TOKEN"],
    "ATLASSIAN_EMAIL": ["ATLASSIAN_EMAIL", "BITBUCKET_USER_EMAIL", "FORMATION_BITBUCKET_EMAIL", "ATLASSIAN_USER_EMAIL"],
    "ATLASSIAN_TOKEN": ["ATLASSIAN_TOKEN", "JIRA_API_TOKEN", "ATLASSIAN_API_TOKEN"],
}
FIXES = {"GITLAB_URL": "https://gitlab.bigone.one", "ATLASSIAN_URL": "https://elpev.atlassian.net"}


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


def dire(msg):
    print(msg, flush=True)


def variable_du_poste(nom):
    v = os.environ.get(nom)
    if v:
        return v
    if platform.system() == "Windows":  # variable posée après l'ouverture du terminal
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                return winreg.QueryValueEx(k, nom)[0] or None
        except OSError:
            return None
    return None


def lire_fichier(chemin):
    vals = {}
    for ligne in open(chemin, encoding="utf-8"):
        ligne = ligne.strip()
        if ligne and not ligne.startswith("#") and "=" in ligne:
            k, v = ligne.split("=", 1)
            v = v.strip().strip('"').strip("'")
            if v:
                vals[k.strip()] = v
    return vals


def connexion_claude():
    """Jeton OAuth et organisation de la connexion Claude Code de ce poste."""
    dossiers = [os.environ.get("CLAUDE_CONFIG_DIR"), os.path.expanduser("~/.claude")]
    for d in filter(None, dossiers):
        f = os.path.join(d, ".credentials.json")
        if os.path.exists(f):
            c = json.load(open(f, encoding="utf-8")).get("claudeAiOauth")
            if c:
                return c
    if platform.system() == "Darwin":  # macOS range la connexion dans le trousseau
        try:
            brut = subprocess.run(["security", "find-generic-password", "-s", "Claude Code-credentials", "-w"],
                                  capture_output=True, text=True, check=True).stdout
            return json.loads(brut).get("claudeAiOauth")
        except Exception:
            pass
    sys.exit("Connexion Claude introuvable : lance `claude`, tape /login avec ton compte claude.ai, puis relance ce script.")


def appel(methode, chemin, corps=None, c=None):
    entetes = {"Authorization": "Bearer " + c["accessToken"], "anthropic-version": "2023-06-01",
               "anthropic-beta": "ccr-byoc-2025-07-29", "content-type": "application/json"}
    if c.get("organizationUuid"):
        entetes["x-organization-uuid"] = c["organizationUuid"]
    req = urllib.request.Request("https://api.anthropic.com" + chemin, method=methode, headers=entetes,
                                 data=None if corps is None else json.dumps(corps).encode())
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")[:500]


def tester(url, entetes):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=entetes), timeout=20) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception as e:
        return str(e)[:80], None


def basic(email, jeton):
    return {"Authorization": "Basic " + base64.b64encode(f"{email}:{jeton}".encode()).decode()}


def etat(s, d, champ):
    """OK si 200, refus bloquant si l'hôte répond autre chose, simple avertissement s'il est injoignable."""
    if s == 200:
        return f"OK, compte {d.get(champ, '') if isinstance(d, dict) else ''}", True
    if isinstance(s, int):
        return f"REFUSÉ ({s}), jeton à refaire", False
    return f"injoignable depuis ce poste ({s}), non vérifié", True


def verifier(v):
    ok = True
    s, d = tester(v["GITLAB_URL"] + "/api/v4/user", {"PRIVATE-TOKEN": v.get("GITLAB_TOKEN", "")})
    m, b = etat(s, d, "username"); dire("GitLab    : " + m); ok &= b
    if v.get("BITBUCKET_TOKEN") and v.get("ATLASSIAN_EMAIL"):
        s, d = tester("https://api.bitbucket.org/2.0/user", basic(v["ATLASSIAN_EMAIL"], v["BITBUCKET_TOKEN"]))
        m, b = etat(s, d, "display_name"); dire("Bitbucket : " + m); ok &= b
    else:
        dire("Bitbucket : pas de jeton, il ne sert qu'aux PR de la DOSI (facultatif pour BigOne)")
    if v.get("ATLASSIAN_TOKEN") and v.get("ATLASSIAN_EMAIL"):
        s, d = tester(v["ATLASSIAN_URL"] + "/rest/api/3/myself", basic(v["ATLASSIAN_EMAIL"], v["ATLASSIAN_TOKEN"]))
        m, b = etat(s, d, "displayName"); dire("Jira      : " + m); ok &= b
    else:
        dire("Jira      : jeton absent, la revue ne lira pas le ticket (facultatif)")
    return ok


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--nom", default=NOM)
    a.add_argument("--variables", help="fichier KEY=valeur qui complète ou remplace les jetons du poste")
    a.add_argument("--essai", action="store_true", help="vérifie les jetons sans rien créer")
    a.add_argument("--github", action="store_true", help="relie aussi au cloud le compte GitHub connecté dans gh")
    args = a.parse_args()

    v = dict(FIXES)
    for cible, noms in SOURCES.items():
        for n in noms:
            val = variable_du_poste(n)
            if val:
                v[cible] = val
                break
    if args.variables:
        v.update(lire_fichier(args.variables))
    if not v.get("GITLAB_TOKEN"):
        sys.exit("Aucun jeton GitLab trouvé sur le poste (GITLAB_PERSONAL_ACCESS_TOKEN ou FORMATION_GITLAB_TOKEN). "
                 "Mets-le dans un fichier GITLAB_TOKEN=... et relance avec --variables <fichier>.")
    dire("Variables envoyées : " + ", ".join(sorted(v)))
    if not verifier(v):
        sys.exit("Un jeton est refusé : corrige-le avant de créer l'environnement.")
    if args.essai:
        return

    c = connexion_claude()
    if args.github:
        jeton = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True).stdout.strip()
        if not jeton:
            sys.exit("gh n'est pas connecté : lance `gh auth login --web`, puis relance.")
        s, d = appel("POST", "/v1/code/github/import-token", {"token": jeton}, c)
        dire(f"GitHub    : {'relié au cloud' if s == 200 else 'REFUSÉ (' + str(s) + ') ' + str(d)[:200]}")

    s, liste = appel("GET", "/v1/environment_providers", c=c)
    if s == 401:
        sys.exit("Connexion Claude expirée : lance `claude -p ok` pour la rafraîchir, puis relance.")
    if s != 200:
        sys.exit(f"L'API des environnements répond {s} : {liste}")
    existant = next((e for e in liste.get("environments", []) if e.get("name") == args.nom and e.get("state") == "active"), None)
    reseau = {"allowed_hosts": DOMAINES, "allow_default_hosts": True}
    if existant:
        eid = existant["environment_id"]
        s, cur = appel("GET", "/v1/environment_providers/" + eid, c=c)
        cfg = cur["config"]
        anciens = (cfg.get("network_config") or {}).get("allowed_hosts") or []
        reseau["allowed_hosts"] = list(dict.fromkeys(anciens + DOMAINES))
        cfg["environment"] = {**(cfg.get("environment") or {}), **v}
        cfg["network_config"] = reseau
        s, d = appel("POST", "/v1/environment_providers/" + eid,
                     {"name": args.nom, "description": cur.get("description") or "", "config": cfg}, c)
        action = "mis à jour"
    else:
        corps = {"name": args.nom, "kind": "anthropic_cloud",
                 "description": "Pré-revue de MR GitLab et de PR Bitbucket",
                 "config": {"environment_type": "anthropic", "cwd": "/home/user", "init_script": None,
                            "environment": v, "network_config": reseau,
                            "languages": [{"name": "python", "version": "3.11"}, {"name": "node", "version": "20"}]}}
        s, d = appel("POST", "/v1/environment_providers/cloud/create", corps, c)
        action = "créé"
    if s not in (200, 201) or not isinstance(d, dict):
        sys.exit(f"Échec ({s}) : {d}")
    cfg = d.get("config", {})
    dire(f"Environnement {action} : {d.get('name')} ({d.get('environment_id')})")
    dire("Variables dans le cloud : " + ", ".join(sorted(cfg.get("environment") or {})))
    dire("Domaines autorisés : " + ", ".join((cfg.get("network_config") or {}).get("allowed_hosts") or []))


if __name__ == "__main__":
    main()
