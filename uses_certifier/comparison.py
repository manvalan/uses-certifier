# uses-cert: stamp-file GOLD 6228-EB31-DCC6-10DE
"""Comparison of a measured value with the threshold of a rule."""
import operator

OPERATORS = {
    "<=": operator.le, "<": operator.lt, ">=": operator.ge,
    ">": operator.gt, "==": operator.eq, "!=": operator.ne,
}


# uses-cert: stamp GOLD BC7F-CA77-9039-DA6C
def passes(symbol, value, threshold):
    """True when the value meets the threshold under the operator."""
    return OPERATORS[symbol](value, threshold)
