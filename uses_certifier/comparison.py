# uses-cert: stamp-file GOLD 34C5-7F9C-AE83-F48E
"""Comparison of a measured value with the threshold of a rule."""
import operator

OPERATORS = {
    "<=": operator.le, "<": operator.lt, ">=": operator.ge,
    ">": operator.gt, "==": operator.eq, "!=": operator.ne,
}


# uses-cert: stamp GOLD 6F69-FE07-95A5-ADF8
def passes(symbol, value, threshold):
    """True when the value meets the threshold under the operator."""
    return OPERATORS[symbol](value, threshold)
