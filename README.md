# humanize

> Anti-slop framework for Claude Code: skill, scorer, agent, hook, and always-on rule. Flags 36 AI-writing patterns and 3 clarity problems, with separate profiles for academic, docs, blog, and commit text. Extends [blader/humanizer](https://github.com/blader/humanizer) (synced at v5.0.0).

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Compatible: Claude Code](https://img.shields.io/badge/Compatible-Claude%20Code-blue)](https://claude.ai/claude-code)
[![Compatible: OpenCode](https://img.shields.io/badge/Compatible-OpenCode-green)](https://opencode.ai)

## What this is

`humanize` is six tools that work together so AI slop has no clear path into your prose:

| Layer | Component | Triggered by |
|---|---|---|
| 1 | Always-on rule, `rules/10-anti-slop.md` (the plugin loads it at session start; `install.sh` copies it to `~/.claude/rules/`) | Loaded into every session |
| 2 | `/humanize` slash command | Manual invocation |
| 3 | PostToolUse hook on Write/Edit | Fires automatically when Claude writes prose |
| 4 | `humanizer-reviewer` subagent | On demand, or proactively after long drafts |
| 5 | `humanize_score.py` CLI | Pattern scoring; exits non-zero above threshold |
| 6 | `burstiness_check.py` CLI | Statistical signatures the pattern list cannot see |

Plus four **domain profiles** (academic, docs, blog, commit) with their own carve-outs. Em-dashes are fine in scientific prose. Passive voice is correct in IMRaD methods. Vague attributions are flagged hard in academic but allowed (with citation) in docs. The framework adapts.

## What it detects (39 patterns)

Inherits 26 from [blader/humanizer](https://github.com/blader/humanizer) v5.0.0, ordered strongest first in six groups: staging instead of stating (not-X-but-Y contrasts, one-line closers, staged openers), rhythm by rule (forced triads, dashes), inflation and borrowed authority, formatting by rule, leftovers from the chat, and writing for the wrong reader (a reply that re-explains context the other person already has). Summaries in [SKILL.md](SKILL.md), full text with before/after in [patterns/core.md](patterns/core.md). Upstream's "what to protect" rules come first: direct quotes are copied exactly, the writer's conclusion keeps its strength, and informal text (chats, rants, reviews) is left alone unless two unrelated tells show up together.

New extensions (#27-36):

| # | Pattern | Why it matters |
|---|---|---|
| 27 | Citation laundering ("studies show" with no citation) | Academic-killer |
| 28 | Manuscript boilerplate ("To the best of our knowledge…") | Generic paper opener |
| 29 | Tutorial-script scaffolding ("Let's walk through…") | Doc tutorial-script feel |
| 30 | Stat parade without effect size | Frequentist hedging |
| 31 | Temporal hedge ladders | Stacked time-disclaimers |
| 32 | Polysyndetic tripleting | Stronger rule-of-three |
| 33 | AI-flavoured commit verbs ("improves", "enhances") | Commit-specific |
| 34 | Methodology pseudo-precision ("careful", "rigorous", "comprehensive") | Self-praise without specifics |
| 35 | Dissertation-grade hedging where stance is required | Academic-only |
| 36 | Padding and signposting ("It is worth noting", "To summarise") | Length without content |

Clarity checks (#37-39), from WebAIM's [Tips for Writing Clearly and Simply](https://webaim.org/blog/tips-for-writing-clearly-and-simply/). People write these too, so they carry low weights:

| # | Pattern | Why it matters |
|---|---|---|
| 37 | Hedge clusters (three or more of "maybe", "kind of", "probably"… in a paragraph) | Backs away from every claim |
| 38 | Generic headings ("Overview", "Conclusion") and titles of 10+ words | Readers cannot skim to what they need |
| 39 | Vague quantities ("a lot more", "numerous") | The reader guesses at a number you have |

WebAIM's other tips (logical order, lists and tables, reading aloud, rewriting instead of patching) need judgment, so they live in the skill's process, not the scorer. Its advice to use transition words is not enforced: "Additionally" and "Furthermore" are §12 tells.

## Install (Claude Code plugin, recommended)

```
/plugin marketplace add rlorenzo/humanize
/plugin install humanize@humanize-rlorenzo
```

The plugin registers the skill, the `humanizer-reviewer` subagent, and the PostToolUse
hook automatically. Its SessionStart hook also loads the always-on rule into every
session. Set `HUMANIZE_RULE=off` to leave the rule out. If `install.sh` already put a
copy in `~/.claude/rules/`, the plugin skips its own so the rule never loads twice.

## Install (Claude Code, file-based)

```bash
# Clone
git clone https://github.com/rlorenzo/humanize.git ~/.claude/skills/humanize
# Activate the agent
cp ~/.claude/skills/humanize/agents/humanizer-reviewer.md ~/.claude/agents/
# Install skill + rule, then wire the hook into settings.json (copy the
# PostToolUse entry from hooks/hooks.json, adjusting the script path)
bash ~/.claude/skills/humanize/install.sh
```

For OpenCode users:

```bash
git clone https://github.com/rlorenzo/humanize.git ~/.config/opencode/skills/humanize
```

## Install (skill only, no git history)

```bash
git clone --depth 1 https://github.com/rlorenzo/humanize.git /tmp/humanize &&
  mkdir -p ~/.claude/skills/humanize &&
  cp -r /tmp/humanize/SKILL.md /tmp/humanize/patterns ~/.claude/skills/humanize/ &&
  rm -rf /tmp/humanize
```

## Usage

### Manual invocation

```
/humanize [paste your text]
```

```
/humanize --profile=academic [paste]
```

```
/humanize --voice=path/to/sample-of-my-writing.md [paste]
```

By default you get back only the finished text, ready to copy. Ask for more when you
want it:

| Ask | Result |
|---|---|
| "Humanize this." | The finished text, with no commentary. |
| "Humanize this and show the edits." | The finished text, its score, and a short list of the main changes. |
| "Review this without rewriting." | The passages worth changing and why. Files are left alone. |

### CLI scoring

```bash
$ python ~/.claude/skills/humanize/scripts/humanize_score.py STAGE3/MANUSCRIPT.md
humanize_score: 8.4/100  (minor_residue)
profile:        academic  (3,420 words)
scope:          38 scorable patterns, not detector evasion — see DETECTION_ROBUSTNESS.md
top offenders:
  - methodology_pseudo                weighted=12.50
  - inflated_significance             weighted=7.50
  - citation_laundering               weighted=5.00
  - hyphenated_pairs                  weighted=2.40
  - stacked_qualifiers                weighted=1.50
```

```bash
# JSON output for CI / pipelines
python humanize_score.py --json --profile=docs README.md
```

### What the score does not mean

The number is a weighted rate of the 38 scorable patterns in this catalogue (39
total; #26, re-explaining what the reader already knows, needs conversation context
no file-based scorer has), per 100 words.
A long clean draft and a short one score the same. That is a claim about writing
quality, and nothing more.

It is **not** a prediction about any AI detector. Detectors such as
[Pangram](https://www.pangram.com/) and GPTZero use trained classifiers, not this
pattern list, and clearing the catalogue does not predict how they score. A score of
0 means these 38 patterns are absent. It does not mean text will pass a classifier,
and nothing here should be relied on as though it did.

[DETECTION_ROBUSTNESS.md](DETECTION_ROBUSTNESS.md) covers the detectors and the
argument in full. It is worth reading before trusting any score, including this one.

The defensible reason to use this tool is the one the always-on rule argues for:
future sessions read past output and infer "this is how we write here", so an
untreated pattern becomes house style. Catching it at write-time is cheaper than
catching it at review.

### Statistical check

`burstiness_check.py` measures what the pattern list structurally cannot: a draft
can score clean on all 38 patterns and still read as machine-written because every
sentence is the same length.

```bash
$ python ~/.claude/skills/humanize/scripts/burstiness_check.py STAGE3/MANUSCRIPT.md
profile:         default
sentences:       42  (mean 18.4 ± 11.2 words, CV 0.610)
paragraphs:      7   (CV 0.383)
lexical MATTR50: 0.812
func-word ratio: 0.472
subord density:  0.061
                 (paragraph_cv, MATTR50, func-word ratio and subord density are reported only; no threshold is asserted)
flags:           none
```

**Read the sentence CV. It is the only metric here that carries a threshold**
(want >= 0.55, or >= 0.50 with `--profile=esl`; that offset is an untested
allowance for non-native writers, not a second calibrated bar). The other four are printed as
diagnostics with nothing asserted about them.

The composite `signature_score` was tested against two labelled corpora and
**retired in 2.0.0**. `sentence_cv` is the only one of its five inputs that
cleared the bar on both: separation AUC against a bar of 0.65, set before any
result was seen:

| metric | HC3 | RAID | RAID chat-only | |
|---|---|---|---|---|
| `sentence_cv` | 0.764 | 0.663 | 0.720 | kept |
| `lexical_diversity` | 0.672 | 0.575 | 0.582 | retired: reverses sign between corpora |
| `function_word_ratio` | 0.600 | 0.553 | 0.576 | retired |
| `subordinate_density` | 0.518 | 0.514 | 0.590 | retired |
| `paragraph_cv` | n/a | n/a | n/a | retired: untestable on either corpus |

Measured on 4,330 length-matched HC3 documents and 4,867 RAID human/AI pairs
sharing a source text, over eight domains and eleven generators.

`sentence_cv` separates best against instruction-tuned generators (0.809 for
cohere-chat, 0.789 for gpt4, 0.785 for mistral-chat, 0.777 for chatgpt, against
0.550-0.617 for the weakest base models), which is the regime this tool is
actually pointed at. It is not a clean base-versus-chat split: cohere, a base
model, reaches 0.713 and beats two of the chat models. The module docstring
carries the detail, and
`scripts/calibration/results/raid_phase1.json` carries the full table.

### Installing the scorers as commands

Optional, if you want them on your `PATH` outside Claude Code:

```bash
pip install .          # or: uv tool install .
humanize-score --profile=academic MANUSCRIPT.md
burstiness-check MANUSCRIPT.md
```

Both scorers are pure Python with **zero dependencies** and need Python 3.14+. The
hook takes the first new-enough interpreter it finds: `python3`, `python`, then
`python3.19` down to `python3.14`, then the Windows `py -3` launcher. So a system
`python3` that is too old (macOS ships 3.9) is fine as long as a newer one is on
`PATH`. If none is, a message at session start says so and the hook stays off until
you install one (for example `brew install python`) and restart Claude Code.

### Hooked into write time

The hook auto-fires after any `.md` / `.tex` Edit/Write and warns when the score exceeds 10, or when a file of at least 10 sentences has uniform sentence lengths (`sentence_cv` under its target). Tune the score with `HUMANIZE_THRESHOLD=20` in your shell.

The hook stays silent to Claude otherwise, including when it fails: a scoring bug must never block a write. That silence hid a real bug once, so set `HUMANIZE_DEBUG=1` to see on stderr what it decided and why:

```bash
$ echo '{"tool_input":{"file_path":"draft.md"}}' | HUMANIZE_DEBUG=1 ~/.claude/hooks/humanize-post-write.sh
[humanize:debug] draft.md scored 4.0 at or under threshold 10
```

Files over 2 MB are skipped. The hook runs on every write, and a 9 MB file took 6.7 s to score; a prose draft is not 2 MB.

### Subagent for deep review

```
> Have the humanizer-reviewer audit this manuscript
```

The agent loads the file, runs the scorer, identifies top-5 offenders by line, rewrites them, self-audits, and reports back.

## Voice calibration

Drop a sample of your own writing and the skill will match your rhythm, vocabulary, and quirks rather than producing a generic "clean" rewrite:

```
/humanize --voice=blog-archive/2024-09-thoughts.md
[paste AI-generated draft]
```

## Domain profiles at a glance

| Pattern | academic | docs | blog | commit |
|---|---|---|---|---|
| Em-dash overuse | OK in moderation | flag | flag | flag |
| Passive voice | OK in IMRaD methods | flag | flag in active voice | flag |
| Hedging | report-grade OK | flag | flag hard | flag hard |
| Stat parade | flag hard | flag | n/a | n/a |
| Citation laundering | flag hard | flag | flag | n/a |
| Manuscript boilerplate | flag hard | n/a | n/a | n/a |
| AI commit verbs | n/a | n/a | n/a | flag hard |

## Why six layers?

The blader/humanizer skill is excellent but **passive only**: Claude only humanises when you type `/humanizer`. Every other write goes through unfiltered. AI slop compounds across sessions because future sessions index "this is how we write here."

`humanize` closes the loop:

- The **rule** (`rules/10-anti-slop.md`) puts the directive into every session prompt.
- The **hook** catches AI patterns at write-time, before they're committed.
- The **scorer** gives a number you can grep in CI and pre-commit.
- The **subagent** does the heavy review on demand.
- The **skill** does the manual cleanup with voice calibration.
- The **profiles** stop us from "fixing" passive voice in a methods section or em-dashes in an academic paper.

## Acknowledgments

This work would not exist without:

- [blader/humanizer](https://github.com/blader/humanizer): MIT, the foundation
- [Wikipedia: Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing): pattern catalog
- [WikiProject AI Cleanup](https://en.wikipedia.org/wiki/Wikipedia:WikiProject_AI_Cleanup): maintains the source

## Changelog

See [CHANGELOG.md](CHANGELOG.md). Releases are tagged `vMAJOR.MINOR.PATCH`; a
marketplace or clone install can pin to a tag.

## License

MIT. See [LICENSE](LICENSE).

## Credits

Original author: Kimal Honour Djam ([@kimhons](https://github.com/kimhons)): the
six-layer design, and patterns 27-35. Patterns 36-39 were added in this fork.

Patterns 1-26 come from [blader/humanizer](https://github.com/blader/humanizer),
which draws them from Wikipedia's "Signs of AI writing".

Maintained as a fork by Rex Lorenzo ([@rlorenzo](https://github.com/rlorenzo)).
