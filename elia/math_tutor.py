"""Small, deterministic math tutor for arithmetic, fractions, ratios, and linear equations.

This module parses a deliberately limited grammar. It never evaluates Python
source and does not call a model or network service.
"""

import re
from fractions import Fraction


MAX_INPUT_LENGTH = 256
MAX_TOKEN_COUNT = 128
MAX_INTEGER_BITS = 4096
MAX_PAREN_DEPTH = 32
TOKEN_RE = re.compile(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)%?|[xX]|[()+*/=-]")
WORD_NUMBER = r"[+-]?(?:[0-9]+(?:/[0-9]+)?|(?:[0-9]*\.[0-9]+))"
_FRACTION_OF_RE = re.compile(
    r"\s*(?:what\s+is\s+)?(?P<fraction>" + WORD_NUMBER + r"%?)\s+of\s+(?P<quantity>" + WORD_NUMBER + r")\s*\??\s*",
    re.IGNORECASE,
)
_RATIO_SHARE_RE = re.compile(
    r"\s*(?:split|divide|share)\s+(?P<total>" + WORD_NUMBER + r")\s+"
    r"(?:in|into)\s+(?:the\s+)?ratio\s+(?P<first>" + WORD_NUMBER + r")\s*:\s*"
    r"(?P<second>" + WORD_NUMBER + r")\s*\??\s*",
    re.IGNORECASE,
)
_PROPORTION_RE = re.compile(
    r"\s*(?:(?:find|solve)\s+(?:for\s+)?x\s*:\s*)?"
    r"(?P<a>x|" + WORD_NUMBER + r")\s*:\s*(?P<b>x|" + WORD_NUMBER + r")\s*=\s*"
    r"(?P<c>x|" + WORD_NUMBER + r")\s*:\s*(?P<d>x|" + WORD_NUMBER + r")\s*\??\s*",
    re.IGNORECASE,
)


class MathTutorError(Exception):
    """An unsupported or invalid math problem."""


class Linear:
    """An exact linear expression represented as coefficient*x + constant."""

    __slots__ = ("coefficient", "constant")

    def __init__(self, coefficient=Fraction(0), constant=Fraction(0)):
        self.coefficient = _bounded(coefficient)
        self.constant = _bounded(constant)

    def __eq__(self, other):
        if not isinstance(other, Linear):
            return NotImplemented
        return self.coefficient == other.coefficient and self.constant == other.constant

    def __add__(self, other):
        return Linear(self.coefficient + other.coefficient, self.constant + other.constant)

    def __sub__(self, other):
        return Linear(self.coefficient - other.coefficient, self.constant - other.constant)

    def __neg__(self):
        return Linear(-self.coefficient, -self.constant)

    def __mul__(self, other):
        if self.coefficient and other.coefficient:
            raise MathTutorError("This tutor supports linear equations only; multiplying two variable terms is unsupported.")
        coefficient = self.coefficient * other.constant + other.coefficient * self.constant
        constant = self.constant * other.constant
        return Linear(coefficient, constant)

    def __truediv__(self, other):
        if other.coefficient:
            raise MathTutorError("Dividing by an expression containing x is unsupported.")
        if not other.constant:
            raise MathTutorError("Division by zero is undefined.")
        return Linear(self.coefficient / other.constant, self.constant / other.constant)


def _bounded(value):
    value = Fraction(value)
    if (abs(value.numerator).bit_length() > MAX_INTEGER_BITS
            or value.denominator.bit_length() > MAX_INTEGER_BITS):
        raise MathTutorError("The exact numbers became too large for this tutor's safety limit.")
    return value


def _tokenize(text):
    if not isinstance(text, str) or not text.strip():
        raise MathTutorError("Enter an arithmetic expression or a linear equation using x.")
    try:
        text.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise MathTutorError("Math input must be valid UTF-8 text.") from exc
    if len(text) > MAX_INPUT_LENGTH:
        raise MathTutorError("A math problem cannot exceed {} characters.".format(MAX_INPUT_LENGTH))
    tokens = []
    position = 0
    while position < len(text):
        if text[position].isspace():
            position += 1
            continue
        match = TOKEN_RE.match(text, position)
        if not match:
            raise MathTutorError("Unsupported character at position {}.".format(position + 1))
        tokens.append(match.group(0))
        position = match.end()
        if len(tokens) > MAX_TOKEN_COUNT:
            raise MathTutorError("A math problem cannot contain more than {} tokens.".format(MAX_TOKEN_COUNT))
    return tokens


class _Parser:
    def __init__(self, tokens, x_value=None):
        self.tokens = tokens
        self.x_value = x_value
        self.position = 0
        self.depth = 0
        self.steps = []

    def _peek(self):
        return self.tokens[self.position] if self.position < len(self.tokens) else None

    def _take(self):
        token = self._peek()
        if token is not None:
            self.position += 1
        return token

    def parse(self):
        value = self._sum()
        if self._peek() is not None:
            raise MathTutorError("Unexpected token {!r}. Check the operators and parentheses.".format(self._peek()))
        return value

    def _sum(self):
        value = self._product()
        while self._peek() in ("+", "-"):
            operator = self._take()
            right = self._product()
            previous = value
            value = value + right if operator == "+" else value - right
            previous_text = _format_linear(previous)
            right_text = _format_step_operand(right, grouped=True)
            result_text = _format_linear(value)
            if value != previous and "{} {} {}".format(
                    previous_text, operator, right_text) != result_text:
                self.steps.append("Apply {}: {} {} {} = {}".format(
                    operator, previous_text, operator, right_text, result_text))
        return value

    def _product(self):
        value = self._unary()
        just_divided = False
        while True:
            operator = self._peek()
            if operator in ("*", "/"):
                self._take()
                right = self._unary()
                previous = value
                value = value * right if operator == "*" else value / right
                if value != previous:
                    self.steps.append("Apply {}: {} {} {} = {}".format(
                        operator, _format_step_operand(previous, grouped=True), operator,
                        _format_step_operand(right, grouped=True), _format_linear(value)))
                just_divided = operator == "/"
            elif _starts_primary(operator):
                # Accept conventional 3x and 2(x+1), but avoid accidental x2/x^2
                # and ambiguous 1/2x. Use explicit * when multiplying after division.
                if just_divided:
                    raise MathTutorError(
                        "Ambiguous division before implicit multiplication. Use an explicit * when multiplying, such as 1/2*x; division by an expression containing x is unsupported.")
                if operator not in ("x", "X", "("):
                    raise MathTutorError(
                        "Implicit multiplication is supported only before x or '('. Put an operator before this value.")
                previous = value
                right = self._unary()
                value = value * right
                if value != previous:
                    self.steps.append("Multiply adjacent terms: {} × {} = {}".format(
                        _format_step_operand(previous, grouped=True),
                        _format_step_operand(right, grouped=True), _format_linear(value)))
                just_divided = False
            else:
                return value

    def _unary(self):
        if self._peek() in ("+", "-"):
            operator = self._take()
            value = self._unary()
            return value if operator == "+" else -value
        return self._primary()

    def _primary(self):
        token = self._take()
        if token is None:
            raise MathTutorError("The expression ends before a value.")
        if token == "(":
            self.depth += 1
            if self.depth > MAX_PAREN_DEPTH:
                raise MathTutorError("Parentheses may be nested no more than {} levels.".format(MAX_PAREN_DEPTH))
            value = self._sum()
            if self._take() != ")":
                raise MathTutorError("A closing parenthesis is missing.")
            self.depth -= 1
            return value
        if token in ("x", "X"):
            if self.x_value is not None:
                return Linear(Fraction(0), self.x_value)
            return Linear(Fraction(1), Fraction(0))
        if token in ("+", "-", "*", "/", ")"):
            raise MathTutorError("Expected a number, x, or parenthesized expression.")
        percent = token.endswith("%")
        number = token[:-1] if percent else token
        try:
            value = Fraction(number)
        except (ValueError, ZeroDivisionError) as exc:
            raise MathTutorError("Invalid number {!r}.".format(token)) from exc
        if percent:
            value /= 100
            self.steps.append("Convert {} to {}".format(token, _format_number(value)))
        elif "." in token:
            self.steps.append("Read decimal {} exactly as {}".format(token, _format_number(value)))
        return Linear(Fraction(0), _bounded(value))


def _starts_primary(token):
    if token is None:
        return False
    return token in ("(", "x", "X") or token[0] in "0123456789."


def _is_numeric_token(token):
    return bool(token) and token[0] in "0123456789."


def _format_number(value):
    value = Fraction(value)
    if value.denominator == 1:
        return str(value.numerator)
    return "{}/{}".format(value.numerator, value.denominator)


def _word_number(text):
    percent = text.endswith("%")
    if percent:
        text = text[:-1]
    try:
        value = Fraction(text)
    except ZeroDivisionError as exc:
        raise MathTutorError("Division by zero is undefined.") from exc
    except ValueError as exc:
        raise MathTutorError("Invalid number {!r}.".format(text)) from exc
    if percent:
        value /= 100
    return _bounded(value)


def _fraction_of(text, match):
    original_fraction = match.group("fraction")
    fraction = _word_number(original_fraction)
    quantity = _word_number(match.group("quantity"))
    if fraction < 0 or quantity < 0:
        raise MathTutorError("A fraction-of-quantity word problem needs a non-negative fraction and quantity.")
    numerator, denominator = fraction.numerator, fraction.denominator
    result = _bounded(fraction * quantity)
    steps = ["Problem: {}".format(text.strip())]
    if original_fraction.endswith("%"):
        steps.append("Convert {} to {}.".format(original_fraction, _format_number(fraction)))
    elif "/" in original_fraction:
        raw_numerator, raw_denominator = original_fraction.split("/", 1)
        if int(raw_numerator) != numerator or int(raw_denominator) != denominator:
            steps.append("Simplify {} to {}.".format(original_fraction, _format_number(fraction)))
    elif "." in original_fraction:
        steps.append("Rewrite {} as {}.".format(original_fraction, _format_number(fraction)))
    part_word = "part" if denominator == 1 else "parts"
    steps.append("Divide {} into {} equal {}: {} / {} = {}.".format(
        _format_number(quantity), denominator, part_word, _format_number(quantity),
        denominator, _format_number(_bounded(quantity / denominator))))
    part = _bounded(quantity / denominator)
    numerator_word = "part" if abs(numerator) == 1 else "parts"
    steps.append("Take {} {}: {} × {} = {}.".format(
        numerator, numerator_word, numerator, _format_number(part), _format_number(result)))
    steps.append("Answer: {}".format(_format_number(result)))
    return "\n".join(steps)


def _ratio_share(text, match):
    total = _word_number(match.group("total"))
    first = _word_number(match.group("first"))
    second = _word_number(match.group("second"))
    if total < 0:
        raise MathTutorError("A ratio split needs a non-negative total.")
    if first <= 0 or second <= 0:
        raise MathTutorError("Both ratio parts must be greater than zero.")
    total_parts = _bounded(first + second)
    one_part = _bounded(total / total_parts)
    first_share = _bounded(one_part * first)
    second_share = _bounded(one_part * second)
    verified_total = _bounded(first_share + second_share)
    if verified_total != total:
        raise MathTutorError("The ratio-share check failed; no answer was returned.")
    return "\n".join((
        "Problem: {}".format(text.strip()),
        "Add the ratio parts: {} + {} = {}.".format(
            _format_number(first), _format_number(second), _format_number(total_parts)),
        "Find the value of one part: {} / {} = {}.".format(
            _format_number(total), _format_number(total_parts), _format_number(one_part)),
        "First share: {} × {} = {}.".format(
            _format_number(first), _format_number(one_part), _format_number(first_share)),
        "Second share: {} × {} = {}.".format(
            _format_number(second), _format_number(one_part), _format_number(second_share)),
        "Check: {} + {} = {}.".format(
            _format_number(first_share), _format_number(second_share), _format_number(verified_total)),
        "Answer: {} and {}.".format(_format_number(first_share), _format_number(second_share)),
    ))


def _proportion(text, match):
    names = ("a", "b", "c", "d")
    values = [None if match.group(name).lower() == "x" else _word_number(match.group(name))
              for name in names]
    missing = [index for index, value in enumerate(values) if value is None]
    if len(missing) != 1:
        raise MathTutorError("A proportion must contain exactly one x.")
    if any(value is not None and value <= 0 for value in values):
        raise MathTutorError("Known ratio values must be greater than zero.")
    index = missing[0]
    a, b, c, d = values
    if index == 0:
        answer = _bounded(b * c / d)
        substitution = "x × {} = {} × {}".format(
            _format_number(d), _format_number(b), _format_number(c))
        solve_formula = "({} × {}) / {}".format(
            _format_number(b), _format_number(c), _format_number(d))
    elif index == 1:
        answer = _bounded(a * d / c)
        substitution = "{} × {} = x × {}".format(
            _format_number(a), _format_number(d), _format_number(c))
        solve_formula = "({} × {}) / {}".format(
            _format_number(a), _format_number(d), _format_number(c))
    elif index == 2:
        answer = _bounded(a * d / b)
        substitution = "{} × {} = {} × x".format(
            _format_number(a), _format_number(d), _format_number(b))
        solve_formula = "({} × {}) / {}".format(
            _format_number(a), _format_number(d), _format_number(b))
    else:
        answer = _bounded(b * c / a)
        substitution = "{} × x = {} × {}".format(
            _format_number(a), _format_number(b), _format_number(c))
        solve_formula = "({} × {}) / {}".format(
            _format_number(b), _format_number(c), _format_number(a))
    values[index] = answer
    a, b, c, d = values
    left_ratio = _bounded(a / b)
    right_ratio = _bounded(c / d)
    if left_ratio != right_ratio:
        raise MathTutorError("The proportion check failed; no answer was returned.")
    return "\n".join((
        "Problem: {}".format(text.strip()),
        "Use the cross-product rule: a × d = b × c.",
        "Substitute: {}.".format(substitution),
        "Solve for x: x = {} = {}.".format(solve_formula, _format_number(answer)),
        "Check the ratios: {} / {} = {} / {} ({} = {}).".format(
            _format_number(a), _format_number(b), _format_number(c), _format_number(d),
            _format_number(left_ratio), _format_number(right_ratio)),
    ))


def _solve_word_problem(text):
    match = _FRACTION_OF_RE.fullmatch(text)
    if match:
        return _fraction_of(text, match)
    match = _RATIO_SHARE_RE.fullmatch(text)
    if match:
        return _ratio_share(text, match)
    match = _PROPORTION_RE.fullmatch(text)
    if match:
        return _proportion(text, match)
    return None


def _has_multiple_terms(value):
    return bool(value.coefficient and value.constant)


def _format_step_operand(value, grouped=False):
    text = _format_linear(value)
    leading_negative = value.coefficient < 0 and not value.constant
    negative_constant = value.coefficient == 0 and value.constant < 0
    if grouped and (_has_multiple_terms(value) or leading_negative or negative_constant):
        return "({})".format(text)
    return text


def _format_subtraction(left, right):
    left_text = _format_number(left)
    right_text = _format_number(right)
    if right < 0:
        right_text = "({})".format(right_text)
    return "{} - {}".format(left_text, right_text)


def _format_linear(value):
    pieces = []
    coefficient = value.coefficient
    if coefficient:
        magnitude = abs(coefficient)
        if magnitude == 1:
            term = "x"
        elif magnitude.denominator != 1:
            term = "({})x".format(_format_number(magnitude))
        else:
            term = "{}x".format(_format_number(magnitude))
        pieces.append(("-" if coefficient < 0 else "+", term))
    constant = value.constant
    if constant:
        pieces.append(("-" if constant < 0 else "+", _format_number(abs(constant))))
    if not pieces:
        return "0"
    sign, term = pieces[0]
    result = ("-" if sign == "-" else "") + term
    for sign, term in pieces[1:]:
        result += " {} {}".format(sign, term)
    return result


def solve(text):
    """Return a transparent solution for supported exact math input forms."""
    if not isinstance(text, str) or not text.strip():
        raise MathTutorError("Enter an arithmetic expression, linear equation, or supported fraction/ratio problem.")
    try:
        text.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise MathTutorError("Math input must be valid UTF-8 text.") from exc
    if len(text) > MAX_INPUT_LENGTH:
        raise MathTutorError("A math problem cannot exceed {} characters.".format(MAX_INPUT_LENGTH))
    word_solution = _solve_word_problem(text)
    if word_solution is not None:
        return word_solution
    tokens = _tokenize(text)
    equal_positions = [index for index, token in enumerate(tokens) if token == "="]
    if not equal_positions:
        parser = _Parser(tokens)
        result = parser.parse()
        if result.coefficient:
            raise MathTutorError("Use one '=' sign to enter a linear equation, such as 2x + 3 = 11.")
        lines = ["Problem: {}".format(text.strip())]
        lines.extend(parser.steps)
        lines.append("Exact answer: {}".format(_format_number(result.constant)))
        return "\n".join(lines)
    if len(equal_positions) != 1:
        raise MathTutorError("A linear equation must contain exactly one '=' sign.")
    split_at = equal_positions[0]
    if split_at == 0 or split_at == len(tokens) - 1:
        raise MathTutorError("Put an expression on both sides of '='.")
    left_tokens = tokens[:split_at]
    right_tokens = tokens[split_at + 1:]
    left_parser = _Parser(left_tokens)
    right_parser = _Parser(right_tokens)
    left = left_parser.parse()
    right = right_parser.parse()
    lhs = left.coefficient - right.coefficient
    rhs = right.constant - left.constant
    steps = ["Problem: {}".format(text.strip())]
    steps.extend("Simplify left: {}".format(step) for step in left_parser.steps)
    steps.extend("Simplify right: {}".format(step) for step in right_parser.steps)
    steps.append("Simplify each side: {} = {}".format(_format_linear(left), _format_linear(right)))
    has_variable = "x" in tokens or "X" in tokens
    if not has_variable:
        steps.append("Check constants: {} = {}".format(
            _format_number(left.constant), _format_number(right.constant)))
        steps.append("True statement." if left.constant == right.constant else "False statement.")
        return "\n".join(steps)
    if not lhs:
        if not rhs:
            steps.append("Every value of x satisfies this identity.")
            return "\n".join(steps)
        steps.append("No value of x satisfies this contradiction.")
        return "\n".join(steps)
    if right.coefficient:
        steps.append("Move variable terms left: {} = {}".format(
            _format_linear(Linear(lhs, left.constant)), _format_number(right.constant)))
    variable_term = _format_linear(Linear(lhs, 0))
    if left.constant:
        steps.append("Move constants right: {} = {}".format(
            variable_term, _format_subtraction(right.constant, left.constant)))
    steps.append("Simplify: {} = {}".format(variable_term, _format_number(rhs)))
    answer = _bounded(rhs / lhs)
    steps.append("Divide both sides by {}: x = {}".format(_format_number(lhs), _format_number(answer)))
    substituted_left = _Parser(left_tokens, x_value=answer).parse().constant
    substituted_right = _Parser(right_tokens, x_value=answer).parse().constant
    steps.append("Check at x = {}: left {} = right {}".format(
        _format_number(answer), _format_number(substituted_left), _format_number(substituted_right)))
    checked_left = substituted_left
    checked_right = substituted_right
    if checked_left != checked_right:
        raise MathTutorError("The substitution check failed; no answer was returned.")
    steps.append("Check passed.")
    return "\n".join(steps)
