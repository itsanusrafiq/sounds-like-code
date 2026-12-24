#!/usr/bin/env python3
"""Match a spoken name to the real names in a repository, by sound.

    soundalike.py find "सेलर सिंक" [--root DIR] [--json]
    soundalike.py audit [--root DIR] [--json]

Reads Devanagari, Urdu script and Latin letters. Standard library only.
It only reads files; it never changes them.
"""
import argparse
import itertools
import json
import os
import re
import subprocess
import sys
import unicodedata
from collections import defaultdict

# --- text -> phones -------------------------------------------------------
# A phone is one character. Vowels: a e i o u. Glide: y. C = ch, S = sh.
# w and v are one phone, because Hindi and Urdu do not separate them.
VOWELS = set("aeiou")
WEAK = VOWELS | {"y", "h"}

DEV_CONS = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ",
                    "kkggnCCjjnttddnttddnpfbbmyrlvSSshl"))
DEV_NUKTA = {"क": "k", "ख": "k", "ग": "g", "ज": "z", "झ": "z", "फ": "f", "ड": "r", "ढ": "r"}
DEV_VOWELS = {"अ": "a", "आ": "a", "इ": "i", "ई": "i", "उ": "u", "ऊ": "u", "ए": "e", "ऐ": "e",
              "ओ": "o", "औ": "o", "ऑ": "o", "ऍ": "e", "ऋ": "ri"}
DEV_SIGNS = {"ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u", "े": "e", "ै": "e", "ो": "o",
             "ौ": "o", "ॉ": "o", "ॅ": "e", "ृ": "ri"}
NUKTA, VIRAMA = "\u093c", "\u094d"

URDU = {"ا": "a", "آ": "a", "أ": "a", "ب": "b", "پ": "p", "ت": "t", "ٹ": "t", "ث": "s", "ج": "j",
        "چ": "C", "ح": "h", "خ": "k", "د": "d", "ڈ": "d", "ذ": "z", "ر": "r", "ڑ": "r", "ز": "z",
        "ژ": "z", "س": "s", "ش": "S", "ص": "s", "ض": "z", "ط": "t", "ظ": "z", "ع": "a", "غ": "g",
        "ف": "f", "ق": "k", "ک": "k", "ك": "k", "گ": "g", "ل": "l", "م": "m", "ن": "n", "ں": "n",
        "ہ": "h", "ه": "h", "ھ": "", "ء": "", "ئ": "i", "ے": "e", "ؤ": "o"}

# Common code words whose spelling hides their sound.
IRREGULAR = {"cache": "kaS", "cached": "kaSt", "caches": "kaSez", "queue": "kyu", "queues": "kyuz",
             "schema": "skima", "schemas": "skimaz", "schedule": "skejul", "scheduler": "skejular",
             "char": "kar", "async": "esink", "sync": "sink", "suite": "svit", "one": "van", "two": "tu",
             "eight": "et", "choir": "kvayar", "quay": "ki", "user": "yuzar", "users": "yuzarz", "aisle": "ail", "isle": "ail",
             "archive": "arkaiv", "echo": "eko", "epoch": "epok", "hash": "haS", "monarch": "monark"}

LATIN_RULES = [(re.compile(p), r) for p, r in [
    (r"^wr", "r"), (r"^kn", "n"), (r"^gn", "n"), (r"^ps", "s"), (r"^wh", "v"), (r"^x", "z"),
    (r"^u(?=[^aeiou][aeiou])", "yu"), (r"eigh", "e"), (r"ough", "o"), (r"augh", "o"), (r"igh", "I"), (r"gh", "g"), (r"mb$", "m"),
    (r"tch", "C"), (r"[st]ion", "San"), (r"sch", "sk"), (r"ck", "k"), (r"ph", "f"), (r"sh", "S"),
    (r"ch", "C"), (r"th", "t"), (r"qu(?=[aeio])", "kv"), (r"q", "k"), (r"x", "ks"),
    (r"sc(?=[eiy])", "s"), (r"c(?=[eiy])", "s"), (r"c", "k"), (r"dge", "j"), (r"gg", "G"),
    (r"g(?=e(?!t|ar)|y)|(?<!^)g(?=i(?![nt]))", "j"), (r"G", "g"), (r"ture", "Car"), (r"al(?=k)", "o"), (r"gn$", "n"),
    (r"ee|ea|ie", "i"), (r"oo", "u"), (r"au|aw", "o"), (r"ou|ow", "au"),
    (r"ai|ay|ei|ey", "e"), (r"oa", "o"), (r"^([^aeiou]*)i(?=[^aeiou]es?$)", r"\1ai"),
    (r"(?<=[^aeiou])le$", "al"), (r"(?<=[aeiou][bdfgjklmnprstvzCS])e(?=s?$)", ""),
    (r"(?<=[^aeiou])y$", "i"), (r"(?<=[^aeiou])y(?=[^aeiou])", "i"), (r"w", "v"), (r"I", "ai"),
]]


def _devanagari(word):
    out, i = [], 0
    word = unicodedata.normalize("NFD", word)
    while i < len(word):
        c = word[i]
        i += 1
        if c in DEV_CONS:
            phone = DEV_CONS[c]
            if i < len(word) and word[i] == NUKTA:
                phone, i = DEV_NUKTA.get(c, phone), i + 1
            out.append(phone)
            if i < len(word) and word[i] == VIRAMA:
                i += 1
            elif i < len(word) and word[i] in DEV_SIGNS:
                out.append(DEV_SIGNS[word[i]])
                i += 1
            elif i < len(word):  # inherent vowel, silent at the end of a word
                out.append("a")
        elif c in DEV_VOWELS:
            out.append(DEV_VOWELS[c])
        elif c in "ंँ":
            out.append("m" if word[i:i + 1] in tuple("पफबभम") else "n")
    return "".join(out)


def _urdu(word):
    out = []
    for i, c in enumerate(word):
        after_vowel = bool(out) and out[-1] in VOWELS
        before_alef = i + 1 < len(word) and word[i + 1] in "اآےیي"
        if c == "و":
            out.append("v" if i == 0 or before_alef else "u" if after_vowel else "o")
        elif c in "یي":
            out.append("y" if i == 0 or word[i + 1:i + 2] == "ا" else "i")
        elif c == "ا" and i == 0 and word[1:2] in ("ی", "و"):
            continue
        else:
            out.append(URDU.get(c, ""))
    return "".join(out)


def _latin(word):
    word = "".join(c for c in unicodedata.normalize("NFD", word.lower()) if c.isalnum())
    if word in IRREGULAR:
        return IRREGULAR[word]
    for pattern, repl in LATIN_RULES:
        word = pattern.sub(repl, word)
    return re.sub(r"(.)\1+", r"\1", word)


# How letters and digits are said, for names such as URL, db and v2.
SAID = dict(zip("abcdefghijklmnopqrstuvwxyz0123456789",
                "e bi si di i ef ji eC ai je ke el em en o pi kyu ar es ti yu vi dablyu eks vai zed "
                "ziro van tu tri for faiv siks seven et nain".split()))
SPELLED = set("ai api aws ci cli cpu css csv db dns dto faq fps ftp gpu gui html http https id ide io ios ip "
              "jwt kpi llm npm ocr orm os otp pdf php pk pr qa qr ram rpc sdk seo sms sql ssh ssl svg tcp tls "
              "ttl udp ui uri url usb uuid ux vm vpn xml yml".split())
# Short forms in code that people say as the full word.
SHORT = {k: v.split("/") for k, v in (pair.split("=") for pair in (
    "acc=account addr=address amt=amount app=application/app arg=argument args=arguments arr=array "
    "attr=attribute auth=authentication/authorization bg=background btn=button buf=buffer cat=category "
    "cb=callback cert=certificate cfg=config/configuration cmd=command cnt=count col=column "
    "conf=config/configuration config=configuration conn=connection ctrl=control/controller ctx=context "
    "cur=current db=database def=default del=delete desc=description dest=destination dev=development "
    "dir=directory dirs=directories doc=document docs=documents elem=element env=environment err=error "
    "errs=errors evt=event exec=execute expr=expression ext=extension fmt=format fn=function func=function "
    "hdr=header idx=index img=image imgs=images impl=implementation info=information init=initialize "
    "iter=iterator lang=language len=length lib=library libs=libraries loc=location max=maximum "
    "mgr=manager min=minimum mod=module msg=message msgs=messages nav=navigation num=number obj=object "
    "opt=option opts=options org=organization param=parameter params=parameters perm=permission "
    "perms=permissions pkg=package pos=position prev=previous prod=production/product prop=property "
    "props=properties pwd=password ptr=pointer qty=quantity ref=reference repo=repository req=request "
    "reqs=requests res=response/result resp=response ret=return seq=sequence sess=session sig=signature "
    "spec=specification src=source srv=server/service stat=statistic stats=statistics stmt=statement "
    "str=string svc=service sync=synchronize sys=system temp=temporary tmp=temporary/temp tx=transaction "
    "txn=transaction txt=text usr=user util=utility utils=utilities val=value vals=values var=variable "
    "vars=variables ver=version vol=volume win=window").split())}


def _load_words():
    """Real pronunciations of common code words that the spelling rules get wrong."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "words.tsv")
    try:
        with open(path, encoding="utf-8") as f:
            return dict(line.split() for line in f if not line.startswith("#"))
    except OSError:
        return {}


WORDS = _load_words()


def _latin_ways(word):
    word = word.lower()
    ways = [_latin(word)]
    if word in WORDS:
        ways.append(WORDS[word])
    stem = word[:-1] if word.endswith("s") and word[:-1] in SPELLED else word
    if len(word) == 1 or stem in SPELLED or len(word) <= 5 and not VOWELS & set(word):
        letters = "".join(SAID.get(c, "") for c in stem)
        ways.append(letters + ("z" if stem != word else ""))
    for full in SHORT.get(word, ()):
        ways += [_latin(full)] + ([WORDS[full]] if full in WORDS else [])
    if word.isdigit():
        ways = ["".join(SAID[c] for c in word if c in SAID)]
    return ways


WAYS = {}


def ways(word):
    """Every way to say one word, as phone strings."""
    if word not in WAYS:
        if re.search(r"[\u0900-\u097f]", word):
            found = [_devanagari(word)]
        elif re.search(r"[\u0600-\u06ff]", word):
            found = [_urdu(word)]
        else:
            found = _latin_ways(word)
        WAYS[word] = list(dict.fromkeys(re.sub(r"([aeiou])\1+", r"\1", p) for p in found if p))
    return WAYS[word]


def joined_ways(words):
    """Every way to say several words as one run. Capped, because ways multiply."""
    return ["".join(p) for p in itertools.islice(itertools.product(*map(ways, words)), 24)]


# --- distance -------------------------------------------------------------
CLOSE = {frozenset(p): c for p, c in [
    ("zj", .2), ("sz", .2), ("sS", .7), ("CS", .7), ("fp", .4), ("bv", .5), ("nm", .5),
    ("td", .6), ("kg", .6), ("pb", .6), ("Cj", .6)]}


def _costs(text):
    """Cost of dropping each phone. Vowels and the second of a double letter are cheap."""
    return [.3 if c in WEAK or i and text[i - 1] == c else 1.0 for i, c in enumerate(text)]


def _sub(a, b):
    if a == b:
        return 0.0
    if a in VOWELS and b in VOWELS:
        return .2
    if {a, b} in ({"i", "y"}, {"u", "v"}, {"o", "v"}):
        return .2
    return CLOSE.get(frozenset(a + b), 1.2)


SUB = {(a, b): _sub(a, b) for a in "abdefghijklmnopqrstuvyzCS" for b in "abdefghijklmnopqrstuvyzCS"}


def distance(a, b):
    """0 means the same sound. About 0.3 and up means a different word."""
    drop_a, drop_b = _costs(a), _costs(b)
    size = max(sum(drop_a), sum(drop_b), 1.0)
    row = [0.0, *itertools.accumulate(drop_b)]
    for x, dx in zip(a, drop_a):
        last = row[0] + dx
        new = [last]
        for j, y in enumerate(b):
            last = min(row[j + 1] + dx, last + drop_b[j], row[j] + SUB.get((x, y), 1.2))
            new.append(last)
        row = new
    return row[-1] / size


def closest(some, others):
    return min((distance(a, b) for a in some for b in others), default=9.0)


# --- names in the repository ----------------------------------------------
SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", "target", "__pycache__", ".venv", "venv"}
CODE = set(".py .js .jsx .ts .tsx .mjs .cjs .go .rs .java .kt .swift .rb .php .c .h .cc .cpp .hpp .cs .dart "
           ".scala .lua .sh .sql .vue .svelte .ex .exs .toml .yaml .yml .env .ini .tf .graphql .proto".split())
DECLARES = re.compile(
    r"\b(?:def|class|func|function|fn|struct|enum|trait|interface|type|const|let|var|val|module|message|"
    r"service|table)\s+(?:\([^)]*\)\s*)?([A-Za-z_$][\w$]*)"
    r"|^\s*(?:export\s+)?([A-Za-z_][\w]*)\s*(?::[^=\n]+)?=(?!=)"
    r"|^\s*[\"']?([A-Za-z_][\w-]*)[\"']?\s*:", re.M)
MAX_BYTES = 1_000_000


def split_name(name):
    return re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", name)


def list_files(root):
    try:
        got = subprocess.run(["git", "-C", root, "ls-files", "-z", "-co", "--exclude-standard"],
                             capture_output=True, check=True).stdout
        files = [f for f in got.decode("utf-8", "replace").split("\0") if f]
    except (OSError, subprocess.CalledProcessError):
        files = []
        for base, dirs, names in os.walk(root):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            files += [os.path.relpath(os.path.join(base, n), root) for n in names]
    return sorted(f for f in files if not SKIP_DIRS & set(f.split(os.sep)[:-1]))


def collect(root):
    """Return {name: [where, ...]} for files, folders and declared names."""
    names = defaultdict(list)
    for path in list_files(root):
        parts = path.split("/")
        for i, folder in enumerate(parts[:-1], 1):
            where = "/".join(parts[:i]) + "/"
            if where not in names[folder]:
                names[folder].append(where)
        stem = parts[-1].lstrip(".").split(".")[0]
        if stem:
            names[stem].append(path)
        full = os.path.join(root, path)
        if os.path.splitext(path)[1] not in CODE or os.path.islink(full):
            continue
        try:
            if os.path.getsize(full) > MAX_BYTES:
                continue
            with open(full, encoding="utf-8", errors="replace") as f:
                text = f.read()
        except OSError:
            continue
        line, last = 1, 0
        for m in DECLARES.finditer(text):
            name = m.group(1) or m.group(2) or m.group(3)
            start = m.start(m.lastindex)
            line, last = line + text.count("\n", last, start), start
            names[name].append(f"{path}:{line}")
    return {n: w for n, w in names.items() if w}


# --- commands -------------------------------------------------------------
SAME, NEAR, MARGIN = .16, .30, .12


def find(phrase, names, limit=NEAR):
    """Rank the names by how close some of their words sound to the phrase."""
    if re.fullmatch(r"[\x00-\x7f]*", phrase):
        said = split_name(phrase)
    else:
        phrase = re.sub(r"[\u064b-\u0652\u200b-\u200f]", "", phrase)  # Urdu vowel marks, joiners
        said = [w for chunk in re.findall(r"[\w\u0900-\u097f]+", phrase)
                for w in (split_name(chunk) if chunk.isascii() else [chunk])]
    said = [w for w in said if ways(w)]
    if not said:
        return []
    target = joined_ways(said)
    weight = [sum(_costs(ways(w)[0])) for w in said]
    by_word = [{} for _ in said]
    by_run = {}

    def word_distance(k, part):
        if part not in by_word[k]:
            by_word[k][part] = closest(ways(said[k]), ways(part))
        return by_word[k][part]

    def in_words(parts):
        """Match word by word. The name may have extra words, or another order."""
        used, total = [], 0.0
        for k in range(len(said)):
            d, i = min(((word_distance(k, p), i) for i, p in enumerate(parts) if i not in used), default=(9.0, 0))
            if d > limit:
                return None
            used.append(i)
            total += d * weight[k]
        moved = used != list(range(used[0], used[0] + len(used)))
        return total / sum(weight) + (.05 if moved else 0), " ".join(parts[i] for i in used)

    def in_runs(parts):
        """Match the joined sound, for words that dictation split differently."""
        for i in range(len(parts)):
            for j in range(i + 1, min(len(parts), i + len(said) + 2) + 1):
                if j - i != len(said):
                    run = " ".join(parts[i:j])
                    if run not in by_run:
                        by_run[run] = closest(target, joined_ways(parts[i:j]))
                    yield by_run[run], run

    hits = {}
    for name, where in names.items():
        parts = [p.lower() for p in split_name(name)]
        whole = in_words(parts)
        best = min([whole] if whole else [], default=(9.0, ""))
        best = min([best, *in_runs(parts)])
        if best[0] <= limit:
            entry = hits.setdefault(best[1], {"words": best[1], "distance": round(best[0], 3), "names": {}})
            entry["names"][name] = where
    ranked = sorted(hits.values(), key=lambda h: (h["distance"], h["words"]))
    return [h for h in ranked if h["distance"] <= ranked[0]["distance"] + MARGIN]


def audit(names):
    """Group whole names that are spelled differently but sound the same."""
    spelled = defaultdict(dict)
    for name, where in names.items():
        parts = split_name(name)
        if parts:
            spelled[" ".join(parts).lower()][name] = where
    sound = {}
    for words in spelled:
        p = "".join(ways(w)[-1 if w in WORDS and w not in SHORT else 0] for w in words.split() if ways(w))
        if sum(c not in WEAK for c in p) >= 2 and "".join(words.split()).isalpha():
            sound[words] = p
    # Compare only names whose consonants match once close pairs are folded together.
    fold = str.maketrans("zjSCpgdbvm", "ssssfktffn")
    buckets = defaultdict(list)
    for words, p in sound.items():
        buckets["".join(c for c in p if c not in WEAK).translate(fold)].append(words)
    pairs = []
    for group in buckets.values():
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                x, y = sorted((a.replace(" ", ""), b.replace(" ", "")), key=len)
                if y in (x, x + "s", x + "es"):  # same word, or its plural
                    continue
                d = distance(sound[a], sound[b])
                if d <= .08:
                    pairs.append({"distance": round(d, 3), "a": {a: spelled[a]}, "b": {b: spelled[b]}})
    return sorted(pairs, key=lambda p: (p["distance"], list(p["a"])))


def _show(names, limit=6):
    rows = [(n, w) for n, ws in names.items() for w in ws]
    for n, w in rows[:limit]:
        print(f"    {n}  {w}")
    if len(rows) > limit:
        print(f"    ... {len(rows) - limit} more places")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("find", help="names that sound like a phrase")
    f.add_argument("phrase")
    a = sub.add_parser("audit", help="names that sound like each other")
    for p in (f, a):
        p.add_argument("--root", default=".")
        p.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if not os.path.isdir(args.root):
        ap.error(f"not a folder: {args.root}")
    names = collect(args.root)
    if args.cmd == "find":
        hits = find(args.phrase, names)
        guesses = [] if hits else find(args.phrase, names, limit=.45)[:5]
        status = "NONE" if not hits else "ONE" if len(hits) == 1 else "SEVERAL"
        if args.json:
            print(json.dumps({"status": status, "hits": hits, "guesses": guesses}, ensure_ascii=False, indent=1))
            return
        print(f"{status}: {len(hits)} different spelling(s) sound like \"{args.phrase}\"")
        for h in hits:
            print(f"  {h['words']}  (distance {h['distance']})")
            _show(h["names"])
        if guesses:
            print("Closest names, too far to trust:")
        for h in guesses:
            print(f"  {h['words']}  (distance {h['distance']})")
            _show(h["names"], 2)
    else:
        pairs = audit(names)
        if args.json:
            print(json.dumps(pairs, ensure_ascii=False, indent=1))
            return
        print(f"{len(pairs)} pair(s) of names sound the same, from {len(names)} names")
        for p in pairs:
            print(f"  {next(iter(p['a']))}  <->  {next(iter(p['b']))}  (distance {p['distance']})")
            _show(next(iter(p["a"].values())), 3)
            _show(next(iter(p["b"].values())), 3)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
        sys.stdout.flush()
    except BrokenPipeError:  # output piped to head
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
