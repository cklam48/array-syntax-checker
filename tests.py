"""Unit tests for the array syntax checker.

Run all tests:       py -m unittest tests -v
Run one test class:  py -m unittest tests.TestParser -v

One test class per module. Edit only your own class.
Placeholder tests call self.skipTest(...). Replace that line with real
assertions when you write the test.
"""

import unittest

from ast_nodes import ArrayAccess, ArrayAssign, ArrayDecl
from errors import ParseError
from parser import Parser
from tokens import KEYWORDS, SYMBOLS, Token, TokenType


def toks(text):
    """Fake lexer for parser tests, so they don't depend on lexer.py.

    Every token must be separated by spaces, e.g. 'int arr [ 5 ] ;'.
    All tokens are on line 1, and each token's column is its position
    in the list (1, 2, 3, ...), not its real character position.
    """
    tokens = []
    for col, word in enumerate(text.split(), start=1):
        if word in KEYWORDS:
            kind = KEYWORDS[word]
        elif word in SYMBOLS:
            kind = SYMBOLS[word]
        elif word.isdigit():
            kind = TokenType.INTLIT
        elif word.replace(".", "", 1).isdigit():
            kind = TokenType.FLOATLIT
        elif word.startswith('"'):
            kind = TokenType.STRLIT
        else:
            kind = TokenType.VAR
        tokens.append(Token(kind, word, 1, col))
    tokens.append(Token(TokenType.EOF, "", 1, len(tokens) + 1))
    return tokens


def parse(text):
    """Parse space-separated text and return the list of statements."""
    return Parser(toks(text)).parse()


# =====================================================================
# Parser tests (Chris)
# =====================================================================

class TestParser(unittest.TestCase):

    # ----- valid programs ------------------------------------------------

    def test_pdf_example_in_its_original_order(self):
        """Decl, Access, Assign: the order used by the example in the instructions."""
        statements = parse("int arr [ 5 ] ; arr [ 2 ] = 10 ; arr = { 1 , 2 , 3 , 4 , 5 } ;")
        self.assertEqual([type(s) for s in statements],
                         [ArrayDecl, ArrayAccess, ArrayAssign])

    def test_statements_in_any_order_and_any_number(self):
        statements = parse("int a [ 2 ] ; int b [ 3 ] ; b = { 1 } ; a = { 2 } ; a [ 0 ] = 1 ;")
        self.assertEqual([type(s) for s in statements],
                         [ArrayDecl, ArrayDecl, ArrayAssign, ArrayAssign, ArrayAccess])

    def test_declaration_fields(self):
        [decl] = parse("float prices [ 10 ] ;")
        self.assertEqual(decl.type_token.type, TokenType.FLOAT)
        self.assertEqual(decl.name_token.lexeme, "prices")
        self.assertEqual(decl.size_token.lexeme, "10")

    def test_all_three_types(self):
        statements = parse("int a [ 1 ] ; float b [ 1 ] ; string c [ 1 ] ;")
        self.assertEqual([s.type_token.type for s in statements],
                         [TokenType.INT, TokenType.FLOAT, TokenType.STRING])

    def test_assign_with_one_value(self):
        [assign] = parse("arr = { 7 } ;")
        self.assertEqual([v.lexeme for v in assign.values], ["7"])

    def test_assign_with_mixed_value_kinds(self):
        """Mixing kinds is valid syntax. Type matching is a semantic check."""
        [assign] = parse('arr = { 1 , 2.5 , "hi" } ;')
        self.assertEqual([v.type for v in assign.values],
                         [TokenType.INTLIT, TokenType.FLOATLIT, TokenType.STRLIT])

    def test_access_fields(self):
        [access] = parse('names [ 0 ] = "Ann" ;')
        self.assertEqual(access.name_token.lexeme, "names")
        self.assertEqual(access.index_token.lexeme, "0")
        self.assertEqual(access.value_token.type, TokenType.STRLIT)

    def test_undeclared_array_is_still_valid_syntax(self):
        """Declare-before-use is a semantic rule, so the parser accepts this."""
        [access] = parse("ghost [ 1 ] = 3 ;")
        self.assertIsInstance(access, ArrayAccess)

    # ----- syntax errors -------------------------------------------------

    def assertParseError(self, text, expected_message):
        """Check that parsing fails and the error message contains expected_message."""
        with self.assertRaises(ParseError) as context:
            parse(text)
        self.assertIn(expected_message, str(context.exception))

    def test_empty_program(self):
        self.assertParseError("", "expected a statement")

    def test_missing_semicolon_at_end(self):
        self.assertParseError("int arr [ 5 ]", "expected ';' but found end of input")

    def test_missing_semicolon_between_statements(self):
        self.assertParseError("int arr [ 5 ] arr [ 2 ] = 10 ;", "expected ';' but found 'arr'")

    def test_decimal_size(self):
        self.assertParseError("int arr [ 2.5 ] ;", "expected a whole-number array size")

    def test_decimal_index(self):
        self.assertParseError("arr [ 1.5 ] = 3 ;", "expected a whole-number index")

    def test_declaration_without_name(self):
        self.assertParseError("int [ 5 ] ;", "expected an array name but found '['")

    def test_empty_braces(self):
        self.assertParseError("arr = { } ;", "expected a value")

    def test_trailing_comma(self):
        self.assertParseError("arr = { 1 , 2 , } ;", "expected a value")

    def test_missing_comma(self):
        self.assertParseError("arr = { 1 2 } ;", "expected ',' or '}' but found '2'")

    def test_missing_closing_brace(self):
        self.assertParseError("arr = { 1 , 2 ;", "expected ',' or '}' but found ';'")

    def test_missing_value_in_access(self):
        self.assertParseError("arr [ 1 ] = ;", "expected a value")

    def test_name_followed_by_neither_equals_nor_bracket(self):
        self.assertParseError("arr 5 ;", "expected '=' or '[' after the array name")

    def test_unknown_type_word(self):
        """'double' isn't a keyword, so it reads as an array name followed by 'arr'."""
        self.assertParseError("double arr [ 3 ] ;", "expected '=' or '[' after the array name")

    def test_statement_starting_with_number(self):
        self.assertParseError("5 = 3 ;", "expected a statement")

    def test_extra_semicolon(self):
        self.assertParseError("int arr [ 5 ] ; ;", "expected a statement")

    def test_error_reports_position_of_bad_token(self):
        with self.assertRaises(ParseError) as context:
            parse("int arr [ 5 ] ; arr = { } ;")
        error = context.exception
        self.assertEqual((error.line, error.col), (1, 10))   # the '}' is token 10

    def test_token_list_must_end_with_eof(self):
        with self.assertRaises(ValueError):
            Parser([Token(TokenType.VAR, "arr", 1, 1)])


# =====================================================================
# Lexer tests (Group Member B)
# Use Lexer(source).tokenize() on real source text, e.g. "int a[2];"
# =====================================================================

class TestLexer(unittest.TestCase):

    def test_keywords(self):
        """int, float, string -> INT, FLOAT, STRING."""
        self.skipTest("Lexer tests not written yet (Group Member B)")

    def test_identifiers(self):
        """arr, _tmp, list2 -> VAR. A keyword inside a longer word (e.g. 'integer') is VAR."""
        self.skipTest("Lexer tests not written yet (Group Member B)")

    def test_numbers(self):
        """5 -> INTLIT, 3.14 -> FLOATLIT."""
        self.skipTest("Lexer tests not written yet (Group Member B)")

    def test_strings(self):
        """"hi" -> STRLIT with lexeme '"hi"' (quotes kept)."""
        self.skipTest("Lexer tests not written yet (Group Member B)")

    def test_symbols(self):
        """[ ] { } = , ; -> their TokenTypes."""
        self.skipTest("Lexer tests not written yet (Group Member B)")

    def test_ends_with_one_eof(self):
        """Every token list ends with exactly one EOF, including for empty input."""
        self.skipTest("Lexer tests not written yet (Group Member B)")

    def test_line_and_column_positions(self):
        """The example in Lexer.tokenize()'s docstring, plus a multi-line program."""
        self.skipTest("Lexer tests not written yet (Group Member B)")

    def test_no_spaces_needed(self):
        """'int a[2];' gives the same token types as 'int a [ 2 ] ;'."""
        self.skipTest("Lexer tests not written yet (Group Member B)")

    def test_unexpected_character(self):
        """'@' -> LexError "unexpected character '@'" at its line and column."""
        self.skipTest("Lexer tests not written yet (Group Member B)")

    def test_unclosed_string(self):
        """'"abc' -> LexError "string is missing its closing quote"."""
        self.skipTest("Lexer tests not written yet (Group Member B)")


# =====================================================================
# Semantic tests (Group Member C)
# Build statements with Parser(toks(...)).parse(), then call
# SemanticChecker().check(statements).
# =====================================================================

class TestSemantic(unittest.TestCase):

    def test_valid_program_passes(self):
        """The PDF example should raise nothing."""
        self.skipTest("Semantic tests not written yet (Group Member C)")

    def test_used_before_declared(self):
        self.skipTest("Semantic tests not written yet (Group Member C)")

    def test_declared_twice(self):
        self.skipTest("Semantic tests not written yet (Group Member C)")

    def test_too_many_values(self):
        """Also check that exactly `size` values is allowed, and fewer is allowed."""
        self.skipTest("Semantic tests not written yet (Group Member C)")

    def test_index_out_of_bounds(self):
        """Index == size fails; index == size - 1 passes."""
        self.skipTest("Semantic tests not written yet (Group Member C)")

    def test_type_mismatch(self):
        """int/float/string rules, including that float accepts integers."""
        self.skipTest("Semantic tests not written yet (Group Member C)")


# =====================================================================
# End-to-end tests (Group Member C)
# Run whole programs through main.check_source(), including the files
# in examples/. These need the lexer, so they will fail until lexer.py
# is written.
# =====================================================================

class TestEndToEnd(unittest.TestCase):

    def test_pdf_example_is_valid(self):
        """check_source(PDF_EXAMPLE) == "valid"."""
        self.skipTest("End-to-end tests not written yet (Group Member C)")

    def test_valid_example_files(self):
        """Every examples/valid_*.txt file gives "valid"."""
        self.skipTest("End-to-end tests not written yet (Group Member C)")

    def test_invalid_example_files(self):
        """Every examples/invalid_*.txt file gives an error message (not "valid")."""
        self.skipTest("End-to-end tests not written yet (Group Member C)")

    def test_error_labels(self):
        """Messages start with Lexical error / Syntax error / Semantic error as appropriate."""
        self.skipTest("End-to-end tests not written yet (Group Member C)")


if __name__ == "__main__":
    unittest.main()
    