# uses-cert: stamp-file GOLD 2699-C387-0F1A-9AF8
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
