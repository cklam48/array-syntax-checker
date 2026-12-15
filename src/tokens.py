"""Token definitions shared by the lexer and the parser.
"""

from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    """Every kind of token the lexer can produce."""

    # Keywords (the three array types)
    INT = auto()
    FLOAT = auto()
    STRING = auto()

    # Names and literal values
    VAR = auto()        # identifier, e.g. arr
    INTLIT = auto()     # e.g. 5
    FLOATLIT = auto()   # e.g. 3.14
    STRLIT = auto()     # e.g. "hi"

    # Symbols
    LBRACKET = auto()   # [
    RBRACKET = auto()   # ]
    LBRACE = auto()     # {
    RBRACE = auto()     # }
    ASSIGN = auto()     # =
    COMMA = auto()      # ,
    SEMI = auto()       # ;

    # Marks the end of the input. The lexer always adds exactly one at the end.
    EOF = auto()


@dataclass(frozen=True)
class Token:
    """One token from the source text.

    type:   which kind of token this is
    lexeme: the exact text from the source (strings keep their quotes, e.g. '"hi"';
            the EOF token uses an empty string)
    line:   line number, starting at 1
    col:    column number, starting at 1
    """

    type: TokenType
    lexeme: str
    line: int
    col: int


# Words that are keywords instead of array names.
KEYWORDS = {
    "int": TokenType.INT,
    "float": TokenType.FLOAT,
    "string": TokenType.STRING,
}

# Single-character symbols.
SYMBOLS = {
    "[": TokenType.LBRACKET,
    "]": TokenType.RBRACKET,
    "{": TokenType.LBRACE,
    "}": TokenType.RBRACE,
    "=": TokenType.ASSIGN,
    ",": TokenType.COMMA,
    ";": TokenType.SEMI,
}
