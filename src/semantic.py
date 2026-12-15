"""Semantic checker: rules about meaning that the grammar can't express.

Runs only after parsing succeeds, and only with `py src/main.py FILE --semantic`.
Raises SemanticError on the FIRST problem found.

A context-free grammar can't express these rules: they compare a use of an
array with its earlier declaration (a symbol table), which no CFG can do.

Rules and the exact messages (line/col = the token named in brackets):
    1. Declared before use
       "array 'x' is used before it is declared"            [name token]
    2. No redeclaration
       "array 'x' is already declared"                      [second name token]
    3. Not too many values in any { } (checked against that dimension's size)
       "too many values: 'x' has size N"                    [first extra item]
    4. Index in bounds (0 to size - 1, for each dimension)
       "index I is out of bounds for 'x' (size N)"          [index token]
    5. Value type matches array type
       int    accepts INTLIT
       float  accepts INTLIT or FLOATLIT
       string accepts STRLIT
       "value V does not match the type of 'x' (TYPE)"      [value token]
    6. Nesting of { } matches the number of dimensions
       "value V needs another level of braces: 'x' has D dimensions"  [value token]
       "too many levels of braces: 'x' has D dimension(s)"            [the '{']
    7. An access gives one index per dimension
       "'x' has D dimension(s) but I index(es) were given"            [name token]
"""

from ast_nodes import ArrayAccess, ArrayAssign, ArrayDecl, InitList
from errors import SemanticError
from tokens import Token, TokenType

ALLOWED_VALUES = {
    TokenType.INT: {TokenType.INTLIT},
    TokenType.FLOAT: {TokenType.INTLIT, TokenType.FLOATLIT},
    TokenType.STRING: {TokenType.STRLIT},
}


def plural(count: int, word: str) -> str:
    """plural(1, 'dimension') -> '1 dimension'; plural(2, ...) -> '2 dimensions'."""
    if count == 1:
        return f"1 {word}"
    return f"{count} {word}es" if word.endswith("x") else f"{count} {word}s"


class SemanticChecker:
    """Walks the parser's statements in order and checks each one."""

    def __init__(self):
        # Array name (str) -> its ArrayDecl. This is the symbol table.
        self.arrays = {}

    def check(self, statements: list) -> None:
        """Check every statement in order. Raise SemanticError on the first problem."""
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
        """Rules 1, 3, 5, and 6 for arr = {...};"""
        decl = self._lookup(stmt.name_token)
        self._check_list(decl, stmt.init, depth=0)

    def _check_list(self, decl: ArrayDecl, init: InitList, depth: int) -> None:
        """Check one { ... } at the given depth (0 = outermost).

        The list at depth k is limited by the size of dimension k. Its items
        must be nested lists until the last dimension, and values there.
        """
        name = decl.name_token.lexeme
        dims = len(decl.size_tokens)
        size = int(decl.size_tokens[depth].lexeme)
        if len(init.items) > size:
            extra = init.items[size]
            line, col = self._position(extra)
            raise SemanticError(f"too many values: '{name}' has size {size}", line, col)

        last_level = depth == dims - 1
        for item in init.items:
            if isinstance(item, InitList):
                if last_level:
                    raise SemanticError(
                        f"too many levels of braces: '{name}' has {plural(dims, 'dimension')}",
                        item.brace_token.line, item.brace_token.col)
                self._check_list(decl, item, depth + 1)
            else:
                if not last_level:
                    raise SemanticError(
                        f"value {item.lexeme} needs another level of braces: "
                        f"'{name}' has {plural(dims, 'dimension')}",
                        item.line, item.col)
                self._check_value_type(decl, item)

    def _check_access(self, stmt: ArrayAccess) -> None:
        """Rules 1, 4, 5, and 7 for arr[i]...[j] = value;"""
        decl = self._lookup(stmt.name_token)
        name = stmt.name_token
        dims = len(decl.size_tokens)
        if len(stmt.index_tokens) != dims:
            raise SemanticError(
                f"'{name.lexeme}' has {plural(dims, 'dimension')} but "
                f"{plural(len(stmt.index_tokens), 'index')} "
                f"{'was' if len(stmt.index_tokens) == 1 else 'were'} given",
                name.line, name.col)
        for index_token, size_token in zip(stmt.index_tokens, decl.size_tokens):
            size = int(size_token.lexeme)
            index = int(index_token.lexeme)
            if not 0 <= index < size:
                raise SemanticError(
                    f"index {index} is out of bounds for '{name.lexeme}' (size {size})",
                    index_token.line, index_token.col)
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
        if value_token.type not in ALLOWED_VALUES[decl.type_token.type]:
            raise SemanticError(
                f"value {value_token.lexeme} does not match the type of "
                f"'{decl.name_token.lexeme}' ({decl.type_token.lexeme})",
                value_token.line, value_token.col)

    @staticmethod
    def _position(item) -> tuple:
        """(line, col) of a list item: a value Token or a nested InitList."""
        token = item.brace_token if isinstance(item, InitList) else item
        return token.line, token.col
