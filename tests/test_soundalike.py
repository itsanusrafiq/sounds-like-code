import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "skills", "sounds-like-code", "scripts", "soundalike.py")
sys.path.insert(0, os.path.dirname(SCRIPT))
from soundalike import NEAR, audit, closest, collect, distance, find, ways  # noqa: E402

SAME_WORD = """पेमेंट payment|डैशबोर्ड dashboard|यूज़र user|यूजर user|लॉगिन login|चेकआउट checkout
क्यू queue|राइट write|राइट right|साइट site|नोटिफिकेशन notification|डेटाबेस database|कॉन्फ़िग config
मिडलवेयर middleware|इनवॉइस invoice|स्केड्यूलर scheduler|स्कीमा schema|प्रोफाइल profile|ऑथ auth
टोकन token|वर्कर worker|ऑर्डर order|बिल्ड build|सर्च search|फ़ाइल file|कार्ट cart|कैशियर cashier
कैश cache|कैश cash|रूट root|राउट route|वेट wait|वेट weight|सेलर seller|सेलर cellar
ہینڈلر handler|پیمنٹ payment|یوزر user|ڈیشبورڈ dashboard|چیکآؤٹ checkout|انوائس invoice|لاگان login
کیش cache|کیش cash|سیلر seller|سیلر cellar|ویٹ wait|ویٹ weight|ٹوکن token|ورکر worker|آرڈر order
मैनेजर manager|इंजन engine|फीचर feature|जनरेट generate|इशू issue|वॉक walk|साइन sign|इंपोर्ट import
سسٹم system|جج judge|سیو save|لیول level|منیجر manager|ورژن version|کالم column|جنریٹر generator
एपीआई api|यूआरएल url|یو_آر_ایل url|एचटीटीपी http|डीबी db|आईडी id|जेसन json|आईडीज़ ids
मैसेज msg|कॉन्फ़िग cfg|बटन btn|रिक्वेस्ट req|कॉन्टेक्स्ट ctx|میسج msg|یوزر usr|रिपॉज़िटरी repo"""
OTHER_WORD = """पेमेंट patient|सर्च service|टोकन ticket|यूज़र order|वर्कर wrapper|कैश catch
پیمنٹ parent|ٹوکن table|ورکر router"""


def rows(text):
    return [r.split() for line in text.splitlines() for r in line.replace("_", "").split("|")]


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
                self.assertLessEqual(closest(ways(spoken), ways(name)), .25)

    def test_other_word_is_far(self):
        for spoken, name in rows(OTHER_WORD):
            with self.subTest(spoken=spoken, name=name):
                self.assertGreater(closest(ways(spoken), ways(name)), NEAR)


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

    def test_name_has_extra_words(self):
        self.write("payment_retry_router.py")
        self.write("order_router.py")
        self.assertEqual(self.words("पेमेंट राउटर"), {"payment router"})
        self.assertEqual(self.words("राउटर पेमेंट"), {"router payment"})

    def test_one_wrong_word_is_not_hidden_by_a_right_one(self):
        self.write("product_service.py")
        self.write("report_service.py")
        self.assertEqual(self.words("प्रोडक्ट सर्विस"), {"product service"})

    def test_letters_digits_and_short_forms(self):
        self.write("a.py", "BASE_URL = 1\nHTTP_PORT = 2\nMAX_REQ = 3\ndef auth_ctx(): pass\n")
        self.write("user_service_v2.py")
        for said, words in (("बेस यूआरएल", "base url"), ("یو آر ایل", "url"), ("एचटीटीपी पोर्ट", "http port"),
                            ("मैक्स रिक्वेस्ट", "max req"), ("ऑथ कॉन्टेक्स्ट", "auth ctx"), ("U R L", "url"),
                            ("यूज़र सर्विस वी टू", "user service v 2")):
            with self.subTest(said=said):
                self.assertEqual(self.words(said), {words})

    def test_short_form_and_full_word_both_reported(self):
        self.write("a.py", "msg_limit = 1\nmessage_limit = 2\n")
        self.assertEqual(self.words("मैसेज लिमिट"), {"msg limit", "message limit"})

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
        none = subprocess.run([sys.executable, SCRIPT, "find", "कैशर", "--root", self.root],
                              capture_output=True, env=env)
        self.assertTrue(none.stdout.startswith(b"NONE"))
        self.assertIn(b"too far to trust", none.stdout)
        bad = subprocess.run([sys.executable, SCRIPT, "audit", "--root", self.root + "/no"], capture_output=True)
        self.assertEqual(bad.returncode, 2)


class Hook(unittest.TestCase):
    def said(self, raw):
        done = subprocess.run([sys.executable, os.path.join(HERE, "..", "hooks", "dictated.py")],
                              input=raw, capture_output=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_only_speaks_for_hindi_and_urdu_script(self):
        for prompt, speaks in (("कैश साफ़ कर दो", True), ("کیش صاف کر دو", True), ("clear the cache", False)):
            for ascii_json in (True, False):
                raw = json.dumps({"prompt": prompt}, ensure_ascii=ascii_json).encode()
                self.assertEqual(bool(self.said(raw)), speaks)

    def test_bad_input_is_ignored(self):
        for raw in (b"", b"[]", b"{", b'{"prompt": null}', b"\xff"):
            self.assertEqual(self.said(raw), b"")


if __name__ == "__main__":
    unittest.main()
