---
name: sounds-like-code
description: Use when a request was spoken or dictated and names a file, function, setting or service by sound, such as code words written in Devanagari or Urdu script (कैश, सेलर सिंक, کیش, ویٹ لمٹ), odd homophones in Latin text ("cue", "sailor sink"), or a spoken name that grep cannot find. Use before the first edit even when the English spelling looks obvious or grep already found a match.
---

# Sounds Like Code

## Overview

Dictation keeps the sound of a name and loses its spelling. "कैश" is `cache` and also `cash`. "सेलर" is `seller` and also `cellar`. The first spelling you think of often exists in the repository, so grep succeeds and the other match stays unseen.

**Look up the sound before you look up a spelling.**

## Steps

1. Take the spoken name out of the request, without grammar words and values. From "सेलर सिंक का बैच साइज़ सौ कर दो", take "सेलर सिंक".
2. Run the lookup before the first edit. `scripts/` is in this skill's folder:

   ```bash
   python3 <skill-folder>/scripts/soundalike.py find "सेलर सिंक" --root <repo>
   ```

3. Act on the first word of the output:

| Output | What to do |
|---|---|
| `ONE` | Use that name. |
| `SEVERAL` | Open each match and check it for the thing the user asked to change. Then use the next table. |
| `NONE` | The word may be a translation (भुगतान for `payment`) or too garbled. Search by meaning. The output may list closest names: offer them as a question, and do not edit them on your own guess. |

For `SEVERAL`:

| What you found | What to do |
|---|---|
| The user's own words fit only one match ("वाइन वाला", "accounts में") | Do the work there. Name the other match in your reply. |
| Only one match has the thing they asked for | Do the work there. Name the other match in your reply. |
| Two or more matches have it | Change nothing yet. Ask which one. |

Before you edit, count the matches that have the thing they asked for. If the count is 2 or more and the user's words name no difference, your whole reply is the question below.

"Site builder" being a more usual phrase than "cite builder" does not settle it, and neither does a docstring that fits the word you guessed. The user said a sound, and you chose the word. A match that is more common, more central to the product, or closer in distance is still only one of the matches. Distance measures sound, and all of these sound the same.

## How to ask

The answer will probably be dictated too, so the two names will sound the same again. Number the choices and describe each by what it does:

> "Seller sync" do jagah ho sakta hai, dono mein batch 40 hai:
> 1. Dukandaron ke accounts (`services/accounts/seller_sync.py`)
> 2. Wine ka stock (`tools/warehouse/cellar_sync.py`)
>
> 1 ya 2?

Reply in the script the user reads, if you know it. Dictation tools choose the script of the message, and many Urdu speakers get Devanagari they cannot read.

## Names that collide

`soundalike.py audit --root <repo>` lists names in the repository that sound like each other. Use it when the user asks which names to rename, or before you add a name that people will say aloud.

## Limits

The lookup knows Devanagari, Urdu script and English spelling. It also knows spelled letters ("यूआरएल" for `url`), digits (`v2`) and common short forms ("रिक्वेस्ट" for `req`). It matches sound only, so values, translated words and the choice between matches are yours to work out.
