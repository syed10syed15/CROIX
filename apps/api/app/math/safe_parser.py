"""A small mathematics grammar. Never eval, sympify strings, or parse Python.

Supported: real symbols, rational numbers, + - * / ^, implicit multiplication,
parentheses, and a fixed list of elementary functions. Unsupported notation is
uncertain, not evidence of a mathematical error.
"""
from __future__ import annotations

import re
import sympy as sp

TOKEN = re.compile(r"\s*(\d+(?:\.\d*)?(?:[eE][+-]?\d+)?|\.\d+|[A-Za-z]+|\*\*|[()+\-*/^,])")
FUNCTIONS = {"sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "sqrt": sp.sqrt,
             "log": sp.log, "ln": sp.log, "exp": sp.exp, "abs": sp.Abs,
             "asin": sp.asin, "acos": sp.acos, "atan": sp.atan}


def symbols(variable="x"):
    if not re.fullmatch(r"[A-Za-z]|theta", variable):
        raise ValueError("Use a single-letter variable or theta")
    names = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ") | {"theta", variable}
    result = {n: sp.Symbol(n, real=True) for n in names}
    result.update(pi=sp.pi, e=sp.E, E=sp.E)
    return result


class Parser:
    def __init__(self, text, local, evaluate=True):
        if not isinstance(text, str) or len(text) > 1000:
            raise ValueError("Expression exceeds 1000 characters")
        text = text.strip()
        self.tokens = []
        pos = 0
        while pos < len(text):
            match = TOKEN.match(text, pos)
            if not match:
                raise ValueError("Unsupported mathematical notation")
            self.tokens.append(match.group(1))
            pos = match.end()
        if len(self.tokens) > 128 or not self.tokens:
            raise ValueError("Expression must contain 1 to 128 tokens")
        self.index, self.local, self.evaluate = 0, local, evaluate

    def peek(self):
        return self.tokens[self.index] if self.index < len(self.tokens) else ""

    def take(self):
        token = self.peek()
        if not token:
            raise ValueError("Incomplete expression")
        self.index += 1
        return token

    def expression(self, minimum=0, depth=0):
        if depth > 20:
            raise ValueError("Expression nesting limit exceeded")
        token = self.take()
        if token in ("+", "-"):
            left = self.expression(25, depth+1)
            if token == "-": left = sp.Mul(-1, left, evaluate=self.evaluate)
        elif token == "(":
            left = self.expression(0, depth+1)
            if self.take() != ")": raise ValueError("Unbalanced parentheses")
        elif re.fullmatch(r"\d.*|\.\d+", token):
            if len(token) > 32:
                raise ValueError("Numeric literal too long")
            if re.search(r"[eE]", token) and abs(int(re.split(r"[eE]", token)[1])) > 100:
                raise ValueError("Numeric exponent limit exceeded")
            left = sp.Rational(token)
        elif token in FUNCTIONS:
            if self.take() != "(": raise ValueError("Function requires parentheses")
            argument = self.expression(0, depth+1)
            if self.take() != ")": raise ValueError("Function requires one argument")
            left = FUNCTIONS[token](argument, evaluate=self.evaluate)
        elif token in self.local:
            left = self.local[token]
        elif token.isalpha() and 1 < len(token) <= 4 and all(c in self.local for c in token):
            # School notation such as 2ab. Longer unknown words are rejected.
            left = sp.Mul(*(self.local[c] for c in token), evaluate=self.evaluate)
        else:
            raise ValueError("Unknown symbol or operation")
        while self.peek() and self.peek() not in (")", ","):
            op = self.peek()
            implicit = op == "(" or op[0].isalnum() or op.startswith(".")
            binding = 20 if implicit else {"+": 10, "-": 10, "*": 20, "/": 20, "^": 30, "**": 30}.get(op)
            if binding is None: raise ValueError("Unsupported operator")
            if binding < minimum: break
            if implicit: op = "*"
            else: self.take()
            right = self.expression(binding if op in ("^", "**") else binding+1, depth+1)
            if op == "+": left = sp.Add(left, right, evaluate=self.evaluate)
            elif op == "-": left = sp.Add(left, sp.Mul(-1, right, evaluate=self.evaluate), evaluate=self.evaluate)
            elif op == "*": left = sp.Mul(left, right, evaluate=self.evaluate)
            elif op == "/": left = sp.Mul(left, sp.Pow(right, -1, evaluate=self.evaluate), evaluate=self.evaluate)
            else:
                if right.is_number and (not right.is_real or abs(right) > 20):
                    raise ValueError("Power exponent limit is 20")
                left = sp.Pow(left, right, evaluate=self.evaluate)
        return left


def parse_math(text, local_dict=None, *, evaluate=True):
    parser = Parser(text, local_dict or symbols(), evaluate=evaluate)
    value = parser.expression()
    if parser.peek(): raise ValueError("Unexpected trailing notation")
    if value.has(sp.zoo, sp.oo, -sp.oo, sp.nan) or value.is_real is False:
        raise ValueError("Expression is undefined or outside the real domain")
    return value
