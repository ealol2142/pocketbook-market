"""Usage: python3 tools/approve_app.py <id>

Writes the application of catalog/apps, with its repository, into catalog/approved.json. The robot offers those listed there
before a person signs the catalogue (tools/own_updates.py), so only the owner decides about them: with the label "approved"
on GitHub, see .github/workflows/appka.yml.
"""
import json, os, re, sys

catalog = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "catalog")
with open(os.path.join(catalog, "apps", sys.argv[1] + ".json"), encoding="utf-8") as f:
    source = re.fullmatch(r"https://github\.com/([^/]+/[^/]+)", json.load(f)["source"])
if not source:
    sys.exit("the source is not a repository on GitHub")
path = os.path.join(catalog, "approved.json")
approved = {}
if os.path.exists(path):
    with open(path, encoding="utf-8") as f:
        approved = json.load(f)
approved[sys.argv[1]] = source[1]
with open(path, "w", encoding="utf-8", newline="\n") as f:
    f.write(json.dumps(approved, indent=1, sort_keys=True) + "\n")
