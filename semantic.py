"""Semantic checker: rules about meaning that the grammar can't express.

Runs only after parsing succeeds, and only with `py main.py FILE --semantic`.
Raises SemanticError on the FIRST problem found.

Rules and the exact messages to use (line/col = the token named in brackets):
    1. Declared before use
       "array 'x' is used before it is declared"            [name token]
    2. No redeclaration
       "array 'x' is already declared"                      [second name token]
    3. Not too many values in { }
       "too many values: 'x' has size N"                    [first extra value]
    4. Index in bounds (0 to size - 1)
       "index I is out of bounds for 'x' (size N)"          [index token]
    5. Value type matches array type
       int    accepts INTLIT
       float  accepts INTLIT or FLOATLIT
       string accepts STRLIT
       "value V does not match the type of 'x' (TYPE)"      [value token]
       (V is the value's lexeme, TYPE is the array's type, e.g. int)
"""

from ast_nodes import ArrayAccess, ArrayAssign, ArrayDecl
from errors import SemanticError
from tokens import Token, TokenType


class SemanticChecker:
    """Walks the parser's statements in order and checks each one."""

    def __init__(self):
        # Array name (str) -> its ArrayDecl. Filled in as declarations are seen.
        self.arrays = {}

    def check(self, statements: list) -> None:
        """Check every statement in order. Raise SemanticError on the first problem.

        Use isinstance() to send each statement to _check_decl, _check_assign,
        or _check_access. Returns None if everything passes.
        """
        raise NotImplementedError("SemanticChecker.check() has not been written yet")

    def _check_decl(self, stmt: ArrayDecl) -> None:
        """Rule 2: raise if the name is already in self.arrays. Otherwise add it."""
        pass

    def _check_assign(self, stmt: ArrayAssign) -> None:
        """Rules 1, 3, and 5 for arr = {...};

        Look up the declaration, check the number of values against the size,
        then check each value's type.
        """
        pass

    def _check_access(self, stmt: ArrayAccess) -> None:
        """Rules 1, 4, and 5 for arr[i] = value;

        Look up the declaration, check the index against the size,
        then check the value's type.
        """
        pass

    def _lookup(self, name_token: Token) -> ArrayDecl:
        """Rule 1: return the ArrayDecl for this name, or raise if it was never declared."""
        pass

    def _check_value_type(self, decl: ArrayDecl, value_token: Token) -> None:
        """Rule 5: raise if value_token's type isn't allowed for decl's array type."""
        pass
    