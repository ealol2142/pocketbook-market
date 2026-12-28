"""Downloads and release notes of the applications for the market and its web page: .github/workflows/stats.yml.

Usage: GH_TOKEN=... python3 tools/stats.py <stats.json of the last time, or a missing file> <stats.json to write>
The own.json of the robot is looked for beside the first file.
GitHub counts how many times each file of a release was downloaded, by the market or in any other way; nothing is asked from
the readers. An application counts the packages that the catalogue offers, in all the versions; their names may differ only
in numbers. An application whose file is not in a release has no number.
The notes and the day of the release are those of the author for the version offered now, as plain text. An application of which nothing could be
found out this time keeps what it had. The file is not signed: the readers only show it (addStats in src/core/catalog.h).
"""
import html, json, os, re, sys, unicodedata, urllib.parse, urllib.request

import check_updates, own_updates

root = check_updates.root
MAX_NOTES, MAX_PAGES = 700, 20
SAME_TITLE = re.compile(r"(what.?s (new|changed)|changes|changed|change ?log|release notes|highlights|news|čo je nové)\W*$", re.I)
INSTALL_TITLE = re.compile(r"(how to )?(install|upgrad|updating|download|checksum|sha-?256|requirements|files|assets|verif|new contributors|code signing)", re.I)
INSTALL_LINE = re.compile(r"\bunzip\b|\bunpack\b|pick the zip|sha256sums|applications/? (folder|directory)|^install(ation)?:", re.I)


def offered(catalog, own):
    """The applications of the signed catalogue and those added by the robot, in the versions that it has put on top."""
    signed = {a["id"] for a in catalog["apps"]}
    catalog["apps"] += [a for a in own.get("added", []) if a["id"] not in signed]
    published = {a["id"]: a for a in own.get("apps", []) + own.get("others", [])}
    for app in catalog["apps"]:
        p = published.get(app["id"])
        if p and check_updates.number(p["version"]) > check_updates.number(app["version"]):
            own_updates.put(app, p)
    return catalog["apps"]


def releases(repo):
    out = []
    for page in range(1, MAX_PAGES + 1):
        r = urllib.request.Request(f"https://api.github.com/repos/{repo}/releases?per_page=100&page={page}", headers={
            "Authorization": "Bearer " + os.environ["GH_TOKEN"], "User-Agent": "pocketbook-market",
            "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(r, timeout=60) as answer:
            found = json.load(answer)
        out += found
        if len(found) < 100:
            break
    return out


def pattern(name):
    """The name of a package without its version."""
    return re.sub(r"\d+(?:\.\d+)*", "#", name)


def plain(text, limit=MAX_NOTES):
    """Markdown as the text a reader can show: paragraphs and lists stay, the marks, pictures and addresses do not.

    What is the same in every release is left out: how to install it, tables of files, checksums, titles like "What's new"."""
    text = re.sub(r"<!--.*?-->", "", (text or "").replace("\r", ""), flags=re.S)
    text = re.sub(r"^\s*(```|~~~).*?^\s*\1.*?$", "", text, flags=re.M | re.S)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\(\s*\[#\d+\]\([^)]*\)\s*\)|\[#\d+\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = html.unescape(re.sub(r"</?[a-zA-Z][^>]*>", "", text))
    text = re.sub(r"^.*(?:Full Changelog|/compare/).*$", "", text, flags=re.M)
    text = re.sub(r"\(\s*(?:https?://[^\s)]*|#\d+)\s*\)", "", text)
    text = re.sub(r"(?:\s+by\s+@\S+)?\s+in\s+https://github\.com/\S+/pull/\d+|https?://\S+|\s+@[\w-]+\s*$", "", text, flags=re.M)
    text = unicodedata.normalize("NFC", text)
    # So: symbols and emoji, which the fonts of the readers do not have
    text = "".join(c for c in text if c == "\n" or unicodedata.category(c)[0] != "C" and unicodedata.category(c) not in ("So", "Mn", "Sk")
                   or c == "`")
    out, join, skip = [], False, False  # join: the next line continues the last one
    for raw in text.split("\n"):
        heading = re.match(r"\s*#+\s+|\s*\*\*[^*]+\*\*:?\s*$", raw)
        item = re.match(r"\s*(?:[-*+]|\d+[.)])\s+", raw)
        line = re.sub(r"^\s*(?:#+\s+|>\s?|(?:[-*_]\s*){3,}$|[-*+]\s+(?:\[[ xX]\]\s+)?)", "", raw)
        line = re.sub(r"\*\*|__|`|(?<!\w)\*(?=\S)|(?<=\S)\*(?!\w)", "", line)
        line = re.sub(r" (?=[.,;:](?:\s|$))", "", re.sub(r"\s+", " ", line)).strip()
        if heading:
            skip, join = bool(INSTALL_TITLE.match(line)), False
            if not skip and line and not SAME_TITLE.match(line) and not re.search(r"\d\.\d", line):
                out.append(line)
        elif not line or line.startswith("|"):
            join = False
        elif not skip:
            if item or not join:
                out.append(("• " if re.match(r"\s*[-*+]\s", raw) else "") + line)
            else:
                out[-1] += " " + line
            join = True
    text = "\n".join(line for line in out if not INSTALL_LINE.search(line))
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(" \n.,;:•") + "…"


def describe(app, found):
    """The entry of an application from the releases of its repository."""
    links = [re.match(r"https://github\.com/[^/]+/[^/]+/releases/download/([^/]+)/(.+)$", b["url"]) for b in app["builds"]]
    names = {pattern(urllib.parse.unquote(link[2])) for link in links}
    tag = urllib.parse.unquote(links[0][1])
    count = sum(a["download_count"] for r in found for a in r["assets"] if pattern(a["name"]) in names)
    entry = {"downloads": count}
    release = next((r for r in found if r["tag_name"] == tag), {})
    notes, released = plain(release.get("body")), (release.get("published_at") or "")[:10]
    if released:
        entry.update(version=app["version"], released=released)
    if notes and notes.lstrip("v") != app["version"]:
        entry.update(version=app["version"], notes=notes)
    return entry


def collect(apps, last):
    out, known = {}, {}
    for app in apps:
        release = check_updates.DOWNLOAD.match(app["builds"][0]["url"])
        if not release:
            continue
        repo = release[1]
        try:
            if repo not in known:
                known[repo] = releases(repo)
            out[app["id"]] = describe(app, known[repo])
        except (OSError, ValueError, KeyError, TypeError) as e:
            print(f"::warning::{app['id']}: {type(e).__name__}: {e}")
            if app["id"] in last:
                out[app["id"]] = last[app["id"]]
    return dict(sorted(out.items()))


def main(last_path, target):
    last = own_updates.load(last_path).get("apps", {}) if os.path.exists(last_path) else {}
    own_path = os.path.join(os.path.dirname(last_path), "own.json")
    own = own_updates.load(own_path) if os.path.exists(own_path) else {}
    apps = offered(own_updates.load(os.path.join(root, "catalog", "catalog.json")), own)
    result = collect(apps, last)
    own_updates.save(target, {"format": 1, "apps": result})
    for app_id, entry in sorted(result.items(), key=lambda i: -i[1]["downloads"]):
        print(entry["downloads"], app_id, "with notes" if "notes" in entry else "")


if __name__ == "__main__":
    main(*sys.argv[1:3])
