# uses-certifier

Certifier for all the software we produce. It reads the sources, applies
the YAML rules of [uses-rules](https://github.com/manvalan/uses-rules) and
**stamps every method, every class and every source file** with a level
(Gold, Silver, Bronze or Not certified), a score and a code that is valid
only for that exact element. The build then refuses code that does not
match its certificate.

The rules come from *Code That Fits in Your Head* (Mark Seemann): rule of
seven, 80/24 rule, activated objects, nesting. On top of those come the
rules of *Clean Code*, PEP 8 / PEP 257, and 27 design principles from
The Pragmatic Programmer, Clean Architecture, Refactoring and Working
Effectively with Legacy Code.

> **AI agents:** to put a project under certification, follow
> [AGENT_SETUP.md](AGENT_SETUP.md). In short:
> `pip install git+https://github.com/manvalan/uses-certifier`, then
> `uses-certifier setup .` and `uses-certifier guide .` in the project root.
>
> To write or change code in a certified project, follow
> [AGENT_INSTRUCTIONS.md](AGENT_INSTRUCTIONS.md).

## Contents

- [How it works](#how-it-works)
- [Quick start](#quick-start) and
  [upgrading](#upgrading-an-installed-certifier)
- [Commands](#commands)
- [How elements are scored](#how-elements-are-scored)
- [The stamp](#the-stamp) and [the JSON certificate](#the-json-certificate)
- [Build check](#build-check), [CMake](#cmake-c-and-c) and
  [authorizations](#authorizations)
- [Grace periods of stricter rules](#grace-periods-of-stricter-rules)
- [Migrating existing programs](#migrating-existing-programs)
- [Design principles](#design-principles) and
  [instructions for agents](#instructions-for-agents)
- [Justified exceptions](#justified-exceptions),
  [configuration](#project-configuration),
  [GitHub Actions](#in-github-actions)
- [Supported languages and approximations](#approximations)
- [Development](#development)

## How it works

Certification has three actors, each with one job:

```text
 uses-rules (YAML)       uses-certifier certify     build
 rules, principles  -->  stamps + certificate  -->  uses-certifier check
        |                (committed with code)      (first build step)
        v
 developer or agent
 writes code that passes the rules
```

1. **Who writes the code** (a developer or an AI agent) follows the rules.
   `uses-certifier init` writes the instructions for agents into
   `AGENTS.md`, so asking an agent for certified code is enough.
2. **The certifier** (`uses-certifier certify`) measures every element,
   awards a level and issues the certificate: an inline stamp above each
   method and class, and `certification/uses-certificate.json` with the
   fingerprint and code of every method, class and file.
3. **The build** (`uses-certifier check`, or `uses_certifier_check()` in
   CMake) verifies that sources, stamps and certificate still match.
   Code that changed after certification, or was never certified, does
   not build, unless a person authorizes it explicitly in
   `certification/authorizations.yaml`.

## Quick start

Requires Python 3.10 or later and git.

```bash
pip install git+https://github.com/manvalan/uses-certifier
uses-certifier fetch-rules      # caches manvalan/uses-rules locally
```

The rules are looked up in this order: `--rules`, `USES_RULES_PATH`,
`rules_path` in `.uses-certifier.yaml`, then the cache filled by
`fetch-rules` (`~/.cache/uses-certifier/uses-rules`, or
`USES_RULES_CACHE`).

`--ref` accepts a branch, a tag or a commit SHA; pin a SHA for reproducible builds.

**A new project.** From the project root:

```bash
uses-certifier setup . --min-level gold   # config, AGENTS.md, first run
uses-certifier certify . --verbose        # what to fix, element by element
uses-certifier certify . --certificate --min-level gold
uses-certifier stamp .                    # optional inline stamps
uses-certifier check                      # what the build will run
git add certification/ .uses-certifier.yaml AGENTS.md CLAUDE.md
```

**An existing program.** Certify it file by file:

```bash
uses-certifier setup . --min-level gold --migration
uses-certifier certify . --certificate --min-level gold
uses-certifier authorize --reason "legacy, migration planned" --by Ann
```

The last command, run by a person, lets the files that are not yet
certified build while they are migrated. See
[Migrating existing programs](#migrating-existing-programs).

**A C or C++ project with CMake.** Add after `project()`:

```cmake
execute_process(COMMAND uses-certifier cmake-module
                OUTPUT_VARIABLE USES_CERTIFIER_MODULE
                OUTPUT_STRIP_TRAILING_WHITESPACE
                COMMAND_ERROR_IS_FATAL ANY)
include(${USES_CERTIFIER_MODULE})
uses_certifier_check()
```

From then on every executable and library depends on the certification
check. See [CMake](#cmake-c-and-c).

## Upgrading an installed certifier

Projects that already use the certifier upgrade with one command, run
from the project root:

```bash
uses-certifier upgrade .
```

It runs four steps and changes nothing in the project:

1. Installs the latest certifier with pip (`--source` picks another
   requirement, such as `git+https://github.com/manvalan/uses-certifier@v0.10.0`;
   `--skip-install` keeps the installed one), then restarts with it.
2. Updates the rules cache (`fetch-rules`, `--ref` picks the branch, tag
   or commit). When the rules come from `--rules`, `USES_RULES_PATH` or
   `rules_path`, it only reminds you to update that clone.
3. Runs `check`. A stricter rule with a grace period (uses-rules,
   "Stricter rules and grace periods") keeps the level of code that was
   GOLD and has not changed: `check` prints each such element as
   `note: DEPRECATED path:element (RULE): must be fixed by DATE`, and
   fails from that date on.
4. Summarises the elements on a grace period by rule and deadline.

When the new rules differ from those of the certificate, `check` stops
with exit code 3. `upgrade` then certifies in memory with the new rules,
prints the level the project would reach, the files below the required
level and the elements that would be DEPRECATED, and the commands to
recertify. It never writes the certificate, the stamps, the sources or
`certification/authorizations.yaml`: recertifying is a separate step,
and only a person may authorize code.

Certifiers older than the `upgrade` command upgrade with the script
[`scripts/upgrade-certifier.sh`](scripts/upgrade-certifier.sh), which
installs the latest version and hands over to `upgrade`:

```bash
curl -fsSL https://raw.githubusercontent.com/manvalan/uses-certifier/main/scripts/upgrade-certifier.sh | sh -s -- .
```

## Commands

| Command | What it does |
|---|---|
| `certify PATH` | Measures and scores every element and prints the violations (`--verbose`, `--format markdown\|sarif`, `--output`) |
| `certify . --certificate --min-level L` | Also writes `certification/uses-certificate.json`; fails below level `L` |
| `stamp PATH` | Writes or refreshes the inline stamps |
| `verify PATH` | Checks that every inline stamp matches its code |
| `check` | Build check: sources and stamps against the committed certificate; also needs the current rules |
| `authorize --reason R --by NAME [--expires DATE]` | Lets the files that fail `check` build (people only) |
| `cmake-module` | Prints the path of the CMake module |
| `init PATH [--min-level L] [--migration]` | Adds `.uses-certifier.yaml`, `AGENTS.md` and `CLAUDE.md` |
| `setup PATH` | `fetch-rules`, `init` and a first `certify` in one go |
| `fetch-rules [--ref REF]` | Downloads uses-rules into the local cache |
| `guide PATH` | Explains certification, every rule and every principle in force (Markdown) |
| `rules PATH` | Lists the active rules |
| `upgrade [PATH]` | Installs the latest certifier and rules, then runs `check` and lists the elements on a grace period; writes nothing in the project |

Every command that needs the rules accepts `--rules PATH`; commands that
issue or check codes accept `--key-file` (see
[signed codes](#a-code-valid-only-for-that-element)). Examples:

```bash
uses-certifier certify src/
uses-certifier certify src/ --format markdown --output report.md
uses-certifier certify src/ --format sarif --output report.sarif
uses-certifier verify src/
uses-certifier guide . > CERTIFICATION.md
```

## How elements are scored

1. **Analysis.** Python is read through its AST. Other languages (C, C++,
   C#, Java, JavaScript, TypeScript, Go, Rust, Kotlin, Swift, PHP, Ruby,
   Scala, Lua...) through [lizard](https://github.com/terryyin/lizard).
   C and C++ add a syntax tree read with tree-sitter (see
   [C++ analysis](#c-analysis)). Every element gets the metrics listed in
   the uses-rules README.
2. **Rules.** Each rule compares a metric with a threshold. Every
   violation costs 20 points (error), 7 (warning) or 2 (info), starting
   from 100.
3. **Level.** Each element receives the first level of
   `certification.yaml` it satisfies: Gold (≥ 95, no errors, no warnings),
   Silver (≥ 80, no errors), Bronze (≥ 60, no errors), otherwise Not
   certified. A class is worth the worst of itself and its methods, a
   source file the worst of what it contains, the project its worst file.

Example (illustrative codes):

```
[NONE]   orders.py (score 100, stamp 9E16-B88B-D922-31F6)
    [GOLD]   function total l.4 score 100 1660-9C18-FDBD-A0E2
    [NONE]   function discount l.9 score 67 51D7-626A-D417-789E
        - CTF-001 Cyclomatic complexity of at most 7 (measured 8, threshold <= 7)
        - CTF-006 At most 4 parameters (measured 5, threshold <= 4)
        - CC-001 Preferably at most 3 arguments (measured 5, threshold <= 3)
```

## The stamp

`uses-certifier stamp` writes a comment above every method and class, and
one at the top of every source file:

```python
# uses-cert: stamp-file GOLD 9E16-B88B-D922-31F6
"""Orders."""


# uses-cert: stamp GOLD 8B52-FCD3-6006-4E36
class Cart:
    """A cart."""

    # uses-cert: stamp GOLD 51D7-626A-D417-789E
    def total(self, a, b):
        """Total."""
        return a + b
```

The comment syntax follows the language (`#`, `//`, `--`...). Running
`stamp` again replaces the old stamps; stamp lines are removed before
analysis, so they never change a fingerprint or a metric.

### A code valid only for that element

Each code is computed from:

- the file path and the element's kind and qualified name,
- the SHA-256 fingerprint of the element's code,
- the fingerprint of the rules and levels in force,
- the level awarded.

So a code belongs to one element only. If the code changes, if the stamp is
copied onto another method, if the level is edited by hand or if the rules
change, `uses-certifier verify` reports the stamp as `INVALID`. Elements
without a stamp are reported as `MISSING`.

**Signed codes.** Without a key, codes are SHA-256 fingerprints: unique,
but anyone with the tool can recompute them. With a secret key in
`USES_CERT_KEY` (or `--key-file`) they become HMAC-SHA256 signatures that
cannot be forged without the key. Use a key, kept as a CI secret, when
stamps must prove that the official pipeline issued them.

### The JSON certificate

`--certificate` writes `certification/uses-certificate.json`: all the
certification files live in the `certification/` folder of the project,
committed with the sources, never scattered among them (the location can
be changed with `certificate:` in `.uses-certifier.yaml`, or by giving
`--certificate` a path). For every file, class and method it records metrics,
violations, score, level, SHA-256 fingerprint and stamp code. The
certificate itself has a `certificate_id` computed from its whole
content, valid for that certificate only: changing anything in the file
breaks it. (Certificates issued before version 0.8.0, `format` 3, have a
code that covers only the stamps, the rules and the level; it stays valid
until the project is certified again.)

The certificate is **reproducible**: the same method, class and file with
the same rules (and key) always get the same code, and the whole file is
byte-identical. It holds no date and no absolute path; `root` is the
sources folder relative to the certificate. Always certify from the same
folder (normally the project root), because the file path is part of
each code.

## Build check

`uses-certifier check` compares the sources with the certificate. It also
requires the current rules (`--rules`, `USES_RULES_PATH` or the fetched
cache); if they changed since the certificate was issued it fails with
exit code 3: run `certify` again. It fails when code changed after
certification, when
new code is not certified, when certified code disappeared, when an
element is below the required level, or when the certificate was edited.
When a source carries stamps, every stamp must also match the code
recorded in the JSON certificate: a stamp edited by hand, removed or left
over from deleted code fails the build. Each problem is printed on its
own line (`INVALID`, `UNCERTIFIED`, `MISSING`, `BELOW_LEVEL`, `LEGACY`,
`AUTHORIZED`) and the command ends with `Certification check OK` or
`Certification check FAILED`. Run it as the first build step; see
[docs/build-integration.md](docs/build-integration.md) for CMake, Make,
npm, Gradle, Maven, Python, pre-commit and GitHub Actions.

### CMake (C and C++)

The package ships a CMake module (CMake 3.19 or later).
`uses-certifier cmake-module` prints its path; include it and call
`uses_certifier_check()` as shown in the [quick start](#quick-start).
The function adds the `uses_certification` target, which runs
`uses-certifier check` on every build, and makes every executable and
library of the project (in all subdirectories, including targets defined
after the call) depend on it. When the check fails nothing compiles.
The module also lists the sources those targets compile, and the check
fails on any of them that the certificate does not cover, such as a file
excluded in the configuration or outside the project folder; see
[what is compiled](docs/build-integration.md#what-is-compiled).
Configuration fails when `uses-certifier` is not installed, and there is
no option to turn the check off. Optional arguments (`TARGET`,
`PROJECT_DIR`, `CERTIFICATE`, `AUTHORIZATIONS`, `MIN_LEVEL`, `GUARD`) and
vendoring are described in
[docs/build-integration.md](docs/build-integration.md#cmake-c-and-c).

## Authorizations

Code that fails the check does not build by default. A person can let
it build, file by file, in `certification/authorizations.yaml` (the
`authorizations` key of `.uses-certifier.yaml` moves it):

```yaml
authorizations:
  - path: src/legacy/*.cpp        # fnmatch pattern, relative to the root
    reason: legacy parser, rewrite planned for Q1
    authorized_by: Ann
    expires: 2027-03-31           # optional
```

Every entry needs a reason and an author. `uses-certifier authorize
--reason ... --by ... [--expires YYYY-MM-DD]` appends one entry for each
file that currently fails the check, so new files stay blocked. On every
build `check` prints each authorized problem as `AUTHORIZED`, reports
expired entries (which stop working) and entries no longer needed. The
certificate tampering and migration coverage checks cannot be
authorized. Agents never add or extend authorizations: the file is
reviewed like code.

## Grace periods of stricter rules

When a rule of uses-rules becomes stricter, or a new rule is added, the
rule may carry a `transition` decided by a person:

```yaml
  - id: CTF-008
    threshold: 7
    transition:
      previous_threshold: 12      # absent for a new rule
      until: "2027-03-01"
      decided_by: Michele (2026-12-24)
```

`certify` reads the project's certificate before writing a new one.
Until 00:00 UTC of `until`, an element that was Gold there and whose
code has not changed since keeps its level: a violation of the rule is
reported as `[DEPRECATED, fix by 2027-03-01]` and does not count,
provided the element meets `previous_threshold` when there is one. New
or changed code, and code that was below Gold, meets `threshold` at
once.

The certificate lists the deprecated elements under `deprecated` (path,
kind, name, rule and date). `check` prints a `DEPRECATED` note for each
of them, and from `until` on reports each as `GRACE_EXPIRED` and fails,
even when nothing was certified again. From that day `certify` applies
the rule to every element. As for any failing code, only a person can
let it build with an [authorization](#authorizations).

## Migrating existing programs

Programs written before certification can adopt it gradually:

```bash
uses-certifier init . --min-level gold --migration
```

writes `mode: migration` in `.uses-certifier.yaml`. In this mode:

- a source file certified at `min_level` is *migrated*, and from then on
  `check` verifies it as strictly as in a normal project;
- the other files are *legacy*: they are recorded in the certificate,
  `stamp` leaves them untouched and `check` reports them as `LEGACY`.
  They build only while they are authorized (see "Authorizations";
  `uses-certifier authorize` lists all of them at once when the
  migration starts). New files are never legacy: they must be certified;
- `certify` refuses to write the certificate when a migrated file falls
  back below `min_level`, so the migration only moves forward;
- `check` and `certify` print the coverage (migrated files out of all
  sources); `migration_min_coverage` makes the build fail below a
  percentage, and is raised as the migration proceeds.

When every file is migrated, switch to `mode: strict`.

## Design principles

Besides the measured rules, uses-rules holds 27 design principles in
`principles/`, from The Pragmatic Programmer, Clean Code, Clean
Architecture, Refactoring, Working Effectively with Legacy Code and Code
That Fits in Your Head (DRY, orthogonality, broken windows, command query
separation, two hats, seams, characterization tests and more). Most of
them cannot be measured; `uses-certifier guide` presents them by category
with how to apply them, a check question and examples, and the agent
instructions require agents to apply them and report where they did not.
Where part of a principle is measurable it has a rule: duplicated
function bodies (CC-011, DRY), commented-out code (CC-012, broken
windows) and magic numbers (CC-013 and CC-014, intention-revealing names
and DRY).

The API design standard (`principles/api-design.yaml`, API-001 to
API-015) works the same way: agents review every new or changed API
against its 15 questions, and four rules measure what can be seen
statically: swallowed errors (AD-001, Python and C/C++), a method that
changes `self` and returns a value (AD-002, Python), `global` statements
(AD-003, Python) and generic public names such as `process` or `handle`
(AD-004, every language).

## Instructions for agents

`uses-certifier init` adds to a project:

- `.uses-certifier.yaml` with the required level,
- a certification section in `AGENTS.md` (created, appended or
  refreshed between `uses-certifier:start` / `end` markers) that tells
  coding agents how to write code that passes the rules, how to issue
  the certificate and what they must never do,
- `CLAUDE.md` pointing Claude to `AGENTS.md`.

The full reference for agents working on certified code (rules,
workflow, DEPRECATED warnings, upgrades, exceptions, authorizations and
the final report) is [AGENT_INSTRUCTIONS.md](AGENT_INSTRUCTIONS.md).

This repository uses them itself: see [AGENTS.md](AGENTS.md).

## Justified exceptions

When a rule makes no sense in a specific case, suppress it with a comment
above the definition (or above its decorators), always giving a reason:

```python
# uses-cert: ignore[CC-008] fields mirror the YAML format
@dataclass
class Rule:
    ...
```

`# uses-cert: ignore-file[CC-010]` applies to the whole source file.
Suppressed violations stay in the certificate with `"suppressed": true`,
so they remain visible in review.

### Signatures imposed by external frameworks

The signature rules (those marked `signature_rule: true` in uses-rules:
CTF-006, CC-001, CC-002) apply to the functions whose signature we
decide. A callback that an external framework stores in one of its
tables, or the override of a virtual method of an external class, must
keep the framework's signature. Declare it on its definition line or in
the comment block right above it:

```cpp
// uses-cert: external-signature[esp_blockdev_ops_t::read] ESP-IDF 6.1
static esp_err_t readOp(esp_blockdev_handle_t dev, uint8_t *dst,
                        size_t dst_size, uint64_t src_addr,
                        size_t data_read_len)
```

- Between the brackets the external type or method that imposes the
  signature, after them the framework. A marker without both, one that
  sits on no function definition, or two on the same function make the
  file fail to certify.
- Only the signature rules are skipped, for that function. Every other
  rule still applies, and the imposed parameters still count as
  activated objects: the function stays a thin adapter that hands the
  work to a function of ours (DP-028).
- The certificate lists the declared functions in `external_signatures`
  (path, function, line, external type, framework), `certify` prints
  them, and `check` fails when a declaration is added, removed or
  changed after certification.

## Project configuration

A `.uses-certifier.yaml` file in the project root picks the rulesets,
excludes paths, adjusts thresholds and sets the minimum level. See
[`.uses-certifier.example.yaml`](.uses-certifier.example.yaml).

## In GitHub Actions

```yaml
- uses: actions/checkout@v4
- uses: actions/setup-python@v5
  with: {python-version: "3.12"}
# Fast check of the committed certificate (with the current rules)
- uses: manvalan/uses-certifier@main
  with:
    mode: check
    key: ${{ secrets.USES_CERT_KEY }}
# Full certification with the current rules and a report in the job summary
- uses: manvalan/uses-certifier@main
  with:
    min-level: silver
    key: ${{ secrets.USES_CERT_KEY }}
```

In `certify` mode the action fetches uses-rules, certifies, writes the
report into the job summary and leaves the issued certificate in
`$RUNNER_TEMP/uses-certificate.json` (it never overwrites the committed
one). If uses-rules is private, pass a `token` with read access to it.

## C++ analysis

C and C++ sources are read twice: lizard gives complexity, parameters and
lengths, tree-sitter (`tree-sitter-cpp`) gives the structure. Only
`analyzers/cppsyntax.py` imports tree-sitter.

| Metric | What it counts |
| --- | --- |
| `max_nesting` | block depth, same constructs as Python (`else if` stays at the level of its `if`; lambdas and nested functions are not entered) |
| `return_count`, `boolean_parameters` | `return` statements; parameters of type `bool`, `const bool`, `bool&` (not `bool*`, `std::vector<bool>`, `std::optional<bool>`) |
| `activated_objects` | parameters, names declared in the body, fields used (`this->x` and bare names declared in the class) |
| `has_docstring`, `is_public` | Doxygen comment (`///`, `//!`, `/** */`, `/*! */`) before the declaration; in sources nothing is public, in headers only what is outside `private`/`protected`, anonymous namespaces and file-level `static` |
| `field_count`, `method_count`, `undocumented_public_members`, `weighted_complexity` | classes and structs read from the header; `weighted_complexity` adds the out-of-line methods found in the matching sources |
| `swallowed_errors` | empty `catch`, ESP-IDF calls (`esp_`, `nvs_`, `gpio_`, `i2c_`, `spi_`, `uart_`, `i2s_`) used as a statement or cast to `void`; `ESP_ERROR_CHECK*` counts as handled |
| `global_statements`, `mutable_globals` | writes to mutable file/namespace variables and non-const `static` locals; number of mutable globals |
| `mixes_command_and_query` | non-const method that modifies members and returns a useful value (error statuses and `*this` operators excepted) |
| `commented_code_lines` | `//` and `/* */` lines that parse as C++ and end in `;`, `{` or `}` |
| `parse_errors` | syntax errors; a file with errors gets no tree metrics, so it cannot reach a level |

Extensions read as C++: `.c .cc .cpp .cxx .c++`, headers `.h .hh .hpp
.hxx .h++`, inline files `.ipp .inl .tpp .txx`, modules `.ixx .cppm .ccm
.cxxm .c++m .mpp`. A `.inc` file is not read, because many hold data or
assembly.

Header and source files are paired by name (same folder, `include/`, `src/`,
two levels up). The fingerprint of an out-of-line method includes the class
declaration it uses, and the class fingerprint includes its out-of-line
methods, so changing either side invalidates the other in `check`.
Overloads are told apart by signature (`Shape::write(int)`) only when the
name repeats; identical signatures get `#2`.

The functions that return `void` (so ignoring them is fine) are listed in
`uses_certifier/data/esp_idf_void_functions.txt`, 1402 names read from the
public headers of ESP-IDF v6.1.1 (return type exactly `void`; names also
declared with another return type are left out). Regenerate the list when
the ESP-IDF version changes.

ESP-IDF attribute macros (`IRAM_ATTR`, `DRAM_ATTR`, `RTC_DATA_ATTR`,
`RTC_NOINIT_ATTR`, `EXT_RAM_BSS_ATTR`, `NOINLINE_ATTR`, `FORCE_INLINE_ATTR`)
are blanked before parsing; any other unknown macro in that position is a
syntax error on purpose.

Known limits:

- The syntax tree does not accept every valid construct: C++20 module
  declarations (`export module m;`) and a cast to a built-in type inside
  braces (`f({long(x), y})`) are reported as syntax errors (CC-016). Write
  the cast as `static_cast<long>(x)`; a module file needs an
  authorization.
- A method of a class template defined out of line (`Square<T>::area`) is
  certified in its own file but does not enter the fingerprint of the class.
- A header is matched by fully qualified class name; `Shape::area` written
  without its `geo::` namespace does not attach to `geo::Shape`.
- A header more than two folder levels away is not found.
- The class fingerprint covers the class declaration lines only; a method
  defined out of line inside a header does not receive the class fields.
- `bool` through a `typedef` or `using` alias is not recognised.
- Functions that return `std::expected` or similar outside the ESP-IDF
  prefixes are not seen by `swallowed_errors`; use `[[nodiscard]]` and
  `-Werror=unused-result`.
- Rule CC-001 asks for at most 3 arguments: a function with 4 drops to
  Silver, so the certifier itself uses parameter objects.

## Approximations

- With lizard, classes are rebuilt from method names (`Class::method`,
  `Class.method`) and get no inline stamp. Nesting, activated objects,
  docstrings, flag arguments and fields are computed for Python and C++
  only (C++ through tree-sitter, see below).
- **Activated objects** (Python): parameters, local variables and `self`
  fields used by the method. Comprehension variables and calls to `self`
  methods do not count.
- **Nesting**: `if`, `for`, `while`, `with`, `try`, `match`; an `elif`
  stays at the level of its `if`.
- **Duplicated code**: functions of 6 lines or more whose bodies are
  identical anywhere in the certified tree. Python bodies are compared on
  the syntax tree (formatting and comments ignored, names included);
  other languages on their trimmed, non-blank lines.
- **Commented-out code** (Python): full-line comments whose content
  parses as an assignment, call, import, return or control statement.
- **Magic numbers** (Python, C, C++, Objective-C, Java, C#): numeric
  literals other than 0, 1 and 2, in any notation (`2.0`, `0x0`, `1u`,
  `-1`). Inside a function every one counts (CC-013), default values and
  decorators included. Outside functions they count only in files that
  also define functions (CC-014): a file without functions, such as a
  module of constants or a header of `constexpr` values or declarations,
  is a constants file. C-like sources are tokenised so comments,
  strings, character literals and preprocessor directives other than
  `#define` are ignored.

## The certifier certifies itself

CI runs the certifier on its own code and requires the Gold level, and
checks the committed `certification/uses-certificate.json` like any adopting project.

## Development

Tests and the certifier's own certificate must pass before a merge:

```bash
pip install -e ".[test]"
pytest
uses-certifier certify . --certificate --min-level gold
uses-certifier check
```

Changes follow [AGENTS.md](AGENTS.md), which applies to people as well.
[docs/bugs-found-adopting-boardlab.md](docs/bugs-found-adopting-boardlab.md)
records the problems found adopting the certifier on a real project.

| Module | Purpose |
|---|---|
| `analyzers/` | elements and metrics (Python through the AST, other languages through lizard) |
| `rules.py`, `config.py` | loading of YAML rules and project configuration |
| `evaluator.py` | comparison of metrics and thresholds |
| `scoring.py`, `signing.py` | score, level and stamp code |
| `markers.py`, `suppressions.py`, `stamper.py` | stamp and ignore comments in the sources |
| `certificate.py`, `check.py`, `verify.py` | JSON certificate, build check, stamp verification |
| `compiled.py` | sources compiled by the CMake targets and not certified |
| `authorization.py`, `migration.py` | authorizations and file-by-file migration |
| `cmake/` | CMake module (`UsesCertifier.cmake`) |
| `init.py`, `guide.py`, `rules_cache.py`, `templates/` | project setup, agent guide, rules download |
| `reporters/` | console, Markdown and SARIF output |
