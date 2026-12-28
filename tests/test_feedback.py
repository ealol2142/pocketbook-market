"""python3 tests/test_feedback.py"""
import hashlib, json, os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import feedback

KNOWN = {"brogue": "brogue", "pb community market": "market"}


def issue(number, label, by="anna", app="Brogue", model="PB634", firmware="U634.6.10.3425", text="_No response_", **more):
    body = f"### Application\n\n{app}\n\n### Reader model\n\n{model}\n\n### Firmware\n\n{firmware}\n\n" \
           f"### Version of the application\n\n0.3.10\n\n### Comment\n\n{text}"
    events = [{"createdAt": t, "label": {"name": "approved"}} for t in more.pop("approved", [])]
    labels = [label] + (["approved"] if events else [])
    return {"number": number, "state": "OPEN", "stateReason": None, "body": body, "createdAt": "2026-12-27T01:00:00Z",
            "lastEditedAt": None, "author": {"login": by} if by else None, "editor": None,
            "labels": {"nodes": [{"name": n} for n in labels]}, "timelineItems": {"nodes": events}, **more}


class Feedback(unittest.TestCase):
    def test_confirmations_count_once_for_an_account(self):
        result, todo = feedback.collect([
            issue(1, "works"), issue(2, "works"), issue(3, "works", by="boris"),
            issue(4, "works", model="Verta", firmware="U635.6.12.1004"),
            issue(5, "works", model="PocketBook 743K3", firmware="_No response_", by="cyril"),
            issue(6, "works", app="Unknown"), issue(7, "works", by=None),
            issue(8, "works", by="spam", state="CLOSED", stateReason="NOT_PLANNED"),
            issue(9, "works", model="mine", firmware="new", by="dana"),
        ], KNOWN)
        self.assertEqual(result["apps"], {"brogue": {"works": {"634": 2, "635": 1, "743k3": 1}}})
        self.assertEqual(todo, {n: "close" for n in (1, 2, 3, 4, 5, 7)})

    def test_confirmations_from_elsewhere(self):
        result, _ = feedback.collect([issue(1, "works")], KNOWN, {"brogue": {"634": 2, "700": 1}, "gone": {"700": 1}})
        self.assertEqual(result["apps"], {"brogue": {"works": {"634": 3, "700": 1}}})

    def test_confirmations_sent_by_the_readers(self):
        def vote(**more):
            return json.dumps({"format": 1, "app": "brogue", "version": "0.3.10", "model": "634", "firmware": "6.10.3425",
                               "id": "0123456789abcdef", **more})
        votes = {"market": {"700": ["f" * 16]}}
        bad = [None, "hello", "[]", "5", "[" * 100000, vote(app="gone"), vote(app=[]), vote(model="<b>"), vote(model="634\n"),
               vote(firmware="5.1"), vote(id="x"), vote(format=2)]
        self.assertEqual(feedback.take(votes, bad + [vote(), vote(), vote(model="743k3")], KNOWN), True)
        self.assertEqual(feedback.take(votes, [vote()], KNOWN), False)
        self.assertEqual(votes, {"market": {"700": ["f" * 16]}, "brogue": {"634": ["0123456789abcdef"], "743k3": ["0123456789abcdef"]}})
        flood = [vote(id=f"{i:016x}") for i in range(100)]
        self.assertTrue(feedback.take(votes, flood, KNOWN))
        self.assertEqual(len(votes["brogue"]["634"]), 1 + feedback.MAX_NEW)
        self.assertEqual(feedback.add({"market": {"700": 1}}, {"market": {"700": ["a"], "710": ["b"]}, "brogue": {"634": []}}),
                         {"market": {"700": 2, "710": 1}})

    def test_a_reader_takes_its_confirmation_back(self):
        key = "a" * 64
        vote = {"format": 1, "app": "brogue", "model": "634", "firmware": "6.10.3425", "id": hashlib.sha256(key.encode()).hexdigest()[:16]}
        sent, undone, forged = (json.dumps({**vote, **more}) for more in ({}, {"undo": key}, {"undo": "b" * 64}))
        for texts, count in (([sent, forged], 1), ([sent, undone], 0), ([sent, undone], 0), ([sent, undone, sent], 1), ([undone], 0),
                             ([undone, json.dumps({**vote, "undo": ["\ud800"]})], 0)):
            votes = votes if texts == [undone] else {}
            feedback.take(votes, texts, KNOWN)
            self.assertEqual(len(votes["brogue"]["634"]), count)

    def test_text_waits_for_approval(self):
        result, todo = feedback.collect([issue(1, "comment", text="Good"), issue(2, "works", text="Runs well")], KNOWN)
        self.assertEqual(result["apps"], {"brogue": {"works": {"634": 1}}})
        self.assertEqual(todo, {})

    def test_approved_text(self):
        at = ["2026-12-27T02:00:00Z"]
        result, todo = feedback.collect([
            issue(1, "comment", text="Good\n\n\u202egame\u200b", approved=at),
            issue(2, "comment", text="x" * 1000, approved=at, state="CLOSED", stateReason="COMPLETED"),
        ], KNOWN)
        newest, first = result["apps"]["brogue"]["comments"]
        self.assertEqual(first, {"by": "anna", "date": "2026-12-27", "model": "634", "version": "0.3.10", "text": "Good game"})
        self.assertEqual(len(newest["text"]), 400)
        self.assertNotIn("works", result["apps"]["brogue"])
        self.assertEqual(todo, {1: "close"})

    def test_edit_after_approval_needs_another_one(self):
        entry = issue(1, "comment", text="Bad", approved=["2026-12-27T02:00:00Z"], lastEditedAt="2026-12-27T03:00:00Z")
        self.assertEqual(feedback.collect([entry], KNOWN), ({"format": 1, "apps": {}}, {1: "again"}))
        entry["timelineItems"]["nodes"].append({"createdAt": "2026-12-27T04:00:00Z", "label": {"name": "approved"}})
        self.assertIn("brogue", feedback.collect([entry], KNOWN)[0]["apps"])


unittest.main()
