# Array Initialization and Access Syntax Checker

CS3110 Formal Languages and Automata, Project 2 (Team 8)

## What the project is

A syntax checker for a small array language with declarations (`int m[2][3];`),
nested initializer lists (`m = {{1, 2, 3}, {4, 5, 6}};`), and element assignments
(`m[1][2] = 0;`). The language is defined by a context-free grammar kept as data
in `model/`. A lexer turns the program into tokens, a recursive-descent parser
checks them against the grammar, and an optional semantic pass checks the rules a
grammar can't express (declare before use, sizes, indexes, types, nesting depth).

The checker prints `valid`, or the first error with its line, column, what was
expected, and what was found:

```
Syntax error at line 2, column 1: expected ';' but found 'arr'
```

Error labels are `Lexical error`, `Syntax error`, and `Semantic error`.
The report is in [`docs/report.pdf`](docs/report.pdf).

## Prerequisites

- Python 3.9 or newer (tested with Python 3.13). Only the standard library is used.
- Optional, to rebuild the report: a LaTeX distribution with `pdflatex`
  (TeX Live 2023 or newer, or MiKTeX).

On Windows the Python command is `py`. On macOS and Linux, use `python3` instead.

## Build

There is nothing to compile or install. Clone the repository and run the commands
below from its root folder:

```
git clone https://github.com/cklam48/array-syntax-checker.git
cd array-syntax-checker
```

## Run on one input

```
py src/main.py examples/valid_basic.txt               # lexing and syntax only
py src/main.py examples/valid_basic.txt --semantic    # also the semantic checks
py src/main.py                                        # the example from the instructions
```

The exit code is 0 for `valid` and 1 for an error. `examples/README.md` lists every
example file and its expected result.

## Reproduce the report's tables

| Report table | Command | Raw output |
|---|---|---|
| Tables I and III (grammars G and G') | none: the grammars are the files | `model/grammar.bnf`, `model/grammar_ll1.bnf` |
| Table II (LL(1) parse table, FIRST/FOLLOW) | `py src/grammar.py` | `results/grammar_analysis.txt` |
| Tables IV and V (test cases, error messages) | `py -m tests.run --table` | `results/test_cases.md`, `results/test_cases.csv` |
| Unit tests quoted in Section V | `py -m unittest -v` | `results/unittest_output.txt` |

`py -m tests.run --table` reads `tests/cases.txt`, runs every case through the
checker, and also regenerates the LaTeX tables in `docs/generated/`. To rebuild
the report afterwards: `cd docs`, then `pdflatex report.tex` twice.

## Team

| Member | Code | Tests | Other |
|---|---|---|---|
| Chris Lam | `tokens.py`, `errors.py`, `ast_nodes.py`, `parser.py`, `main.py` | parser tests | README, repo setup, reviewing and merging pull requests |
| Ryan Simpson | `lexer.py` | lexer tests | |
| Jairon Caicedo | `semantic.py` | semantic tests, end-to-end tests | `examples/` folder |

## The language

### Grammar G (`model/grammar.bnf`)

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
`py src/grammar.py` builds its LL(1) table (0 conflicts, so the grammar is
unambiguous) and checks that G and G' generate the same token strings up to
length 12.

### Tokens

| Token | Rule | Examples |
|---|---|---|
| keywords | `int`, `float`, `string` | |
| `var` | a letter or `_`, then letters, digits, or `_`; not a keyword | `arr`, `my_list2` |
| `intlit` | one or more digits | `5`, `10` |
| `floatlit` | digits `.` digits | `3.14` |
| `strlit` | text inside double quotes, on one line | `"hello"` |
| symbols | `[` `]` `{` `}` `=` `,` `;` | |

Whitespace and newlines are skipped. Any other character is a lexical error.

### Semantic rules (`--semantic`)

- An array must be declared before it is used, and only once.
- A `{ }` list at nesting level k has at most as many items as dimension k.
- Lists nest exactly as deep as the array has dimensions.
- An element assignment gives one index per dimension, each from 0 to size - 1.
- Values match the type: `int` takes integers, `float` takes integers or decimals, `string` takes strings.

## Design decisions

The grammar in the project instructions has several problems. Here is how we handled each one.

1. **Statement order.** The original rule `Program -> ArrayDecl ArrayAssign ArrayAccess` requires that exact order, but the example program in the instructions uses Decl, Access, Assign. We changed `Program` to a list of statements in any order.
2. **Exactly one of each statement.** The original rule allows only one declaration, one assignment, and one access. The statement list fixes this too: a program is one or more statements of any kind.
3. **`Expr` was never defined.** It is listed as a non-terminal but has no rule. We use `Value` (one literal) for element assignments and `Elem` (a value or a nested list) inside initializers. `NumList` became `ElemList`.
4. **`string`/`float` types vs. number-only lists.** `NumList` allowed only numbers, so `string` and `float` arrays could never be filled, and `num` didn't say whether decimals count. We split `num` into `intlit`, `floatlit`, and `strlit`. Sizes and indexes must be `intlit`, so `int arr[2.5];` is a syntax error. Negative numbers are not supported.
5. **`var` and `num` listed as both terminals and non-terminals.** The instructions list them under terminals (literals) and again under non-terminals. We treat them as terminals: tokens produced by the lexer.
6. **No nesting, so no need for a CFG.** The instructions' grammar has no nesting, so its language is regular. We added multi-dimensional arrays with nested initializers (`{{1, 2}, {3}}`), the usual C-style form of array initialization. Matched braces make the language non-regular (see the pumping-lemma argument in the report), so a context-free grammar and a stack are actually needed.
7. **No semantic checks.** Rules like "declare before use" compare a statement with an earlier one, which a context-free grammar can't express. They are handled in a separate pass (`src/semantic.py`) with a symbol table.

**Parser note (left-factoring):** `ArrayAssign` and `ArrayAccess` both start with `var`. The parser looks one token past the name: `=` means an assignment, and `[` means an access. This is the `VarTail` rule of G'.

## Project structure

```
src/main.py        entry point: reads input, runs each stage, prints the result
src/tokens.py      TokenType, Token, KEYWORDS (shared)
src/errors.py      CheckerError, LexError, ParseError, SemanticError (shared)
src/ast_nodes.py   ArrayDecl, ArrayAssign, ArrayAccess, InitList (shared)
src/lexer.py       Lexer: source text -> tokens
src/parser.py      Parser: tokens -> statements (one method per nonterminal)
src/semantic.py    SemanticChecker: statements -> semantic errors
src/grammar.py     loads model/*.bnf: FIRST/FOLLOW, LL(1) table, language check
model/             the grammars as data (G and G')
tests/             test_checker.py (unit tests), cases.txt + run.py (report tables)
examples/          sample programs (valid_*.txt and invalid_*.txt)
results/           raw output behind every table in the report
docs/              report.pdf, report.tex, generated tables
```

## Git workflow

The shared files (`tokens.py`, `errors.py`, `ast_nodes.py`) are owned by Chris. If you need a change to one of them, ask Chris first, because everyone's code depends on them.

**Each time you work:**
```
git checkout main
git pull                        # get the latest code
git checkout -b <your-branch>   # first time only
# ...edit your files...
py -m unittest -v               # make sure nothing is broken
git add <your files>
git commit -m "Short description of what you did"
git push -u origin <your-branch>
```

Then open a pull request on GitHub into `main`. Chris reviews and merges it.

**Rules:**
- Edit only the files you own.
- In `tests/test_checker.py`, edit only your own test class.
- Run the tests before every push.
- Never push directly to `main`.

## License

MIT. See [`LICENSE`](LICENSE).
