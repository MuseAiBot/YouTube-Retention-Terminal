#!/usr/bin/env python3
"""YouTube Retention Terminal.

Retention only, from the terminal. No opening YouTube Studio, no clicking.

You sign in one time yourself in your own browser to give permission.
After that this program pulls retention and views by itself using the
official YouTube Analytics API. It never sees or stores your password.
Only a refresh token is stored, locally, outside this repo, mode 600.

It cannot do everything Studio does. Numbers only: retention and views.

Commands:
    python3 retention.py demo                 sample data, no sign-in
    python3 retention.py auth                 one-time sign-in (you do it)
    python3 retention.py report --days 28     ranked retention + views
    python3 retention.py curve VIDEO_ID       retention curve for one video

Setup (one time, in Google Cloud Console, signed in as yourself):
    1. Create a Personal mode project as the account that owns the channel.
       Personal mode needs no verification and has no 7-day token expiry.
       Fallback: External app, publish to In production before sign-in,
       because Testing mode refresh tokens expire after 7 days.
    2. Enable "YouTube Analytics API" and "YouTube Data API v3".
    3. Create an OAuth client ID, type Desktop app.
    5. Download the JSON, save it as:
         ~/.config/youtube-retention-terminal/client_secrets.json
    6. Run: python3 retention.py auth
"""

import argparse
import base64
import hashlib
import json
import os
import secrets
import sys
import urllib.parse
import urllib.request
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SCOPES = [
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/youtube.readonly",
]
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
ANALYTICS_URL = "https://youtubeanalytics.googleapis.com/v2/reports"
VIDEOS_URL = "https://www.googleapis.com/youtube/v3/videos"
CONFIG_DIR = Path.home() / ".config" / "youtube-retention-terminal"
CLIENT_SECRETS = CONFIG_DIR / "client_secrets.json"
TOKEN_FILE = CONFIG_DIR / "token.json"
REDIRECT_PORT = 8765
DEFAULT_MIN_VIEWS = 10


# ---------------------------------------------------------------- ranking

def split_ranked(videos, min_views=DEFAULT_MIN_VIEWS):
    """Split videos into (ranked, thin).

    Ranked: at least min_views views and a retention figure present.
    Sorted by retention percent, highest first. Ties: more views first.
    Thin: everything else. Thin extremes are not meaningful, high or low.
    Each video is a dict with title, views, retention (percent or None).
    """
    ranked, thin = [], []
    for v in videos:
        if v.get("retention") is not None and (v.get("views") or 0) >= min_views:
            ranked.append(v)
        else:
            thin.append(v)
    ranked.sort(key=lambda v: (-v["retention"], -(v.get("views") or 0)))
    thin.sort(key=lambda v: -(v.get("views") or 0))
    return ranked, thin


def format_report(videos, min_views=DEFAULT_MIN_VIEWS, heading="Retention"):
    ranked, thin = split_ranked(videos, min_views)
    lines = [heading, ""]
    lines.append(f"Ranked (real audience, {min_views}+ views):")
    if not ranked:
        lines.append("  (none)")
    for i, v in enumerate(ranked, 1):
        lines.append(
            f"  {i:>3}. {v['retention']:5.1f}%  {v['views']:>7,} views  {v['title']}"
        )
    lines.append("")
    lines.append(f"Thin samples, not meaningful (under {min_views} views):")
    if not thin:
        lines.append("  (none)")
    for v in thin:
        ret = f"{v['retention']:5.1f}%" if v.get("retention") is not None else "    - "
        lines.append(f"       {ret}  {v.get('views') or 0:>7,} views  {v['title']}")
    return "\n".join(lines)


SAMPLE_VIDEOS = [
    {"title": "SAMPLE JiDion reaction", "views": 412, "retention": 90.5},
    {"title": "SAMPLE Muse AI Social workflow", "views": 96, "retention": 99.0},
    {"title": "SAMPLE desktop browser video", "views": 35, "retention": 45.3},
    {"title": "SAMPLE GTA 6 sucks", "views": 128, "retention": 71.2},
    {"title": "SAMPLE one viewer stayed", "views": 1, "retention": 100.0},
    {"title": "SAMPLE one viewer left", "views": 1, "retention": 0.0},
    {"title": "SAMPLE new upload", "views": 3, "retention": 66.7},
]


# ---------------------------------------------------------------- oauth

def load_client():
    if not CLIENT_SECRETS.exists():
        sys.exit(
            f"Missing {CLIENT_SECRETS}\n"
            "Create a Desktop OAuth client in Google Cloud Console, "
            "download its JSON, and save it at that path. See README."
        )
    data = json.loads(CLIENT_SECRETS.read_text())
    node = data.get("installed") or data.get("web") or {}
    if not node.get("client_id"):
        sys.exit("client_secrets.json has no client_id. Re-download it.")
    return node["client_id"], node.get("client_secret", "")


def save_token(token):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(CONFIG_DIR, 0o700)
    TOKEN_FILE.write_text(json.dumps(token))
    os.chmod(TOKEN_FILE, 0o600)


def post_form(url, fields):
    body = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request(url, data=body, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


def cmd_auth():
    """One-time sign-in. You sign in yourself in your own browser."""
    client_id, client_secret = load_client()
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(48)).decode().rstrip("=")
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()
    ).decode().rstrip("=")
    state = secrets.token_urlsafe(16)
    redirect = f"http://127.0.0.1:{REDIRECT_PORT}/"
    params = {
        "client_id": client_id,
        "redirect_uri": redirect,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    url = AUTH_URL + "?" + urllib.parse.urlencode(params)
    print("Open this link in your own browser and sign in yourself:")
    print(url)
    print("Waiting for Google to send you back to this terminal...")

    result = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            result.update({k: v[0] for k, v in q.items()})
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<h1>Done. Close this tab, back to the terminal.</h1>")

        def log_message(self, *args):
            pass

    HTTPServer(("127.0.0.1", REDIRECT_PORT), Handler).handle_request()
    if result.get("state") != state or "code" not in result:
        sys.exit(f"Sign-in did not complete: {result.get('error', 'no code returned')}")
    token = post_form(TOKEN_URL, {
        "code": result["code"],
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect,
        "grant_type": "authorization_code",
        "code_verifier": verifier,
    })
    if "refresh_token" not in token:
        sys.exit("Google returned no refresh token. Run auth again.")
    granted = set(token.get("scope", "").split())
    if granted and not set(SCOPES) <= granted:
        sys.exit("Not all read-only scopes were granted. Run auth again and approve both.")
    save_token(token)
    print(f"Signed in. Token saved to {TOKEN_FILE} (mode 600, outside the repo).")
    print("Now run: python3 retention.py report --days 28")


def access_token():
    if not TOKEN_FILE.exists():
        sys.exit("Not signed in yet. Run: python3 retention.py auth")
    token = json.loads(TOKEN_FILE.read_text())
    client_id, client_secret = load_client()
    try:
        fresh = post_form(TOKEN_URL, {
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": token["refresh_token"],
            "grant_type": "refresh_token",
        })
    except Exception:
        sys.exit("Sign-in expired or was revoked. Run: python3 retention.py auth")
    return fresh["access_token"]


def api_get(url, params, token):
    full = url + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(full, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode())


# ---------------------------------------------------------------- reports

def fetch_videos(days, limit):
    token = access_token()
    end = date.today()
    start = end - timedelta(days=days)
    data = api_get(ANALYTICS_URL, {
        "ids": "channel==MINE",
        "startDate": start.isoformat(),
        "endDate": end.isoformat(),
        "metrics": "views,averageViewPercentage,averageViewDuration",
        "dimensions": "video",
        "sort": "-views",
        "maxResults": str(limit),
    }, token)
    rows = data.get("rows", [])
    ids = [r[0] for r in rows]
    titles = {}
    for i in range(0, len(ids), 50):
        chunk = ids[i:i + 50]
        info = api_get(VIDEOS_URL, {
            "part": "snippet", "id": ",".join(chunk),
        }, token)
        for item in info.get("items", []):
            titles[item["id"]] = item["snippet"]["title"]
    videos = []
    for video_id, views, pct, _duration in rows:
        videos.append({
            "id": video_id,
            "title": titles.get(video_id, video_id),
            "views": int(views),
            "retention": float(pct) if pct is not None else None,
        })
    return videos


def cmd_report(args):
    videos = fetch_videos(args.days, args.limit)
    print(format_report(
        videos, args.min_views,
        heading=f"Retention, last {args.days} days (YouTube Analytics API)",
    ))


def cmd_curve(args):
    token = access_token()
    end = date.today()
    start = end - timedelta(days=args.days)
    data = api_get(ANALYTICS_URL, {
        "ids": "channel==MINE",
        "startDate": start.isoformat(),
        "endDate": end.isoformat(),
        "metrics": "audienceWatchRatio,relativeRetentionPerformance",
        "dimensions": "elapsedVideoTimeRatio",
        "filters": f"video=={args.video_id}",
        "sort": "elapsedVideoTimeRatio",
    }, token)
    print(f"Retention curve for {args.video_id}, last {args.days} days")
    print("  elapsed%   watching%   vs similar videos")
    for elapsed, watching, relative in data.get("rows", []):
        print(f"  {float(elapsed) * 100:6.0f}%   {float(watching) * 100:7.1f}%   {float(relative):.2f}")


def main():
    parser = argparse.ArgumentParser(description="YouTube retention from the terminal.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="sample data, no sign-in")
    sub.add_parser("auth", help="one-time sign-in, you do it yourself")
    p = sub.add_parser("report", help="ranked retention and views")
    p.add_argument("--days", type=int, default=28)
    p.add_argument("--min-views", type=int, default=DEFAULT_MIN_VIEWS)
    p.add_argument("--limit", type=int, default=200)
    p = sub.add_parser("curve", help="retention curve for one video")
    p.add_argument("video_id")
    p.add_argument("--days", type=int, default=90)
    args = parser.parse_args()

    if args.cmd == "demo":
        print(format_report(SAMPLE_VIDEOS, heading="Retention DEMO (sample data, not your channel)"))
    elif args.cmd == "auth":
        cmd_auth()
    elif args.cmd == "report":
        cmd_report(args)
    elif args.cmd == "curve":
        cmd_curve(args)


if __name__ == "__main__":
    main()
