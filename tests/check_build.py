#!/usr/bin/env python3
"""Check a build of the store, and how nginx serves it: python3 tests/check_build.py dist/offline-android-apps-*/

Needs nginx, and sudo if this isn't root. The store is served on this computer only, on port 8086.
"""
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

PORT = 8086
HERE = "http://127.0.0.1:%d" % PORT


def check(right, what):
    if not right:
        sys.exit("wrong: " + what)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def files(store):
    """Every file is the one a list names, F-Droid's list matches what it signed, and nothing else is there."""
    repo = store / "fdroid/repo"
    with zipfile.ZipFile(repo / "entry.jar") as jar:
        entry = json.loads(jar.read("entry.json"))
    known = {"fdroid/repo/entry.jar"}
    for file in [entry["index"], *entry["diffs"].values()]:
        name = file["name"].lstrip("/") + ".gz"
        check(sha256(gzip.decompress((repo / name).read_bytes())) == file["sha256"], name + " isn't the one F-Droid signed")
        known.add("fdroid/repo/" + name)
    apps = json.loads((store / "downloads/android/apps.json").read_text(encoding="utf-8"))["apps"]
    for app in apps:
        for file in app["files"]:
            check(sha256((store / file["path"]).read_bytes()) == file["sha256"], file["name"])
            known.add(file["path"])
        if app["picture"]:
            known.add(app["picture"])
    found = {p.relative_to(store).as_posix() for folder in (repo, store / "downloads/android/files") for p in folder.rglob("*") if p.is_file()}
    check(found == known, "files that no list names, or missing ones: %s" % sorted(found ^ known))
    page = (store / "downloads/android/index.html").read_text(encoding="utf-8")
    check("{{" not in page, "the page has a part that isn't filled in")
    check("faya" not in page.lower(), "the page should work on any server, but names Faya Spot")
    check('href="/downloads" hidden' in page, "the link to other downloads should be hidden until the server has them")
    for link in set(re.findall(r'(?:href|src)="/([^"]+)"', page)) - {"downloads"}:
        check((store / link).is_file(), "the page links to /%s, which isn't there" % link)
    return apps


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None


def get(path, **headers):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)
    try:
        with opener.open(urllib.request.Request(HERE + path, headers=headers), timeout=20) as answer:
            return answer.status, answer.headers, answer.read()
    except urllib.error.HTTPError as error:
        return error.code, error.headers, b""


def served(store, apps):
    status, headers, body = get("/downloads/android")
    check(status == 200 and body == (store / "downloads/android/index.html").read_bytes(), "/downloads/android should be the page")
    check("no-cache" in headers["Cache-Control"], "/downloads/android should be checked for changes each time")
    for path in ("/downloads/android/", "/fdroid", "/fdroid/", "/fdroid/repo", "/fdroid/repo/", "/fdroid/repo?fingerprint=ABC"):
        status, headers, _ = get(path)
        check((status, headers["Location"]) == (302, "/downloads/android"), "%s should lead to the page, but gave %s %s" % (path, status, headers["Location"]))
    for path in ("/app-store/", "/downloads", "/downloads/android/none", "/fdroid/repo/none.apk", "/fdroid/repo/none.json", "/fdroid/repo/icons/none.png", "/nginx.conf"):
        check(get(path)[0] == 404, path + " should be missing")
    check(get("/downloads/android/apps.json")[0] == 200, "/downloads/android/apps.json")
    for app in apps:
        for file in app["files"]:
            status, headers, body = get("/" + file["path"])
            check(status == 200 and sha256(body) == file["sha256"], file["name"] + " over nginx")
            check(headers["Content-Type"] == "application/vnd.android.package-archive", "%s has the type %s" % (file["name"], headers["Content-Type"]))
            status, _, body = get("/" + file["path"], Range="bytes=5-")
            check(status == 206 and len(body) == file["size"] - 5, "phones should be able to carry on downloading " + file["name"])
        if app["picture"]:
            check(get("/" + app["picture"])[0] == 200, app["picture"])
    check(get("/fdroid/repo/entry.jar")[2] == (store / "fdroid/repo/entry.jar").read_bytes(), "entry.jar over nginx")
    for path in (store / "fdroid/repo").rglob("*.json.gz"):
        name = "/fdroid/repo/" + path.relative_to(store / "fdroid/repo").as_posix()[:-3]
        # Asking to carry on halfway must give the whole file: F-Droid then starts again.
        for headers in ({}, {"Accept-Encoding": "gzip", "Range": "bytes=5-"}):
            status, answer, body = get(name, **headers)
            check(status == 200 and answer["Content-Encoding"] == "gzip" and body == path.read_bytes(), name + " over nginx")


def main():
    store = Path(sys.argv[1]).resolve()
    apps = files(store)
    sudo = [] if os.geteuid() == 0 else ["sudo"]
    with tempfile.TemporaryDirectory() as work:
        conf = Path(work, "nginx.conf")
        ours = (store / "nginx.conf").read_text(encoding="utf-8")
        check(ours.count("root /library/www/offline-android-apps;") == 3, "nginx.conf's folder")
        # Internet-in-a-Box calls any type it doesn't know a web page.
        conf.write_text("""user root; pid %s/pid; error_log stderr; events {}
http { access_log off; include /etc/nginx/mime.types; default_type text/html; gzip on;
server { listen 127.0.0.1:%d; root /var/empty;
%s
} }""" % (work, PORT, ours.replace("/library/www/offline-android-apps", '"%s"' % store)), encoding="utf-8")
        subprocess.run([*sudo, "nginx", "-c", str(conf)], check=True)
        try:
            time.sleep(0.5)
            served(store, apps)
        finally:
            subprocess.run([*sudo, "nginx", "-s", "stop", "-c", str(conf)], check=True)
            time.sleep(0.5)
    print("all good: %d apps" % len(apps))


if __name__ == "__main__":
    main()
