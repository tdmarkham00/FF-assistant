"""Yahoo Fantasy API connection test (read-only, standard library only).

Steps:
  python scripts/yahoo_test.py url            # print the Yahoo sign-in link
  python scripts/yahoo_test.py exchange CODE  # trade the code for a token (saved to token.json)
  python scripts/yahoo_test.py test           # list your NFL leagues, teams and first roster

Reads YAHOO_CLIENT_ID / YAHOO_CLIENT_SECRET (and optional YAHOO_REDIRECT_URI) from .env.
token.json and .env are git-ignored. Nothing here writes to Yahoo.
"""
import base64
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKEN_FILE = ROOT / "token.json"
AUTH_URL = "https://api.login.yahoo.com/oauth2/request_auth"
TOKEN_URL = "https://api.login.yahoo.com/oauth2/get_token"
API = "https://fantasysports.yahooapis.com/fantasy/v2"


def load_env():
    env = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    env.setdefault("YAHOO_REDIRECT_URI", "https://localhost:8080")
    return env


def token_request(env, form):
    basic = base64.b64encode(
        f"{env['YAHOO_CLIENT_ID']}:{env['YAHOO_CLIENT_SECRET']}".encode()
    ).decode()
    req = urllib.request.Request(
        TOKEN_URL,
        data=urllib.parse.urlencode(form).encode(),
        headers={"Authorization": f"Basic {basic}",
                 "Content-Type": "application/x-www-form-urlencoded"},
    )
    try:
        with urllib.request.urlopen(req) as r:
            tok = json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Token request failed ({e.code}): {e.read().decode(errors='replace')}")
    tok["expires_at"] = time.time() + int(tok.get("expires_in", 3600)) - 60
    TOKEN_FILE.write_text(json.dumps(tok, indent=2), encoding="utf-8")
    return tok


def get_token(env):
    if not TOKEN_FILE.exists():
        sys.exit("No token.json yet. Run the 'url' and 'exchange' steps first.")
    tok = json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
    if time.time() >= tok.get("expires_at", 0):
        tok = token_request(env, {"grant_type": "refresh_token",
                                  "refresh_token": tok["refresh_token"],
                                  "redirect_uri": env["YAHOO_REDIRECT_URI"]})
    return tok["access_token"]


def api_get(env, path):
    sep = "&" if "?" in path else "?"
    req = urllib.request.Request(f"{API}/{path}{sep}format=json",
                                 headers={"Authorization": f"Bearer {get_token(env)}"})
    try:
        with urllib.request.urlopen(req) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"API call failed ({e.code}) on {path}: {e.read().decode(errors='replace')[:500]}")


def find(obj, key):
    """Every value stored under `key` anywhere in Yahoo's nested JSON."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == key:
                yield v
            yield from find(v, key)
    elif isinstance(obj, list):
        for v in obj:
            yield from find(v, key)


def flat(v):
    """Merge Yahoo's list-of-single-key-dicts into one dict (top level only)."""
    out, stack = {}, [v]
    while stack:
        x = stack.pop(0)
        if isinstance(x, list):
            stack[:0] = x
        elif isinstance(x, dict):
            for k, val in x.items():
                out.setdefault(k, val)
    return out


def cmd_url(env):
    q = urllib.parse.urlencode({"client_id": env["YAHOO_CLIENT_ID"],
                                "redirect_uri": env["YAHOO_REDIRECT_URI"],
                                "response_type": "code"})
    print(f"{AUTH_URL}?{q}")


def cmd_exchange(env, code):
    token_request(env, {"grant_type": "authorization_code", "code": code,
                        "redirect_uri": env["YAHOO_REDIRECT_URI"]})
    print("Token saved to token.json")


def cmd_test(env):
    data = api_get(env, "users;use_login=1/games;game_keys=nfl/teams")
    teams = [flat(t) for t in find(data, "team")]
    if not teams:
        print("Signed in, but no NFL teams found on this Yahoo account for the current season.")
        return
    print(f"Found {len(teams)} NFL team(s):")
    for t in teams:
        print(f"  {t.get('name')}  [{t.get('team_key')}]")

    team_key = teams[0]["team_key"]
    league_key = team_key.split(".t.")[0]
    league = flat(next(find(api_get(env, f"league/{league_key}/settings"), "league"), {}))
    print(f"\nLeague: {league.get('name')}  [{league_key}]  "
          f"week {league.get('current_week')}, {league.get('num_teams')} teams, "
          f"scoring: {league.get('scoring_type')}")

    roster = api_get(env, f"team/{team_key}/roster")
    print(f"\nRoster for {teams[0].get('name')}:")
    for p in find(roster, "player"):
        info = flat(p)
        name = (info.get("name") or {}).get("full", "?")
        slot = flat(info.get("selected_position", {})).get("position", "?")
        status = info.get("status", "")
        print(f"  {slot:<5} {name:<28} {info.get('display_position', ''):<6} "
              f"{info.get('editorial_team_abbr', ''):<4} {status}")


if __name__ == "__main__":
    env = load_env()
    args = sys.argv[1:]
    if args[:1] == ["url"]:
        cmd_url(env)
    elif args[:1] == ["exchange"] and len(args) == 2:
        cmd_exchange(env, args[1])
    elif args[:1] == ["test"]:
        cmd_test(env)
    else:
        print(__doc__)
