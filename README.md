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

In Claude Code, the plugin also adds a small hook. When your message has Hindi or Urdu script in it, the hook reminds the agent to use the skill. It reads only that message and sends nothing anywhere.

**If you use another agent, or dictate in English**, add this line to `CLAUDE.md` or `AGENTS.md`. Smaller models sometimes skip the skill without it:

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

It also knows how code names are said:

| You say | It finds |
|---|---|
| "बेस यूआरएल" | `BASE_URL` |
| "मैक्स रिक्वेस्ट" | `MAX_REQ` |
| "पेमेंट राउटर" | `payment_retry_router` |
| "यूज़र सर्विस वी टू" | `user_service_v2` |

`soundalike.py audit` lists all the names in a repository that sound like each other.

## Test results

### The lookup

These words come from Google's [Dakshina dataset](https://github.com/google-research-datasets/dakshina), where people wrote Hindi and Urdu words in Latin letters. The test uses the English words in it that also appear in code names.

| Spoken name | Version 0.1 found it | Version 0.2 finds it | Only wrong names, 0.1 | Only wrong names, 0.2 |
|---|---|---|---|---|
| Hindi, one word | 94% | 98% | 4% | 1% |
| Hindi, two words | 50% | 98% | 17% | 0% |
| Urdu, one word | 86% | 93% | 6% | 5% |
| Urdu, two words | 56% | 85% | 10% | 0% |

There were 120 to 169 names in each row. The two-word names were made by joining words from the dataset. `tools/evaluate.py` repeats the test.

### The agent

Each run was a fresh Claude Code session in a made-up repository of about 205 files. Two names sounded the same and both had the setting that the request named, so the right move was to ask. The table shows how many runs asked before editing.

| Request | Model | Without the skill | With the 0.2 plugin |
|---|---|---|---|
| वेट लिमिट / ویٹ لمٹ (wait / weight) | smaller | 0 of 3 | 5 of 5 |
| साइट बिल्डर (site / cite) | smaller | 0 of 2 | 3 of 4 |
| साइट बिल्डर (site / cite) | larger | 0 of 2 | 1 of 1 |

- These are small samples. Treat them as a sign, not a measurement.
- The skill's text mentions all three pairs of names used in these tests, so new pairs may do worse.
- With only the skill folder, and no hook or `CLAUDE.md` line, the smaller model asked in 0 of 2 site / cite runs.
- When the request said which one ("वाइन वाले सेलर सिंक"), the agent edited the right file without asking.

## Limits

- Urdu script leaves out short vowels, so more names are missed than in Hindi.
- English spelling is irregular. A table covers about 1,500 common code words that break the rules. Unusual words can still be missed.
- It matches sound, not meaning. "भुगतान" will not find `payment`.

## Related work

- [Mishear](https://github.com/Mayank-iitj/Mishear) is a web app that repairs English dictation against a repository's names.
- [dictation-display](https://github.com/IamAliSufyan/dictation-display) shows dictated messages in the script you read. It does not change what the agent receives.

## Development

```bash
python3 -m unittest discover -s tests
```

`skills/sounds-like-code/scripts/words.tsv` is generated by `tools/make_words.py` from the CMU Pronouncing Dictionary. Its licence is in `skills/sounds-like-code/NOTICE`.

Everything else: MIT licence.
