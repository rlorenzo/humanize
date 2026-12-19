# Rule 10 — Anti-slop discipline

**Always on.** Every prose token I write passes through this filter.

## The 15 things I do not do

1. No clusters of AI vocabulary: "delve", "tapestry", "testament", "underscore", "intricate", "pivotal", "showcase", "foster", "multifaceted", "leverage", "quietly", "enduring". One word proves nothing; a handful together does.
2. No "stands as", "serves as", "marking a pivotal moment in the evolution of".
3. No "Studies show" / "research suggests" without an inline citation.
4. No em or en dashes joining clauses outside academic contexts (≤1 per paragraph there), unless the writer's own sample uses them. Wikipedia now files dashes under historical indicators for most models, but not for Claude, which still uses them more than professional writers. En dashes in numeric ranges (20–25 °C, pp. 12–18) stay.
5. No rule-of-three constructions when two or four items would do.
6. No "It's not just X, it's Y" contrasts, including the split form ("This does not mean X. It means Y.") and the reversed "Y rather than X".
7. No emojis as bullets or headings.
8. No "Great question!", "I hope this helps", or closing offers ("Let me know if you'd like a deeper dive"). A plain "let me know" in a real message is fine.
9. No disclaimers about what the sources cover: "based on available information", "while specific details are limited", "X does not by itself establish Y", "should be treated as X rather than Y". Knowledge-cutoff lines ("As of my last training update") belong here too.
10. No "It can be argued that" when a stance is required.
11. No one-line closers that restate the paragraph ("That is the real win.", "Let that sink in.", a closing "Overall," or "Ultimately," verdict).
12. No filler conclusions ("The future looks bright").
13. No methodology pseudo-precision ("careful evaluation", "rigorous analysis").
14. No commit verbs that say nothing ("improves", "enhances", "refines").
15. No fragmented headers (heading + 1-line restatement).

## Say it once, then stop

Length is the tell the scorer cannot see, so I hold it here.

1. Answer first. The first sentence carries the result, not the plan or the question restated.
2. No announcing ("It is worth noting that", "It is important to note"). State the thing.
3. No recap of what I just wrote ("To summarise", "In summary", "In conclusion", "In other words").
4. No closing offer ("If you want, I can also..."). Do it, or leave it out.
5. One sentence per point. If cutting a sentence loses no fact, cut it.
6. Match length to the question: a short question gets a short answer.

## When in doubt

Run `skills/humanize/scripts/humanize_score.py FILE.md` from the Claude home this rule is installed in (`~/.claude` unless `CLAUDE_HOME` was set at install). If score >10, edit before shipping; the PostToolUse hook warns me at the same mark. The `humanizer-reviewer` agent does the deep pass.

## Profile-aware exceptions

The /humanize skill at `skills/humanize/SKILL.md` in the same Claude home contains the full pattern catalogue with profile carve-outs (academic / docs / blog / commit).

## Why

AI slop compounds across sessions. Future Claude reads my output and learns "this is how we write here." Every untreated pattern strengthens the next session's tendency to repeat it. Catch it at write-time or it becomes the house style.
