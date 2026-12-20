# uses-cert: stamp-file GOLD C799-3577-8276-0655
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
# Returns, lambdas and parameters: the nodes of the return and bool
# parameter metrics.
CPP_RETURN_NODE = "return_statement"
CPP_LAMBDA_NODE = "lambda_expression"
# Nodes whose contents belong to another function: not searched for returns.
CPP_OPAQUE_NODES = frozenset({CPP_LAMBDA_NODE, CPP_FUNCTION_NODE})
CPP_FUNCTION_DECLARATOR = "function_declarator"
CPP_PARAMETER_NODES = frozenset({
    "parameter_declaration",
    "optional_parameter_declaration",
})
# Declarators that keep a parameter of plain type: a name or a reference.
CPP_PLAIN_DECLARATORS = frozenset({"identifier", "reference_declarator"})
CPP_BOOL_TEXT = b"bool"
# Activated objects: declarations, identifiers and this->field accesses.
CPP_DECLARATION_NODE = "declaration"
CPP_RANGE_LOOP_NODE = "for_range_loop"
CPP_IDENTIFIER_NODE = "identifier"
CPP_STRUCTURED_BINDING_NODE = "structured_binding_declarator"
CPP_REFERENCE_DECLARATOR = "reference_declarator"
CPP_FIELD_EXPRESSION = "field_expression"
CPP_CALL_NODE = "call_expression"
CPP_THIS_NODE = "this"
# Documentation and visibility: comments, the scopes that set the access
# of a member, and the storage class that keeps a free function in its file.
CPP_COMMENT_NODE = "comment"
CPP_TEMPLATE_NODE = "template_declaration"
CPP_NAMESPACE_NODE = "namespace_definition"
CPP_CLASS_NODE = "class_specifier"
CPP_STRUCT_NODE = "struct_specifier"
CPP_MEMBER_LIST_NODE = "field_declaration_list"
CPP_ACCESS_NODE = "access_specifier"
CPP_STORAGE_CLASS_NODE = "storage_class_specifier"
CPP_STATIC_TEXT = b"static"
CPP_PUBLIC_TEXT = b"public"
# Doxygen comments that document the node below them.
CPP_DOC_ABOVE_PREFIXES = ("///", "//!", "/**", "/*!")
# Comments that document what stands before them on the same line: they
# are not documentation of the node below, even when they start with ///.
CPP_DOC_AFTER_PREFIXES = ("///<", "//!<", "/**<", "/*!<")
# Documentation placed after a node, on its last line.
CPP_DOC_TRAILING_PREFIXES = ("///<", "//!<")
CPP_EMPTY_BLOCK_COMMENT = "/**/"
# Classes: the nodes of class and struct definitions, the member list of a
# body, and the nodes that declare a member (a data member or a method).
CPP_CLASS_BODY_FIELD = "body"
CPP_NAME_FIELD = "name"
CPP_DECLARATOR_FIELD = "declarator"
CPP_MEMBER_DECLARATION_NODES = frozenset({"field_declaration", "declaration"})
CPP_SCOPE_NODES = frozenset({
    CPP_NAMESPACE_NODE,
    CPP_CLASS_NODE,
    CPP_STRUCT_NODE,
})
CPP_DECLARATOR_WRAPPERS = frozenset({
    "pointer_declarator",
    "reference_declarator",
})
CPP_SCOPE_SEPARATOR = "::"
# Files whose definitions can be public declarations.
HEADER_SUFFIXES = (".h", ".hpp", ".hh", ".hxx")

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

# C++ header and source lookup: source extensions, the folder names that
# hold headers and sources, and how many parents the search climbs.
CPP_SOURCE_SUFFIXES = (".cpp", ".cc", ".cxx", ".c")
CPP_INCLUDE_DIR = "include"
CPP_SOURCE_DIR = "src"
CPP_HEADER_SEARCH_DEPTH = 2
# Names a C++ declarator or an identifier expression can carry.
CPP_NAME_NODES = frozenset({"identifier", "field_identifier"})
# Prefix that names a data member reached through this.
CPP_THIS_PREFIX = "this->"
# Swallowed errors: syntax nodes of a statement, a cast and a block.
CPP_EXPRESSION_STATEMENT = "expression_statement"
CPP_CAST_NODE = "cast_expression"
CPP_CAST_TYPE_FIELD = "type"
CPP_CAST_VALUE_FIELD = "value"
CPP_TYPE_DESCRIPTOR_NODE = "type_descriptor"
CPP_BODY_NODE = "compound_statement"
CPP_VOID_TEXT = b"void"
# Name prefixes of ESP-IDF functions that return an error code (esp_err_t).
CPP_ERROR_PREFIXES = ("esp_", "nvs_", "gpio_", "i2c_", "spi_", "uart_",
                      "i2s_")
# ESP-IDF functions with a name of CPP_ERROR_PREFIXES that return void, so
# that ignoring their result is not an error. Each one was read on the
# Espressif documentation, ESP-IDF v5.1 and v5.1.5 (docs.espressif.com,
# esp-idf/en/v5.1 and esp-idf/en/v5.1.5 pages): system/misc_system_api,
# system/log, system/sleep_modes and system/internal-unstable.
CPP_VOID_ERROR_PREFIX_FUNCTIONS = frozenset({
    # misc_system_api (v5.1.5)
    "esp_restart",
    "esp_system_abort",
    "esp_chip_info",
    "esp_cpu_stall",
    "esp_cpu_unstall",
    "esp_cpu_reset",
    "esp_cpu_wait_for_intr",
    "esp_cpu_set_cycle_count",
    "esp_cpu_intr_set_ivt_addr",
    "esp_cpu_intr_set_handler",
    "esp_cpu_intr_enable",
    "esp_cpu_intr_disable",
    "esp_cpu_intr_edge_ack",
    "esp_cpu_configure_region_protection",
    "esp_cpu_dbgr_break",
    # log (v5.1.5)
    "esp_log_write",
    "esp_log_writev",
    "esp_log_level_set",
    # sleep_modes (v5.1)
    "esp_deep_sleep",
    "esp_deep_sleep_start",
    "esp_deep_sleep_deregister_hook",
    "esp_wake_deep_sleep",
    "esp_set_deep_sleep_wake_stub",
    "esp_set_deep_sleep_wake_stub_default_entry",
    "esp_default_wake_deep_sleep",
    "esp_deep_sleep_disable_rom_logging",
    "esp_sleep_config_gpio_isolate",
    "esp_sleep_enable_gpio_switch",
    # internal-unstable (v5.1)
    "esp_rom_delay_us",
    "esp_rom_software_reset_system",
    "esp_rom_install_uart_printf",
})
