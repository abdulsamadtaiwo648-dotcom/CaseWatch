"""Every backend route must be sent to the API service by vercel.json. Otherwise the live site serves
the web page instead, and the request fails in the browser (this happened to /complaints and /contacts)."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _backend_prefixes():
    text = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
    routes = re.findall(r'@app\.(?:get|post|put|delete)\("(/[^"]*)"', text)
    return sorted({"/" + r.lstrip("/").split("/")[0] for r in routes if r != "/"})


def _app_rewrites():
    config = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
    return [r["source"] for r in config["rewrites"] if r["destination"].get("service") == "app"]


def test_every_backend_route_is_sent_to_the_api_service():
    rewrites = _app_rewrites()
    for prefix in _backend_prefixes():
        assert prefix in rewrites, f"{prefix} is not routed to the app service in vercel.json"
        assert f"{prefix}/(.*)" in rewrites, f"{prefix}/(.*) is not routed to the app service in vercel.json"


def test_the_backend_prefixes_found_include_the_new_ones():
    prefixes = _backend_prefixes()
    assert {"/cases", "/voice", "/contacts", "/complaints"} <= set(prefixes)
