"""Error classes for every stage of the checker.

Owner: Chris. Ask before changing anything here; every other module imports it.

Each stage raises its own subclass. main.py catches CheckerError (the parent),
so it handles all three the same way: print the error and stop.
"""


class CheckerError(Exception):
    """Base class for every error the checker reports."""

    label = "Error"

    def __init__(self, message: str, line: int, col: int):
        super().__init__(message)
        self.message = message
        self.line = line
        self.col = col

    def __str__(self) -> str:
        return f"{self.label} at line {self.line}, column {self.col}: {self.message}"


class LexError(CheckerError):
    """Raised by the lexer for a character or string it can't turn into a token."""

    label = "Lexical error"


class ParseError(CheckerError):
    """Raised by the parser when the tokens don't match the grammar."""

    label = "Syntax error"


class SemanticError(CheckerError):
    """Raised by the semantic checker when a valid program breaks a meaning rule."""

    label = "Semantic error"
    