"""Recursive-descent parser for the array language.

Grammar (one method per rule):

    Program     -> StmtList
    StmtList    -> Stmt | Stmt StmtList
    Stmt        -> ArrayDecl | ArrayAssign | ArrayAccess
    ArrayDecl   -> Type 'var' '[' 'intlit' ']' ';'
    ArrayAssign -> 'var' '=' '{' ExprList '}' ';'
    ArrayAccess -> 'var' '[' 'intlit' ']' '=' Expr ';'
    Type        -> 'int' | 'float' | 'string'
    ExprList    -> Expr | Expr ',' ExprList
    Expr        -> 'intlit' | 'floatlit' | 'strlit'
"""

from ast_nodes import ArrayAccess, ArrayAssign, ArrayDecl, Statement
from errors import ParseError
from tokens import Token, TokenType

TYPE_TOKENS = {TokenType.INT, TokenType.FLOAT, TokenType.STRING}
VALUE_TOKENS = {TokenType.INTLIT, TokenType.FLOATLIT, TokenType.STRLIT}


def describe(token: Token) -> str:
    """How a token is shown in error messages."""
    if token.type is TokenType.EOF:
        return "end of input"
    return f"'{token.lexeme}'"


class Parser:
    """Turns a list of Tokens into a list of statements, or raises ParseError."""

    def __init__(self, tokens: list):
        if not tokens or tokens[-1].type is not TokenType.EOF:
            raise ValueError("Parser needs a token list that ends with an EOF token")
        self.tokens = tokens
        self.pos = 0

    # ----- grammar rules -------------------------------------------------

    def parse(self) -> list:
        """Program -> StmtList,  StmtList -> Stmt | Stmt StmtList

        The recursion in StmtList becomes a loop: parse one statement,
        then keep going until we reach the end of the input.
        """
        statements = [self._statement()]
        while self._peek().type is not TokenType.EOF:
            statements.append(self._statement())
        return statements

    def _statement(self) -> Statement:
        """Stmt -> ArrayDecl | ArrayAssign | ArrayAccess"""
        token = self._peek()

        if token.type in TYPE_TOKENS:
            return self._array_decl()

        if token.type is TokenType.VAR:
            # Left-factoring: both ArrayAssign and ArrayAccess start with a name,
            # so look one token further to decide which one this is.
            next_token = self._peek(1)
            if next_token.type is TokenType.ASSIGN:
                return self._array_assign()
            if next_token.type is TokenType.LBRACKET:
                return self._array_access()
            raise self._error("'=' or '[' after the array name", next_token)

        raise self._error("a statement (a type like 'int', or an array name)", token)

    def _array_decl(self) -> ArrayDecl:
        """ArrayDecl -> Type 'var' '[' 'intlit' ']' ';'"""
        type_token = self._type()
        name_token = self._expect(TokenType.VAR, "an array name")
        self._expect(TokenType.LBRACKET, "'['")
        size_token = self._expect(TokenType.INTLIT, "a whole-number array size")
        self._expect(TokenType.RBRACKET, "']'")
        self._expect(TokenType.SEMI, "';'")
        return ArrayDecl(type_token, name_token, size_token)

    def _array_assign(self) -> ArrayAssign:
        """ArrayAssign -> 'var' '=' '{' ExprList '}' ';'"""
        name_token = self._expect(TokenType.VAR, "an array name")
        self._expect(TokenType.ASSIGN, "'='")
        self._expect(TokenType.LBRACE, "'{'")
        values = self._expr_list()
        self._expect(TokenType.RBRACE, "',' or '}'")
        self._expect(TokenType.SEMI, "';'")
        return ArrayAssign(name_token, values)

    def _array_access(self) -> ArrayAccess:
        """ArrayAccess -> 'var' '[' 'intlit' ']' '=' Expr ';'"""
        name_token = self._expect(TokenType.VAR, "an array name")
        self._expect(TokenType.LBRACKET, "'['")
        index_token = self._expect(TokenType.INTLIT, "a whole-number index")
        self._expect(TokenType.RBRACKET, "']'")
        self._expect(TokenType.ASSIGN, "'='")
        value_token = self._expr()
        self._expect(TokenType.SEMI, "';'")
        return ArrayAccess(name_token, index_token, value_token)

    def _type(self) -> Token:
        """Type -> 'int' | 'float' | 'string'"""
        token = self._peek()
        if token.type in TYPE_TOKENS:
            return self._advance()
        raise self._error("a type ('int', 'float', or 'string')", token)

    def _expr_list(self) -> list:
        """ExprList -> Expr | Expr ',' ExprList

        Same idea as StmtList: the recursion becomes a loop.
        """
        values = [self._expr()]
        while self._peek().type is TokenType.COMMA:
            self._advance()
            values.append(self._expr())
        return values

    def _expr(self) -> Token:
        """Expr -> 'intlit' | 'floatlit' | 'strlit'"""
        token = self._peek()
        if token.type in VALUE_TOKENS:
            return self._advance()
        raise self._error("a value (a number or a string)", token)

    # ----- helpers -------------------------------------------------------

    def _peek(self, offset: int = 0) -> Token:
        """Look at a token without consuming it. Never goes past EOF."""
        index = min(self.pos + offset, len(self.tokens) - 1)
        return self.tokens[index]

    def _advance(self) -> Token:
        """Consume the current token and return it. Stays on EOF once reached."""
        token = self.tokens[self.pos]
        if token.type is not TokenType.EOF:
            self.pos += 1
        return token

    def _expect(self, token_type: TokenType, description: str) -> Token:
        """Consume the current token if it has the given type; otherwise raise."""
        token = self._peek()
        if token.type is token_type:
            return self._advance()
        raise self._error(description, token)

    def _error(self, expected: str, found: Token) -> ParseError:
        """Build (not raise) a ParseError pointing at the token we found."""
        return ParseError(f"expected {expected} but found {describe(found)}",
                          found.line, found.col)
    