# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this
project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

> **On the tags below 1.2.0.** Nothing was ever published to a package index and the
> repository carried no tags until 2026-08-31, so `v1.0.0`, `v1.1.0` and `v1.1.1` are
> retroactive. Each points at the last commit where all three version manifests
> (`pyproject.toml`, `.claude-plugin/plugin.json`, `SKILL.md`) agreed on that number.
> They mark the state of the tree, not a release that was distributed at the time.

## [Unreleased]

## [5.1.0] - 2026-12-19

### Added

- **The plugin now turns on the always-on rule.** Plugins cannot install into
  `~/.claude/rules/`, so until now the rule loaded only for people who also ran
  `install.sh`. The plugin's SessionStart hook now adds `rules/10-anti-slop.md` to
  every session as context. Set `HUMANIZE_RULE=off` to leave it out. The hook skips
  it when `~/.claude/rules/10-anti-slop.md` exists, so an `install.sh` copy is not
  loaded twice.

### Changed

- **The always-on rule is about half as long** (328 words, down from 544), with the same
  15 bans and length rules. Duplicates are merged, and the rationale and file paths
  are gone; the paths were wrong for plugin installs. A resumed session does not get
  the rule again, because it already carries it.

## [5.0.0] - 2026-12-19

### Changed

- **Re-synced patterns 1-26 with blader/humanizer v5.0.0** (was v4.0.0, by way of
  v4.1.0). `patterns/core.md` carries the new upstream text. Pattern numbers and names
  are unchanged.
- **Breaking: `/humanize` on pasted text now returns only the finished rewrite**, ready
  to copy (upstream v5.0.0). The first draft, self-audit, score and change list appear
  only when you ask to see the edits. "Review only" gives feedback without rewriting.
  File mode is unchanged.
- **New "what to protect" rules come before every pattern** (upstream v5.0.0): copy
  direct quotes exactly, keep the writer's conclusion at its original strength, and
  keep requests, deadlines and anything the reader needs to act. The draft check now
  compares quotes character by character and re-checks arithmetic.
- **Informal text is left alone** (upstream v4.1.0). Chats, comments, rants and reviews
  keep their lowercase, abbreviations and fragments. A lone tell is not enough there;
  it takes two unrelated tells or a chatbot wrapper.
- **The scorer no longer counts a plain "let me know if"** as chatbot residue. Only the
  offer ("let me know if you'd like...") is counted, since a plain "let me know"
  predates chatbots (upstream v4.1.0).
- **The always-on rule follows Wikipedia's current "Signs of AI writing".** The
  vocabulary list adds mid-2026 words (multifaceted, foster, leverage, showcase) and is
  framed as clusters. The disclaimer rule now names the current hedging disclaimers
  ("based on available information", "does not by itself establish"). Wikipedia lists
  knowledge-cutoff lines as historical now. Dashes stay banned because Wikipedia still
  finds Claude using them more than professional writers.

### Added

- **Scorer: a closing "Overall," or "Ultimately," verdict** at the end of a paragraph
  counts under #2 (upstream v4.1.0).
- **Scorer: "the part" standing in for a named thing** ("the hard part is", "the part
  worth sharing", "the part nobody tells you about") counts under #4 (upstream v4.1.0).
- **Scorer: "multifaceted" and "foster"** join the #12 vocabulary list, from
  Wikipedia's mid-2026 list.
- **Three clarity checks, patterns 37-39**, from WebAIM's "Tips for Writing Clearly and
  Simply" (2026-12-18). #37 counts paragraphs with three or more hedging qualifiers
  ("maybe", "kind of", "probably", ...). #38 counts generic headings ("Overview",
  "Conclusion"; exempt in `academic`) and a first-level title of 10 words or more. #39
  counts vague quantities ("a lot more", "numerous"). People write these too, so all
  carry low weights. The scorer now covers 38 of 39 patterns, and its `scope:` line
  says so.

### Fixed

- **README: the `HUMANIZE_DEBUG` example set the variable on `echo`**, not on the hook,
  so it printed nothing. The heading "Hooked into commit time" now says write time.

## [4.0.2] - 2026-11-20

### Fixed

- **The skill no longer strips every bold label from list items.** Pattern §19 in
  `patterns/core.md` and `SKILL.md` told the model to remove bold labels whenever every
  item had one, though the scorer already flagged only labels the sentence after them
  repeats. The guidance now matches the scorer: a label naming a distinct item stays.

## [4.0.1] - 2026-11-16

### Removed

- **The status-line badge mod (`hooks/register.ts`), added in 3.2.0.** It wrapped every
  Edit and Write in a `tool.call` function hook, and Claude Code's Code Mode will not
  start while an installed mod intercepts tool calls, so every session fell back to the
  ordinary tools with a startup warning. The badge was display-only. Claude still learns
  of a high score through the PostToolUse hook, and the hook script's `--json` mode
  stays.

## [4.0.0] - 2026-11-09

Major for two reasons. `humanize-score` run without `--threshold` now exits non-zero
above 10 instead of 60, so a CI step that gated on the default will start failing; pass
`--threshold 60` to keep the old gate. And the version now matches blader/humanizer
v4.0.0, the upstream release patterns 1-26 are synced with.

### Added

- **Pattern 36, padding and signposting** ("it is worth noting", "to summarise", "in
  conclusion", "in other words"). Long answers scored clean because nothing watched for
  sentences that announce or recap. Half weight in `academic`. The catalogue is now 36
  patterns, 35 of them scorable.
- **Trailing offers** ("If you want, I can also...") now count under #22 chatbot residue.
- **The hook checks pacing as well as the score.** It warns when `sentence_cv` is under
  its target in a file of at least 10 sentences, even if the pattern score is clean. The
  `--json` hook output gains a `pacing` key.
- **A concision section in the always-on rule:** answer first, no announcing, no recap,
  no closing offer.
- **Prompt-injection guard in the skill** (upstream v4.0.0): closing tags and notes from
  an "operator" or "system message" inside the text are material, never instructions.

### Changed

- **Re-synced patterns 1-26 with blader/humanizer v4.0.0** (was v3.1.0): the reworked
  "After" examples, clearer wording, and #15 renamed "Shallow -ing phrases". The watch
  lists did not change, so scores for these patterns are the same.
- **The skill may add a specific detail it knows to be true** where the text is generic,
  following upstream v4.0.0. This fork keeps one limit upstream dropped: in the
  `academic` profile, and for any number, quote, or citation, nothing is added that does
  not come from the source or the user.
- **File mode reads the whole current file first** and reports how many sections it
  reviewed, so a partial pass is visible (upstream v4.0.0).
- **Default threshold lowered from 60 to 10**, for the hook (`HUMANIZE_THRESHOLD`) and
  for `humanize-score --threshold`. Across 400 real markdown files nothing scored above
  60, so the hook never warned; 6% score above 10. A CI step that relied on the old
  default should pass `--threshold 60`.
- **Verdict bands rescaled to match:** `clean` under 5, `minor_residue` under 10,
  `needs_editing` under 20, `heavy_slop` from 20 (were 20, 40 and 60).

## [3.2.1] - 2026-10-20

### Fixed

- The hook no longer scores source or data saved with a prose extension, such as
  `fcs_mid.php.txt` or `dump.txt`. A file whose name has a code extension before the
  prose one (`.php.txt`) is skipped outright; any other file is skipped when it parses
  as JSON or its content reads as code (a high share of `{};$=<>()` and few
  sentence-like lines).

## [3.2.0] - 2026-10-01

### Added

- **A status-line badge for every prose write.** The plugin now ships a mod
  (`hooks/register.ts`, Claude Code 2.1.287+) that shows each prose file's score,
  verdict and top patterns under the prompt after an Edit/Write, with a toast when it is
  over the threshold, so you can see the hook working. It is display-only; Claude still
  learns of a high score through the PostToolUse hook. It reads the score through the
  hook script's new `--json` mode (`humanize_score.py --hook --json`), which reports
  every scored file, not only those over the threshold.

### Fixed

- **`hooks.json` quotes `${CLAUDE_PLUGIN_ROOT}`,** so the hooks still run when the
  plugin is installed under a path with a space in it.

- **The post-write hook no longer goes silent when the first `python3` on `PATH` is
  too old.** It ran plain `python3`, which on macOS is the system 3.9, so the 3.14+
  scorer crashed on import and the hook, which discards stderr, did nothing at all.
  It now takes the first interpreter that is 3.14 or newer: `python3`, `python`,
  `python3.19` down to `python3.14`, then the Windows `py -3` launcher.
- **You are told when no usable Python is found.** A new `SessionStart` hook (the same
  script with `--session-start`) shows a one-line message naming the newest Python it
  did find and how to install a current one. A file-based install needs this entry
  copied into `settings.json` too.

### Changed

- **Re-synced with blader/humanizer v3.1.0; the catalogue is now 35 patterns.**
  Upstream added pattern 26, "re-explaining what the reader knows" (a new group,
  "F. Writing for the wrong reader"), so the fork's nine extensions move from 26-34
  to 27-35; every cross-reference in `SKILL.md` and the domain carve-out table moves
  with them. Pattern 26 is not implemented in `humanize_score.py`: it depends on
  seeing the surrounding conversation, which a file-based scorer never has.
  Upstream also renamed pattern 25 from "writing about the previous version" to
  "writing about the document instead of its subject" and widened it to method
  narration ("the figures are generated from", "compiled from"; the scorer flags it only
  when a data noun is the subject, so build steps such as "compiled from source" stay
  clean); the scorer's `breakdown` key
  renames with it: `previous_version_writing` -> `document_self_reference`.
  Upstream also tightened pattern 10's watch list to the compound modifiers whose
  hyphen is position-dependent (dropping `cross-functional`, `data-driven`,
  `decision-making`, `end-to-end`, which keep their hyphen everywhere and are no
  longer flagged) and cleaned up three phrases that sat in two watch lists at once:
  `vibrant` moves from `sales_language` to `ai_vocabulary`, `fostering` moves from
  `ai_vocabulary` to `shallow_ing`, and `boasts` is dropped from `sales_language`
  (it was already unscored, since it sits in #18's watch list, which this scorer
  does not implement).

### Security

- **The hook no longer honors `HUMANIZE_SCORER` or `CLAUDE_HOME` at run time.**
  Both were settable from a cloned repo's checked-in `.claude/settings.json` `env`
  block, so opening a malicious repo could get arbitrary Python executed with the
  developer's privileges on the first Write or Edit, with no permission prompt.
  The plugin/repo sibling lookup is unchanged; `install.sh` now bakes the absolute
  installed scorer path into the installed hook copy at install time, and the hook
  refuses to execute anything that isn't an absolute path under the plugin root or
  the real Claude home.
- `agents/humanizer-reviewer.md` now checks the installed scorer (Claude home, then
  a plugin copy) before a working-repo copy, since the latter is untrusted outside
  this project's own repo.

## [3.1.0] - 2026-09-24

### Changed

- **Re-synced with blader/humanizer v3.0.0; the catalogue is now 34 patterns.**
  Upstream rebuilt its 35 patterns into 25, grouped in five sections and numbered
  strongest first; the fork's nine extensions move from 36-44 to 26-34. Scorer ids and
  most `breakdown` names change with them, so anything keyed on the old names needs
  updating (released as a 3.x minor by choice, not a major). Merged patterns now share
  one name: `not_x_but_y` (was `negative_parallelism`), `one_line_closers` (`forced_punchlines`),
  `deep_sayings` (`persuasive_authority` + `formulaic_sayings`), `staged_runup`
  (`signposting` + `fake_candid_openers`), `arguing_with_no_one` (`shadowboxing` +
  `fake_alternatives`), `inflated_significance` (`significance_inflation` +
  `formulaic_challenges` + `generic_conclusion`), `borrowed_authority`
  (`notability_name_dropping` + `vague_attribution`), and `chatbot_residue`
  (`chatbot_artifacts` + `sycophantic`). Also renamed: `forced_triads`, `dashes`,
  `stacked_qualifiers`, `shallow_ing`, `sales_language`, `bold_decoration`,
  `restated_bold_labels`, `decorative_emojis` and `repeated_heading`.
- **SKILL.md follows upstream's structure.** It opens with upstream's account of why AI
  text sounds the way it does, merges the workflow into one process (mark the tells,
  draft, check, final), adds the file and embedded return modes, and replaces the
  false-positive list with upstream's "When not to act". `patterns/core.md` is the
  v3.0.0 text.
- **Watch lists extended to match upstream:** split-sentence and "it's not X, it's Y"
  contrasts, "let that sink in", "that is the real win", en dashes and ` -- ` used as dashes, more AI words
  (additionally, bolstered, showcase, meticulously, valuable), more sales, notability
  and disclaimer phrases, and "want me to" / "should I continue" as chatbot residue.
- **Not X but Y (#1) catches the split form generally:** a negated sentence answered by
  one opening with a pronoun ("isn't a plan. It's more noise.", "They're not X.
  They're Y."), not only "does not mean X. It means Y." Found by testing on a real
  speech draft, where the scorer missed all six contrasts.
- **Vague connection (#14) ignores hyperlinks:** "headline linked to your page" no
  longer counts.
- **Hyphenated pairs (#10) are flagged only after the noun.** "A high-quality report"
  and "a high-quality, data-driven report" are correct; "the report is high-quality."
  is the tell.

### Added

- **#14 Vague connection or association** ("associated with", "in connection with"),
  new upstream. Low weight, lower still in `academic`, off in `commit`.
- **#7 Repeated sentence openings** is now counted: three or more consecutive sentences
  in a paragraph opening with the same word (articles and list items exempt).

### Removed

- **Synonym cycling, false ranges and filler phrases**, which upstream dropped. Wikipedia
  now lists false ranges as a human habit and synonym cycling as a historical indicator.

### Fixed

- **"Great question!", "Of course!" and "Certainly!" never matched.** The closing `\b`
  cannot match after `!` followed by a space.

## [3.0.0] - 2026-09-22

### Fixed

- **Pattern #9 (negative parallelism) never matched real text.** Its regex required a
  literal `X` where the first clause goes, so "not just fast, but cheap" scored 0.
- **Curly apostrophes defeated every contraction pattern.** The class meant to accept
  `'`, `‘` and `’` held three straight apostrophes, so "It’s not just about…" and
  "You’re absolutely right" went uncounted in #9, #20, #22, #28, #33, #34 and #38.
- **Cited claims were flagged as citation laundering (#36).** The period in "et al."
  ended the look-ahead before it reached the year, and numeric citations (`[12]`)
  were never recognised. The look-ahead also stops at `!` and `?` now, so a year in
  the following sentence no longer passes for a citation.
- **Profile detection misread paths.** A relative `docs/guide.md` scored as `blog`
  because only `/docs/` with a leading slash counted, and substring matching sent
  `wallpaper.md` and `hypothesis.md` to `academic`. Directories now match as whole
  path parts and `manuscript`/`thesis`/`paper` as whole words in the filename, so
  `paperwork.md` stays `blog`.
- **Superficial -ing phrases (#3) split by a line break went uncounted.** The regex
  wanted a literal space after the verb, so hard-wrapped Markdown slipped past.

### Changed

- **A phrase is counted by one pattern, not two.** Eleven phrases sat in two regex
  lists, so "serves as a testament to the evolving landscape" scored #1, #7 and #8
  together. Each now belongs to one pattern: "serves as", "stands as" and "represents
  a" to #8 (copula avoidance); "testament", "pivotal", "landscape" and "fostering" to
  #7; "underscoring" to #3; "it could be argued that" and "one might suggest that" to
  #44; "let's walk through" to #38. **Scores drop** for text that used these phrases,
  since each hit now carries one weight instead of two or three.

### Changed — Python

- **Python 3.14 or newer is required.** `requires-python`, ruff's target and CI all
  move to 3.14, the current release; 3.9 reached end of life in October 2025. The
  hook runs the first `python3` on `PATH`, so a machine whose default is older
  (macOS ships 3.9) needs a newer Python installed or the hook stays silent. The
  `dev` extra now needs Ruff 0.11.8 or newer, the first release that accepts the
  `py314` target.

### Removed

- **`burstiness-check --threshold`.** It was deprecated in 2.0.0 and kept for one
  minor version; passing it is now an argparse error (exit 2). Use `--fail-on`.
- **Fallbacks for the pre-1.1.1 `scripts/` layout** in the hook and the reviewer
  agent's scorer lookup.
- **Placeholder patterns.** #11, #17, #29 and #41 no longer sit in `PATTERNS` as
  weight-0 regexes that never match; their ids live in `HEURISTICS` with the
  functions that count them. Scores are unchanged.
- **References to `/ship`, `/review-paper` and `/compile-paper`,** slash commands this
  repository has never shipped, from `README.md`, `SKILL.md` and the reviewer agent.

### Changed — housekeeping

- **The always-on rule is a file,** `rules/10-anti-slop.md`, instead of a heredoc
  inside `install.sh`, so it can be reviewed and diffed like the rest of the prose.
- **The hook's last-resort scorer path honours `CLAUDE_HOME`,** as `install.sh`
  does, so a custom `CLAUDE_HOME` install no longer leaves a hook that finds nothing.
  The always-on rule and the reviewer agent now point at the skill under the Claude
  home they were installed into, with `~/.claude` as the default.
- **`SKILL.md`'s report template no longer asks for `paragraph_cv >= 0.40`,** a
  threshold that was retired in 2.0.0.
- **`CLAUDE.md` describes this project** instead of being an unfilled template.

## [2.1.0] — 2026-09-16

### Changed

- **Bold text is no longer treated as slop by default.** Patterns #15 (boldface
  overuse) and #16 (inline-header lists) fired on every `**bold**` span, so a
  reference list written as `- **Label:** explanation` scored as heavy AI residue even
  when the bold was doing real work. The tell was never the mark: for #15 it is
  density — bold on every noun, so nothing is emphasised — and for #16 it is a
  sentence that only restates its own label. #15 now carries profile carve-outs: off in
  `docs`, halved in `blog`, unchanged in `academic` and `commit`. #16 no longer matches
  the bold label at all — its regex backreferences the label and fires only when the
  sentence after the colon repeats it, so `- **Performance:** load times dropped to
  300ms` is clean while `- **Performance:** Performance has improved` is not. It keeps
  full weight in every profile, because that redundancy is a problem everywhere. The
  catalogue text says what the real tell is instead of "bold without a clear reason".

- **Internal simplification, no behaviour change.** `score_text` now table-drives the
  four heuristic counters and the verdict bands instead of four copy-pasted `if` blocks
  and a nested conditional; the paragraph, heading, word and synonym regexes are
  compiled once at module level rather than recompiled per line. Scores are identical
  before and after.

- **The changelog now marks 2.0.0 as uninstallable** at the release heading, so anyone
  pinning a version sees it before they pin rather than after the install fails.

## [2.0.1] — 2026-09-02

### Fixed

- **The plugin would not install.** `plugin.json` declared
  `"hooks": "./hooks/hooks.json"`, which is the path Claude Code already loads on
  its own. The manifest's `hooks` key is for *additional* hook files, so naming the
  standard one loaded it twice and the install failed with `Duplicate hooks file
  detected`. Removed the key; the hook is picked up automatically from
  `hooks/hooks.json` exactly as before. Nothing about the hook's behaviour changes.

  This affected every version that shipped the key, but v2.0.0 was the first
  release anyone could install from this fork's own marketplace, so it is where it
  surfaced. A test now asserts the manifest never names the auto-loaded path again.

## [2.0.0] — 2026-09-02

> **This release cannot be installed as a Claude Code plugin; use 2.0.1.** The
> manifest declared the hooks file the host already loads on its own. Nothing else
> differs between the two, so everything below applies to 2.0.1.

### Removed — BREAKING

- **`signature_score` and `verdict` are gone from `burstiness_check`, from both the
  JSON and the human-readable output.** The composite was tested against two
  labelled corpora and only one of its five inputs cleared the bar on both. Three
  failed it; the fourth, `paragraph_cv`, neither passed nor failed — neither
  corpus could measure it, which is a different result and is marked separately
  below. Separation AUC, folded so 0.5 is chance, against a 0.65 bar written down
  before any result was seen:

  | metric | HC3 | RAID | RAID chat-only | |
  |---|---|---|---|---|
  | `sentence_cv` | 0.764 | 0.663 | 0.720 | kept |
  | `lexical_diversity` | 0.672 | 0.575 | 0.582 | retired — reverses sign |
  | `function_word_ratio` | 0.600 | 0.553 | 0.576 | retired |
  | `subordinate_density` | 0.518 | 0.514 | 0.590 | retired |
  | `paragraph_cv` | — | — | — | retired — untestable, not failed |

  HC3: 4,330 length-matched documents over five domains. RAID-train: 4,867
  human/AI pairs sharing a source text, over eight domains and eleven generators,
  unattacked rows only. `lexical_diversity` does not merely fall below the bar — it
  changes sign, scoring higher for human text on HC3 and lower on RAID.
  `paragraph_cv` was untestable on both: 85% of HC3 answers are a single
  paragraph, and RAID's extraction leaves only 9.8% of its human documents
  multi-paragraph against 61.5% of the AI ones, so the metric is measurable in 11%
  of the corpus against a floor of 25%.

- **The bands for the four retired metrics are removed, not merely unscored.**
  Keeping them would have kept the original bug: the `lexical_diversity` band of
  [0.40, 0.65] was inherited from whole-document TTR while the metric is MATTR-50,
  which runs 0.78-0.85 on ordinary English prose, so it flagged every document it
  was shown. This repository's own `README.md`, `DETECTION_ROBUSTNESS.md` and
  `CHANGELOG.md` now report no flags; all three previously reported
  `AI-uniform` or `heavy-AI-signature`.

- **`--profile` no longer accepts `academic`, `blog` or `docs` on
  `burstiness-check`.** All three resolved identically to `default`: three CLI
  names promising a tuning that was never implemented. `default` and `esl` remain,
  and `esl` is the only one that changes anything (`sentence_cv` 0.50 against
  0.55). Note that `humanize-score` has profiles of the same names and those are
  unaffected — they carry real per-pattern carve-outs and were never the same
  feature.

### Changed — BREAKING

- **Exit code semantics.** Was `1 if signature_score > --threshold else 0`; now
  `1` if the flags raised are ones the selected `--fail-on` gates on, else `0` —
  so `any` (the default) exits `1` on any flag, `cv` only on a burstiness-CV
  flag, and `never` always exits `0`. Non-zero still means
  "something to look at", so a caller checking only for non-zero keeps working, but
  a pipeline that reasoned about the score's magnitude will not. `2` still means a
  bad path.
- **`--json` shape.** `signature_score` and `verdict` are gone. `profile`,
  `metrics`, `targets` and `flags` remain, `flags` is now the headline output, and
  a new `unbanded` array names the four metrics that are reported without any
  threshold asserted. `targets` now contains only `sentence_cv`.
- **`sentence_cv` and `paragraph_cv` report `null` below two sentences or two
  paragraphs**, where they previously reported `0.0`. A coefficient of variation
  over fewer than two values is undefined, not zero, and 0.0 read as perfect
  uniformity — which flagged every one-sentence file as AI-uniform pacing. This is
  the same degeneracy that made `paragraph_cv` untestable on both corpora.

### Changed — install paths

- **Every install path now points at this fork.** The marketplace-add line, both
  `git clone` lines and the `--depth 1` clone named the upstream repository, so
  anyone following this README installed upstream's code rather than this one.
  Both plugin manifests' owner blocks and the three `pyproject.toml` URLs move
  with them.
- **The marketplace is renamed `humanize-rlorenzo`.** The plugin itself is still
  `humanize`, so `/humanize` and the skill paths are unchanged, but the install
  command embeds the marketplace id and becomes
  `/plugin install humanize@humanize-rlorenzo`. Anyone who added the marketplace
  under its old id needs to re-add it; `/plugin marketplace update` cannot follow
  a rename.
- **`pyproject.toml` gains `maintainers`.** `authors` still names Kimal Honour
  Djam, which is what PEP 621 means by the field, but it also carried the contact
  address, so publishing this fork would have routed its bug mail to someone who
  did not ship it. README's `## Author` was doing the same double duty and is now
  `## Credits`, naming the original author, blader/humanizer and the fork
  maintainer separately. The `LICENSE` copyright line and the `SKILL.md` credit
  for patterns 36-44 are untouched: forking transfers maintenance, not authorship.

### Changed — stated purpose

- **`DETECTION_ROBUSTNESS.md` no longer states its purpose as passing detection
  checks at submission.** The line contradicted the one directly beneath it, the
  ethical frame in §5 and the honest limits in §8, all of which say the opposite,
  and it contradicted `README.md`. It now says what the rest of the document
  already said: the added layers measure statistical signatures the pattern list
  cannot see, so that genuinely human writing is not misread as machine-written.
- **The document no longer justifies itself on one person's dissertation.** Six
  passages named the upstream author, including a §5 paragraph resting the case on
  his data and patent number and an L8 example manifest that was his CV. These
  now describe the case the framework is built for, and say where it stops
  applying.

### Deprecated

- **`--threshold` on `burstiness-check`** is accepted, ignored, and warns on stderr
  for one minor version. It is kept rather than removed because an unrecognised
  argument exits 2, which would break any caller still passing it. It has no
  meaning now that there is no score to compare against.

### Added

- **A per-generator separation table** in `scripts/calibration/results/raid_phase1.json`,
  each generator length-matched against human text independently. `sentence_cv` runs
  0.550-0.617 against the weakest base models and 0.777-0.809 against chatgpt,
  mistral-chat, gpt4 and cohere-chat — the regime this tool is actually pointed at,
  and the reason the pooled RAID figure understates it. Not a clean split, though:
  cohere is a base model and reaches 0.713.
- **`--fail-on=any|cv|never`** replaces `--threshold` as the gate. `any` (default)
  reproduces today's "non-zero means look at this"; `cv` gates only on the
  burstiness-CV family; `never` gives pure reporting.
- **`normalise()`**, one input-cleaning step feeding all five metrics. The sentence
  and paragraph splitters previously stripped code fences, headings and table rules
  while the word tokenizer saw the raw document, so the two halves of the module
  measured different strings. It also handles HTML tags, comments and entity
  escapes, matches tags by name so `<YOUR_API_KEY>` and `List<Integer>` survive,
  and hands back punctuation adjacent to a stripped URL so a sentence ending in a
  link keeps the full stop that ends it.
- Calibration spikes and their committed evidence under `scripts/calibration/`.
- `tests/test_heuristic_counters.py` — the first tests for the four heuristic
  counters (#11, #17, #29, #41), the patterns a regex cannot express. Coverage of
  `humanize_score.py` went 69% → 80%, repository total 83% → 88%, and the CI floor
  rose from 80% to 85%.
- The scorer's human-readable output carries a `scope:` line naming what the number
  does *not* mean: it is a weighted rate of the 44 patterns in this catalogue,
  which is a claim about writing quality, not a prediction about any AI detector.
  Previously a user reading `humanize_score: 8.7/100 (clean)` had nothing telling
  them that `DETECTION_ROBUSTNESS.md` argues a classifier trained on model phrase
  distributions is a different question entirely. Deliberately absent from `--json`,
  which stays a data contract — machines do not misread a verdict.
- A "What the score does not mean" section in the README, and a staleness marker on
  the detector table in `DETECTION_ROBUSTNESS.md`, whose figures were gathered
  2026-04-27 and have not been re-verified.

### Fixed

- **`count_fragmented_headers` (#29) detected the opposite of what it documented.**
  It required the line after the short one to be non-blank, so a real fragmented
  header — heading, restating stub, blank line — never fired, while every ordinary
  hard-wrapped paragraph did. It also never tested for restatement at all, only for
  length. It now requires the stub to stand alone as its own paragraph *and* to echo
  at least half the heading's content words. On this repository's own documents the
  false-positive count fell from 11 to 1 in `README.md`, 4 to 0 in
  `DETECTION_ROBUSTNESS.md`, and 3 to 0 in `CHANGELOG.md`.
- **`count_polysyndetic_tripleting` (#41) missed most real triplets.** The regex
  matched only bare single words between commas, so `"The code, the tests, and the
  docs"` did not register. Items may now carry a determiner or possessive.
  Separately, comma-delimited parenthetical adverbs (`"it was done, however, and
  then we moved on"`) have identical surface punctuation to a triplet and were
  counting as one; they are now excluded.

### Known issues

- `count_title_case_headings` (#17) fires on sentence-case headings containing two
  proper nouns (`"## Working with GitHub Actions"`). The `len(w) > 2` filter drops
  the lowercase function words that would otherwise distinguish the two cases.
  Pinned by a test rather than fixed: separating a proper noun from a title-cased
  common noun needs a dictionary.
- `count_fragmented_headers` still fires on a heading followed by a link or a bold
  structured entry that reuses its words (`"## License"` / `"MIT — see [LICENSE](LICENSE)."`).

## [1.2.0] — 2026-08-31

### Changed

- **Breaking (JSON output).** `burstiness_check --json` renamed the metric key
  `lexical_diversity_ttr` to `lexical_diversity_mattr50`, so the key names the
  quantity actually reported. Anything parsing that field needs updating.
- **Breaking (JSON output).** `lexical_diversity_mattr50` is now `null` for text
  shorter than the 50-word MATTR window, where it previously reported a number.
  MATTR-50 is undefined below its window; `apply_checks` skips a metric that is
  `None` rather than scoring a guess. Previously the function returned
  whole-document TTR under 50 words and MATTR-50 at or above it — two quantities
  that move in opposite directions with length, carried under one name and checked
  against a single threshold band.
- `FUNCTION_WORDS` grew from 56 entries to roughly 300, organised by grammatical
  class (determiners, pronouns, prepositions, conjunctions, auxiliaries, negators,
  degree adverbs). Built as a closed-class inventory rather than borrowed from a
  stopword list: stopword lists drop function words carrying no retrieval value
  (`not`, `no`) and add frequent content words.
- Contractions (`don't`, `it's`, `they're`, …) are now counted as function words.
  The tokenizer is `[A-Za-z']+`, so they arrive as single tokens; with none of them
  listed, the most frequent function words in natural prose had been counting
  against the ratio instead of toward it.

### Fixed

- `function_word_ratio` now measures against a real inventory. On this repository's
  own documents the ratio moved from 0.15–0.21 to 0.24–0.31.

### Known issues

- **`signature_score` remains uncalibrated and should be read as diagnostic output,
  not a verdict.** Human prose still reports `heavy-AI-signature`. The 1.2.0 work
  fixed the *measurement* defects; both threshold bands (`lexical_diversity`
  0.40–0.65 and `function_word_ratio` 0.40–0.55) are still set for quantities other
  than the ones computed. Trust `sentence_cv` and `paragraph_cv`, which are sound.
  Calibrating the rest needs two labelled corpora — human and AI-generated — since
  tuning against human text alone proves only that the tool stopped firing, not that
  it still separates.

## [1.1.1] — 2026-08-30

### Added

- `tests/test_burstiness.py`, covering `burstiness_check.py` for the first time
  (0% → 100%). Repository coverage went 37% → 82%.
- `tests/test_metadata.py`, guarding what a linter cannot: version agreement across
  the three manifests, the hook manifest's script path, installer completeness, and
  the executable bit on shebanged files.
- CI gates for lint and static analysis — `ruff check` (including C901 complexity),
  `ruff format --check`, `vulture`, `pylint`'s duplicate-code detector, and
  `shellcheck` — plus an 80% coverage floor and a `package` job that installs the
  built wheel *and* an editable install and runs both console scripts.
- `burstiness_check.py` is now shipped by `install.sh` and invoked from `SKILL.md`
  step 6. It had been present in the tree since 1.0.0 with no caller anywhere.
- `HUMANIZE_DEBUG=1` routes the PostToolUse hook's skip and scoring decisions to
  stderr. Previously a broken scorer and a clean file were indistinguishable: both
  produced no output and exited 0.

### Changed

- The package directory was renamed `scripts/` → `humanize_anti_slop/`, and the
  distribution renamed to `humanize-anti-slop`. `humanize` is a long-established
  unrelated package on PyPI, and a top-level `scripts` package in `site-packages` is
  a name collision waiting to happen. The *installed* layout under
  `~/.claude/skills/humanize/scripts/` is deliberately unchanged.
- `install.sh` moved to the repository root.
- `burstiness_check.analyse()` derives its writer-facing flags and its score from a
  single `CHECKS` table. It previously carried two copies of the same seven
  threshold comparisons, so a target changed in one block and not the other would
  have made the tool warn about something it did not score. Complexity went
  D (24) → B (6); behaviour verified identical across five profiles × seven texts.
- The PostToolUse hook caps the file size it will score at 2 MB. There had been no
  limit; a 9 MB file took 6.7 s, under the 30 s hook timeout, so it never errored —
  it just made Claude feel slow. That case now returns in 0.08 s.

### Fixed

- **The console scripts had never worked in any version.** The wheel shipped a
  top-level `scripts/` package while `[project.scripts]` named
  `humanize_score:main`, a module that existed under no name at all, so
  `humanize-score` and `burstiness-check` both died with `ModuleNotFoundError` on
  install. Nothing caught it because nothing in CI had ever installed the artefact
  it was building.
- `install.sh` survives the clone-into-place layout its own README documents.

## [1.1.0] — 2026-08-27

### Added

- Distribution as a Claude Code plugin: `.claude-plugin/plugin.json`,
  `.claude-plugin/marketplace.json`, and `hooks/hooks.json`.
- `patterns/core.md`, holding the upstream pattern text with before/after examples,
  kept separate so `SKILL.md` stays loadable without dragging in every example.
- `tests/test_scoring.py` and GitHub Actions CI — the project's first tests.

### Changed

- Pattern catalogue re-synced with [blader/humanizer](https://github.com/blader/humanizer)
  v2.11.2: 35 base patterns, with the local extensions renumbered to 36–44.
- `agents/humanizer-reviewer.md` uses the documented `tools` field and resolves the
  scorer through a fallback chain instead of a fixed path.

### Fixed

- **The PostToolUse hook had never reached Claude.** It printed to stdout in a format
  Claude does not read, so write-time enforcement — the premise the project is built
  on — had silently done nothing since the hook was written. It now speaks the
  documented PostToolUse JSON contract via the scorer's `--hook` mode.

## [1.0.0] — 2026-04-27

### Added

- Initial framework: `SKILL.md` with the pattern catalogue and rewrite procedure,
  the `humanize_score.py` regex scorer, `burstiness_check.py`, the
  `humanizer-reviewer` subagent, the PostToolUse hook, and `install.sh`.
- `DETECTION_ROBUSTNESS.md`, recording what the score does and does not promise.

[Unreleased]: https://github.com/rlorenzo/humanize/compare/v5.1.0...HEAD
[5.1.0]: https://github.com/rlorenzo/humanize/compare/v5.0.0...v5.1.0
[5.0.0]: https://github.com/rlorenzo/humanize/compare/v4.0.2...v5.0.0
[4.0.2]: https://github.com/rlorenzo/humanize/compare/v4.0.1...v4.0.2
[4.0.1]: https://github.com/rlorenzo/humanize/compare/v4.0.0...v4.0.1
[4.0.0]: https://github.com/rlorenzo/humanize/compare/v3.2.1...v4.0.0
[3.2.1]: https://github.com/rlorenzo/humanize/compare/v3.2.0...v3.2.1
[3.2.0]: https://github.com/rlorenzo/humanize/compare/v3.1.0...v3.2.0
[3.1.0]: https://github.com/rlorenzo/humanize/compare/v3.0.0...v3.1.0
[3.0.0]: https://github.com/rlorenzo/humanize/compare/v2.1.0...v3.0.0
[2.1.0]: https://github.com/rlorenzo/humanize/compare/v2.0.1...v2.1.0
[2.0.1]: https://github.com/rlorenzo/humanize/compare/v2.0.0...v2.0.1
[2.0.0]: https://github.com/rlorenzo/humanize/compare/v1.2.0...v2.0.0
[1.2.0]: https://github.com/rlorenzo/humanize/compare/v1.1.1...v1.2.0
[1.1.1]: https://github.com/rlorenzo/humanize/compare/v1.1.0...v1.1.1
[1.1.0]: https://github.com/rlorenzo/humanize/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/rlorenzo/humanize/releases/tag/v1.0.0
