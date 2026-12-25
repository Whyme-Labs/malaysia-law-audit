#!/usr/bin/env python3
"""Scoped exact-token substitution and manual phrase-count checkpoint validation."""
from __future__ import annotations
import argparse
import hashlib
import itertools
import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PIN = "e2e0370cae38ddf8a944581bbabdbce4c56377a6"
OLD = ("an", "operator")
NEW = ("a", "takaful", "operator")
SCOPE = ("53", "110C", "1")
OUTSIDE = ("53", "110C", "2")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def occurrences(tokens, pattern):
    require(bool(pattern), "empty pattern")
    return [i for i in range(len(tokens) - len(pattern) + 1)
            if tokens[i:i + len(pattern)] == pattern]


def substitute(state, scope, old=OLD, new=NEW):
    """Pure conservative edit: complete scope key, exact tokens, one match."""
    require(bool(old) and bool(new) and old != new, "invalid edit")
    if scope not in state:
        return "missing_scope", state
    tokens = state[scope]
    hits = occurrences(tokens, old)
    if len(hits) != 1:
        return ("missing_anchor" if not hits else "ambiguous_anchor"), state
    i = hits[0]
    changed = dict(state)
    changed[scope] = tokens[:i] + new + tokens[i + len(old):]
    return "applied", changed


def oracle(state, scope, old=OLD, new=NEW):
    """Independent candidate decomposition, not a call to occurrences/substitute."""
    if scope not in state:
        return "missing_scope", state
    tokens = state[scope]
    candidates = []
    for left in range(len(tokens)):
        right = left + len(old)
        if right <= len(tokens) and all(a == b for a, b in zip(tokens[left:right], old)):
            candidates.append(tuple(itertools.chain(tokens[:left], new, tokens[right:])))
    if len(candidates) == 1:
        return "applied", {k: candidates[0] if k == scope else v for k, v in state.items()}
    return ("missing_anchor" if not candidates else "ambiguous_anchor"), state


def project(state, scope):
    """Specialized count projection for these two disjoint, non-overlapping phrases.
    It is not a generic theorem for arbitrary phrase substitutions."""
    if scope not in state:
        return "missing_scope", state
    old, new = state[scope]
    if old != 1:
        return ("missing_anchor" if old == 0 else "ambiguous_anchor"), state
    return "applied", {k: (0, new + 1) if k == scope else v for k, v in state.items()}


def counts(state):
    return {k: (len(occurrences(v, OLD)), len(occurrences(v, NEW))) for k, v in state.items()}


def bounded_check():
    # All words of length 0..6 over this declared alphabet; all contexts are synthetic.
    alphabet = ("an", "operator", "a", "takaful", "x")
    tally = {"applied": 0, "missing_anchor": 0, "ambiguous_anchor": 0, "missing_scope": 0}
    for n in range(7):
        for tokens in itertools.product(alphabet, repeat=n):
            state = {SCOPE: tokens, OUTSIDE: OLD + NEW}
            before = dict(state)
            status, actual = substitute(state, SCOPE)
            require((status, actual) == oracle(state, SCOPE), "oracle disagreement")
            projected_status, projected = project(counts(state), SCOPE)
            require((status, counts(actual)) == (projected_status, projected), "projection disagreement")
            require(state == before and actual[OUTSIDE] == before[OUTSIDE], "scope or rollback violation")
            tally[status] += 1
    absent = {OUTSIDE: OLD}
    require(substitute(absent, SCOPE) == oracle(absent, SCOPE) == ("missing_scope", absent), "absent scope")
    tally["missing_scope"] += 1
    require(sum(tally.values()) == sum(5**n for n in range(7)) + 1, "case coverage drift")
    return tally


def observe(manifest, residual, source_manifest, checkpoints, rev):
    require(manifest["version"] == "v0.36" and manifest["corpus_revision"] == PIN, "manifest version")
    require(residual["version"] == "v0.35" and residual["corpus_revision"] == PIN
            and residual["research_revision"] == rev, "residual input revision")
    require(residual["counts"]["full_interval_matches"] == 6
            and residual["counts"]["remaining_residuals"] == 0
            and residual["counts"]["legal_replays_eligible"] == 0, "structural baseline")
    require(manifest["legal_replay_eligible"] is False and manifest["pdf_bytes_verified"] is False,
            "authority promotion")
    require(tuple(manifest["target"][k] for k in ("principal", "section", "subsection")) == SCOPE,
            "scope mismatch")
    require(tuple(manifest["phrases"]["old"].split()) == OLD and
            tuple(manifest["phrases"]["new"].split()) == NEW, "phrase mismatch")
    insert = [g for g in source_manifest["groups"] if g["id"] == manifest["insertion_id"]]
    edit = [g for g in source_manifest["content_only"] if g["id"] == manifest["edit_id"]]
    require(len(insert) == len(edit) == 1, "missing source event")
    insert, edit = insert[0], edit[0]
    require(insert["id"] == "act764_s16" and insert["targets"] == ["110C"] and
            insert["after"] == "110B" and insert["source"]["principal"] == "53", "insertion drift")
    require(edit["id"] == "act785_s21" and edit["target"] == "110C" and
            edit["subsection"] == "1" and edit["source"]["principal"] == "53" and
            edit["old_words"] == manifest["phrases"]["old"] and edit["new_words"] == manifest["phrases"]["new"] and
            edit["structural_replay_eligible"] is False, "content event drift")
    inserted_groups = [g for w in residual["windows"] for g in w["groups"]
                       if g.get("evidence_id") == insert["id"]]
    observed_edits = [g for g in residual["content_only_observations"] if g["id"] == edit["id"]]
    require(len(inserted_groups) == len(observed_edits) == 1 and inserted_groups[0]["targets"] == ["110C"]
            and observed_edits[0]["source"] == edit["source"], "v35 evidence linkage")
    i_label = insert["source"]["commencement"]["label"]
    e_label = edit["source"]["commencement"]["label"]
    require(i_label["axis"] == "assessment_year" and i_label["start"] == 2015 and
            e_label["axis"] == "calendar" and e_label["start"] == "2013-06-30" and e_label["deemed"],
            "typed temporal drift")
    obs = manifest["observations"]
    require([x["id"] for x in obs] == ["inserted_text", "act53_2023", "act53_2026"], "checkpoint inventory")
    require(obs[0]["source_kind"] == "enacting_text_not_historical_snapshot" and
            obs[0]["url"] == insert["source"]["url"] and obs[0]["pages"] == [13, 14] and
            obs[0]["act"] == "764" and obs[0]["section"] == 16, "insertion observation")
    for o, expected_pages in zip(obs[1:], ([350], [374, 375])):
        d = checkpoints["documents"][o["id"]]
        require(o["url"] == d["url"] and o["as_at"] == d["as_at"] and o["pages"] == expected_pages
                and o["cover_page"] == d["cover_page"] == 1 and
                o["source_kind"] == "updated_text_not_authentic" and
                d["legal_authentication"] == "document_explicitly_disclaims_authentic_text", "checkpoint source drift")
    for o in obs:
        require(o["image_reviewed"] is True and len(o["counts"]) == 4 and
                all(len(row) == 2 and all(type(v) is int and v >= 0 for v in row) for row in o["counts"]),
                "invalid count observation")
    def state(o):
        return {("53", "110C", str(i+1)): tuple(row) for i, row in enumerate(o["counts"])}
    pre, post1, post2 = map(state, obs)
    require(pre == {SCOPE:(1,0), OUTSIDE:(1,0), ("53","110C","3"):(1,0), ("53","110C","4"):(0,0)},
            "manual pre-projection drift")
    status, predicted = project(pre, SCOPE)
    require(status == "applied" and predicted == post1 == post2, "observed phrase counts disagree")
    # Mutants: omission; applying to whole section; editing wrong subsection; repeated edit.
    globally = {k: (0, a+b) for k,(a,b) in pre.items()}
    _, wrong = project(pre, OUTSIDE)
    require(pre != post1 and globally != post1 and wrong != post1, "undetected mutation")
    require(project(predicted, SCOPE) == ("missing_anchor", predicted), "double-application guard")
    return {"observations": obs, "matching_updated_texts": 2, "out_of_scope_old_occurrences_preserved": 2,
            "detected_projection_mutants": 3, "repeat_rejected": True, "predicted_counts": list(predicted.values()),
            "structural_insertion_event": inserted_groups[0]["event"], "content_edit_id": edit["id"],
            "temporal_evidence": {"insertion": i_label, "insertion_publication": insert["source"]["published"],
                                  "edit": e_label, "edit_publication": edit["source"]["published"],
                                  "comparison": "incomparable_temporal_axes"},
            "legal_replay_eligible": False}


class Tests(unittest.TestCase):
    def test_exact(self):
        before = {SCOPE: ("x",)+OLD+("x",), OUTSIDE: OLD}
        status, after = substitute(before, SCOPE)
        self.assertEqual(status, "applied")
        self.assertEqual(after[SCOPE], ("x",)+NEW+("x",))
        self.assertEqual(after[OUTSIDE], OLD)
        self.assertEqual(before[SCOPE], ("x",)+OLD+("x",))

    def test_ambiguity(self):
        before = {SCOPE: OLD+OLD}
        self.assertEqual(substitute(before, SCOPE), ("ambiguous_anchor", before))

    def test_no_substring_or_cross_scope(self):
        before = {SCOPE: ("an", "operators"), OUTSIDE: OLD}
        self.assertEqual(substitute(before, SCOPE), ("missing_anchor", before))
        split = {SCOPE: ("an",), OUTSIDE: ("operator",)}
        self.assertEqual(substitute(split, SCOPE), ("missing_anchor", split))

    def test_scope_and_repeat(self):
        before = {SCOPE: OLD, OUTSIDE: OLD}
        self.assertEqual(substitute(before, ("169", "110C", "1")), ("missing_scope", before))
        _, after = substitute(before, SCOPE)
        self.assertEqual(substitute(after, SCOPE), ("missing_anchor", after))

    def test_bounded(self):
        tally = bounded_check()
        self.assertGreater(tally["ambiguous_anchor"], 0)
        self.assertGreater(tally["applied"], 0)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--residual", type=Path)
    p.add_argument("--output", type=Path)
    p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test:
        unittest.main(argv=["scoped_content_v36.py"], verbosity=2)
        return
    if not a.residual or not a.output:
        p.error("supply --residual and --output")
    paths = [ROOT/"formal/scoped-content-v36.json", a.residual,
             ROOT/"formal/residual-sources-v35.json", ROOT/"formal/reprint-checkpoints-v34.json"]
    raw = [x.read_bytes() for x in paths]
    manifest, residual, sources, checkpoints = map(json.loads, raw)
    require(residual["inputs"]["external_observations"] == digest(raw[2]), "source manifest hash drift")
    revision = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    result = observe(manifest, residual, sources, checkpoints, revision)
    tally = bounded_check()
    report = {"version":"v0.36", "corpus_revision":PIN, "research_revision":revision,
              "input_sha256":dict(zip(("manifest","residual","sources","checkpoints"),map(digest,raw))),
              "bounded_synthetic_cases":sum(tally.values()), "status_counts":tally, "oracle_disagreements":0,
              "manual_observation_not_pdf_authentication":True, "full_text_reconstructed":False, **result}
    with a.output.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    print(json.dumps({"matching_updated_texts":result["matching_updated_texts"],
                      "outside_scope_occurrences_preserved":result["out_of_scope_old_occurrences_preserved"],
                      "detected_mutants":result["detected_projection_mutants"],
                      "synthetic_cases":sum(tally.values()),"statuses":tally,
                      "legal_replay_eligible":False,"report_sha256":digest(a.output.read_bytes())}, indent=2))


if __name__ == "__main__":
    main()
