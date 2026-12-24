"""Measure the lookup on spellings that people really wrote.

    python3 tools/evaluate.py DAKSHINA_FOLDER cmudict.dict CODE_FOLDER...

Uses the dev and test word lists of Google's Dakshina dataset (Hindi and Urdu)
for the English words that appear in names in the given code folders.
"""
import collections
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "sounds-like-code",
                                "scripts"))
import soundalike as s  # noqa: E402


def main(dakshina, dictionary, folders):
    with open(dictionary, encoding="utf-8") as f:
        english = {line.split()[0] for line in f}
    count = collections.Counter()
    for folder in folders:
        for name in s.collect(folder):
            count.update({p.lower() for p in s.split_name(name)})
    vocab = [w for w, n in count.most_common() if n >= 4 and len(w) >= 3 and w in english]
    rng = random.Random(7)
    for lang in ("hi", "ur"):
        pairs = []
        for part in ("dev", "test"):
            with open(f"{dakshina}/{lang}/lexicons/{lang}.translit.sampled.{part}.tsv", encoding="utf-8") as f:
                pairs += [tuple(line.split("\t")[:2]) for line in f]
        known = set(vocab)
        pairs = sorted({(a, b) for a, b in pairs if b in known and len(b) >= 4})
        report(f"{lang} one word", {w: ["x"] for w in vocab}, pairs)
        names, asked = {f"{rng.choice(vocab[:900])}_{rng.choice(vocab[:900])}": ["x"] for _ in range(1500)}, []
        for _ in range(120):
            (a, b), (c, d) = rng.sample(pairs, 2)
            middle = [rng.choice(vocab[:900])] if rng.random() < .4 else []
            names["_".join([b, *middle, d])] = ["x"]
            asked.append((f"{a} {c}", f"{b} {d}"))
        report(f"{lang} two words", names, asked)


def report(title, names, asked):
    found = wrong = total = 0
    for said, want in asked:
        hits = [h["words"] for h in s.find(said, names)]
        found += want in hits
        wrong += bool(hits) and want not in hits
        total += len(hits)
    n = len(asked)
    print(f"{title}: {n} asked, {found / n:.0%} found, {wrong / n:.0%} only wrong names, {total / n:.1f} hits each")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
