"""Recursive-descent parser for the array language.

Grammar G (model/grammar.bnf), one method per nonterminal:

    Program     -> StmtList                                     parse()
    StmtList    -> Stmt | Stmt StmtList                         parse()
    Stmt        -> ArrayDecl | ArrayAssign | ArrayAccess        _statement()
    ArrayDecl   -> Type 'var' Subscripts ';'                    _array_decl()
    ArrayAssign -> 'var' '=' Init ';'                           _array_assign()
    ArrayAccess -> 'var' Subscripts '=' Value ';'               _array_access()
    Subscripts  -> '[' 'intlit' ']' | '[' 'intlit' ']' Subscripts   _subscripts()
    Init        -> '{' ElemList '}'                             _init()
    ElemList    -> Elem | Elem ',' ElemList                     _elem_list()
    Elem        -> Value | Init                                 _elem()
    Type        -> 'int' | 'float' | 'string'                   _type()
    Value       -> 'intlit' | 'floatlit' | 'strlit'             _value()

The parser makes the same choices as the LL(1) table of the left-factored
grammar G' (model/grammar_ll1.bnf): right recursion (StmtList, Subscripts,
ElemList) becomes a loop, and Stmt looks at the token after a 'var'.
Init and Elem call each other, so nesting depth is tracked by the Python
call stack, which plays the role of a PDA's stack.
"""

from ast_nodes import ArrayAccess, ArrayAssign, ArrayDecl, InitList, Statement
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
        """ArrayDecl -> Type 'var' Subscripts ';'"""
        type_token = self._type()
        name_token = self._expect(TokenType.VAR, "an array name")
        size_tokens = self._subscripts("a whole-number array size")
        self._expect(TokenType.SEMI, "';'")
        return ArrayDecl(type_token, name_token, size_tokens)

    def _array_assign(self) -> ArrayAssign:
        """ArrayAssign -> 'var' '=' Init ';'"""
        name_token = self._expect(TokenType.VAR, "an array name")
        self._expect(TokenType.ASSIGN, "'='")
        init = self._init()
        self._expect(TokenType.SEMI, "';'")
        return ArrayAssign(name_token, init)

    def _array_access(self) -> ArrayAccess:
        """ArrayAccess -> 'var' Subscripts '=' Value ';'"""
        name_token = self._expect(TokenType.VAR, "an array name")
        index_tokens = self._subscripts("a whole-number index")
        self._expect(TokenType.ASSIGN, "'='")
        value_token = self._value()
        self._expect(TokenType.SEMI, "';'")
        return ArrayAccess(name_token, index_tokens, value_token)

    def _subscripts(self, number_description: str) -> list:
        """Subscripts -> '[' 'intlit' ']' | '[' 'intlit' ']' Subscripts

        The recursion becomes a loop: one [n] group, then more while the
        next token is '['. Returns the INTLIT tokens.
        """
        numbers = []
        while True:
            self._expect(TokenType.LBRACKET, "'['")
            numbers.append(self._expect(TokenType.INTLIT, number_description))
            self._expect(TokenType.RBRACKET, "']'")
            if self._peek().type is not TokenType.LBRACKET:
                return numbers

    def _init(self) -> InitList:
        """Init -> '{' ElemList '}'"""
        brace_token = self._expect(TokenType.LBRACE, "'{'")
        items = self._elem_list()
        self._expect(TokenType.RBRACE, "',' or '}'")
        return InitList(brace_token, items)

    def _elem_list(self) -> list:
        """ElemList -> Elem | Elem ',' ElemList

        Same idea as StmtList: the recursion becomes a loop.
        """
        items = [self._elem()]
        while self._peek().type is TokenType.COMMA:
            self._advance()
            items.append(self._elem())
        return items

    def _elem(self):
        """Elem -> Value | Init   ('{' starts a nested list)"""
        if self._peek().type is TokenType.LBRACE:
            return self._init()
        if self._peek().type in VALUE_TOKENS:
            return self._value()
        raise self._error("a value or '{'", self._peek())

    def _type(self) -> Token:
        """Type -> 'int' | 'float' | 'string'"""
        token = self._peek()
        if token.type in TYPE_TOKENS:
            return self._advance()
        raise self._error("a type ('int', 'float', or 'string')", token)

    def _value(self) -> Token:
        """Value -> 'intlit' | 'floatlit' | 'strlit'"""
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
    