# Example programs

From the project root, run an example with semantic checks enabled:

```sh
python3 main.py examples/valid_basic.txt --semantic
```

On Windows, use `py` instead of `python3`. Omit `--semantic` to check only
lexing and syntax; the five semantic error examples then report `valid`.

| File | Expected result with `--semantic` |
|---|---|
| `valid_basic.txt` | Valid: the program from the project instructions |
| `valid_types.txt` | Valid: integer, float, and string arrays |
| `valid_partial.txt` | Valid: partial assignment, boundary indexes, and reassignment |
| `invalid_lexical.txt` | Lexical error: negative numbers are unsupported |
| `invalid_syntax.txt` | Syntax error: missing comma between values |
| `invalid_undeclared.txt` | Semantic error: use before declaration |
| `invalid_redeclaration.txt` | Semantic error: duplicate array name |
| `invalid_too_many_values.txt` | Semantic error: more values than the declared size |
| `invalid_index.txt` | Semantic error: index equals the array size |
| `invalid_type.txt` | Semantic error: integer value in a string array |

Errors include the line and column of the offending token. Valid programs
exit with code 0; programs with an error exit with code 1.
