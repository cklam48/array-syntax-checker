"""Load the grammar files in model/ and analyse them.

This module treats the grammar as data, separate from the parser:

    py src/grammar.py            print the analysis and write it to results/

It does three things:
  1. Loads model/grammar.bnf (G) and model/grammar_ll1.bnf (G').
  2. Computes FIRST and FOLLOW sets for G' and builds its LL(1) parse table.
     A grammar with no LL(1) conflicts is unambiguous.
  3. Lists every token string up to a length bound in L(G) and in L(G'),
     and checks that the two sets are equal.
"""

import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EPSILON = "ε"
END = "$"


class Grammar:
    """A context-free grammar read from a .bnf file in model/.

    nonterminals: names in file order (the first one is the start symbol)
    productions:  nonterminal -> list of alternatives; each alternative is a
                  tuple of symbols (an empty tuple means ε)
    terminals:    the quoted symbols, in order of first appearance
    """

    def __init__(self, path):
        self.path = Path(path)
        self.nonterminals = []
        self.productions = {}
        self.terminals = []
        for raw in self.path.read_text(encoding="utf-8").splitlines():
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            head, body = (part.strip() for part in line.split("->", 1))
            alternatives = []
            for alt in body.split("|"):
                symbols = tuple(s.strip("'") if s.startswith("'") else s
                                for s in alt.split() if s != EPSILON)
                for s in alt.split():
                    if s.startswith("'") and s.strip("'") not in self.terminals:
                        self.terminals.append(s.strip("'"))
                alternatives.append(symbols)
            self.nonterminals.append(head)
            self.productions[head] = alternatives
        self.start = self.nonterminals[0]
        undefined = {s for alts in self.productions.values() for alt in alts
                     for s in alt if s not in self.terminals and s not in self.productions}
        if undefined:
            raise ValueError(f"{self.path.name}: undefined symbols {sorted(undefined)}")

    def is_terminal(self, symbol):
        return symbol in self.terminals

    def production_count(self):
        """Number of productions, counting each alternative separately."""
        return sum(len(alts) for alts in self.productions.values())

    # ----- FIRST and FOLLOW ------------------------------------------------

    def first_sets(self):
        first = {a: set() for a in self.nonterminals}
        changed = True
        while changed:
            changed = False
            for a, alts in self.productions.items():
                for alt in alts:
                    before = len(first[a])
                    first[a] |= self.first_of(alt, first)
                    changed |= len(first[a]) != before
        return first

    def first_of(self, symbols, first):
        """FIRST of a sequence of symbols (contains ε if it can derive ε)."""
        result = set()
        for s in symbols:
            if self.is_terminal(s):
                result.add(s)
                return result
            result |= first[s] - {EPSILON}
            if EPSILON not in first[s]:
                return result
        result.add(EPSILON)
        return result

    def follow_sets(self, first):
        follow = {a: set() for a in self.nonterminals}
        follow[self.start].add(END)
        changed = True
        while changed:
            changed = False
            for a, alts in self.productions.items():
                for alt in alts:
                    for i, s in enumerate(alt):
                        if self.is_terminal(s):
                            continue
                        before = len(follow[s])
                        rest = self.first_of(alt[i + 1:], first)
                        follow[s] |= rest - {EPSILON}
                        if EPSILON in rest:
                            follow[s] |= follow[a]
                        changed |= len(follow[s]) != before
        return follow

    def ll1_table(self):
        """Return (table, conflicts). table[(A, a)] = alternative."""
        first = self.first_sets()
        follow = self.follow_sets(first)
        table, conflicts = {}, []
        for a, alts in self.productions.items():
            for alt in alts:
                select = self.first_of(alt, first)
                if EPSILON in select:
                    select = (select - {EPSILON}) | follow[a]
                for t in select:
                    if (a, t) in table and table[(a, t)] != alt:
                        conflicts.append((a, t, table[(a, t)], alt))
                    table[(a, t)] = alt
        return table, conflicts

    # ----- bounded language enumeration ------------------------------------

    def strings_up_to(self, max_len):
        """Every terminal string of length <= max_len in L(G), as tuples."""
        min_len = self._min_lengths()

        @lru_cache(maxsize=None)
        def of_symbol(symbol, n):
            if self.is_terminal(symbol):
                return frozenset({(symbol,)}) if n >= 1 else frozenset()
            out = set()
            for alt in self.productions[symbol]:
                out |= of_sequence(alt, n)
            return frozenset(out)

        @lru_cache(maxsize=None)
        def of_sequence(symbols, n):
            if not symbols:
                return frozenset({()})
            head, rest = symbols[0], symbols[1:]
            rest_min = sum(min_len[s] for s in rest)
            if min_len[head] + rest_min > n:
                return frozenset()
            out = set()
            for s in of_symbol(head, n - rest_min):
                for t in of_sequence(rest, n - len(s)):
                    out.add(s + t)
            return frozenset(out)

        return of_symbol(self.start, max_len)

    def _min_lengths(self):
        inf = float("inf")
        lengths = {t: 1 for t in self.terminals}
        lengths.update({a: inf for a in self.nonterminals})
        changed = True
        while changed:
            changed = False
            for a, alts in self.productions.items():
                best = min(sum(lengths[s] for s in alt) for alt in alts)
                if best < lengths[a]:
                    lengths[a], changed = best, True
        return lengths


def load_models():
    return (Grammar(ROOT / "model" / "grammar.bnf"),
            Grammar(ROOT / "model" / "grammar_ll1.bnf"))


def show(alt):
    return " ".join(alt) if alt else EPSILON


def report(max_len=12):
    """Build the text written to results/grammar_analysis.txt."""
    g, g1 = load_models()
    lines = []
    for grammar in (g, g1):
        lines.append(f"{grammar.path.name}: {len(grammar.nonterminals)} nonterminals, "
                     f"{len(grammar.terminals)} terminals, "
                     f"{grammar.production_count()} productions")
    lines.append("")

    first = g1.first_sets()
    follow = g1.follow_sets(first)
    table, conflicts = g1.ll1_table()
    lines.append("FIRST and FOLLOW sets of G' (grammar_ll1.bnf)")
    for a in g1.nonterminals:
        lines.append(f"  {a:<11} FIRST = {{{', '.join(sorted(first[a]))}}}   "
                     f"FOLLOW = {{{', '.join(sorted(follow[a]))}}}")
    lines.append("")
    lines.append("LL(1) parse table of G' (every (nonterminal, token) pair not listed is a syntax error)")
    for a in g1.nonterminals:
        by_alt = {}
        for t in g1.terminals + [END]:
            if (a, t) in table:
                by_alt.setdefault(table[(a, t)], []).append(t)
        for alt, tokens in by_alt.items():
            lines.append(f"  {a:<11} on {{{', '.join(tokens)}}}  ->  {show(alt)}")
    filled = len(table)
    total = len(g1.nonterminals) * (len(g1.terminals) + 1)
    lines.append(f"  {filled} of {total} cells select a production; the other {total - filled} are error entries")
    lines.append(f"LL(1) conflicts: {len(conflicts)}")
    for c in conflicts:
        lines.append(f"  CONFLICT {c}")
    lines.append("")

    lang_g = g.strings_up_to(max_len)
    lang_g1 = g1.strings_up_to(max_len)
    lines.append(f"Token strings of length <= {max_len}: |L(G)| = {len(lang_g)}, "
                 f"|L(G')| = {len(lang_g1)}, equal: {lang_g == lang_g1}")
    return "\n".join(lines), not conflicts and lang_g == lang_g1


def main():
    # Windows may default to a legacy encoding when output is redirected to a
    # file; the tables contain non-ASCII symbols (✓, ε), so always use UTF-8.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    text, ok = report()
    print(text)
    out = ROOT / "results" / "grammar_analysis.txt"
    out.parent.mkdir(exist_ok=True)
    out.write_text(text + "\n", encoding="utf-8")
    print(f"\nWrote {out.relative_to(ROOT)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
