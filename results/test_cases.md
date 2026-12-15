Produced by `py -m tests.run --table`

| # | Mode | Input | Expected | Actual | Pass | What it tests |
|---|---|---|---|---|---|---|
| 1 | syntax | `(empty)` | Syntax error at line 1, column 1: expected a statement (a type like 'int', or an array name) but found end of input | Syntax error at line 1, column 1: expected a statement (a type like 'int', or an array name) but found end of input | ✓ | Empty string is not in the language |
| 2 | syntax | `;` | Syntax error at line 1, column 1: expected a statement (a type like 'int', or an array name) but found ';' | Syntax error at line 1, column 1: expected a statement (a type like 'int', or an array name) but found ';' | ✓ | One-symbol string |
| 3 | syntax | `a` | Syntax error at line 1, column 2: expected '=' or '[' after the array name but found end of input | Syntax error at line 1, column 2: expected '=' or '[' after the array name but found end of input | ✓ | Shortest rejected string that starts like a statement |
| 4 | syntax | `a={1};` | valid | valid | ✓ | Shortest accepted string (6 tokens) |
| 5 | semantic | `int arr[5]; ⏎ arr[2] = 10; ⏎ arr = {1, 2, 3, 4, 5};` | valid | valid | ✓ | Example program from the project instructions |
| 6 | semantic | `int arr[5]; ⏎ arr = {1, 2, 3, 4, 5}; ⏎ arr[2] = 10;` | valid | valid | ✓ | Statement order of the original Program rule |
| 7 | semantic | `int m[2][3]; ⏎ m = {{1, 2, 3}, {4, 5, 6}}; ⏎ m[1][2] = 0;` | valid | valid | ✓ | Two dimensions, nesting depth 2 |
| 8 | semantic | `int h[2][2][2][2]; ⏎ h = {{{{1, 2}, {3, 4}}, {{5, 6}}}, {{{7}}}}; ⏎ h[1][1][1][1] = 8;` | valid | valid | ✓ | Four dimensions, nesting depth 4 (stack past depth 3) |
| 9 | syntax | `a = {^201}^20;` | valid | valid | ✓ | Nesting depth 20 |
| 10 | syntax | `a = {^50001}^5000;` | valid | Error: braces are nested too deeply for this implementation | ✗ | Nesting depth 5000 (in L(G) at any depth) |
| 11 | syntax | `a = {{1};` | Syntax error at line 1, column 9: expected ',' or '}' but found ';' | Syntax error at line 1, column 9: expected ',' or '}' but found ';' | ✓ | Unbalanced braces: one '}' missing |
| 12 | syntax | `a = {1}};` | Syntax error at line 1, column 8: expected ';' but found '}' | Syntax error at line 1, column 8: expected ';' but found '}' | ✓ | Unbalanced braces: one '}' too many |
| 13 | syntax | `a = {1, 2,};` | Syntax error at line 1, column 11: expected a value or '{' but found '}' | Syntax error at line 1, column 11: expected a value or '{' but found '}' | ✓ | Trailing comma (one symbol from valid) |
| 14 | syntax | `a = {};` | Syntax error at line 1, column 6: expected a value or '{' but found '}' | Syntax error at line 1, column 6: expected a value or '{' but found '}' | ✓ | Empty braces |
| 15 | syntax | `a = {1 2};` | Syntax error at line 1, column 8: expected ',' or '}' but found '2' | Syntax error at line 1, column 8: expected ',' or '}' but found '2' | ✓ | Missing comma (one symbol from valid) |
| 16 | syntax | `int arr[5] ⏎ arr[2] = 10;` | Syntax error at line 2, column 1: expected ';' but found 'arr' | Syntax error at line 2, column 1: expected ';' but found 'arr' | ✓ | Missing ';' between statements |
| 17 | syntax | `int a[2.5];` | Syntax error at line 1, column 7: expected a whole-number array size but found '2.5' | Syntax error at line 1, column 7: expected a whole-number array size but found '2.5' | ✓ | Decimal array size |
| 18 | syntax | `a[0] = -1;` | Lexical error at line 1, column 8: unexpected character '-' | Lexical error at line 1, column 8: unexpected character '-' | ✓ | Negative numbers are not tokens |
| 19 | syntax | `s = {"abc};` | Lexical error at line 1, column 6: string is missing its closing quote | Lexical error at line 1, column 6: string is missing its closing quote | ✓ | Unclosed string literal |
| 20 | syntax | `int arr[3]; ⏎ arr(0) = 1;` | Lexical error at line 2, column 4: unexpected character '(' | Lexical error at line 2, column 4: unexpected character '(' | ✓ | Parentheses instead of brackets |
| 21 | syntax | `double arr[3];` | Syntax error at line 1, column 8: expected '=' or '[' after the array name but found 'arr' | Syntax error at line 1, column 8: expected '=' or '[' after the array name but found 'arr' | ✓ | Unknown type name |
| 22 | syntax | `a[0] = {1};` | Syntax error at line 1, column 8: expected a value (a number or a string) but found '{' | Syntax error at line 1, column 8: expected a value (a number or a string) but found '{' | ✓ | Braces are not allowed in an element assignment |
| 23 | syntax | `int a[2][3;` | Syntax error at line 1, column 11: expected ']' but found ';' | Syntax error at line 1, column 11: expected ']' but found ';' | ✓ | Missing ']' in the second dimension |
| 24 | syntax | `int int[2];` | Syntax error at line 1, column 5: expected an array name but found 'int' | Syntax error at line 1, column 5: expected an array name but found 'int' | ✓ | Keyword used as an array name |
| 25 | syntax | `a[1] = ;` | Syntax error at line 1, column 8: expected a value (a number or a string) but found ';' | Syntax error at line 1, column 8: expected a value (a number or a string) but found ';' | ✓ | Missing value (one symbol from valid) |
| 26 | syntax | `int a[1]; ⏎ a = {{1}};` | valid | valid | ✓ | Wrong shape is still valid syntax (semantic check) |
| 27 | semantic | `a = {1}; ⏎ int a[1];` | Semantic error at line 1, column 1: array 'a' is used before it is declared | Semantic error at line 1, column 1: array 'a' is used before it is declared | ✓ | Use before declaration |
| 28 | semantic | `int a[2]; ⏎ float a[3];` | Semantic error at line 2, column 7: array 'a' is already declared | Semantic error at line 2, column 7: array 'a' is already declared | ✓ | Redeclaration |
| 29 | semantic | `int a[2]; ⏎ a = {1, 2, 3};` | Semantic error at line 2, column 12: too many values: 'a' has size 2 | Semantic error at line 2, column 12: too many values: 'a' has size 2 | ✓ | One value more than the size |
| 30 | semantic | `int a[2]; ⏎ a = {1, 2}; ⏎ a[1] = 5;` | valid | valid | ✓ | Boundary: exactly size values, largest index |
| 31 | semantic | `int a[2]; ⏎ a[2] = 1;` | Semantic error at line 2, column 3: index 2 is out of bounds for 'a' (size 2) | Semantic error at line 2, column 3: index 2 is out of bounds for 'a' (size 2) | ✓ | Boundary: index equal to size |
| 32 | semantic | `string s[2]; ⏎ s = {"Ada", 42};` | Semantic error at line 2, column 13: value 42 does not match the type of 's' (string) | Semantic error at line 2, column 13: value 42 does not match the type of 's' (string) | ✓ | Integer in a string array |
| 33 | semantic | `float f[2]; ⏎ f = {1, 2.5};` | valid | valid | ✓ | float arrays accept integers |
| 34 | semantic | `int m[2][2]; ⏎ m = {{1}, {2}, {3}};` | Semantic error at line 2, column 16: too many values: 'm' has size 2 | Semantic error at line 2, column 16: too many values: 'm' has size 2 | ✓ | Too many rows in a 2-D initializer |
| 35 | semantic | `int m[2][2]; ⏎ m = {1, 2};` | Semantic error at line 2, column 6: value 1 needs another level of braces: 'm' has 2 dimensions | Semantic error at line 2, column 6: value 1 needs another level of braces: 'm' has 2 dimensions | ✓ | Nesting shallower than the dimensions |
| 36 | semantic | `int a[2]; ⏎ a = {{1}};` | Semantic error at line 2, column 6: too many levels of braces: 'a' has 1 dimension | Semantic error at line 2, column 6: too many levels of braces: 'a' has 1 dimension | ✓ | Nesting deeper than the dimensions |
| 37 | semantic | `int m[2][2]; ⏎ m[1] = 5;` | Semantic error at line 2, column 1: 'm' has 2 dimensions but 1 index was given | Semantic error at line 2, column 1: 'm' has 2 dimensions but 1 index was given | ✓ | Too few indexes |
| 38 | semantic | `int m[2][3]; ⏎ m[1][3] = 0;` | Semantic error at line 2, column 6: index 3 is out of bounds for 'm' (size 3) | Semantic error at line 2, column 6: index 3 is out of bounds for 'm' (size 3) | ✓ | Second index checked against second dimension |
| 39 | semantic | `int z[0]; ⏎ z[0] = 1;` | Semantic error at line 2, column 3: index 0 is out of bounds for 'z' (size 0) | Semantic error at line 2, column 3: index 0 is out of bounds for 'z' (size 0) | ✓ | Boundary: zero-size array |
| 40 | semantic | `ghost = {1}; ⏎ int a[1]` | Syntax error at line 2, column 9: expected ';' but found end of input | Syntax error at line 2, column 9: expected ';' but found end of input | ✓ | Syntax errors are reported before semantic ones |
