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
        for stmt in statements:
            if isinstance(stmt, ArrayDecl):
                self._check_decl(stmt)
            elif isinstance(stmt, ArrayAssign):
                self._check_assign(stmt)
            elif isinstance(stmt, ArrayAccess):
                self._check_access(stmt)

    def _check_decl(self, stmt: ArrayDecl) -> None:
        """Rule 2: raise if the name is already in self.arrays. Otherwise add it."""
        name = stmt.name_token
        if name.lexeme in self.arrays:
            raise SemanticError(f"array '{name.lexeme}' is already declared",
                                name.line, name.col)
        self.arrays[name.lexeme] = stmt

    def _check_assign(self, stmt: ArrayAssign) -> None:
        """Rules 1, 3, and 5 for arr = {...};

        Look up the declaration, check the number of values against the size,
        then check each value's type.
        """
        decl = self._lookup(stmt.name_token)
        size = int(decl.size_token.lexeme)
        if len(stmt.values) > size:
            extra = stmt.values[size]
            raise SemanticError(
                f"too many values: '{stmt.name_token.lexeme}' has size {size}",
                extra.line, extra.col)
        for value in stmt.values:
            self._check_value_type(decl, value)

    def _check_access(self, stmt: ArrayAccess) -> None:
        """Rules 1, 4, and 5 for arr[i] = value;

        Look up the declaration, check the index against the size,
        then check the value's type.
        """
        decl = self._lookup(stmt.name_token)
        size = int(decl.size_token.lexeme)
        index = int(stmt.index_token.lexeme)
        if not 0 <= index < size:
            raise SemanticError(
                f"index {index} is out of bounds for '{stmt.name_token.lexeme}' (size {size})",
                stmt.index_token.line, stmt.index_token.col)
        self._check_value_type(decl, stmt.value_token)

    def _lookup(self, name_token: Token) -> ArrayDecl:
        """Rule 1: return the ArrayDecl for this name, or raise if it was never declared."""
        if name_token.lexeme not in self.arrays:
            raise SemanticError(
                f"array '{name_token.lexeme}' is used before it is declared",
                name_token.line, name_token.col)
        return self.arrays[name_token.lexeme]

    def _check_value_type(self, decl: ArrayDecl, value_token: Token) -> None:
        """Rule 5: raise if value_token's type isn't allowed for decl's array type."""
        allowed_types = {
            TokenType.INT: {TokenType.INTLIT},
            TokenType.FLOAT: {TokenType.INTLIT, TokenType.FLOATLIT},
            TokenType.STRING: {TokenType.STRLIT},
        }
        if value_token.type not in allowed_types[decl.type_token.type]:
            raise SemanticError(
                f"value {value_token.lexeme} does not match the type of "
                f"'{decl.name_token.lexeme}' ({decl.type_token.lexeme})",
                value_token.line, value_token.col)
