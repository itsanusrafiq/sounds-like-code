import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "skills", "sounds-like-code", "scripts", "soundalike.py")
sys.path.insert(0, os.path.dirname(SCRIPT))
from soundalike import NEAR, audit, collect, distance, find, phones  # noqa: E402

SAME_WORD = """पेमेंट payment|डैशबोर्ड dashboard|यूज़र user|यूजर user|लॉगिन login|चेकआउट checkout
क्यू queue|राइट write|राइट right|साइट site|नोटिफिकेशन notification|डेटाबेस database|कॉन्फ़िग config
मिडलवेयर middleware|इनवॉइस invoice|स्केड्यूलर scheduler|स्कीमा schema|प्रोफाइल profile|ऑथ auth
टोकन token|वर्कर worker|ऑर्डर order|बिल्ड build|सर्च search|फ़ाइल file|कार्ट cart|कैशियर cashier
कैश cache|कैश cash|रूट root|राउट route|वेट wait|वेट weight|सेलर seller|सेलर cellar
ہینڈلر handler|پیمنٹ payment|یوزر user|ڈیشبورڈ dashboard|چیکآؤٹ checkout|انوائس invoice|لاگان login
کیش cache|کیش cash|سیلر seller|سیلر cellar|ویٹ wait|ویٹ weight|ٹوکن token|ورکر worker|آرڈر order"""
OTHER_WORD = """पेमेंट patient|सर्च service|टोकन ticket|यूज़र order|वर्कर wrapper|कैश catch
پیمنٹ parent|ٹوکن table|ورکر router"""


def rows(text):
    return [r.split() for line in text.splitlines() for r in line.split("|")]


class Repo(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name

    def write(self, path, text=""):
        full = os.path.join(self.root, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(text)

    def words(self, phrase):
        return {h["words"] for h in find(phrase, collect(self.root))}


class Sounds(unittest.TestCase):
    def test_same_word_is_close(self):
        for spoken, name in rows(SAME_WORD):
            with self.subTest(spoken=spoken, name=name):
                self.assertLessEqual(distance(phones(spoken), phones(name)), .25)

    def test_other_word_is_far(self):
        for spoken, name in rows(OTHER_WORD):
            with self.subTest(spoken=spoken, name=name):
                self.assertGreater(distance(phones(spoken), phones(name)), NEAR)


class Find(Repo):
    def test_reports_every_soundalike(self):
        self.write("a/seller_sync.py")
        self.write("b/cellar_sync.py")
        self.write("c/order_model.py")
        for said in ("सेलर सिंक", "سیلر سنک", "seller sync", "sailor sink"):
            with self.subTest(said=said):
                self.assertEqual(self.words(said), {"seller sync", "cellar sync"})

    def test_camel_case_and_declared_names(self):
        self.write("a.ts", "export const maxWaitLimit = 3\nexport function weightLimit() {}\n")
        self.assertEqual(self.words("वेट लिमिट"), {"wait limit", "weight limit"})

    def test_line_number(self):
        self.write("a.py", "\n\nWAIT_LIMIT = 3\n")
        self.assertEqual(collect(self.root)["WAIT_LIMIT"], ["a.py:3"])

    def test_words_split_differently(self):
        self.write("web/checkout.js")
        self.assertEqual(self.words("चेक आउट"), {"checkout"})

    def test_nothing(self):
        self.write("a/order_model.py")
        self.assertEqual(self.words("ज़िप्पी"), set())
        self.assertEqual(self.words("!!"), set())


class Audit(Repo):
    def test_pairs(self):
        self.write("cache_service.py")
        self.write("cash_service.py")
        self.write("order_service.py")
        self.write("order_services.py")
        pairs = [{*p["a"], *p["b"]} for p in audit(collect(self.root))]
        self.assertEqual(pairs, [{"cache service", "cash service"}])


class Cli(Repo):
    def test_find_and_bad_root(self):
        self.write("cache.py")
        self.write("cash.py")
        env = {**os.environ, "PYTHONIOENCODING": "ascii"}
        ok = subprocess.run([sys.executable, SCRIPT, "find", "कैश", "--root", self.root],
                            capture_output=True, env=env)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertTrue(ok.stdout.startswith(b"SEVERAL"))
        bad = subprocess.run([sys.executable, SCRIPT, "audit", "--root", self.root + "/no"], capture_output=True)
        self.assertEqual(bad.returncode, 2)


if __name__ == "__main__":
    unittest.main()
