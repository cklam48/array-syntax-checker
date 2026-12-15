# Example programs

From the repository root, run an example with semantic checks enabled:

```
py src/main.py examples/valid_basic.txt --semantic
```

On macOS or Linux, use `python3` instead of `py`. Without `--semantic` only
lexing and syntax are checked, so the semantic error examples report `valid`.

| File | Expected result with `--semantic` |
|---|---|
| `valid_basic.txt` | Valid: the program from the project instructions |
| `valid_types.txt` | Valid: integer, float, and string arrays |
| `valid_partial.txt` | Valid: partial assignment, boundary indexes, and reassignment |
| `valid_nested.txt` | Valid: 2-D and 3-D arrays with nested initializers |
| `invalid_lexical.txt` | Lexical error: negative numbers are unsupported |
| `invalid_syntax.txt` | Syntax error: missing comma between values |
| `invalid_unbalanced.txt` | Syntax error: a nested list is missing its closing `}` |
| `invalid_undeclared.txt` | Semantic error: use before declaration |
| `invalid_redeclaration.txt` | Semantic error: duplicate array name |
| `invalid_too_many_values.txt` | Semantic error: more values than the declared size |
| `invalid_index.txt` | Semantic error: index equals the array size |
| `invalid_type.txt` | Semantic error: integer value in a string array |
| `invalid_nesting.txt` | Semantic error: a 2-D array initialized without inner braces |

Errors include the line and column of the offending token. Valid programs
exit with code 0; programs with an error exit with code 1.
