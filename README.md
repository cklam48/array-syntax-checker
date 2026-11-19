# Array Initialization and Access Syntax Checker

CS3110 Formal Languages and Automata, Project 2

A Python syntax checker for a small array language. It reads a program, splits it into tokens, parses it with a recursive-descent parser, and prints `valid` or an error message with the line and column where the problem is.

## Team

| Member | Code | Tests | Other |
|---|---|---|---|
| Chris | `tokens.py`, `errors.py`, `ast_nodes.py`, `parser.py`, `main.py` | parser tests | README, repo setup, reviewing and merging pull requests |
| Group Member B | `lexer.py` | lexer tests | |
| Group Member C | `semantic.py` | semantic tests, end-to-end tests | `examples/` folder |

## How it works

```
source text --> Lexer --> tokens --> Parser --> statements --> SemanticChecker (with --semantic)
                  |                    |                              |
               LexError            ParseError                   SemanticError
```

Each stage either passes its output to the next stage or raises an error. `main.py` catches the error and prints it. If no stage raises an error, it prints `valid`.

## Final grammar

```
Program     -> StmtList
StmtList    -> Stmt | Stmt StmtList
Stmt        -> ArrayDecl | ArrayAssign | ArrayAccess

ArrayDecl   -> Type 'var' '[' 'intlit' ']' ';'
ArrayAssign -> 'var' '=' '{' ExprList '}' ';'
ArrayAccess -> 'var' '[' 'intlit' ']' '=' Expr ';'

Type        -> 'int' | 'float' | 'string'
ExprList    -> Expr | Expr ',' ExprList
Expr        -> 'intlit' | 'floatlit' | 'strlit'
```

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

## Design decisions

The grammar in the project instructions has several problems. Here is how we handled each one.

1. **Statement order.** The original rule `Program -> ArrayDecl ArrayAssign ArrayAccess` requires that exact order, but the example program in the instructions uses Decl, Access, Assign. We changed `Program` to a list of statements in any order.
2. **Exactly one of each statement.** The original rule allows only one declaration, one assignment, and one access. The statement list fixes this too: a program is one or more statements of any kind.
3. **`Expr` was never defined.** It is listed as a non-terminal but has no rule. We defined `Expr` as a single literal value and use it for assigned values and list items. `NumList` was renamed `ExprList`.
4. **`string`/`float` types vs. number-only lists.** `NumList` allowed only numbers, so `string` and `float` arrays could never be filled, and `num` didn't say whether decimals count. We split `num` into `intlit`, `floatlit`, and `strlit`. Array sizes and indexes must be `intlit`, so `int arr[2.5];` is a syntax error. Negative numbers are not supported.
5. **No semantic checks.** Rules like "declare before use" depend on earlier statements, which a context-free grammar can't express. They are handled in a separate pass (`semantic.py`), run with `--semantic`:
   - An array must be declared before it is used.
   - An array name can't be declared twice.
   - The number of values in `{ }` can't be more than the size.
   - The index must be less than the size.
   - Values must match the array type: `int` takes integers, `float` takes integers or decimals, and `string` takes strings.
6. **The language is actually regular.** Nothing nests: statements don't contain statements, and lists don't contain lists. The only repetition is a list repeating at the end, which a regular expression can express. We still use a CFG and a recursive-descent parser because the project asks for them.

**Parser note (left-factoring):** `ArrayAssign` and `ArrayAccess` both start with `var`. The parser looks one token past the name: `=` means an assignment, and `[` means an access.

## How to run

Requires Python 3.9 or newer. On Windows, use `py`.

```
py main.py                                  # checks the example program from the instructions
py main.py examples\valid_basic.txt         # checks a file
py main.py examples\valid_basic.txt --semantic   # also runs the semantic checks
py -m unittest tests -v                     # runs all tests
```

Example output:

```
valid
```
```
Syntax error at line 2, column 7: expected ';' but found '='
```

Error labels are `Lexical error`, `Syntax error`, and `Semantic error`.

## Project structure

```
main.py        entry point: reads input, runs each stage, prints the result
tokens.py      TokenType, Token, KEYWORDS (shared)
errors.py      CheckerError, LexError, ParseError, SemanticError (shared)
ast_nodes.py   ArrayDecl, ArrayAssign, ArrayAccess (shared)
lexer.py       Lexer: source text -> tokens
parser.py      Parser: tokens -> statements
semantic.py    SemanticChecker: statements -> semantic errors
tests.py       unittest tests, one test class per module
examples/      sample programs (valid_*.txt and invalid_*.txt)
```

## Git workflow

The shared files (`tokens.py`, `errors.py`, `ast_nodes.py`) are owned by Chris. If you need a change to one of them, ask Chris first, because everyone's code depends on them.

**First time:**
```
git clone https://github.com/cklam48/array-syntax-checker.git
cd array-syntax-checker
code .
```

**Each time you work:**
```
git checkout main
git pull                        # get the latest code
git checkout -b <your-branch>   # first time only; e.g. lexer or semantic
                                # after that: git checkout <your-branch>
# ...edit your files...
py -m unittest tests -v         # make sure nothing is broken
git add <your files>
git commit -m "Short description of what you did"
git push -u origin <your-branch>
```

Then open a pull request on GitHub into `main`. Chris reviews and merges it.

**Rules:**
- Edit only the files you own.
- In `tests.py`, edit only your own test class.
- Run the tests before every push.
- Never push directly to `main`.