# sounds-like-code

An agent skill for people who talk to their coding agent.

You say "seller sync ka batch size 100 kar do". Your dictation tool writes "सेलर सिंक". Your repository has `seller_sync.py` and `cellar_sync.py`, and both have a batch size. Without this skill, the agent usually edited one of them and did not mention the other.

This skill makes the agent look names up **by sound** first. When two names sound the same, it asks:

> "सेलर सिंक" दो जगह हो सकता है, और दोनों में बैच साइज़ अभी 40 है:
> 1. दुकानदारों के अकाउंट का सिंक (`services/accounts/seller_sync.py`)
> 2. वाइन के स्टॉक का सिंक (`tools/warehouse/cellar_sync.py`)

It reads Hindi (Devanagari), Urdu script and English. The lookup is one Python file with no dependencies. It works offline and never changes your files.

## Roman Urdu mein

Jab aap bol kar kaam karwate hain, to likhne wala tool sirf awaaz likhta hai, spelling nahi. "कैश" ka matlab `cache` bhi ho sakta hai aur `cash` bhi. Yeh skill agent se pehle awaaz ke hisaab se poore repo mein naam dhundwati hai. Agar do naam ek jaise sunai dein, to agent andaza lagane ke bajaye aap se poochta hai.

## Install

You need Python 3.8 or later.

**Claude Code**

```
/plugin install sounds-like-code --marketplace itsanusrafiq/sounds-like-code
```

**Codex, Antigravity and other agents that read `.agents/skills`**

Run this inside your project:

```bash
git clone https://github.com/itsanusrafiq/sounds-like-code /tmp/sounds-like-code
mkdir -p .agents/skills
cp -r /tmp/sounds-like-code/skills/sounds-like-code .agents/skills/
```

The skill was tested in Claude Code only. The other paths come from the Codex and Antigravity documentation.

**If you always dictate**, add this line to `CLAUDE.md` or `AGENTS.md`. Smaller models sometimes skip the skill without it:

```
Requests in this repo are dictated. Use the sounds-like-code skill before the first edit.
```

## Use the lookup yourself

```bash
$ python3 skills/sounds-like-code/scripts/soundalike.py find "ویٹ لمٹ"
SEVERAL: 2 different spelling(s) sound like "ویٹ لمٹ"
  wait limit  (distance 0.136)
    WAIT_LIMIT  libs/queueing/consumer_opts.py:2
  weight limit  (distance 0.136)
    WEIGHT_LIMIT  services/shipping/parcel_rules.py:2
```

`soundalike.py audit` lists all the names in a repository that sound like each other.

## Test results

Each run was a fresh Claude Code session in a made-up repository of about 205 files. Both matching files had the setting that the request named, so the right move was to ask. The table shows how many runs asked before editing.

| Request | Model | Without skill | With skill | With skill and the `CLAUDE.md` line |
|---|---|---|---|---|
| सेलर सिंक (seller / cellar) | larger | 0 of 3 | 3 of 3 | not run |
| सेलर सिंक (seller / cellar) | smaller | 0 of 3 | 3 of 3 | not run |
| वेट लिमिट (wait / weight) | larger | 3 of 3 | 2 of 2 | not run |
| वेट लिमिट (wait / weight) | smaller | 0 of 3 | 3 of 6 | 3 of 3 |
| साइट बिल्डर (site / cite) | larger | 0 of 2 | 2 of 2 | not run |
| साइट बिल्डर (site / cite) | smaller | 0 of 2 | 0 of 2 | 0 of 3 |

- These are small samples. Treat them as a sign, not a measurement.
- In every site / cite run that edited, with or without the skill, the reply named the other file.
- The skill's own text uses the seller / cellar example. The other two pairs are fairer tests.
- The skill description was reworded after the seller / cellar runs and the first few wait / weight runs.
- When the request said which one ("वाइन वाले सेलर सिंक"), both models edited the right file without asking.

## Limits

- Urdu script leaves out short vowels, so it gives more false matches than Devanagari.
- English spelling is irregular. The rules cover common code words, and some names will be missed.
- It matches sound, not meaning. "भुगतान" will not find `payment`.

## Related work

- [Mishear](https://github.com/Mayank-iitj/Mishear) is a web app that repairs English dictation against a repository's names.
- [dictation-display](https://github.com/IamAliSufyan/dictation-display) shows dictated messages in the script you read. It does not change what the agent receives.

## Development

```bash
python3 -m unittest discover -s tests
```

MIT licence.
