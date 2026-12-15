"""cardscan.live/business: the SlabVault Business front page. The page itself lives on the business site; this shows that same
page here, so editing it there updates it in both places. Sign-up, sign-in and the dashboard stay on the business site."""
import os
import re
import time

import requests
from flask import Blueprint, Response, redirect

SITE = os.environ.get("BUSINESS_SITE", "https://dashboard-production-38fc.up.railway.app").rstrip("/")
FRESH = 300                                          # seconds before asking the business site for the page again
bp = Blueprint("business_page", __name__)
_cache = {"at": 0.0, "html": ""}


def localize(html, site=SITE):
    """Point the page's own /links, pictures and forms back at the business site, so none of them land on cardscan.live's pages
    (both sites have a /signup and a /login)."""
    html = re.sub(r'\b(href|src|action)="/(?!/)', lambda m: f'{m[1]}="{site}/', html)
    return re.sub(r"(\.href\s*=\s*)'/(?!/)", lambda m: f"{m[1]}'{site}/", html)      # the price toggle rewrites links in script


@bp.route("/business")
def business():
    if not _cache["html"] or time.time() - _cache["at"] > FRESH:
        try:
            r = requests.get(SITE + "/welcome", timeout=8)
            r.raise_for_status()
            r.encoding = "utf-8"
            _cache.update(at=time.time(), html=localize(r.text))
        except requests.RequestException:
            if not _cache["html"]:
                return redirect(SITE + "/welcome")          # better the real page than an error
    return Response(_cache["html"], mimetype="text/html")


@bp.route("/business/admin")
def business_admin():
    """A short address to remember: cardscan.live/business/admin takes the owner to the admin sign-in. It only redirects, so the admin
    password is typed on the business site itself and never passes through this one."""
    return redirect(SITE + "/admin")
