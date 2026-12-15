"""The statement types the parser returns.

Each node keeps the original Tokens (not just their text), so later
stages can report the exact line and column of a problem.
"""

from dataclasses import dataclass
from typing import Union

from tokens import Token


@dataclass
class InitList:
    """{ 1, 2, 3 }  or a nested list such as { {1, 2}, {3} }"""

    brace_token: Token  # the opening '{' (used for error positions)
    items: list         # Tokens (INTLIT, FLOATLIT, STRLIT) and/or InitLists, at least one


@dataclass
class ArrayDecl:
    """int arr[5];   or   int grid[2][3];"""

    type_token: Token   # INT, FLOAT, or STRING
    name_token: Token   # VAR
    size_tokens: list   # INTLIT tokens, one per dimension (at least one)


@dataclass
class ArrayAssign:
    """arr = {1, 2, 3};   or   grid = {{1, 2, 3}, {4, 5, 6}};"""

    name_token: Token   # VAR
    init: InitList      # the outer { ... }

    @property
    def values(self) -> list:
        """The items of the outer list (Tokens and/or nested InitLists)."""
        return self.init.items


@dataclass
class ArrayAccess:
    """arr[2] = 10;   or   grid[1][0] = 4;"""

    name_token: Token     # VAR
    index_tokens: list    # INTLIT tokens, one per subscript (at least one)
    value_token: Token    # INTLIT, FLOATLIT, or STRLIT


# "Any one of the three statement types." Used in type hints.
Statement = Union[ArrayDecl, ArrayAssign, ArrayAccess]
