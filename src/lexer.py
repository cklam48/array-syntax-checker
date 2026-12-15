"""Lexer: turns source text into a list of Tokens.

Token rules (see the README for the full table):
    keywords   int, float, string                  -> INT, FLOAT, STRING (use KEYWORDS)
    var        letter or _, then letters/digits/_  -> VAR (any word not in KEYWORDS)
    intlit     one or more digits                  -> INTLIT     e.g. 5
    floatlit   digits '.' digits                   -> FLOATLIT   e.g. 3.14
    strlit     "..." on one line                   -> STRLIT     e.g. "hi" (lexeme keeps the quotes)
    symbols    [ ] { } = , ;                        -> use SYMBOLS
Whitespace and newlines are skipped. Anything else is a LexError.

Lines and columns both start at 1. A token's line/col is where its FIRST
character is.
"""

from errors import LexError
from tokens import KEYWORDS, SYMBOLS, Token, TokenType


def _is_digit(ch: str) -> bool:
    """True for 0-9 only."""
    return ch != "" and "0" <= ch <= "9"


def _is_word_start(ch: str) -> bool:
    """True for an ASCII letter or _ (what a name can start with)."""
    return ch == "_" or ("a" <= ch <= "z") or ("A" <= ch <= "Z")


def _is_word_char(ch: str) -> bool:
    """True for a character that can appear inside a name."""
    return _is_word_start(ch) or _is_digit(ch)


class Lexer:
    """Reads the source one character at a time and builds Tokens."""

    def __init__(self, source: str):
        self.source = source
        self.pos = 0    # index of the next character to read
        self.line = 1   # line of the next character
        self.col = 1    # column of the next character

    def tokenize(self) -> list:
        """Return every token in the source, ending with exactly one EOF token.

        Loop until the end of the source:
          1. Skip whitespace (_skip_whitespace).
          2. If at the end, add Token(TokenType.EOF, "", self.line, self.col) and stop.
          3. Save self.line and self.col (where this token starts).
          4. Look at the current character and pick one:
               letter or _      -> _read_word
               digit            -> _read_number
               "                -> _read_string
               in SYMBOLS       -> _advance() it and make a Token from SYMBOLS
               anything else    -> raise LexError(f"unexpected character '{ch}'", line, col)

        Example: "int a[2];" gives
            INT 'int' (1,1), VAR 'a' (1,5), LBRACKET '[' (1,6), INTLIT '2' (1,7),
            RBRACKET ']' (1,8), SEMI ';' (1,9), EOF '' (1,10)
        """
        tokens = []
        while True:
            self._skip_whitespace()

            if self.pos >= len(self.source):
                tokens.append(Token(TokenType.EOF, "", self.line, self.col))
                return tokens

            # Where this token starts (for error messages)
            line, col = self.line, self.col
            ch = self._peek()

            if _is_word_start(ch):
                tokens.append(self._read_word(line, col))
            elif _is_digit(ch):
                tokens.append(self._read_number(line, col))
            elif ch == '"':
                tokens.append(self._read_string(line, col))
            elif ch in SYMBOLS:
                self._advance()
                tokens.append(Token(SYMBOLS[ch], ch, line, col))
            else:
                raise LexError(f"unexpected character '{ch}'", line, col)

    # ----- helpers -------------------------------------------------------

    def _peek(self, offset: int = 0) -> str:
        """Return the character `offset` places ahead without consuming it.

        Return "" (empty string) if that position is past the end of the source.
        """
        index = self.pos + offset
        if index < len(self.source):
            return self.source[index]
        return ""

    def _advance(self) -> str:
        """Consume the current character and return it.

        Update self.pos, and update self.line / self.col:
          - after a newline ("\\n"): line goes up by 1, col goes back to 1
          - after anything else: col goes up by 1
        """
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def _skip_whitespace(self) -> None:
        """Advance past spaces, tabs, and newlines (str.isspace())."""
        while self._peek() != "" and self._peek().isspace():
            self._advance()

    def _read_word(self, line: int, col: int) -> Token:
        """Read letters, digits, and _ into a word.

        If the word is in KEYWORDS, return that keyword's token.
        Otherwise return a VAR token.
        """
        start = self.pos
        while _is_word_char(self._peek()):
            self._advance()
        word = self.source[start:self.pos]

        token_type = KEYWORDS.get(word, TokenType.VAR)
        return Token(token_type, word, line, col)

    def _read_number(self, line: int, col: int) -> Token:
        """Read digits. Return an INTLIT token, or a FLOATLIT token if a '.'
        followed by at least one digit comes next (e.g. 3.14).

        "5." is INTLIT 5 followed by '.', which then fails as an
        unexpected character. Negative numbers are not supported.
        """
        start = self.pos
        while _is_digit(self._peek()):
            self._advance()

        token_type = TokenType.INTLIT
        # Only a float if the '.' has at least one digit after it
        if self._peek() == "." and _is_digit(self._peek(1)):
            self._advance()  # the '.'
            while _is_digit(self._peek()):
                self._advance()
            token_type = TokenType.FLOATLIT

        return Token(token_type, self.source[start:self.pos], line, col)

    def _read_string(self, line: int, col: int) -> Token:
        """Read a string starting at the opening quote, through the closing quote.

        Return a STRLIT token whose lexeme includes both quotes, e.g. '"hi"'.
        If the line or the source ends before the closing quote, raise
        LexError("string is missing its closing quote", line, col).
        """
        start = self.pos
        self._advance()  # the opening quote

        while self._peek() != '"':
            if self._peek() in ("", "\n"):
                raise LexError("string is missing its closing quote", line, col)
            self._advance()

        self._advance()  # the closing quote
        return Token(TokenType.STRLIT, self.source[start:self.pos], line, col)
