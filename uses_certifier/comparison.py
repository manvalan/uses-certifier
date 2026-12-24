# uses-cert: stamp-file GOLD D1C0-E0BF-65C9-CB5B
"""Comparison of a measured value with the threshold of a rule."""
import operator

OPERATORS = {
    "<=": operator.le, "<": operator.lt, ">=": operator.ge,
    ">": operator.gt, "==": operator.eq, "!=": operator.ne,
}


# uses-cert: stamp GOLD FCF4-CBE8-AA96-09DB
def passes(symbol, value, threshold):
    """True when the value meets the threshold under the operator."""
    return OPERATORS[symbol](value, threshold)
