# uses-cert: stamp-file GOLD EA55-E39A-C3F4-3799
"""Named values of the certifier, grouped by topic.

This module defines no function: it is a constants file, the only kind
of source where uses-rules CC-014 allows numeric literals.
"""

# Exit codes of the command line; the build check reports a rules change
# with its own code, apart from the plain failure.
EXIT_OK, EXIT_FAILED, EXIT_USAGE = 0, 1, 2
EXIT_RULES_CHANGED = 3
# Certificates issued before this version may lack the rules digest.
LEGACY_DIGEST_BEFORE = "0.7.0"

# Scoring: points an element starts from before penalties.
FULL_SCORE = 100
# Migration coverage is reported as a percentage.
PERCENT = 100.0

# Duplicate detection: shorter functions never count as copies.
MIN_DUPLICATE_LINES = 6

# Certificate and stamp codes.
CERTIFICATE_FORMAT = 4
# From this format on, the certificate code covers the whole content;
# before, it covered only the stamps, the rules and the level.
FULL_CONTENT_FORMAT = 4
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
HEADER_SUFFIXES = (".h", ".hpp", ".hh", ".hxx", ".h++")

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
CPP_INLINE_SUFFIXES = (".ipp", ".inl", ".tpp", ".txx")
CPP_MODULE_SUFFIXES = (".ixx", ".cppm", ".ccm", ".cxxm", ".c++m", ".mpp")
CPP_SOURCE_SUFFIXES = (".cpp", ".cc", ".cxx", ".c", ".c++",
                       *CPP_INLINE_SUFFIXES, *CPP_MODULE_SUFFIXES)
CPP_SUFFIXES = frozenset(HEADER_SUFFIXES + CPP_SOURCE_SUFFIXES)
# lizard picks its reader by extension and does not know them all: every
# C++ source is given to it under this one.
CPP_READER_SUFFIX = ".cpp"
# Sources that a CMake target can compile: C, C++, Objective-C and CUDA.
COMPILED_SUFFIXES = CPP_SUFFIXES | {".m", ".mm", ".cu"}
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
# C++ ESP-IDF void functions: the list of error-prefix functions that
# return void lives in a data file generated from the ESP-IDF headers (see
# uses_certifier/analyzers/espidf.py), not in a constant of this file.
CPP_DATA_DIR = "data"
CPP_VOID_FUNCTIONS_FILE = "esp_idf_void_functions.txt"
CPP_DATA_COMMENT = "#"

# C++ global state (micro-step 0.9): nodes and texts of declarations,
# assignments and calls, and the scopes whose declarations are globals.
CPP_TYPE_QUALIFIER_NODE = "type_qualifier"
CPP_ASSIGNMENT_NODE = "assignment_expression"
CPP_UPDATE_NODE = "update_expression"
CPP_POINTER_DECLARATOR = "pointer_declarator"
CPP_FIELD_IDENTIFIER_NODE = "field_identifier"
CPP_ARGUMENT_FIELD = "argument"
CPP_LEFT_FIELD = "left"
CPP_FUNCTION_FIELD = "function"
CPP_FIELD_NAME_FIELD = "field"
CPP_TYPE_FIELD = "type"
CPP_CONST_TEXT = b"const"
CPP_CONSTEXPR_TEXT = b"constexpr"
CPP_MUTABLE_TEXT = b"mutable"
CPP_CONST_SPECIFIER_TEXTS = frozenset({CPP_CONST_TEXT, CPP_CONSTEXPR_TEXT})
CPP_THIS_DEREF_TEXT = b"*this"
# Member access and dereference: a write through these changes the object
# that their argument names.
CPP_ACCESS_NODES = frozenset({
    "field_expression",
    "subscript_expression",
    "pointer_expression",
})
# Scopes whose declarations are file, namespace or extern variables.
CPP_GLOBAL_SCOPE_NODES = frozenset({
    "translation_unit",
    "namespace_definition",
    "linkage_specification",
    "declaration_list",
    "preproc_if",
    "preproc_ifdef",
    "preproc_else",
    "preproc_elif",
})
# Methods of a global object that only read it: calling them is no write.
CPP_READONLY_METHODS = frozenset({
    "size", "empty", "begin", "end", "cbegin", "cend", "front", "back",
    "at", "find", "count", "c_str", "data", "get", "load",
})

# C++ methods (micro-step 0.9, AD-002): return types that carry no value a
# caller can use, and the operators that return *this by reference.
CPP_STATUS_TYPES = frozenset({"esp_err_t", "esp_err", "err_t"})
CPP_STATUS_SUFFIXES = ("Error", "Status")
CPP_EXPECTED_VOID_PREFIX = "std::expected<void"
CPP_OPERATOR_PREFIX = "operator"
CPP_COMPARISON_OPERATORS = frozenset({
    "operator==", "operator!=", "operator<=", "operator>=",
})

# C++ comments (micro-step 0.9, CC-012): markers of the code examples of
# Doxygen and of Markdown, and the endings and prefixes of a code line.
CPP_CODE_OPEN_MARKER = "@code"
CPP_CODE_CLOSE_MARKER = "@endcode"
CPP_CODE_FENCE = "```"
CPP_CODE_LINE_ENDINGS = (";", "{", "}")
CPP_NON_CODE_PREFIXES = ("namespace ", "end of ")

# C++ overloads (micro-step 0.10): the signature of a definition is its
# parameter types, normalised, then its const and ref-qualifiers.
CPP_ELLIPSIS = "..."
CPP_VOID_TYPE = "void"
CPP_CONST_WORD = "const"
CPP_REF_QUALIFIER_NODE = "ref_qualifier"
CPP_ANGLE_OPEN = "<"
CPP_ANGLE_CLOSE = ">"
CPP_TOKEN_PATTERN = r"\w+|::|&&|\S"
CPP_WORD_PATTERN = r"\w"
CPP_DECLARATOR_MARKERS = "*&[]"

# Rules fetch: a --ref that is a commit SHA, abbreviated or full, in hex.
COMMIT_SHA_PATTERN = r"[0-9a-f]{7,40}"
FULL_SHA_LENGTH = 40

# Design metrics (uses-rules ctfiyh practices measured by the certifier).
# Non-deterministic sources a query must not read (book 13.1.3): calls
# matched on their last two dotted names, modules whose every function
# is non-deterministic, and names imported bare.
NONDETERMINISTIC_CALLS = frozenset({
    ("time", "time"), ("time", "time_ns"), ("time", "monotonic"),
    ("time", "monotonic_ns"), ("time", "perf_counter"),
    ("time", "perf_counter_ns"), ("time", "localtime"), ("time", "gmtime"),
    ("time", "ctime"), ("datetime", "now"), ("datetime", "utcnow"),
    ("datetime", "today"), ("date", "today"), ("uuid", "uuid1"),
    ("uuid", "uuid4"), ("os", "urandom"), ("os", "getrandom"),
})
NONDETERMINISTIC_MODULES = frozenset({"random", "secrets"})
NONDETERMINISTIC_NAMES = frozenset({
    "input", "uuid1", "uuid4", "urandom", "perf_counter", "monotonic",
    "time_ns", "utcnow"})
# C and C++ sources of non-determinism, as regular expressions on the
# text of the called function.
CPP_NONDETERMINISTIC_CALL = (
    r"(^|::)(system_clock|steady_clock|high_resolution_clock|utc_clock|"
    r"file_clock)::now$|^(std::)?(rand|random|time|clock|gettimeofday|"
    r"clock_gettime|arc4random|getrandom)$|^(esp_random|esp_fill_random|"
    r"esp_timer_get_time|esp_log_timestamp|xTaskGetTickCount|millis|"
    r"micros)$")
CPP_RANDOM_DEVICE = "random_device"
# Validators (book 7.2.4, Parse, don't validate): a name with one of
# these words that returns a bool.
VALIDATOR_WORDS = frozenset({
    "valid", "validate", "validates", "validated", "validation",
    "validator", "invalid"})
BOOL_TYPE = "bool"
BOOLEAN_CALLS = frozenset({"bool", "isinstance", "issubclass", "all",
                           "any", "callable", "hasattr"})
# Feature envy (book 7.2.3): a method uses at least this many distinct
# features of one parameter, and more of it than of its own object.
FEATURE_ENVY_MIN_FEATURES = 3
# Arrange Act Assert (book 4.2.2): test functions and test files.
TEST_PREFIX = "test"
TEST_FILE_PREFIX = "test_"
TEST_FILE_SUFFIX = "_test.py"
TEST_FOLDERS = frozenset({"test", "tests"})
