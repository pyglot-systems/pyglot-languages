#!/usr/bin/env python3
"""Independent character-level reference model of the Pyglot strict query syntax.

Provenance
----------
Adapted from the executable differential model of the pyglot-query language
contribution (reference.py). The two parsers below were reviewed against the
strict query compiler they model — ``lex_query``, ``take_name``,
``parse_pattern`` and ``compile_query`` in ``core/src/structural.rs`` — at core
revision 5ebe17c6065241195c156aab072721b0bb38b162; that file is byte-identical
at the pinned runner's core revision 321e0fc6511b4dde4ea1b906efc69689e8e8dbda
and at core draft revisions 613d6707c18c and c4c600bc848f (verified by diff),
so the model describes all recorded revisions.

The model is deliberately independent of the Pyglot runtime: it re-implements
the compiler's character-level scanning and parsing rules from the reviewed
source, and the token-class ``candidate`` side re-implements the authored
lexical partition of the combined description (language.pyglot). Agreement
between the two sides is evidence about the description, not about either
implementation being "the"
compiler. The existing compiler remains a syntax oracle for the description,
never an oracle for its own correctness; the corpus fixtures carry
independently reviewed verdicts.

Semantics pinned here (each a place where a plausible shortcut is wrong):

* Whitespace is the Unicode White_Space set (Rust ``char::is_whitespace``),
  NOT Python ``str.isspace``: U+001C (FILE SEPARATOR) is *not* whitespace and
  is name material, while NBSP (U+00A0) *is* whitespace. ``WS`` below is that
  exact set.
* A head may not be exactly ``terminal:`` or ``component:`` (the category
  prefix alone leaves an empty name); qualified heads such as
  ``terminal:STRING`` and ``component::`` (name ``:``) are fine.
* A field token must end in ``:`` with a nonempty prefix; the two empty
  categories are valid field tokens but invalid heads.
* A capture must be adjacent to its ``@``: whitespace between a closed
  pattern and ``@`` is trivia, but the capture name itself may not contain
  whitespace, parentheses or ``@``.
* ``#`` and ``:`` are ordinary name characters; there is no global colon
  splitting and no comment form in the raw syntax.
* The 16,384 UTF-8 byte bound and the 128-pattern nesting bound are HOST
  resource policy, not grammar: both parsers return ``None`` for oversized
  input *and* for syntax errors, so ``None`` alone does not distinguish them.
  ``scripts/check_pyglot_query_oracle.py`` asserts the host rejection reasons
  separately for the resource-policy fixtures.

Usage
-----
``python3 query_reference_model.py`` runs the contribution's complete
differential sweep (seed 193: 30,000 random + 10,000 generated/mutated inputs,
both parsers compared on acceptance and on the raw pattern/capture/field
tree) and prints the recorded counts. Importable API: ``strict``, ``candidate``,
``accepts`` and ``sweep``.
"""

from __future__ import annotations

import json
import random
import re

# Rust char::is_whitespace / the Unicode White_Space set, NOT Python str.isspace:
# this set excludes U+001C and includes U+00A0 and U+2028/9.
WS = "\t\n\v\f\r \u0085\u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"

# Host resource policy (not grammar): enforced by the compiler before parsing
# and at each nesting level. Returned as a plain rejection here; see module
# docstring for why None does not distinguish policy from syntax.
MAX_QUERY_BYTES = 16_384
MAX_NESTING_DEPTH = 128


def strict(s: str):
    """Character-level model of the core strict query compiler.

    Returns ``(head, children, capture)`` with ``children`` a tuple of
    ``(field_or_None, child)`` pairs, or ``None`` when the input is rejected
    (syntax error or host resource policy).
    """
    p = 0

    def space():
        nonlocal p
        while p < len(s) and s[p] in WS:
            p += 1

    def word():
        nonlocal p
        start = p
        while p < len(s) and s[p] not in WS + "()@":
            p += 1
        if p == start:
            raise ValueError()
        return s[start:p]

    def eat(c):
        nonlocal p
        if p >= len(s) or s[p] != c:
            raise ValueError()
        p += 1

    def pattern(depth):
        nonlocal p
        if depth >= MAX_NESTING_DEPTH:
            raise ValueError()
        space()
        eat("(")
        space()
        h = word()
        # The category prefix alone (no nonempty remainder) is not a head.
        if h in ("terminal:", "component:"):
            raise ValueError()
        children = []
        space()
        while p < len(s) and s[p] != ")":
            field = None
            if s[p] != "(":
                # Child position: a non-'(' token must be a field token —
                # ending in ':' with a nonempty prefix — and is followed by a
                # nested pattern.
                f = word()
                if len(f) < 2 or not f.endswith(":"):
                    raise ValueError()
                field = f[:-1]
            children.append((field, pattern(depth + 1)))
            space()
        eat(")")
        space()
        cap = None
        # The capture '@' must be immediately followed by a name; whitespace
        # before '@' was consumed above, whitespace after '@' ends the name.
        if p < len(s) and s[p] == "@":
            p += 1
            cap = word()
        return (h, tuple(children), cap)

    try:
        if len(s.encode()) > MAX_QUERY_BYTES:
            return None
        result = pattern(0)
        space()
        return result if p == len(s) else None
    except ValueError:
        return None


# --- token-class side: the authored description, re-implemented -------------

N = "[^" + re.escape(WS) + "()@]"
RULES = [
    ("LPAREN", r"\("),
    ("RPAREN", r"\)"),
    ("WORD", N + "+"),
    ("FIELD_WORD", N + "+:"),
    ("EMPTY_CATEGORY", r"(?:terminal|component):"),
    ("CAPTURE", "@" + N + "+"),
    ("WS", "[" + re.escape(WS) + "]+"),
]
RULES = [(k, re.compile(v)) for k, v in RULES]
# Equal-length ties are ordered pairwise, exactly as the combined description's
# dominance block does; no transitive reliance.
DOMINANCE = {("FIELD_WORD", "WORD"), ("EMPTY_CATEGORY", "WORD"), ("EMPTY_CATEGORY", "FIELD_WORD")}


def scan(s: str):
    """Longest-match token scan with pairwise dominance; raises on lex failure."""
    i = 0
    out = []
    while i < len(s):
        hits = [(k, m.group()) for k, r in RULES if (m := r.match(s, i))]
        if not hits:
            raise ValueError("lex")
        longest = max(len(v) for _, v in hits)
        top = [(k, v) for k, v in hits if len(v) == longest]
        winners = [(k, v) for k, v in top if not any((j, k) in DOMINANCE for j, _ in top)]
        if len(winners) != 1:
            raise AssertionError(top)
        k, v = winners[0]
        i += len(v)
        if k != "WS":
            out.append((k, v))
    return out


def candidate(s: str):
    """Token-class model of the combined description (language.pyglot).

    Same return shape as ``strict``; ``None`` on rejection (syntax error or
    host resource policy).
    """
    try:
        if len(s.encode()) > MAX_QUERY_BYTES:
            return None
        ts = scan(s)
        p = 0

        def kind():
            return ts[p][0] if p < len(ts) else "EOF"

        def take(*ks):
            nonlocal p
            if kind() not in ks:
                raise ValueError("parse")
            v = ts[p][1]
            p += 1
            return v

        def pattern(d):
            if d >= MAX_NESTING_DEPTH:
                raise ValueError("depth")
            take("LPAREN")
            # Head accepts exactly W \ C: WORD or FIELD_WORD, never the
            # EMPTY_CATEGORY spelling of the two empty categories.
            h = take("WORD", "FIELD_WORD")
            children = []
            while kind() in ("LPAREN", "FIELD_WORD", "EMPTY_CATEGORY"):
                f = take("FIELD_WORD", "EMPTY_CATEGORY")[:-1] if kind() != "LPAREN" else None
                children.append((f, pattern(d + 1)))
            take("RPAREN")
            cap = take("CAPTURE")[1:] if kind() == "CAPTURE" else None
            return (h, tuple(children), cap)

        result = pattern(0)
        return result if kind() == "EOF" else None
    except ValueError:
        return None


def accepts(s: str) -> bool:
    """Reference acceptance of a query source (host policy included)."""
    return strict(s) is not None


# --- the contribution's differential sweep (seed 193) ------------------------

SWEEP_ALPHABET = ["(", ")", "@", "a", "b", ":", "terminal:", "component:", " ", "\n", "\u00a0", "#", "é", "\x1c"]
SWEEP_SEED = 193
RANDOM_COUNT = 30_000
GENERATED_COUNT = 10_000
# Recorded result of the contribution's run, reproduced by sweep():
# {random: 30000, random_accepted: 20, generated_or_mutated: 10000,
#  generated_accepted: 6791, disagreements: 0}
RECORDED_COUNTS = {
    "random": RANDOM_COUNT,
    "random_accepted": 20,
    "generated_or_mutated": GENERATED_COUNT,
    "generated_accepted": 6791,
}


def random_samples(count: int, rng: random.Random | None = None):
    """The sweep's random-input family; ``rng=None`` starts the seed-193 stream,
    so the first ``count`` samples are the sweep's first inputs."""
    rng = rng or random.Random(SWEEP_SEED)
    return ["".join(rng.choices(SWEEP_ALPHABET, k=rng.randrange(25))) for _ in range(count)]


def generated_sample(rng: random.Random):
    """One generated-then-possibly-mutated query, as the sweep builds them."""

    def gen(d=0):
        h = rng.choice(["X", "component:Value", "terminal:STRING", ":", "x:", "日本語", "component::", "#"])
        kids = [] if d == 4 else [(rng.choice(["", "end:", "terminal:", "x::"]) + " " + gen(d + 1)) for _ in range(rng.randrange(3))]
        return "(" + h + (" " + " ".join(kids) if kids else "") + ")" + rng.choice(["", " @x", " @:", " @über"])

    s = gen()
    if rng.randrange(2):
        j = rng.randrange(len(s))
        s = s[:j] + rng.choice(["", "@", "(", ")", ":", " ", "#"]) + s[j + 1:]
    return s


def sweep(random_count: int = RANDOM_COUNT, generated_count: int = GENERATED_COUNT, seed: int = SWEEP_SEED):
    """Run both parsers over the deterministic sweep families and compare.

    Compares acceptance AND the raw pattern/capture/field tree, exactly as the
    contribution's run did. Raises AssertionError on the first disagreement or
    on a count that differs from the recorded result when the full counts are
    requested. Returns the observed counts.
    """
    rng = random.Random(seed)
    counts = {"random": 0, "random_accepted": 0, "generated_or_mutated": 0, "generated_accepted": 0}
    for _ in range(random_count):
        s = "".join(rng.choices(SWEEP_ALPHABET, k=rng.randrange(25)))
        a, b = strict(s), candidate(s)
        assert a == b, repr(s)
        counts["random"] += 1
        counts["random_accepted"] += a is not None
    for _ in range(generated_count):
        s = generated_sample(rng)
        a, b = strict(s), candidate(s)
        assert a == b, repr(s)
        counts["generated_or_mutated"] += 1
        counts["generated_accepted"] += a is not None
    full = random_count == RANDOM_COUNT and generated_count == GENERATED_COUNT and seed == SWEEP_SEED
    if full:
        assert counts == RECORDED_COUNTS, (counts, RECORDED_COUNTS)
    return counts


if __name__ == "__main__":
    observed = sweep()
    print(json.dumps(observed, indent=2))
    print("0 disagreements (acceptance and raw pattern/capture/field tree)")