# Array Initialization and Access Syntax Checker

CS3110 Formal Languages and Automata, Project 2 (Team 8): Chris Lam, Ryan Simpson, Jairon Caicedo

## What the project is

A syntax checker for a small array language with declarations (`int m[2][3];`),
nested initializer lists (`m = {{1, 2, 3}, {4, 5, 6}};`), and element assignments
(`m[1][2] = 0;`). The language is defined by a context-free grammar kept as data
in `model/`. A lexer turns the program into tokens, a recursive-descent parser
checks them against the grammar, and an optional semantic pass checks the rules a
grammar can't express (declare before use, sizes, indexes, types, nesting depth).

The checker prints `valid`, or the first error with its line, column, what was
expected, and what was found. Error labels are `Lexical error`, `Syntax error`,
and `Semantic error`.

The report is [`docs/report.pdf`](docs/report.pdf).

## Prerequisites

- **Python 3.10 or newer.** Tested with Python 3.10.20, 3.13, and 3.14.6. Only the
  standard library is used. Python 3.9 does not work: it has a built-in module
  named `parser` that hides `src/parser.py`.
- **Git**, to clone the repository.
- Optional, only to rebuild the report PDF: a LaTeX distribution with `pdflatex`
  (tested with TeX Live 2023).

The commands below use `py`, the Python launcher on Windows. On macOS and Linux,
use `python3` instead.

## Build

There is nothing to compile or install. Clone the repository and run every
command below from its root folder:

```
git clone https://github.com/cklam48/array-syntax-checker.git
cd array-syntax-checker
```

## Run on one input

```
py src/main.py examples/valid_nested.txt --semantic
```

prints `valid`. Without `--semantic`, only lexing and syntax are checked.
An input with an error:

```
py src/main.py examples/invalid_unbalanced.txt
Syntax error at line 2, column 29: expected ',' or '}' but found ';'
```

The exit code is 0 for `valid` and 1 for an error. Running `py src/main.py` with no
file checks the example program from the project instructions. Every example file
and its expected result is listed in [`examples/README.md`](examples/README.md).

## Reproduce the report's tables

| In the report | Command | Raw output / source |
|---|---|---|
| Table I (productions of grammar G) | none: the table is the file | `model/grammar.bnf` |
| Table II (LL(1) parse table of G'), the 0-conflict and 423-string checks | `py src/grammar.py` | `results/grammar_analysis.txt` (from `model/grammar_ll1.bnf`) |
| Table III (nonterminal → parser function) | `py -m unittest -v` checks it | the docstrings in `src/parser.py` |
| Tables IV and V (40 test strings, error messages) | `py -m tests.run --table` | `results/test_cases.md`, `results/test_cases.csv` (from `tests/cases.txt`) |
| Unit test count (80) | `py -m unittest -v 2> results/unittest_output.txt` | `results/unittest_output.txt` |
| Fig. 1 (parse trees) and the PDF | `cd docs`, then `pdflatex report.tex` twice | `docs/report.tex` |

`py -m tests.run --table` should report **39 passed, 1 failed**. The failure is
case 10 (braces nested 5000 deep), a documented discrepancy explained in Section VI
of the report: the parser uses Python's call stack and stops at depth 331. The
command still exits with code 0, because the failure is expected. It also rewrites
the LaTeX tables in `docs/generated/` that the report includes.

## The language

Grammar G (`model/grammar.bnf`):

```
Program     -> StmtList
StmtList    -> Stmt | Stmt StmtList
Stmt        -> ArrayDecl | ArrayAssign | ArrayAccess
ArrayDecl   -> Type 'var' Subscripts ';'
ArrayAssign -> 'var' '=' Init ';'
ArrayAccess -> 'var' Subscripts '=' Value ';'
Subscripts  -> '[' 'intlit' ']' | '[' 'intlit' ']' Subscripts
Init        -> '{' ElemList '}'
ElemList    -> Elem | Elem ',' ElemList
Elem        -> Value | Init
Type        -> 'int' | 'float' | 'string'
Value       -> 'intlit' | 'floatlit' | 'strlit'
```

`model/grammar_ll1.bnf` is the same language in left-factored LL(1) form (G').

| Token | Rule | Examples |
|---|---|---|
| keywords | `int`, `float`, `string` | |
| `var` | a letter or `_`, then letters, digits, or `_`; not a keyword | `arr`, `my_list2` |
| `intlit` | one or more digits | `5`, `10` |
| `floatlit` | digits `.` digits | `3.14` |
| `strlit` | text inside double quotes, on one line | `"hello"` |
| symbols | `[` `]` `{` `}` `=` `,` `;` | |

Whitespace and newlines are skipped. Any other character is a lexical error.

Semantic rules (`--semantic`):

- An array must be declared before it is used, and only once.
- A `{ }` list at nesting level k has at most as many items as dimension k.
- Lists nest exactly as deep as the array has dimensions.
- An element assignment gives one index per dimension, each from 0 to size - 1.
- Values match the type: `int` takes integers, `float` takes integers or decimals, `string` takes strings.

## Changes to the grammar in the project instructions

1. **Statement order.** `Program -> ArrayDecl ArrayAssign ArrayAccess` forces that order, but the instructions' own example uses Decl, Access, Assign. A program is now one or more statements in any order.
2. **Exactly one of each statement.** The same rule allowed only one of each; the statement list fixes this too.
3. **`Expr` was never defined.** We use `Value` (one literal) for element assignments and `Elem` (a value or a nested list) in initializers. `NumList` became `ElemList`.
4. **`string`/`float` arrays could not be filled, and `num` was ambiguous.** `num` is split into `intlit`, `floatlit`, and `strlit`. Sizes and indexes must be `intlit`. Negative numbers are not supported.
5. **`var` and `num` were listed as both terminals and nonterminals.** We treat them as terminals (tokens).
6. **The original language was regular.** Nothing in it nested, so no grammar or stack was needed. We added multi-dimensional arrays with nested initializers; matched braces make the language non-regular (pumping-lemma proof in the report).
7. **No semantic checks.** Rules that compare a statement with an earlier one need a symbol table, which a CFG can't provide, so they are a separate pass (`src/semantic.py`).

## Project structure

```
src/main.py        entry point: reads input, runs each stage, prints the result
src/lexer.py       Lexer: source text -> tokens                (Ryan Simpson)
src/parser.py      Parser: tokens -> statements, one method per nonterminal (Chris Lam)
src/semantic.py    SemanticChecker: symbol-table rules          (Jairon Caicedo)
src/tokens.py      TokenType, Token, KEYWORDS
src/errors.py      LexError, ParseError, SemanticError
src/ast_nodes.py   ArrayDecl, ArrayAssign, ArrayAccess, InitList
src/grammar.py     loads model/*.bnf: FIRST/FOLLOW, LL(1) table, language check
model/             the grammars as data (G and G')
tests/             test_checker.py (unit tests), cases.txt and run.py (report tables)
examples/          sample programs (valid_*.txt and invalid_*.txt)
results/           raw output behind every table in the report
docs/              report.pdf, report.tex, IEEEtran.cls, generated tables
```

## License

MIT. See [`LICENSE`](LICENSE).
