#!/usr/bin/env python3
"""Make the page of Android apps, and the mirror of F-Droid: python3 tools/build.py. The result is in dist/.

Downloads F-Droid's signed list and the newest version of each app in apps.json, all unchanged, and checks them. Needs
fdroidserver (for the signature on the list), jarsigner, and apksigner. README.md says what's in the result.
"""
import gzip
import hashlib
import html
import http.client
import json
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIST = json.loads((ROOT / "apps.json").read_text(encoding="utf-8"))
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
ANDROID = {21: "5", 22: "5.1", 23: "6", 24: "7", 25: "7.1", 26: "8", 27: "8.1", 28: "9", 29: "10", 30: "11", 31: "12",
           32: "12", 33: "13", 34: "14", 35: "15", 36: "16"}
# The processors phones have, and what the button says when an app has a file for each. The 32-bit one works on most
# phones of both kinds, so it's first.
PROCESSORS = {
    "armeabi-v7a": {"en": "Download for most phones", "fr": "Télécharger pour la plupart des téléphones"},
    "arm64-v8a": {"en": "Download for 64-bit phones, if the first one won't install",
                  "fr": "Télécharger pour les téléphones 64 bits, si le premier fichier ne s'installe pas"}}
ONE_FILE = {"en": "Download", "fr": "Télécharger"}


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def signer_of(apk):
    """The SHA-256 of the one certificate an app is signed with, from apksigner, which checks the signature too."""
    done = subprocess.run(["apksigner", "verify", "--print-certs", str(apk)], capture_output=True, text=True)
    if done.returncode:
        sys.exit("%s isn't signed properly:\n%s%s" % (apk.name, done.stdout, done.stderr))
    found = set(re.findall(r"^(?!Source Stamp).*certificate SHA-256 digest: ([0-9a-f]{64})", done.stdout, re.M))
    if len(found) != 1:
        sys.exit("%s should have one signer, not %d" % (apk.name, len(found)))
    return found.pop()


def get(name, repo, right):
    """Download a file of F-Droid's store to the same place in ours. right(path) says whether it's the file we want.

    F-Droid's server is sometimes slow or cut off, so this tries its mirrors too, and then all of them once more.
    """
    path = (repo / name.lstrip("/")).resolve()
    if repo.resolve() not in path.parents:
        sys.exit("%r is outside the folder" % name)
    path.parent.mkdir(parents=True, exist_ok=True)
    for address in LIST["source"]["addresses"] * 2:
        started = time.monotonic()
        try:
            with urllib.request.urlopen(address + "/" + name.lstrip("/"), timeout=20) as answer, open(path, "wb") as f:
                while block := answer.read(1 << 18):
                    f.write(block)
                    if time.monotonic() - started > 300:
                        raise TimeoutError("too slow")
            if right(path):
                return path
            problem = "it isn't the file in F-Droid's list"  # such as a mirror that's a day behind
        except (OSError, http.client.HTTPException) as error:
            problem = error
        print("  %s from %s: %s" % (path.name, address, problem))
    sys.exit("Couldn't get %s from F-Droid or its mirrors." % path.name)


def get_checked(file, repo):
    """The same, for a file that a list names, checked against it."""
    return get(file["name"], repo, lambda path: sha256(path) == file["sha256"])


def compress(path):
    with open(path, "rb") as plain, open("%s.gz" % path, "wb") as f, gzip.GzipFile("", "wb", 9, f, mtime=0) as small:
        shutil.copyfileobj(plain, small)
    path.unlink()


def fetch_list(repo):
    """F-Droid's signed list, whole, and the smaller files that take a phone from an older list to this one."""
    from fdroidserver import common, index
    common.get_config()  # finds jarsigner

    def signed(path):
        try:
            index.get_index_from_jar(str(path), LIST["source"]["fingerprint"])
        except Exception as error:  # fdroidserver has several for this
            print("  %s" % error)
            return False
        return True
    jar = get("entry.jar", repo, signed)
    with zipfile.ZipFile(jar) as z:
        entry = json.loads(z.read("entry.json"))
    path = get_checked(entry["index"], repo)
    listed = json.loads(path.read_text(encoding="utf-8"))
    compress(path)
    # Phones ask for one of these when the list names it, and give up if it's missing.
    for diff in entry["diffs"].values():
        compress(get_checked(diff, repo))
    print("F-Droid's list is from %s, with %d apps and %d smaller files" % (day(entry), len(listed["packages"]), len(entry["diffs"])))
    return entry, listed


def day(entry):
    return datetime.fromtimestamp(entry["timestamp"] / 1000, timezone.utc).date().isoformat()


def newest(package, signer):
    """The versions F-Droid offers phones as newest, one for each kind of processor: {version code: its entry}.

    The box must have exactly these, since F-Droid offers what its list says is newest. Test versions have a release
    channel, and F-Droid only offers those to people who ask for them.
    """
    chosen = {}
    for processor in PROCESSORS:
        fits = [v for v in package["versions"].values() if not v.get("releaseChannels")
                and signer in ((v["manifest"].get("signer") or {}).get("sha256") or [signer])
                and (not v["manifest"].get("nativecode") or processor in v["manifest"]["nativecode"])]
        if fits:
            best = max(fits, key=lambda v: v["manifest"]["versionCode"])
            chosen.setdefault(best["manifest"]["versionCode"], (processor, best))
    return chosen


def fetch_release(app, store):
    """An app that isn't on F-Droid: the one file from its makers that apps.json names. It goes beside the page."""
    release, folder = app["release"], store / "downloads/android/files"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / ("%s_%d.apk" % (app["id"], release["code"]))
    print("downloading %s %s" % (app["title"], release["version"]))
    with urllib.request.urlopen(release["url"], timeout=60) as answer, open(path, "wb") as f:
        shutil.copyfileobj(answer, f)
    if sha256(path) != release["sha256"] or signer_of(path) != app["signer"]:
        sys.exit("%s isn't the file that apps.json describes" % release["url"])
    picture = folder / (app["id"] + ".png")
    with zipfile.ZipFile(path) as z:
        picture.write_bytes(z.read(release["picture"]))
        processors = sorted({name.split("/")[1] for name in z.namelist() if re.fullmatch("lib/[^/]+/.+", name)})
    say_if_newer(app)
    return {**{key: value for key, value in app.items() if key != "release"},
            "picture": picture.relative_to(store).as_posix(), "files": [{
                "name": path.name, "path": path.relative_to(store).as_posix(), "code": release["code"],
                "version": release["version"], "size": path.stat().st_size, "sha256": release["sha256"],
                "min_sdk": release["min_sdk"], "processors": processors, "label": ONE_FILE}]}


def say_if_newer(app):
    """A warning on GitHub when the makers have a newer release. It never stops the build."""
    address = "https://api.github.com/repos/%s/releases/latest" % "/".join(app["release"]["url"].split("/")[3:5])
    try:
        with urllib.request.urlopen(address, timeout=20) as answer:
            latest = json.load(answer)["tag_name"].lstrip("v")
    except (OSError, ValueError, KeyError, http.client.HTTPException) as error:
        print("  couldn't check for a newer %s: %s" % (app["title"], error))
        return
    if latest != app["release"]["version"]:
        print("::warning file=apps.json::%s %s is out, and apps.json has %s" % (app["title"], latest, app["release"]["version"]))


def fetch_apps(listed, repo):
    apps = []
    for app in LIST["apps"]:
        if "release" in app:
            apps.append(fetch_release(app, repo.parent.parent))
            continue
        package = listed["packages"].get(app["id"])
        chosen = newest(package, app["signer"]) if package else {}
        if not chosen:
            sys.exit("%s isn't in F-Droid's list, or not with this signer" % app["title"])
        about = package["metadata"]
        icons = about.get("icon") or {}
        icon = icons.get("en-US") or next(iter(icons.values()), None)
        entry = {**app, "license": about.get("license"), "source": about.get("sourceCode"),
                 "picture": get_checked(icon, repo) and "fdroid/repo" + icon["name"] if icon else None, "files": []}
        for code, (processor, version) in chosen.items():
            manifest = version["manifest"]
            print("downloading %s %s (%d)" % (app["title"], manifest["versionName"], code))
            signer = signer_of(get_checked(version["file"], repo))
            if signer != app["signer"]:
                sys.exit("%s %d is signed by %s, but apps.json has %s" % (app["title"], code, signer, app["signer"]))
            entry["files"].append({
                "name": version["file"]["name"].lstrip("/"), "path": "fdroid/repo" + version["file"]["name"], "code": code, "version": manifest["versionName"],
                "size": version["file"]["size"], "sha256": version["file"]["sha256"],
                "min_sdk": manifest["usesSdk"]["minSdkVersion"],
                "processors": manifest.get("nativecode") or [],  # empty: any
                "label": PROCESSORS[processor] if len(chosen) > 1 else ONE_FILE})
        apps.append(entry)
    return apps


def both(texts, tag="span"):
    """The same words in each language. The page shows the one that people read."""
    return "".join('<%s lang="%s">%s</%s>' % (tag, lang, text, tag) for lang, text in texts.items())


def page(apps):
    esc, cards = html.escape, []
    for app in apps:
        first = app["files"][0]
        buttons = ""
        for number, file in enumerate(app["files"]):
            size = max(1, round(file["size"] / 1e6))
            buttons += '<a class="%s" href="/%s">%s</a>' % ("other" if number else "go", esc(file["path"]), both({
                "en": "%s <small>(%d MB)</small>" % (esc(file["label"]["en"]), size),
                "fr": "%s <small>(%d&nbsp;Mo)</small>" % (esc(file["label"]["fr"]), size)}))
        if first["min_sdk"] not in ANDROID:
            sys.exit("%s: add its oldest Android (%d) to ANDROID" % (app["title"], first["min_sdk"]))
        facts = {"en": "For Android %s and newer. Version %s.", "fr": "Pour Android %s et plus récent. Version %s."}
        source = {"en": ' <a href="%s">Source code</a> (needs the internet).', "fr": ' <a href="%s">Code source</a> (avec Internet).'}
        cards.append('<li id="%s">%s<div><h3>%s</h3>%s%s</div></li>' % (
            esc(app["id"]),
            '<img src="/%s" alt="" width="56" height="56">' % esc(app["picture"]) if app["picture"] else "",
            esc(app["title"]),
            both({lang: '%s</p><p class="small" lang="%s">%s' % (
                esc(app["what"][lang]), lang, facts[lang] % (ANDROID[first["min_sdk"]], esc(first["version"]))
                + (source[lang] % esc(app["source"]) if app["source"] else "")) for lang in facts}, "p"), buttons))
    text = (ROOT / "page/index.html").read_text(encoding="utf-8")
    return text.replace("{{APPS}}", "\n".join(cards)).replace("{{FINGERPRINT}}", LIST["source"]["fingerprint"].upper())


def notes(apps, entry):
    """What's in this build, for the release's page."""
    lines = ["Apps, copied unchanged from F-Droid (its list of %s) or from their makers:" % day(entry), ""]
    for app in apps:
        lines.append("- **%s** %s (%s), %s%s" % (
            app["title"], app["files"][0]["version"], ", ".join("%d MB" % round(f["size"] / 1e6) for f in app["files"]),
            app["license"] or "license unknown", ": " + app["source"] if app["source"] else ""))
    return "\n".join(lines) + "\n"


def write(store, apps, entry):
    """Everything in the store that isn't F-Droid's."""
    (store / "downloads/android").mkdir(parents=True, exist_ok=True)
    (store / "downloads/android/index.html").write_text(page(apps), encoding="utf-8", newline="\n")
    (store / "downloads/android/apps.json").write_text(json.dumps(
        {"kind": "offline-android-apps", "version": VERSION, "list_time": entry["timestamp"], "apps": apps},
        indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    shutil.copyfile(ROOT / "nginx/offline-android-apps.conf", store / "nginx.conf")


def pack(store, dist):
    def tidy(info):
        info.uid = info.gid = 0
        info.uname = info.gname = ""
        info.mode = 0o755 if info.isdir() else 0o644
        return info
    name = store.name + ".tar"
    with tarfile.open(dist / name, "w") as tar:  # not compressed: what's in it already is
        tar.add(store, store.name, filter=tidy)
    (dist / "SHA256SUMS").write_text("%s  %s\n" % (sha256(dist / name), name), encoding="utf-8", newline="\n")
    print("%s: %d MB" % (name, (dist / name).stat().st_size / 1e6))


def main():
    dist = ROOT / "dist"
    shutil.rmtree(dist, ignore_errors=True)
    store = dist / ("offline-android-apps-" + VERSION)
    repo = store / "fdroid/repo"
    repo.mkdir(parents=True)
    entry, listed = fetch_list(repo)
    apps = fetch_apps(listed, repo)
    write(store, apps, entry)
    pack(store, dist)
    (dist / "notes.md").write_text(notes(apps, entry), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
