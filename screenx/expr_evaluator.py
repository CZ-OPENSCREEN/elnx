# provides safe expression evaluator which can be used with user input

# Provides safe simple expression evalutator
# Same thing is implemented in JS in screenx/vue/screenx/exprEvaluator.js
# make sure to change both implementations when changing this file

# interntional differences: Python supports named arguments

import re
import numpy as np
from typing import Callable
import logging
logger = logging.getLogger('expr_evaluator')

def tokenize(expr: str) -> list[str]:
    """Tokenize an expression:
    * multi-whitespace
    * enumerated multi-char operators (**)
    * single-char tokens
    * floating-point number
    """
    pattern = r'(\s+|[*][*]|\W|\d+(?:[.]\d+)?(?:e-?\d+)?)'
    tokens = re.split(pattern, expr)
    return [t for t in tokens if t.strip() != '']

class Scanner:
    def __init__(self, tokens: list[str]):
        self.tokens = tokens
        self.i = 0

    def peek(self, *, ahead: int = 0) -> str | None:
        if self.i + ahead < len(self.tokens):
            return self.tokens[self.i + ahead]
        return None

    def is_end(self) -> bool:
        return self.i >= len(self.tokens)

    def consume(self) -> str:
        self.i += 1
        return self.tokens[self.i - 1]

    def matches(self, pattern: str | re.Pattern | Callable[[str], bool]) -> bool:
        if self.i >= len(self.tokens):
            return False

        token = self.tokens[self.i]

        if isinstance(pattern, str):
            return token == pattern
        elif isinstance(pattern, re.Pattern):
            match = pattern.match(token)
            return match is not None and match.group() == token
        else:
            return bool(pattern(token))

    def match(self, pattern: str | re.Pattern | Callable[[str], bool]) -> bool:
        if self.matches(pattern):
            self.i += 1
            return True
        return False

    def assert_match(self, pattern: str | re.Pattern | Callable[[str], bool], message: str | None = None):
        if not self.matches(pattern):
            if message is None:
                message = f"expected {pattern}"
            token = self.tokens[self.i] if self.i < len(self.tokens) else "end of expression"
            raise ValueError(f'Error at token {self.i} "{token}": {message}')
        self.i += 1

_VarDict = dict[str, float | int | np.ndarray | list[float]]
_FunDict = dict[str, Callable[..., np.ndarray]]

class Parser:
    def __init__(self, sc: Scanner, vars: _VarDict, functions: _FunDict) -> None:
        self.sc = sc
        self.vars = vars
        self.functions = functions

    def run_top_level(self) -> np.ndarray:
        return self.run_binary_add()

    def run_binary_add(self) -> np.ndarray:
        res = self.run_binary_mul()
        pattern = re.compile(r'[+-]')
        while self.sc.matches(pattern):
            op = self.sc.consume()
            res2 = self.run_binary_mul()
            if op == '+':
                res = res + res2  # noqa: PLR6104 because numpy broadcasting
            elif op == '-':
                res = res - res2  # noqa: PLR6104 because numpy broadcasting
            else:
                raise RuntimeError(f"?? {op}")
        return res

    def run_binary_mul(self) -> np.ndarray:
        res = self.run_unary()
        pattern = re.compile(r'[/*]')
        while self.sc.matches(pattern):
            op = self.sc.consume()
            res2 = self.run_unary()
            if op == '*':
                res = res * res2  # noqa: PLR6104 because numpy broadcasting
            elif op == '/':
                res = res / res2  # noqa: PLR6104 because numpy broadcasting
            else:
                raise RuntimeError(f"?? {op}")
        return res

    def run_unary(self) -> np.ndarray:
        if self.sc.match('+'):
            return self.run_unary()
        if self.sc.match('-'):
            return -self.run_unary()
        return self.run_binary_pow()

    def run_binary_pow(self) -> np.ndarray:
        res = self.run_atomic()
        if self.sc.match('**') or self.sc.match('^'):
            res2 = self.run_binary_pow()
            return res ** res2
        return res

    def run_atomic(self) -> np.ndarray:
        if self.sc.match('('):
            res = self.run_top_level()
            self.sc.assert_match(')')
            return res

        digit_pattern = re.compile(r'\d.*')
        if self.sc.matches(digit_pattern):
            token = self.sc.consume()
            return np.array(float(token))

        word_pattern = re.compile(r'\w+')
        if self.sc.matches(word_pattern):
            name = self.sc.consume()
            if self.sc.match('('):
                # function call
                if name not in self.functions:
                    raise NameError(f'Function "{name}" does not exist (available functions: {", ".join(self.functions.keys())})')

                args = []
                kwargs = {}
                while not self.sc.match(')'):
                    if len(args) > 0 or len(kwargs) > 0:
                        self.sc.assert_match(',')

                    if self.sc.peek(ahead=1) == '=' and self.sc.matches(word_pattern):
                        arg_name = self.sc.consume()
                        self.sc.consume()
                        if arg_name in kwargs:
                            raise ValueError(f"Argument '{arg_name}' specified multiple times")
                        if arg_name.startswith("_") or arg_name.endswith("_"):
                            raise ValueError(f"Argument '{arg_name}' name is invalid")
                        kwargs[arg_name] = self.run_top_level()
                    else:
                        if len(kwargs) > 0:
                            raise ValueError(f"Positional argument after keyword arguments '{"', '".join(kwargs.keys())}'")
                        args.append(self.run_top_level())
                return self.functions[name](*args, **kwargs)
            else:
                if name in self.vars:
                    return np.array(self.vars[name])
                raise NameError(f'Variable "{name}" does not exist (available variables: {", ".join(self.vars.keys())})')

        self.sc.assert_match(lambda _: False, "Expected atomic expression (number, variable, ...)")
        raise AssertionError

def _round_number(n: np.ndarray, /, digits=0):
    return np.round(n * 10 ** digits) * 0.1 ** digits

# ruff: ignore[PLW0108]  - parameter count is important
default_functions: _FunDict = {
    'dbg': lambda *args, **kwargs: (logger.info("DEBUG eval-expr:", *args, kwargs), args[0] if args else np.array(np.nan))[1],
    'abs': lambda a, /: np.abs(a),
    'roundNumber': _round_number,
    'round': lambda a, /: np.round(a),
    'ceil': lambda a, /: np.ceil(a),
    'floor': lambda a, /: np.floor(a),
    'trunc': lambda a, /: np.trunc(a),
    'clamp': lambda val, /, min, max: np.clip(val, min, max),
    'min': lambda *xs: np.min(xs, axis=0),
    'max': lambda *xs: np.max(xs, axis=0),
    'sqrt': lambda a, /: np.sqrt(a),
    'log': lambda a, /: np.log(a),
    'log2': lambda a, /: np.log2(a),
    'log10': lambda a, /: np.log10(a),
    'exp': lambda a, /: np.exp(a),
    'sign': lambda a, /: np.sign(a),
}

def run(expr: str, variables: _VarDict | None = None, functions: _FunDict | None = None) -> np.ndarray:
    if variables is None:
        variables = {}
    if functions is None:
        functions = default_functions

    tokens = tokenize(expr)
    # print("tokens", tokens)
    sc = Scanner(tokens)
    p = Parser(sc, variables, functions)
    res = p.run_top_level()
    if not sc.is_end():
        sc.assert_match(lambda _: False, "expected end of expression")
    return res

__all__ = ['default_functions', 'run']
