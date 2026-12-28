"""python3 tests/test_stats.py"""
import os, sys, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import stats


def app(app_id="notes", version="1.2", file="notes-1.2-b288.zip"):
    return {"id": app_id, "version": version, "builds": [
        {"platform": "allwinner", "url": f"https://github.com/anna/{app_id}/releases/download/v{version}/{file}"}]}


def release(tag, body="", **files):
    return {"tag_name": tag, "body": body, "assets": [{"name": n, "download_count": c} for n, c in files.items()]}


class Stats(unittest.TestCase):
    def test_counts_the_packages_of_all_versions(self):
        found = [release("v1.2", "", **{"notes-1.2-b288.zip": 5, "notes-1.2-kobo.zip": 100, "sums.txt": 7}),
                 release("v1.1.3", "", **{"notes-1.1.3-b288.zip": 40})]
        self.assertEqual(stats.describe(app(), found), {"downloads": 45})

    def test_notes_only_of_the_offered_version(self):
        found = [release("v1.3", "Later"), release("v1.2", "## What's new\r\n\r\n- **Faster** start"), release("v1.1", "Older")]
        self.assertEqual(stats.describe(app(), found), {"downloads": 0, "version": "1.2", "notes": "• Faster start"})
        self.assertNotIn("notes", stats.describe(app(), [release("v1.2", "v1.2")]))

    def test_day_of_the_release(self):
        found = [{**release("v1.3"), "published_at": "2026-12-28T10:00:00Z"}, {**release("v1.2"), "published_at": "2026-12-26T12:02:00Z"}]
        self.assertEqual(stats.describe(app(), found), {"downloads": 0, "version": "1.2", "released": "2026-12-26"})

    def test_plain(self):
        self.assertEqual(stats.plain("# Title 🎉\n\n![shot](https://a/b.png)\n* [Fix](https://a) of `file_name` &amp; <b>menu</b>\n"
                                     "- [x] done\n---\n<!-- hidden\ntext -->\n```sh\nmake\n```\n"
                                     "**Full Changelog**: https://github.com/a/b/compare/v1...v2"),
                         "Title\n• Fix of file_name & menu\n• done")
        self.assertEqual(stats.plain("* Dark mode by @anna in https://github.com/a/b/pull/12"), "• Dark mode")
        self.assertEqual(stats.plain("* Header (https://github.com/a/b/pull/7) @anna\n* Fix ([#8](https://a/8))\n* Menu (#9).\n**New Contributors**\n* @anna"),
                         "• Header\n• Fix\n• Menu.")
        self.assertEqual(stats.plain("# Notes 1.2\n\nThe text is\nwrapped.\n- An item\n  that goes on\n\n## Added\nSearch\n"
                                     "## Installation\nCopy it.\n\nRestart.\n### Fixed\n1. Crash\n| a | b |\n\nUnzip it."),
                         "The text is wrapped.\n• An item that goes on\nAdded\nSearch\nFixed\n1. Crash")
        self.assertEqual(stats.plain("2 * 3 and a*b"), "2 * 3 and a*b")
        self.assertEqual(stats.plain("Žltý kôň\u202e\u200b"), "Žltý kôň")
        self.assertEqual(stats.plain("one two three", 9), "one two…")
        self.assertEqual(stats.plain(None), "")

    def test_a_failure_keeps_the_last_entry(self):
        def releases(repo):
            if repo == "anna/broken":
                raise OSError("busy")
            return [release("v1.2", "", **{"notes-1.2-b288.zip": 5})]
        raw = app("raw")
        raw["builds"][0]["url"] = "https://raw.githubusercontent.com/anna/raw/main/raw.app"
        with mock.patch.object(stats, "releases", releases), mock.patch("builtins.print"):
            self.assertEqual(stats.collect([app(), app("broken"), raw], {"broken": {"downloads": 3}}),
                             {"broken": {"downloads": 3}, "notes": {"downloads": 5}})

    def test_offered(self):
        own = {"others": [{"id": "notes", "version": "1.10", "news": {}, "builds": [{"platform": "allwinner", "url": "new"}]},
                          {"id": "clock", "version": "1.1", "news": {}, "builds": [{"platform": "allwinner", "url": "old"}]}]}
        apps = stats.offered({"apps": [app(), app("clock")]}, own)
        self.assertEqual([(a["version"], a["builds"][0]["url"][-3:]) for a in apps], [("1.10", "new"), ("1.2", "zip")])
        added = {"added": [app("chess"), app("clock")]}
        self.assertEqual([a["id"] for a in stats.offered({"apps": [app("clock")]}, added)], ["clock", "chess"])


if __name__ == "__main__":
    unittest.main()
