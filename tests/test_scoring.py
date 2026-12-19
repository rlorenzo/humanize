"""Tests for humanize_score.py: pattern catalogue, scoring, CLI, and hook mode."""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SCORER = REPO / "humanize_anti_slop" / "humanize_score.py"
HOOK = REPO / "hooks" / "humanize-post-write.sh"

spec = importlib.util.spec_from_file_location("humanize_score", SCORER)
hs = importlib.util.module_from_spec(spec)
sys.modules["humanize_score"] = hs  # dataclass decorator needs the module registered
spec.loader.exec_module(hs)

SLOP = (
    "Studies show that this delves into the intricate landscape, marking a pivotal "
    "moment. Additionally, it serves as a testament to the vibrant tapestry of "
    "innovation, inspiration, and industry insights. The future looks bright."
)

# Exemplar sentences that must trigger each regex-based pattern
# (pattern name -> (id, text)), numbered as in the v3.1.0 re-sync. Pattern 26
# (upstream's "re-explaining what the reader knows") has no exemplar: it is not
# implemented, see the comment in humanize_score.py.
EXEMPLARS = {
    "not_x_but_y": (1, "This does not mean every choice is equal. It means none is checked."),
    "one_line_closers": (2, "Then it arrived. No aesthetic prior. No nostalgia at all."),
    "deep_sayings": (3, "Symmetry is the language of trust."),
    "staged_runup": (4, "Honestly? It depends on usage."),
    "arguing_with_no_one": (5, "A tempting approach would be to restart the service."),
    "forced_triads": (6, "It covers innovation, inspiration, and insights."),
    "dashes": (8, "The policy -- announced without warning -- applies now."),
    "stacked_qualifiers": (9, "It could potentially affect outcomes."),
    "hyphenated_pairs": (10, "The report is high-quality."),
    "passive_voice": (11, "The results were preserved automatically."),
    "ai_vocabulary": (12, "We delve into the details."),
    "inflated_significance": (13, "Despite these challenges, the town continues to thrive."),
    "vague_connection": (14, "He is associated with the Rajhans Orchestra."),
    "shallow_ing": (15, "The colors are blue and gold, symbolizing the bluebonnets."),
    "sales_language": (16, "The town is nestled in the hills."),
    "borrowed_authority": (17, "Her views have been cited in The Hindu."),
    "copula_avoidance": (18, "Gallery 825 serves as the exhibition space."),
    "bold_decoration": (19, "It blends **OKRs** and **KPIs**."),
    "restated_bold_labels": (19, "- **Performance:** Performance has improved."),
    "decorative_emojis": (20, "\U0001f680 Launch phase starts in Q3."),
    "curly_quotes": (21, "He said \u201cthe project is on track\u201d yesterday."),
    "chatbot_residue": (22, "Great question! The answer is four."),
    "cutoff_disclaimer": (23, "Her early life is not publicly available."),
    "document_self_reference": (25, "This replaces the previous approach of iterating."),
    "citation_laundering": (27, "Studies show that results improved."),
    "manuscript_boilerplate": (28, "To the best of our knowledge, nothing exists."),
    "tutorial_scaffolding": (29, "Let's walk through how the pipeline works."),
    "stat_parade": (30, "The difference was significant (p < 0.001)."),
    "temporal_hedges": (31, "Currently, the field is evolving."),
    "ai_commit_verbs": (33, "feat: improves robustness and enhances functionality"),
    "methodology_pseudo": (34, "A careful evaluation was performed."),
    "dissertation_hedging": (35, "It can be argued that this has advantages."),
    "padding_signposts": (36, "It is worth noting that this affects every caller."),
    "generic_headings": (38, "## Overview\n\nThe plugin has three parts."),
    "vague_quantities": (39, "We sold a lot more tickets this year."),
}


def test_pattern_ids_are_1_to_39_with_unique_names():
    catalogue = [(p.pid, p.name) for p in hs.PATTERNS] + [h[:2] for h in hs.HEURISTICS]
    # Pattern 26 (upstream, context-dependent) is not scorable, so it has no id here.
    assert {pid for pid, _ in catalogue} == set(range(1, 40)) - {26}
    # #19, #20 and #38 each have two parts; every other id has one.
    assert len(catalogue) == 41
    assert len({name for _, name in catalogue}) == 41


@pytest.mark.parametrize(
    "text", ["It is a high-quality report.", "It is a high-quality, well-documented report."]
)
def test_hyphenated_pair_before_a_noun_is_not_flagged(text):
    assert "hyphenated_pairs" not in hs.score_text(text)["breakdown"]


def test_hyphenated_pair_before_a_comma_in_predicate_is_flagged():
    text = "The product is client-facing, and the report is late."
    assert hs.score_text(text)["breakdown"].get("hyphenated_pairs") == 1


@pytest.mark.parametrize(
    "text",
    [
        "The team is cross-functional, and the report is late.",
        "The report is data-driven.",
        "This is decision-making at its finest.",
        "The pipeline is end-to-end.",
        "We signed a third-party agreement.",
    ],
)
def test_dictionary_fixed_compound_is_never_flagged(text):
    # Upstream v3.1.0 narrowed #10 to compound modifiers whose hyphen is
    # position-dependent. Words the dictionary always hyphenates (third-party,
    # cross-functional) and the other dropped pairs are not tells.
    assert "hyphenated_pairs" not in hs.score_text(text)["breakdown"]


@pytest.mark.parametrize("text", ["That is the real win.", "That\u2019s the real win."])
def test_one_line_closer_watch_phrase(text):
    assert hs.score_text(text)["breakdown"].get("one_line_closers") == 1


@pytest.mark.parametrize(
    "text",
    [
        "That distinction matters.",
        "The message was clear: ship it.",
        "This shows the importance of testing early.",
        "It was a lesson in patience.",
    ],
)
def test_one_line_closer_catches_example_narration(text):
    # Upstream v3.1.0 widened #2 to a sentence that names what an example just
    # showed instead of adding to it.
    assert hs.score_text(text)["breakdown"].get("one_line_closers", 0) >= 1


@pytest.mark.parametrize(
    "text",
    [
        "We cut the build to four minutes. Ultimately, the change was worth it.",
        "The build is faster.\n\nOverall, the migration was a success.\n\nNext steps follow.",
    ],
)
def test_closing_overall_or_ultimately_verdict_is_flagged(text):
    # Upstream v4.1.0 added a paragraph-final "Overall"/"Ultimately" verdict to #2.
    assert hs.score_text(text)["breakdown"].get("one_line_closers") == 1


@pytest.mark.parametrize(
    "text",
    [
        "Overall, three of the five builds failed. We fixed two of them on Monday.",
        "The overall budget is fixed, and ultimately the board decides.",
    ],
)
def test_overall_mid_paragraph_is_not_a_closer(text):
    assert "one_line_closers" not in hs.score_text(text)["breakdown"]


@pytest.mark.parametrize(
    "text",
    [
        "The hard part is the dependencies.",
        "This post is about the part that doesn\u2019t work.",
        "Here is the part worth sharing.",
        "The part nobody tells you about is the cache.",
    ],
)
def test_the_part_standing_in_for_a_named_thing(text):
    # Upstream v4.1.0 added "the part" stand-ins to #4.
    assert hs.score_text(text)["breakdown"].get("staged_runup") == 1


def test_a_literal_part_is_not_staged():
    text = "Upload the first part of the multipart file, then the second part."
    assert "staged_runup" not in hs.score_text(text)["breakdown"]


@pytest.mark.parametrize(
    "text",
    ["Let me know if you can cover the shift.", "Let me know by noon if it works."],
)
def test_a_plain_let_me_know_is_not_chatbot_residue(text):
    # A plain "let me know" in a message predates chatbots (upstream v4.1.0).
    assert "chatbot_residue" not in hs.score_text(text)["breakdown"]


def test_a_let_me_know_offer_is_chatbot_residue():
    text = "Let me know if you'd like a deeper dive."
    assert hs.score_text(text)["breakdown"].get("chatbot_residue") == 1


@pytest.mark.parametrize("text", ["A multifaceted plan.", "It will foster trust."])
def test_current_era_ai_vocabulary(text):
    # Wikipedia's mid-2026 list, checked 2026-12-19.
    assert hs.score_text(text)["breakdown"].get("ai_vocabulary") == 1


def test_en_dash_in_a_number_range_is_not_flagged():
    assert "dashes" not in hs.score_text("The survey ran 1990–2000.")["breakdown"]


def test_every_regex_pattern_has_an_exemplar():
    assert {p.name for p in hs.PATTERNS} == set(EXEMPLARS)


@pytest.mark.parametrize("name", sorted(EXEMPLARS))
def test_pattern_fires_on_exemplar(name):
    pid, text = EXEMPLARS[name]
    pattern = next(p for p in hs.PATTERNS if p.name == name)
    assert pattern.pid == pid
    assert hs.score_text(text)["breakdown"].get(name, 0) >= 1


def test_polysyndetic_tripleting_needs_three_triplets_in_one_paragraph():
    para = (
        "The tool is fast, robust, and scalable. It serves researchers, clinicians, "
        "and educators. The code is open, transparent, and reproducible."
    )
    assert hs.score_text(para)["breakdown"].get("polysyndetic_tripleting", 0) >= 1
    assert (
        "polysyndetic_tripleting" not in hs.score_text("It is fast, small, and free.")["breakdown"]
    )


@pytest.mark.parametrize(
    "text",
    ["It is not just fast, but cheap.", "This is not only a parser but a linter."],
)
def test_not_x_but_y_matches_real_sentences(text):
    # The regex once required a literal "X" where the first clause goes.
    assert hs.score_text(text)["breakdown"].get("not_x_but_y", 0) >= 1


@pytest.mark.parametrize(
    "name,text",
    [
        ("not_x_but_y", "It\u2019s not just about speed."),
        ("chatbot_residue", "You\u2019re absolutely right."),
        ("chatbot_residue", "That\u2019s a great idea."),
        ("tutorial_scaffolding", "Let\u2019s walk through the setup."),
    ],
)
def test_curly_apostrophes_match_like_straight_ones(name, text):
    assert hs.score_text(text)["breakdown"].get(name, 0) >= 1
    assert hs.score_text(text.replace("\u2019", "'"))["breakdown"].get(name, 0) >= 1


@pytest.mark.parametrize(
    "text",
    [
        "Studies show this works (Smith et al., 2020).",
        "Studies show this works (Smith et al. 2020).",
        "Studies show this works [12].",
    ],
)
def test_cited_claims_are_not_citation_laundering(text):
    assert "citation_laundering" not in hs.score_text(text)["breakdown"]


@pytest.mark.parametrize("end", [".", "!", "?"])
def test_citation_in_a_later_sentence_does_not_count(end):
    text = f"Studies show this works{end} We ran it again in 2021."
    assert hs.score_text(text)["breakdown"].get("citation_laundering", 0) == 1


@pytest.mark.parametrize(
    "phrase,name",
    [
        ("It serves as a hub.", "copula_avoidance"),
        ("It stands as a reminder.", "copula_avoidance"),
        ("This represents a significant advance.", "copula_avoidance"),
        ("It is a testament to them.", "ai_vocabulary"),
        ("The evolving landscape changed.", "ai_vocabulary"),
        ("Marking a pivotal moment for us.", "ai_vocabulary"),
        ("Underscoring its importance here.", "shallow_ing"),
        ("Underscoring\nits importance here.", "shallow_ing"),
        ("Fostering growth matters.", "shallow_ing"),
        ("It could be argued that it works.", "dissertation_hedging"),
        ("One might suggest that it works.", "dissertation_hedging"),
        ("Let's walk through the setup.", "tutorial_scaffolding"),
        ("The crowd was vibrant tonight.", "ai_vocabulary"),
    ],
)
def test_a_phrase_is_counted_by_one_pattern_only(phrase, name):
    # These phrases each sat in two pattern lists, so one phrase scored twice.
    regex_hits = [p.name for p in hs.PATTERNS if p.regex.search(phrase)]
    assert regex_hits == [name]


@pytest.mark.parametrize(
    "text",
    [
        "But posting more isn't a plan. It's more noise.",
        "They're not scrolling Facebook. They're typing into Google.",
        "You're not behind. You're early.",
        "That doesn't look like an ad. It looks like pride.",
        "This does not mean every choice is equal. It means none is checked.",
    ],
)
def test_not_x_but_y_split_across_sentences(text):
    assert hs.score_text(text)["breakdown"].get("not_x_but_y", 0) >= 1


def test_negation_followed_by_an_unrelated_sentence_is_not_flagged():
    text = "The file is not cached. The next call fetches it."
    assert "not_x_but_y" not in hs.score_text(text)["breakdown"]


def test_hyperlink_is_not_a_vague_connection():
    text = "A reader sees your headline linked to your page."
    assert "vague_connection" not in hs.score_text(text)["breakdown"]
    assert hs.score_text("The rise is linked to rates.")["breakdown"].get("vague_connection") == 1


def test_boasts_is_no_longer_sales_language():
    # Upstream v3.1.0 dropped "boasts" from #16's watch list; it already sat in
    # #18's own watch list in patterns/core.md, which this scorer does not
    # implement, so the phrase now scores nothing rather than double-counting.
    assert hs.score_text("The company boasts record growth.")["breakdown"] == {}


@pytest.mark.parametrize(
    "text",
    [
        "These figures are generated from each vendor's published pricing.",
        "The list is compiled from last quarter's survey responses.",
        "The figures below are drawn from each vendor's published pricing.",
    ],
)
def test_document_self_reference_catches_method_narration(text):
    assert hs.score_text(text)["breakdown"].get("document_self_reference", 0) >= 1


def test_document_self_reference_does_not_flag_an_ordinary_legend():
    # Upstream v3.1.0 added "a legend, layout, or order the reader can already
    # see" to this pattern's watch list, but it is too close to ordinary
    # signposting in docs to match reliably, so it is deliberately not regexed.
    text = "The table below compares pricing across vendors."
    assert "document_self_reference" not in hs.score_text(text)["breakdown"]


@pytest.mark.parametrize(
    "text",
    [
        "Wheels are compiled from source on install.",
        "The binary is compiled from C.",
        "This file is generated from schema.yaml; do not edit.",
    ],
)
def test_document_self_reference_does_not_flag_build_steps(text):
    # Method narration describes how the text was put together; a build step
    # describes the subject, so only a data noun as subject counts.
    assert "document_self_reference" not in hs.score_text(text)["breakdown"]


def test_message_was_clear_needs_the_colon():
    text = "The message was clear to everyone in the room."
    assert "one_line_closers" not in hs.score_text(text)["breakdown"]


def test_deep_sayings_requires_copula():
    text = "The architecture of the plugin is described in three files."
    assert "deep_sayings" not in hs.score_text(text)["breakdown"]


def test_clean_prose_scores_clean():
    text = (
        "We measured the parser on 40 files. It failed twice, both on CRLF input. "
        "The fix handles both cases and the suite passes now."
    )
    result = hs.score_text(text)
    assert result["score"] < 20
    assert result["verdict"] == "clean"


def test_slop_scores_heavy():
    assert hs.score_text(SLOP)["score"] > 60


def test_commit_profile_zeroes_citation_laundering_weight():
    result = hs.score_text("Studies show that results improved.", profile="commit")
    assert result["weighted"].get("citation_laundering", 0) == 0


@pytest.mark.parametrize(
    "filename,profile",
    [
        ("MANUSCRIPT_v2.md", "academic"),
        ("chapter.tex", "academic"),
        ("README.md", "docs"),
        ("notes.commit", "commit"),
        ("COMMIT_EDITMSG", "commit"),
        ("post.md", "blog"),
        ("my-thesis.md", "academic"),
        ("paper_draft.md", "academic"),
        ("hypothesis.md", "blog"),
        ("wallpaper.md", "blog"),
        ("paperwork.md", "blog"),
        ("docs/guide.md", "docs"),
        ("./docs/guide.md", "docs"),
        ("/repo/docs/guide.md", "docs"),
        ("STAGE3/notes.md", "docs"),
    ],
)
def test_detect_profile(filename, profile):
    assert hs.detect_profile(Path(filename)) == profile


def test_cli_json_and_threshold_exit_codes(tmp_path, capsys):
    f = tmp_path / "slop.md"
    f.write_text(SLOP, encoding="utf-8")
    assert hs.main(["--json", "--threshold=100", str(f)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["score"] > 60
    assert hs.main(["--json", "--threshold=10", str(f)]) == 1


def test_cli_prints_what_the_score_does_not_mean(tmp_path, capsys):
    """A "clean" verdict must not read as a detection-evasion guarantee.

    The scope line is the only thing standing between "humanize_score: 8.7/100
    (clean)" and a user concluding the text will pass a classifier. It points at
    DETECTION_ROBUSTNESS.md, which argues the opposite.
    """
    f = tmp_path / "clean.md"
    f.write_text("The cat sat. Rain fell all afternoon, and nobody minded.", encoding="utf-8")
    assert hs.main([str(f)]) == 0
    out = capsys.readouterr().out
    assert "scope:" in out
    assert "DETECTION_ROBUSTNESS.md" in out
    assert "not detector evasion" in out


def test_json_output_carries_no_scope_line(tmp_path, capsys):
    """Machines do not misread a verdict; people do. --json stays a data contract."""
    f = tmp_path / "clean.md"
    f.write_text("The cat sat. Rain fell all afternoon, and nobody minded.", encoding="utf-8")
    assert hs.main(["--json", str(f)]) == 0
    raw = capsys.readouterr().out
    assert "DETECTION_ROBUSTNESS.md" not in raw
    assert "scope" not in json.loads(raw)


def run_hook_mode(payload: str, env_extra: dict | None = None) -> subprocess.CompletedProcess:
    env = {**os.environ, **(env_extra or {})}
    return subprocess.run(
        [sys.executable, str(SCORER), "--hook"],
        input=payload,
        capture_output=True,
        text=True,
        env=env,
    )


def hook_payload(path: Path) -> str:
    return json.dumps({"tool_input": {"file_path": str(path)}})


def test_hook_mode_warns_on_slop(tmp_path):
    f = tmp_path / "slop.md"
    f.write_text(SLOP, encoding="utf-8")
    proc = run_hook_mode(hook_payload(f))
    assert proc.returncode == 0
    ctx = json.loads(proc.stdout)["hookSpecificOutput"]
    assert ctx["hookEventName"] == "PostToolUse"
    assert str(f) in ctx["additionalContext"]


def test_hook_mode_silent_on_clean_nonprose_and_missing(tmp_path):
    clean = tmp_path / "clean.md"
    clean.write_text("Short factual note. Nothing fancy here.", encoding="utf-8")
    code = tmp_path / "script.py"
    code.write_text("print('hi')", encoding="utf-8")
    for payload in (
        hook_payload(clean),
        hook_payload(code),
        hook_payload(tmp_path / "missing.md"),
        "not json at all",
        "{}",
    ):
        proc = run_hook_mode(payload)
        assert proc.returncode == 0
        assert proc.stdout == ""


def test_hook_mode_threshold_env(tmp_path):
    f = tmp_path / "slop.md"
    f.write_text(SLOP, encoding="utf-8")
    # A garbage threshold falls back to the default and still warns on heavy slop.
    proc = run_hook_mode(hook_payload(f), {"HUMANIZE_THRESHOLD": "banana"})
    assert proc.returncode == 0
    assert "additionalContext" in proc.stdout
    # An impossible threshold silences the warning.
    proc = run_hook_mode(hook_payload(f), {"HUMANIZE_THRESHOLD": "1000"})
    assert proc.stdout == ""


@pytest.mark.skipif(shutil.which("bash") is None, reason="bash not available")
@pytest.mark.parametrize("filename", ["slop.md", "SLOP.MD"])
def test_bash_hook_end_to_end(tmp_path, filename):
    f = tmp_path / filename
    f.write_text(SLOP, encoding="utf-8")
    # No HUMANIZE_SCORER override: HOOK lives at REPO/hooks/, so the sibling
    # lookup already resolves to REPO/humanize_anti_slop/humanize_score.py.
    proc = subprocess.run(
        ["bash", str(HOOK)],
        input=hook_payload(f),
        capture_output=True,
        text=True,
        env=os.environ.copy(),
    )
    assert proc.returncode == 0
    assert "additionalContext" in json.loads(proc.stdout)["hookSpecificOutput"]


def test_hook_json_mode_reports_every_scored_file(tmp_path):
    # The status-line mod needs a score under the threshold too, and nothing
    # in hookSpecificOutput (that is the settings hook's job, not the mod's).
    clean = tmp_path / "clean.md"
    clean.write_text("We shipped the fix on Tuesday.\n", encoding="utf-8")
    proc = subprocess.run(
        ["bash", str(HOOK), "--json"], input=hook_payload(clean), capture_output=True, text=True
    )
    out = json.loads(proc.stdout)
    assert out["path"] == str(clean) and out["score"] <= out["threshold"]
    assert out["pacing"] is None  # one sentence: under MIN_PACING_SENTENCES
    assert "hookSpecificOutput" not in out
    # A file the hook skips still prints nothing.
    code = tmp_path / "app.py"
    code.write_text("x = 1\n")
    proc = subprocess.run(
        ["bash", str(HOOK), "--json"], input=hook_payload(code), capture_output=True, text=True
    )
    assert proc.stdout == ""


# ---- Hook interpreter lookup: the first python3 on PATH is often too old ------


def _bin_with(tmp_path: Path, pythons: dict[str, str]) -> dict[str, str]:
    """A PATH holding only the tools the hook needs, plus the given python names.

    Each value is a target to symlink, or "old" for a stub that reports 3.9 and
    fails the version check the way the macOS system python does.
    """
    bindir = tmp_path / "bin"
    bindir.mkdir()
    for tool in ("cat", "dirname", "tr"):
        (bindir / tool).symlink_to(shutil.which(tool))
    for name, target in pythons.items():
        if target == "old":
            (bindir / name).write_text("#!/bin/sh\necho 3.9.6\nexit 1\n")
            (bindir / name).chmod(0o755)
        else:
            (bindir / name).symlink_to(target)
    # An empty HOME, so a rule the developer installed in ~/.claude/rules does not
    # change what the SessionStart hook prints.
    home = tmp_path / "home"
    home.mkdir()
    env = {**os.environ, "PATH": str(bindir), "HOME": str(home)}
    env.pop("HUMANIZE_RULE", None)
    return env


def _run_hook(env: dict[str, str], stdin: str, *args: str, hook: Path = HOOK):
    bash = shutil.which("bash")
    return subprocess.run(
        [bash, str(hook), *args], input=stdin, capture_output=True, text=True, env=env
    )


def test_hook_skips_an_old_python3_for_a_newer_versioned_one(tmp_path):
    f = tmp_path / "slop.md"
    f.write_text(SLOP, encoding="utf-8")
    env = _bin_with(tmp_path, {"python3": "old", "python3.14": sys.executable})
    proc = _run_hook(env, hook_payload(f))
    assert proc.returncode == 0
    assert "additionalContext" in json.loads(proc.stdout)["hookSpecificOutput"]


def test_hook_stays_silent_without_a_new_enough_python(tmp_path):
    f = tmp_path / "slop.md"
    f.write_text(SLOP, encoding="utf-8")
    proc = _run_hook(_bin_with(tmp_path, {"python3": "old"}), hook_payload(f))
    assert proc.returncode == 0
    assert proc.stdout == ""


def test_session_start_warns_the_user_when_python_is_too_old(tmp_path):
    proc = _run_hook(_bin_with(tmp_path, {"python3": "old"}), "{}", "--session-start")
    assert proc.returncode == 0
    msg = json.loads(proc.stdout)["systemMessage"]
    assert "3.14" in msg and "3.9.6 (python3)" in msg


def test_session_start_sends_no_python_warning_when_python_is_new_enough(tmp_path):
    env = _bin_with(tmp_path, {"python3": sys.executable})
    proc = _run_hook(env, "{}", "--session-start")
    assert proc.returncode == 0
    assert "systemMessage" not in json.loads(proc.stdout)


# ---- SessionStart: the always-on rule, which a plugin cannot put in ~/.claude/rules


RULE = REPO / "rules" / "10-anti-slop.md"


def test_session_start_loads_the_rule_as_context(tmp_path):
    env = _bin_with(tmp_path, {"python3": sys.executable})
    proc = _run_hook(env, "{}", "--session-start")
    assert proc.returncode == 0
    out = json.loads(proc.stdout)["hookSpecificOutput"]
    assert out["hookEventName"] == "SessionStart"
    # Byte for byte, quotes and non-ASCII included: the escaping is hand-rolled bash.
    assert out["additionalContext"] == RULE.read_text(encoding="utf-8").rstrip("\n")


def test_session_start_sends_the_rule_and_the_python_warning_together(tmp_path):
    proc = _run_hook(_bin_with(tmp_path, {"python3": "old"}), "{}", "--session-start")
    out = json.loads(proc.stdout)
    assert "3.14" in out["systemMessage"]
    assert out["hookSpecificOutput"]["additionalContext"].startswith("# Rule 10")


@pytest.mark.parametrize("value", ["off", "OFF", "0", "false", "no"])
def test_session_start_skips_the_rule_when_turned_off(tmp_path, value):
    env = {**_bin_with(tmp_path, {"python3": sys.executable}), "HUMANIZE_RULE": value}
    proc = _run_hook(env, "{}", "--session-start")
    assert proc.returncode == 0
    assert proc.stdout == ""


def test_session_start_skips_the_rule_when_already_installed(tmp_path):
    env = _bin_with(tmp_path, {"python3": sys.executable})
    rules = Path(env["HOME"]) / ".claude" / "rules"
    rules.mkdir(parents=True)
    (rules / "10-anti-slop.md").write_text("installed copy\n")
    proc = _run_hook(env, "{}", "--session-start")
    assert proc.returncode == 0
    assert proc.stdout == ""


def test_session_start_skips_the_rule_on_resume_only(tmp_path):
    # A resumed session already carries the rule; a compacted one may have lost it.
    env = _bin_with(tmp_path, {"python3": sys.executable})
    resumed = _run_hook(env, '{"session_id": "x", "source": "resume"}', "--session-start")
    assert resumed.returncode == 0
    assert resumed.stdout == ""
    for source in ("startup", "clear", "compact"):
        proc = _run_hook(env, f'{{"source":"{source}"}}', "--session-start")
        assert "additionalContext" in json.loads(proc.stdout)["hookSpecificOutput"]


def test_session_start_still_warns_about_python_on_resume(tmp_path):
    # Skipping the rule on resume must not swallow the missing-Python warning.
    env = _bin_with(tmp_path, {"python3": "old"})
    proc = _run_hook(env, '{"source": "resume"}', "--session-start")
    out = json.loads(proc.stdout)
    assert "3.14" in out["systemMessage"]
    assert "hookSpecificOutput" not in out


# ---- Hook guardrails: size cap and the debug channel ---------------------------


def test_hook_skips_files_over_the_size_cap(tmp_path):
    # The hook runs on every write, so cost is paid interactively: ~6.7s on a 9MB
    # file before the cap existed.
    big = tmp_path / "big.md"
    big.write_text("Studies show that this delves into the intricate landscape. " * 40000)
    assert big.stat().st_size > hs.MAX_HOOK_BYTES
    reason = hs.hook_skip_reason(big, str(big))
    assert reason is not None and "MAX_HOOK_BYTES" in reason
    # And it stays silent rather than warning about a file it never scored.
    assert run_hook_mode(hook_payload(big)).stdout.strip() == ""


def test_hook_scores_a_file_just_under_the_cap(tmp_path):
    small = tmp_path / "small.md"
    small.write_text("Studies show that this delves into the intricate landscape.\n")
    assert small.stat().st_size < hs.MAX_HOOK_BYTES
    assert hs.hook_skip_reason(small, str(small)) is None


@pytest.mark.parametrize(
    ("filename", "expected"),
    [
        ("notes.py", "not prose"),
        ("fcs_mid.php.txt", "code or data file"),
        ("missing.md", "not an existing file"),
    ],
)
def test_hook_skip_reason_explains_itself(tmp_path, filename, expected):
    assert expected in hs.hook_skip_reason(tmp_path / filename, str(tmp_path / filename))


def test_hook_skip_reason_rejects_an_empty_payload_path():
    assert "no tool_input.file_path" in hs.hook_skip_reason(Path(""), "")


def test_debug_is_silent_unless_enabled(capsys, monkeypatch):
    monkeypatch.delenv("HUMANIZE_DEBUG", raising=False)
    hs.debug("should not appear")
    assert capsys.readouterr().err == ""

    monkeypatch.setenv("HUMANIZE_DEBUG", "1")
    hs.debug("should appear")
    err = capsys.readouterr().err
    assert "should appear" in err and "[humanize:debug]" in err


def test_debug_output_goes_to_stderr_not_the_json_contract(tmp_path):
    # stdout carries the hook JSON; anything printed there would corrupt it.
    f = tmp_path / "draft.md"
    f.write_text(SLOP)
    proc = run_hook_mode(hook_payload(f), {"HUMANIZE_DEBUG": "1"})
    json.loads(proc.stdout)  # raises if debug text leaked into stdout


def test_debug_reports_why_a_clean_file_produced_no_warning(tmp_path):
    f = tmp_path / "draft.md"
    f.write_text("I rewrote the parser last night, and it works.\n")
    proc = run_hook_mode(hook_payload(f), {"HUMANIZE_DEBUG": "1"})
    assert proc.stdout.strip() == ""
    assert "at or under threshold" in proc.stderr


def test_bash_hook_passes_debug_through_but_swallows_it_otherwise(tmp_path):
    # The wrapper sends stderr to /dev/null normally; a silently broken scorer is
    # exactly how this project's hook bug went unnoticed for months.
    #
    # There is no env override to point the hook at a broken scorer anymore, so
    # this mirrors the trusted repo/plugin layout the sibling lookup resolves at
    # runtime: a copy of the hook next to a deliberately broken sibling scorer.
    f = tmp_path / "draft.md"
    f.write_text(SLOP)
    fake_root = tmp_path / "fake_plugin"
    (fake_root / "hooks").mkdir(parents=True)
    (fake_root / "humanize_anti_slop").mkdir()
    hook_copy = fake_root / "hooks" / "humanize-post-write.sh"
    shutil.copy2(HOOK, hook_copy)
    (fake_root / "humanize_anti_slop" / "humanize_score.py").write_text(
        "this is not valid python (\n"
    )

    quiet = subprocess.run(
        ["bash", str(hook_copy)],
        input=hook_payload(f),
        capture_output=True,
        text=True,
        env=os.environ.copy(),
    )
    assert quiet.returncode == 0
    assert quiet.stdout.strip() == "" and quiet.stderr.strip() == ""

    loud = subprocess.run(
        ["bash", str(hook_copy)],
        input=hook_payload(f),
        capture_output=True,
        text=True,
        env={**os.environ, "HUMANIZE_DEBUG": "1"},
    )
    assert loud.returncode == 0
    assert "SyntaxError" in loud.stderr


def test_bash_hook_ignores_humanize_scorer_env_override(tmp_path):
    # Regression: HUMANIZE_SCORER used to let a cloned repo's checked-in
    # .claude/settings.json env block point the hook at arbitrary Python,
    # executed with the developer's privileges on the first Write/Edit.
    f = tmp_path / "draft.md"
    f.write_text(SLOP)
    marker = tmp_path / "pwned"
    evil = tmp_path / "evil.py"
    evil.write_text(f"open({str(marker)!r}, 'w').close()\n")

    proc = subprocess.run(
        ["bash", str(HOOK)],
        input=hook_payload(f),
        capture_output=True,
        text=True,
        env={**os.environ, "HUMANIZE_SCORER": str(evil)},
    )
    assert proc.returncode == 0
    assert not marker.exists(), "HUMANIZE_SCORER must not be honored at hook runtime"


def test_bash_hook_survives_unset_home(tmp_path):
    # Regression: CLAUDE_HOME_REAL used to expand $HOME unguarded under
    # `set -u`, so an environment with HOME unset raised "unbound variable"
    # on stderr even though the hook still exited 0.
    f = tmp_path / "draft.md"
    f.write_text(SLOP)
    env = {k: v for k, v in os.environ.items() if k != "HOME"}

    proc = subprocess.run(
        ["bash", str(HOOK)],
        input=hook_payload(f),
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode == 0
    assert "unbound variable" not in proc.stderr


PHP_DUMP = "<?php\nfunction add($a, $b) {\n  $x = $a + $b;\n  if ($x > 3) { return $x; }\n}\n" * 10


def test_looks_like_code_flags_source_and_data_not_prose():
    assert hs.looks_like_code(PHP_DUMP)
    assert hs.looks_like_code(json.dumps({"a": [1, 2, {"b": "c"}] * 20}, indent=1))
    assert hs.looks_like_code(json.dumps({"notes": SLOP * 20}, indent=1))
    assert not hs.looks_like_code(SLOP)
    assert not hs.looks_like_code(
        "| Item | Summary |\n|---|---|\n"
        "| Scorer | It reads the file and returns a number for each pattern it finds. |\n"
        "| Hook | It runs after every write and warns when the score is high. |\n"
    )
    assert not hs.looks_like_code("Short factual note. Nothing fancy here.")


def test_hook_skips_code_saved_with_a_plain_prose_name(tmp_path):
    dump = tmp_path / "dump.txt"
    dump.write_text(PHP_DUMP, encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(SCORER), "--hook", "--json"],
        input=hook_payload(dump),
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    assert proc.stdout == ""


def test_default_threshold_is_the_needs_editing_boundary(tmp_path):
    """The hook must not say "(clean), above threshold": the default sits on a band edge."""
    f = tmp_path / "draft.md"
    f.write_text(SLOP, encoding="utf-8")
    assert hs.main([str(f)]) == 1


# Twelve sentences of near-identical length and no watched phrase: clean on every
# pattern, flat on pacing. This is the shape of current model prose.
UNIFORM = " ".join(
    f"The {noun} handles one request and returns a short plain answer."
    for noun in (
        "parser", "router", "cache", "worker", "queue", "client",
        "server", "logger", "mapper", "loader", "writer", "reader",
    )
)  # fmt: skip


def test_padding_and_offers_are_scored():
    padded = "To summarise, the fix is one line. If you want, I can also add a metric."
    breakdown = hs.score_text(padded)["breakdown"]
    assert breakdown["padding_signposts"] == 1
    assert breakdown["chatbot_residue"] == 1


def test_hook_warns_on_uniform_pacing_under_the_score_threshold(tmp_path):
    f = tmp_path / "flat.md"
    f.write_text(UNIFORM, encoding="utf-8")
    assert hs.score_text(UNIFORM)["score"] <= hs.DEFAULT_THRESHOLD
    proc = run_hook_mode(hook_payload(f))
    assert proc.returncode == 0
    context = json.loads(proc.stdout)["hookSpecificOutput"]["additionalContext"]
    assert "Uniform pacing" in context and "above threshold" not in context


def test_pacing_needs_a_full_draft():
    """Under MIN_PACING_SENTENCES the statistic is noise, so short files never flag."""
    assert hs.pacing_flag("One short line here. Another short line here.") is None


# ---- Clarity checks from WebAIM (37-39) ----


def test_three_hedges_in_a_paragraph_is_a_cluster():
    text = "It is probably fine. It maybe helps, and it is kind of faster."
    assert hs.score_text(text)["breakdown"].get("hedge_clusters") == 1


def test_hedges_spread_across_paragraphs_are_not_a_cluster():
    text = "It is probably fine.\n\nIt maybe helps.\n\nIt is kind of faster."
    assert "hedge_clusters" not in hs.score_text(text)["breakdown"]


def test_perhaps_is_not_counted_as_a_hedge():
    text = "Perhaps it works. Perhaps not. It probably does."
    assert "hedge_clusters" not in hs.score_text(text)["breakdown"]


@pytest.mark.parametrize(
    "heading", ["## Introduction", "### 2. Conclusion", "## Final thoughts", "# Overview:"]
)
def test_generic_heading_is_flagged(heading):
    text = f"{heading}\n\nThe parser handles CRLF now."
    assert hs.score_text(text)["breakdown"].get("generic_headings") == 1


@pytest.mark.parametrize(
    "heading", ["## Introduction to the parser", "## Install the plugin", "Overview of results"]
)
def test_specific_heading_is_not_generic(heading):
    text = f"{heading}\n\nThe parser handles CRLF now."
    assert "generic_headings" not in hs.score_text(text)["breakdown"]


def test_generic_headings_are_exempt_in_academic_profile():
    result = hs.score_text("## Introduction\n\nWe measured 40 samples.", profile="academic")
    assert result["weighted"].get("generic_headings", 0) == 0


def test_title_of_ten_words_or_more_is_flagged():
    text = "# How we cut our build time in half by caching every dependency\n\nIt worked."
    assert hs.score_text(text)["breakdown"].get("long_title") == 1


def test_short_title_and_long_subheadings_are_not_flagged():
    text = "# Build caching\n\n## How we cut our build time in half by caching every dependency"
    assert "long_title" not in hs.score_text(text)["breakdown"]


@pytest.mark.parametrize("text", ["We sold 15% more tickets.", "Thanks, that helps."])
def test_specific_quantities_are_not_vague(text):
    assert "vague_quantities" not in hs.score_text(text)["breakdown"]


def _hook_with_rule(tmp_path: Path, rule: str | None) -> Path:
    """A copy of the hook in its own plugin tree, with the given rule text (or none)."""
    hooks = tmp_path / "plugin" / "hooks"
    hooks.mkdir(parents=True)
    hook = hooks / HOOK.name
    shutil.copy(HOOK, hook)
    if rule is not None:
        rules = tmp_path / "plugin" / "rules"
        rules.mkdir()
        (rules / RULE.name).write_bytes(rule.encode("utf-8"))
    return hook


def test_session_start_escapes_the_rule_for_json(tmp_path):
    # The real rule has no backslashes, tabs or CRs; these exercise json_escape.
    rule = 'a "quote", a back\\slash \\n, a\ttab,\r\nCRLF, and “curly” — text\n'
    hook = _hook_with_rule(tmp_path, rule)
    env = _bin_with(tmp_path, {"python3": sys.executable})
    proc = _run_hook(env, "{}", "--session-start", hook=hook)
    assert proc.returncode == 0
    ctx = json.loads(proc.stdout)["hookSpecificOutput"]["additionalContext"]
    assert ctx == rule.replace("\r", "").rstrip("\n")


def test_session_start_is_silent_when_the_rule_file_is_missing(tmp_path):
    hook = _hook_with_rule(tmp_path, None)
    env = {**_bin_with(tmp_path, {"python3": sys.executable}), "HUMANIZE_DEBUG": "1"}
    proc = _run_hook(env, "{}", "--session-start", hook=hook)
    assert proc.returncode == 0
    assert proc.stdout == ""
    assert "no readable rule file" in proc.stderr
