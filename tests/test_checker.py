"""Unit tests for the array syntax checker.

Run all tests (from the repository root):   py -m unittest -v
Run one test class:  py -m unittest tests.test_checker.TestParser -v

One test class per module. Edit only your own class.
Placeholder tests call self.skipTest(...). Replace that line with real
assertions when you write the test.
"""

import unittest
from pathlib import Path
import subprocess
import sys

from ast_nodes import ArrayAccess, ArrayAssign, ArrayDecl, InitList
from errors import LexError, ParseError, SemanticError
from lexer import Lexer
from main import PDF_EXAMPLE, check_source
from parser import Parser
from semantic import SemanticChecker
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
        self.assertEqual([t.lexeme for t in decl.size_tokens], ["10"])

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
        self.assertEqual([t.lexeme for t in access.index_tokens], ["0"])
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

    # ----- nested arrays ---------------------------------------------------

    def test_multi_dimensional_declaration_and_access(self):
        [decl, access] = parse("int grid [ 2 ] [ 3 ] ; grid [ 1 ] [ 0 ] = 4 ;")
        self.assertEqual([t.lexeme for t in decl.size_tokens], ["2", "3"])
        self.assertEqual([t.lexeme for t in access.index_tokens], ["1", "0"])

    def test_nested_initializer(self):
        [assign] = parse("grid = { { 1 , 2 } , { 3 } } ;")
        self.assertEqual(len(assign.values), 2)
        self.assertTrue(all(isinstance(v, InitList) for v in assign.values))
        self.assertEqual([v.lexeme for v in assign.values[0].items], ["1", "2"])

    def test_mixed_values_and_lists_are_valid_syntax(self):
        """Whether the shape fits the array is a semantic check."""
        [assign] = parse("a = { 1 , { 2 } } ;")
        self.assertIsInstance(assign.values[1], InitList)

    def test_deep_nesting_parses(self):
        depth = 50
        [assign] = parse("a = " + "{ " * depth + "1 " + "} " * depth + ";")
        level = assign.init
        for _ in range(depth - 1):
            level = level.items[0]
        self.assertEqual(level.items[0].lexeme, "1")

    def test_unbalanced_braces(self):
        self.assertParseError("a = { { 1 } ;", "expected ',' or '}' but found ';'")
        self.assertParseError("a = { 1 } } ;", "expected ';' but found '}'")

    def test_empty_nested_braces(self):
        self.assertParseError("a = { { } } ;", "expected a value or '{' but found '}'")

    def test_nested_list_not_allowed_in_access(self):
        self.assertParseError("a [ 0 ] = { 1 } ;", "expected a value (a number or a string) but found '{'")

    def test_missing_bracket_in_second_dimension(self):
        self.assertParseError("int a [ 2 ] [ 3 ;", "expected ']' but found ';'")


    def test_token_list_must_end_with_eof(self):
        with self.assertRaises(ValueError):
            Parser([Token(TokenType.VAR, "arr", 1, 1)])


# =====================================================================
# Lexer tests
# Use Lexer(source).tokenize() on real source text, e.g. "int a[2];"
# =====================================================================

def lex(source):
    """Run the real lexer and return the list of Tokens."""
    return Lexer(source).tokenize()


def lex_types(source):
    """Run the real lexer and return just the token types, without the final EOF."""
    return [t.type for t in lex(source)[:-1]]


class TestLexer(unittest.TestCase):

    def test_keywords(self):
        """int, float, string -> INT, FLOAT, STRING."""
        self.assertEqual(lex_types("int float string"),
                         [TokenType.INT, TokenType.FLOAT, TokenType.STRING])

    def test_identifiers(self):
        """arr, _tmp, list2 -> VAR. A keyword inside a longer word (e.g. 'integer') is VAR."""
        tokens = lex("arr _tmp list2 integer floats Int")[:-1]
        self.assertEqual([t.type for t in tokens], [TokenType.VAR] * 6)
        self.assertEqual([t.lexeme for t in tokens],
                         ["arr", "_tmp", "list2", "integer", "floats", "Int"])

    def test_numbers(self):
        """5 -> INTLIT, 3.14 -> FLOATLIT."""
        tokens = lex("5 3.14 007 10.0")[:-1]
        self.assertEqual([(t.type, t.lexeme) for t in tokens], [
            (TokenType.INTLIT, "5"),
            (TokenType.FLOATLIT, "3.14"),
            (TokenType.INTLIT, "007"),
            (TokenType.FLOATLIT, "10.0"),
        ])

    def test_number_then_letters_splits(self):
        """'2abc' is INTLIT 2 then VAR abc (names can't start with a digit)."""
        tokens = lex("2abc")[:-1]
        self.assertEqual([(t.type, t.lexeme) for t in tokens],
                         [(TokenType.INTLIT, "2"), (TokenType.VAR, "abc")])

    def test_strings(self):
        """"hi" -> STRLIT with lexeme '"hi"' (quotes kept)."""
        tokens = lex('"hi" "" "two words, 1 = 2;"')[:-1]
        self.assertEqual([t.type for t in tokens], [TokenType.STRLIT] * 3)
        self.assertEqual([t.lexeme for t in tokens], ['"hi"', '""', '"two words, 1 = 2;"'])

    def test_symbols(self):
        """[ ] { } = , ; -> their TokenTypes."""
        self.assertEqual(lex_types("[ ] { } = , ;"), [
            TokenType.LBRACKET, TokenType.RBRACKET, TokenType.LBRACE, TokenType.RBRACE,
            TokenType.ASSIGN, TokenType.COMMA, TokenType.SEMI,
        ])

    def test_ends_with_one_eof(self):
        """Every token list ends with exactly one EOF, including for empty input."""
        for source in ["", "   \n\t  ", "int a[2];", "int a[2];\n\n"]:
            types = [t.type for t in lex(source)]
            self.assertEqual(types[-1], TokenType.EOF, source)
            self.assertEqual(types.count(TokenType.EOF), 1, source)
        self.assertEqual(lex(""), [Token(TokenType.EOF, "", 1, 1)])

    def test_line_and_column_positions(self):
        """The example in Lexer.tokenize()'s docstring, plus a multi-line program."""
        self.assertEqual([(t.type, t.lexeme, t.line, t.col) for t in lex("int a[2];")], [
            (TokenType.INT, "int", 1, 1),
            (TokenType.VAR, "a", 1, 5),
            (TokenType.LBRACKET, "[", 1, 6),
            (TokenType.INTLIT, "2", 1, 7),
            (TokenType.RBRACKET, "]", 1, 8),
            (TokenType.SEMI, ";", 1, 9),
            (TokenType.EOF, "", 1, 10),
        ])

        tokens = lex("int arr[5];\n  arr[2] = 10;\n")
        positions = [(t.lexeme, t.line, t.col) for t in tokens]
        self.assertEqual(positions[6:], [
            ("arr", 2, 3), ("[", 2, 6), ("2", 2, 7), ("]", 2, 8),
            ("=", 2, 10), ("10", 2, 12), (";", 2, 14), ("", 3, 1),
        ])

    def test_no_spaces_needed(self):
        """'int a[2];' gives the same token types as 'int a [ 2 ] ;'."""
        self.assertEqual(lex_types("int a[2];"), lex_types("int a [ 2 ] ;"))
        self.assertEqual(lex_types('s={"a",1,2.5};'), lex_types('s = { "a" , 1 , 2.5 } ;'))

    def test_unexpected_character(self):
        """'@' -> LexError "unexpected character '@'" at its line and column."""
        with self.assertRaises(LexError) as context:
            lex("int a[2];\narr @ 3")
        error = context.exception
        self.assertEqual(error.message, "unexpected character '@'")
        self.assertEqual((error.line, error.col), (2, 5))

    def test_other_bad_characters(self):
        """Negative numbers, a trailing '.', and non-ASCII letters are all lexical errors."""
        for source, bad in [("-5", "-"), ("5.", "."), ("arr(1)", "("), ("café", "é")]:
            with self.assertRaises(LexError, msg=source) as context:
                lex(source)
            self.assertEqual(context.exception.message, f"unexpected character '{bad}'")

    def test_unclosed_string(self):
        """'"abc' -> LexError "string is missing its closing quote"."""
        for source in ['"abc', 'x = {"abc\n"};']:
            with self.assertRaises(LexError, msg=source) as context:
                lex(source)
            self.assertEqual(context.exception.message, "string is missing its closing quote")

        # The error points at the opening quote
        with self.assertRaises(LexError) as context:
            lex('int a[1];\na = {"oops};')
        self.assertEqual((context.exception.line, context.exception.col), (2, 6))

    def test_lexer_output_parses(self):
        """The real lexer's tokens work with the parser (PDF example from the instructions)."""
        statements = Parser(lex("int arr[5];\narr[2] = 10;\narr = {1, 2, 3, 4, 5};\n")).parse()
        self.assertEqual([type(s) for s in statements], [ArrayDecl, ArrayAccess, ArrayAssign])


# =====================================================================
# Semantic tests
# Build statements with Parser(toks(...)).parse(), then call
# SemanticChecker().check(statements).
# =====================================================================

class TestSemantic(unittest.TestCase):

    def assertSemanticError(self, statements, message, token):
        with self.assertRaises(SemanticError) as context:
            SemanticChecker().check(statements)
        error = context.exception
        self.assertEqual(error.message, message)
        self.assertEqual((error.line, error.col), (token.line, token.col))

    def test_valid_program_passes(self):
        """The PDF example should raise nothing."""
        statements = parse("int arr [ 5 ] ; arr [ 2 ] = 10 ; arr = { 1 , 2 , 3 , 4 , 5 } ;")
        self.assertIsNone(SemanticChecker().check(statements))

    def test_used_before_declared(self):
        for use in ["arr = { 1 } ;", "arr [ 0 ] = 1 ;"]:
            for declaration in ["", " int arr [ 1 ] ;"]:
                with self.subTest(use=use, declaration=declaration):
                    statements = parse(use + declaration)
                    self.assertSemanticError(
                        statements, "array 'arr' is used before it is declared",
                        statements[0].name_token)

    def test_declared_twice(self):
        for second_type in ["int", "float", "string"]:
            with self.subTest(second_type=second_type):
                statements = parse(f"int arr [ 2 ] ; {second_type} arr [ 3 ] ;")
                self.assertSemanticError(
                    statements, "array 'arr' is already declared", statements[1].name_token)

    def test_too_many_values(self):
        """Also check that exactly `size` values is allowed, and fewer is allowed."""
        for values in ["1", "1 , 2"]:
            with self.subTest(values=values):
                self.assertIsNone(SemanticChecker().check(
                    parse(f"int arr [ 2 ] ; arr = {{ {values} }} ;")))
        statements = parse("int arr [ 2 ] ; arr = { 1 , 2 , 3 , 4 } ;")
        self.assertSemanticError(statements, "too many values: 'arr' has size 2",
                                 statements[1].values[2])

    def test_index_out_of_bounds(self):
        """Index == size fails; index == size - 1 passes."""
        for index in [0, 1]:
            with self.subTest(index=index):
                self.assertIsNone(SemanticChecker().check(
                    parse(f"int arr [ 2 ] ; arr [ {index} ] = 1 ;")))
        for index in [2, 10]:
            with self.subTest(index=index):
                statements = parse(f"int arr [ 2 ] ; arr [ {index} ] = 1 ;")
                self.assertSemanticError(
                    statements, f"index {index} is out of bounds for 'arr' (size 2)",
                    statements[1].index_tokens[0])

    def test_type_mismatch(self):
        """int/float/string rules, including that float accepts integers."""
        accepted = {"int": {"1"}, "float": {"1", "2.5"}, "string": {'"hi"'}}
        for array_type, valid_values in accepted.items():
            for value in ["1", "2.5", '"hi"']:
                for use in [f"arr = {{ {value} }} ;", f"arr [ 0 ] = {value} ;"]:
                    with self.subTest(array_type=array_type, value=value, use=use):
                        statements = parse(f"{array_type} arr [ 1 ] ; {use}")
                        if value in valid_values:
                            self.assertIsNone(SemanticChecker().check(statements))
                        else:
                            stmt = statements[1]
                            token = stmt.values[0] if isinstance(stmt, ArrayAssign) else stmt.value_token
                            self.assertSemanticError(
                                statements,
                                f"value {value} does not match the type of 'arr' ({array_type})",
                                token)

    def test_checks_every_list_value(self):
        statements = parse('int arr [ 3 ] ; arr = { 1 , 2.5 , "bad" } ;')
        self.assertSemanticError(
            statements, "value 2.5 does not match the type of 'arr' (int)",
            statements[1].values[1])

    def test_zero_size_array(self):
        """Zero-sized declarations are allowed, but no value or index fits."""
        self.assertIsNone(SemanticChecker().check(parse("int arr [ 0 ] ;")))
        statements = parse("int arr [ 0 ] ; arr = { 1 } ;")
        self.assertSemanticError(statements, "too many values: 'arr' has size 0",
                                 statements[1].values[0])
        statements = parse("int arr [ 0 ] ; arr [ 0 ] = 1 ;")
        self.assertSemanticError(statements, "index 0 is out of bounds for 'arr' (size 0)",
                                 statements[1].index_tokens[0])

    def test_multiple_arrays_and_repeated_assignments(self):
        statements = parse(
            'int a [ 2 ] ; float b [ 3 ] ; string c [ 1 ] ; '
            'b = { 1 , 2.5 } ; a [ 1 ] = 7 ; c = { "hi" } ; '
            'a = { 2 } ; a = { 3 , 4 } ; b [ 2 ] = 5 ; c [ 0 ] = "" ;')
        self.assertIsNone(SemanticChecker().check(statements))

    def test_first_bad_statement_is_reported(self):
        statements = parse('int arr [ 1 ] ; arr [ 1 ] = 2 ; ghost = { "bad" } ;')
        self.assertSemanticError(statements, "index 1 is out of bounds for 'arr' (size 1)",
                                 statements[1].index_tokens[0])

    def test_size_and_bounds_checked_before_value_types(self):
        statements = parse('int arr [ 1 ] ; arr = { "bad" , 2 } ;')
        self.assertSemanticError(statements, "too many values: 'arr' has size 1",
                                 statements[1].values[1])
        statements = parse('int arr [ 1 ] ; arr [ 1 ] = "bad" ;')
        self.assertSemanticError(statements, "index 1 is out of bounds for 'arr' (size 1)",
                                 statements[1].index_tokens[0])

    # ----- nested arrays ---------------------------------------------------

    def test_valid_two_dimensional_program(self):
        statements = parse("int g [ 2 ] [ 3 ] ; g = { { 1 , 2 , 3 } , { 4 } } ; g [ 1 ] [ 2 ] = 9 ;")
        self.assertIsNone(SemanticChecker().check(statements))

    def test_too_many_rows_and_too_many_columns(self):
        statements = parse("int g [ 2 ] [ 2 ] ; g = { { 1 } , { 2 } , { 3 } } ;")
        self.assertSemanticError(statements, "too many values: 'g' has size 2",
                                 statements[1].values[2].brace_token)
        statements = parse("int g [ 2 ] [ 2 ] ; g = { { 1 , 2 , 3 } } ;")
        self.assertSemanticError(statements, "too many values: 'g' has size 2",
                                 statements[1].values[0].items[2])

    def test_missing_level_of_braces(self):
        statements = parse("int g [ 2 ] [ 2 ] ; g = { 1 , 2 } ;")
        self.assertSemanticError(
            statements, "value 1 needs another level of braces: 'g' has 2 dimensions",
            statements[1].values[0])

    def test_extra_level_of_braces(self):
        statements = parse("int a [ 2 ] ; a = { { 1 } } ;")
        self.assertSemanticError(
            statements, "too many levels of braces: 'a' has 1 dimension",
            statements[1].values[0].brace_token)

    def test_wrong_number_of_indexes(self):
        statements = parse("int g [ 2 ] [ 2 ] ; g [ 1 ] = 5 ;")
        self.assertSemanticError(statements, "'g' has 2 dimensions but 1 index was given",
                                 statements[1].name_token)
        statements = parse("int a [ 2 ] ; a [ 0 ] [ 0 ] = 5 ;")
        self.assertSemanticError(statements, "'a' has 1 dimension but 2 indexes were given",
                                 statements[1].name_token)

    def test_each_index_checked_against_its_own_dimension(self):
        statements = parse("int g [ 2 ] [ 5 ] ; g [ 1 ] [ 4 ] = 1 ; g [ 4 ] [ 1 ] = 1 ;")
        self.assertSemanticError(statements, "index 4 is out of bounds for 'g' (size 2)",
                                 statements[2].index_tokens[0])

    def test_type_checked_inside_nested_lists(self):
        statements = parse('float g [ 1 ] [ 2 ] ; g = { { 1 , "x" } } ;')
        self.assertSemanticError(statements, 'value "x" does not match the type of \'g\' (float)',
                                 statements[1].values[0].items[1])

    def test_four_dimensions(self):
        statements = parse("int h [ 2 ] [ 2 ] [ 2 ] [ 2 ] ; h = { { { { 1 , 2 } } } } ; h [ 1 ] [ 1 ] [ 1 ] [ 1 ] = 3 ;")
        self.assertIsNone(SemanticChecker().check(statements))


    def test_preserves_original_token_positions(self):
        statements = [
            ArrayDecl(Token(TokenType.INT, "int", 2, 3),
                      Token(TokenType.VAR, "arr", 2, 7),
                      [Token(TokenType.INTLIT, "1", 2, 11)]),
            ArrayAssign(Token(TokenType.VAR, "arr", 5, 4),
                        InitList(Token(TokenType.LBRACE, "{", 6, 7),
                                 [Token(TokenType.FLOATLIT, "2.5", 6, 9)])),
        ]
        self.assertSemanticError(
            statements, "value 2.5 does not match the type of 'arr' (int)",
            statements[1].values[0])


# =====================================================================
# End-to-end tests
# Run whole programs through main.check_source(), including the files
# in examples/, using the real lexer, parser, and semantic checker.
# =====================================================================

class TestEndToEnd(unittest.TestCase):

    examples = Path(__file__).resolve().parent.parent / "examples"

    def test_pdf_example_is_valid(self):
        """check_source(PDF_EXAMPLE) == "valid"."""
        for semantic in [False, True]:
            with self.subTest(semantic=semantic):
                self.assertEqual(check_source(PDF_EXAMPLE, semantic=semantic), "valid")

    def test_valid_example_files(self):
        """Every examples/valid_*.txt file gives "valid"."""
        paths = sorted(self.examples.glob("valid_*.txt"))
        self.assertTrue(paths, "No valid example files found")
        for path in paths:
            for semantic in [False, True]:
                with self.subTest(file=path.name, semantic=semantic):
                    self.assertEqual(check_source(path.read_text(encoding="utf-8"),
                                                  semantic=semantic), "valid")

    def test_invalid_example_files(self):
        """Every examples/invalid_*.txt file gives an error message (not "valid")."""
        paths = sorted(self.examples.glob("invalid_*.txt"))
        self.assertTrue(paths, "No invalid example files found")
        for path in paths:
            with self.subTest(file=path.name):
                result = check_source(path.read_text(encoding="utf-8"), semantic=True)
                self.assertRegex(result, r"^(Lexical|Syntax|Semantic) error at line \d+, column \d+: ")

    def test_error_labels(self):
        """Messages start with Lexical error / Syntax error / Semantic error as appropriate."""
        cases = [
            ("int arr[1];\n@", "Lexical error at line 2, column 1: unexpected character '@'"),
            ("int arr[1]\narr = {1};", "Syntax error at line 2, column 1: expected ';' but found 'arr'"),
            ("\narr = {1};", "Semantic error at line 2, column 1: array 'arr' is used before it is declared"),
            ("int arr[1];\nfloat arr[2];", "Semantic error at line 2, column 7: array 'arr' is already declared"),
            ("int arr[1];\narr = {1, 2};", "Semantic error at line 2, column 11: too many values: 'arr' has size 1"),
            ("int arr[1];\narr[1] = 2;", "Semantic error at line 2, column 5: index 1 is out of bounds for 'arr' (size 1)"),
            ('int arr[1];\narr[0] = "bad";', 'Semantic error at line 2, column 10: value "bad" does not match the type of \'arr\' (int)'),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(check_source(source, semantic=True), expected)

    def test_semantic_checks_are_optional(self):
        for source in ["ghost = {1};", "int a[1]; int a[2];",
                       "int a[1]; a = {1, 2};", "int a[1]; a[1] = 2;",
                       'int a[1]; a[0] = "bad";']:
            with self.subTest(source=source):
                self.assertEqual(check_source(source), "valid")
                self.assertTrue(check_source(source, semantic=True).startswith("Semantic error"))

    def test_earlier_stages_run_before_semantic_checks(self):
        self.assertTrue(check_source("ghost = {1}; @", semantic=True).startswith("Lexical error"))
        self.assertTrue(check_source("ghost = {1}; int a[1]", semantic=True).startswith("Syntax error"))

    def test_programs_do_not_share_declarations(self):
        self.assertEqual(check_source("int arr[1];", semantic=True), "valid")
        self.assertTrue(check_source("arr = {1};", semantic=True).startswith("Semantic error"))
        self.assertEqual(check_source("int arr[1];", semantic=True), "valid")

    def test_empty_program_is_a_syntax_error(self):
        for source in ["", " \n\t"]:
            with self.subTest(source=source):
                self.assertTrue(check_source(source, semantic=True).startswith("Syntax error"))

    def test_nesting_deeper_than_the_python_stack(self):
        """The grammar allows any depth; the implementation has a limit (see report)."""
        depth = 5000
        source = "int a[1]; a = " + "{" * depth + "1" + "}" * depth + ";"
        self.assertEqual(check_source(source),
                         "Error: braces are nested too deeply for this implementation")


    def test_command_line_output_and_exit_codes(self):
        script = self.examples.parent / "src" / "main.py"
        cases = [
            ([], 0, "valid"),
            (["--semantic"], 0, "valid"),
            ([str(self.examples / "valid_basic.txt"), "--semantic"], 0, "valid"),
            ([str(self.examples / "invalid_undeclared.txt")], 0, "valid"),
            ([str(self.examples / "invalid_undeclared.txt"), "--semantic"], 1, "Semantic error"),
            ([str(self.examples / "invalid_syntax.txt")], 1, "Syntax error"),
            ([str(self.examples / "invalid_lexical.txt")], 1, "Lexical error"),
        ]
        for args, exit_code, expected in cases:
            with self.subTest(args=args):
                result = subprocess.run([sys.executable, str(script), *args],
                                        capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, exit_code, result.stderr)
                self.assertEqual(result.stderr, "")
                last_line = result.stdout.strip().splitlines()[-1]
                if expected == "valid":
                    self.assertEqual(last_line, expected)
                else:
                    self.assertTrue(last_line.startswith(expected), last_line)


# =====================================================================
# Model tests: the parser follows the grammar files in model/
# =====================================================================

class TestGrammarModel(unittest.TestCase):

    def setUp(self):
        from grammar import load_models
        self.g, self.g_ll1 = load_models()

    def test_ll1_grammar_has_no_conflicts(self):
        _, conflicts = self.g_ll1.ll1_table()
        self.assertEqual(conflicts, [])

    def test_both_grammar_files_define_the_same_language(self):
        """Every token string up to length 12 is in both languages or neither."""
        self.assertEqual(self.g.strings_up_to(12), self.g_ll1.strings_up_to(12))

    def test_every_production_appears_in_a_parser_docstring(self):
        """Each rule of G is written, exactly, in the docstring of the method that parses it."""
        docs = " ".join(" ".join((getattr(Parser, name).__doc__ or "").split())
                        for name in dir(Parser) if not name.startswith("__"))
        for head, alternatives in self.g.productions.items():
            rhs = " | ".join(" ".join(f"'{s}'" if self.g.is_terminal(s) else s for s in alt)
                             for alt in alternatives)
            with self.subTest(rule=head):
                self.assertIn(f"{head} -> {rhs}", docs)

    def test_parser_accepts_every_short_string_of_the_grammar(self):
        """Every token string of length <= 10 in L(G) parses (with the token-list helper)."""
        sample = {"var": "a", "intlit": "1", "floatlit": "2.5", "strlit": '"s"'}
        strings = self.g.strings_up_to(10)
        self.assertGreater(len(strings), 50)
        for tokens in strings:
            text = " ".join(sample.get(t, t) for t in tokens)
            with self.subTest(text=text):
                parse(text)


if __name__ == "__main__":
    unittest.main()
