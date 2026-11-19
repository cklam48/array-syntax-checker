"""The three statement types the parser returns.

Owner: Chris. Ask before changing anything here; parser.py builds these and
semantic.py reads them.

Each statement keeps the original Tokens (not just their text), so later
stages can report the exact line and column of a problem.
"""

from dataclasses import dataclass
from typing import Union

from tokens import Token


@dataclass
class ArrayDecl:
    """int arr[5];"""

    type_token: Token   # INT, FLOAT, or STRING
    name_token: Token   # VAR
    size_token: Token   # INTLIT


@dataclass
class ArrayAssign:
    """arr = {1, 2, 3};"""

    name_token: Token   # VAR
    values: list        # list of Tokens: INTLIT, FLOATLIT, or STRLIT (at least one)


@dataclass
class ArrayAccess:
    """arr[2] = 10;"""

    name_token: Token   # VAR
    index_token: Token  # INTLIT
    value_token: Token  # INTLIT, FLOATLIT, or STRLIT


# "Any one of the three statement types." Used in type hints.
Statement = Union[ArrayDecl, ArrayAssign, ArrayAccess]
