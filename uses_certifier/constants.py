# uses-cert: stamp-file GOLD 0141-F512-7611-DC70
"""Named values of the certifier, grouped by topic.

This module defines no function: it is a constants file, the only kind
of source where uses-rules CC-014 allows numeric literals.
"""

# Scoring: points an element starts from before penalties.
FULL_SCORE = 100
# Migration coverage is reported as a percentage.
PERCENT = 100.0

# Duplicate detection: shorter functions never count as copies.
MIN_DUPLICATE_LINES = 6

# Certificate and stamp codes.
CERTIFICATE_FORMAT = 3
CODE_GROUPS = 4
CODE_GROUP_SIZE = 4

# Reports.
BADGE_WIDTH = 8
DIGEST_PREFIX = 12

# C++ syntax node types of the tree-sitter grammar, used by the nesting
# metric: functions, control statements and the blocks they contain.
CPP_FUNCTION_NODE = "function_definition"
CPP_IF_NODE = "if_statement"
CPP_ELSE_NODE = "else_clause"
CPP_SWITCH_NODE = "switch_statement"
CPP_TRY_NODE = "try_statement"
CPP_CATCH_NODE = "catch_clause"
CPP_LOOP_NODES = frozenset({
    "for_statement",
    "for_range_loop",
    "while_statement",
    "do_statement",
})
CPP_BLOCK_NODES = frozenset({
    "compound_statement",
    "case_statement",
    "default_statement",
    "labeled_statement",
})

# C++ attribute macros of ESP-IDF: blanked before parsing, same length.
ATTRIBUTE_MACROS = (
    "IRAM_ATTR",
    "DRAM_ATTR",
    "RTC_DATA_ATTR",
    "RTC_NOINIT_ATTR",
    "EXT_RAM_BSS_ATTR",
    "NOINLINE_ATTR",
    "FORCE_INLINE_ATTR",
)
