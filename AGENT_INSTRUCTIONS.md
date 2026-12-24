# Instructions for AI agents working on certified code

This file is for coding agents (and the people who brief them) working
in a project certified with uses-certifier. It is the full reference
behind the short certification section that `uses-certifier init`
writes into the project's `AGENTS.md`. To put a project under
certification for the first time, follow
[AGENT_SETUP.md](AGENT_SETUP.md) instead.

The project is certified when it has a `.uses-certifier.yaml` file in
its root. Its `min_level` is the required level, and `mode` says
whether the project is certified as a whole (`strict`) or file by file
(`migration`).

## 1. When these instructions apply

- Whenever you are asked for **certified code**, in any project.
- Whenever you write or change code in a certified project, even when
  nobody mentions certification: the build fails when the certificate
  does not match the code.

Certified code is code you wrote to pass the rules from the start, not
code you wrote freely and then forced through the certifier. Read the
rules before you write the first line.

## 2. Before you start

```bash
pip install git+https://github.com/manvalan/uses-certifier
uses-certifier fetch-rules          # rules cache from uses-rules main
uses-certifier guide .              # how certification works, every rule
uses-certifier rules .              # the active rules and their limits
uses-certifier check                # where the project stands now
```

If the certifier is already installed, upgrade it instead (section 6).
`USES_RULES_PATH` or `--rules PATH` point the commands to a local clone
of uses-rules instead of the cache.

Read the whole output of `guide`. The rules listed by `rules .` are the
authority: the summary below can fall behind them.

## 3. Write code that passes the rules

The rules live in [uses-rules](https://github.com/manvalan/uses-rules)
as YAML. The main limits, at the time of writing:

| Element | Rule |
|---|---|
| Method | at most 24 lines and 80 columns (CTF-003, CTF-004) |
| Method | cyclomatic complexity at most 7 (CTF-001) |
| Method | at most 4 parameters, preferably 3 (CTF-006, CC-001) |
| Method | nesting at most 3 levels (CTF-007) |
| Method | at most 7 activated objects: parameters, locals, fields used (CTF-002) |
| Method | no boolean flag parameters (CC-002), no bare `except:` (CC-005) |
| Method | at most 4 returns (CC-006), no duplicated bodies (CC-011) |
| Class | at most 7 methods, 7 fields, 300 lines (CTF-008, CC-008, CC-007) |
| Class | total complexity at most 49 (CTF-009) |
| File | lines at most 80 columns (CTF-005), at most 500 lines (CC-009) |
| File | no syntax errors (CC-016), no TODO left (CC-010), no commented-out code (CC-012) |
| Docs | docstrings on public functions, classes and members (CC-003, CC-004, CC-015) |
| Numbers | no literal other than 0, 1 and 2 outside a constants file (CC-013, CC-014) |
| API | no swallowed errors, no method that both changes state and returns a value, no `global`, no mutable globals, no generic names such as `process` (AD-001 to AD-005) |
| Practices | queries do not read clocks or random sources (CTF-010) |
| Practices | validators return a parsed value, not a bool (CTF-011) |
| Practices | a method uses its own object more than another one (CTF-012) |
| Practices | tests have at most three phases: Arrange, Act, Assert (CTF-013) |

Magic numbers: put every value other than 0, 1 and 2 in a constants or
coefficients file that defines no function, grouped by topic, and use
its name. A named constant at the top of an ordinary source file is
still a violation.

How to stay inside the limits: extract small, well-named methods,
introduce parameter objects, flatten nesting with guard clauses, split
large classes by responsibility, and move logic out of I/O code into a
pure core.

### Design principles

`guide` also lists the design principles DP-001 and following (from The
Pragmatic Programmer, Clean Code, Clean Architecture, Refactoring,
Working Effectively with Legacy Code and Code That Fits in Your Head),
the practices of Code That Fits in Your Head, and the API design
questions API-001 to API-015. Most of them cannot be measured. For the
code you touched, answer each check question, and report every
principle you did not follow and why.

Two of them shape how you work, not only what you write:

- **Two hats.** Never refactor and change behaviour in the same step.
- **Tests first.** Before changing existing code, make sure tests cover
  it; for legacy code, write characterization tests first.

## 4. After every change

Run these from the project root, in this order:

```bash
uses-certifier certify . --verbose                        # 1. find violations
uses-certifier certify . --certificate --min-level gold   # 2. write the certificate
uses-certifier stamp .                                    # 3. only if the project keeps stamps
uses-certifier check                                      # 4. must print "Certification check OK"
```

Use the project's `min_level` in place of `gold`.

1. Fix every violation in the code you touched until the project
   reaches the required level. `certify` refuses to write the
   certificate below `--min-level`.
2. The certificate `certification/uses-certificate.json` holds a code
   for every method, class and file. Never edit it by hand.
3. Stamps are the `uses-cert: stamp` comments in the sources. A project
   keeps them when its sources already contain them. Never edit them by
   hand either.
4. `check` is the first step of the build. It compares the sources and
   the stamps with the certificate, and the certificate with the
   current rules.
5. Commit `certification/` (and the stamps) in the same commit as the
   code they certify.

Exit codes of `check`: `0` OK, `1` the code does not match the
certificate (or a grace period has expired), `2` wrong usage, `3` the
rules changed since the certificate was written: run `certify` again
(steps 1 to 4).

Never commit or hand over code for which `check` fails.

## 5. Warnings marked DEPRECATED

When a rule becomes stricter, or a new rule is added, uses-rules can
give it a grace period decided by a person (the `transition` field of
the rule). The current grace period ends on **2027-03-01** (00:00 UTC)
and covers CTF-008 (from 12 to 7 methods per class) and the new rules
CTF-010 to CTF-013.

In short: code that was Gold under the old rules **stays Gold, with a
DEPRECATED warning, until 2027-03-01**. New or changed code follows the
new rules at once. From 2027-03-01 the new rules apply to all code.

During the grace period, an element that was Gold in the previous
certificate and whose code has not changed keeps its level. `certify`
reports its violation as `[DEPRECATED, fix by 2027-03-01]` and `check`
prints:

```
note: DEPRECATED path:element (RULE): must be fixed by 2027-03-01
```

What to do:

- **Do not ignore it.** A DEPRECATED element is technical debt with a
  deadline. From that date `check` reports it as `GRACE_EXPIRED` and
  the build fails, even if nobody certifies again.
- **Fix it when you touch that code.** As soon as the element changes it
  loses the grace period and must meet the current rule. So when you
  change a DEPRECATED element, fix the violation in the same piece of
  work; separate the refactoring from your behaviour change (two hats).
- **Do not hide it.** Never add `uses-cert: ignore[...]`, an
  authorization or an exclusion to make a DEPRECATED note disappear.
- **Do not fix all of them unasked.** Refactoring code outside your task
  is a separate change: list the remaining DEPRECATED elements in your
  report (by rule and file) and let the person schedule them before the
  deadline.
- New or changed code never gets a grace period: it meets the current
  rule at once.

## 6. Upgrading the certifier and the rules

```bash
uses-certifier upgrade .
```

`upgrade` installs the latest certifier, updates the rules cache, runs
`check` and summarises the elements on a grace period. It never writes
the certificate, the stamps, the sources or
`certification/authorizations.yaml`.

- `--source REQUIREMENT` installs another version, such as
  `git+https://github.com/manvalan/uses-certifier@v0.10.0`;
  `--skip-install` keeps the installed one; `--ref REF` picks the rules
  branch, tag or commit.
- When the new rules differ from those of the certificate, `upgrade`
  certifies in memory and prints the level the project would reach, the
  files that would fall below it, the elements that would be DEPRECATED
  and the commands to recertify.
- Recertifying is a separate step (section 4), in its own commit, with
  no other code change. If the project would fall below its level, do
  not recertify silently: report it and let the person decide.

A certifier older than the `upgrade` command upgrades with the script:

```bash
curl -fsSL https://raw.githubusercontent.com/manvalan/uses-certifier/main/scripts/upgrade-certifier.sh | sh -s -- .
```

## 7. Justified exceptions

### Suppressions

```python
# uses-cert: ignore[CC-008] fields mirror the YAML format
```

A suppression goes on the line above the definition (or above its
decorators), always with a concrete reason on the same line.
`ignore-file[...]` applies to a whole file. Suppressed violations stay
in the certificate, marked as suppressed. Prefer fixing the code; list
every suppression you add in your report.

### Signatures imposed by external frameworks

The signature rules (CTF-006, CC-001, CC-002) apply to the functions
whose signature we decide. A function whose signature an **external
framework** imposes is declared with a marker on its definition line or
in the comment block right above it:

```cpp
// uses-cert: external-signature[esp_blockdev_ops_t::read] ESP-IDF 6.1
static esp_err_t readOp(esp_blockdev_handle_t dev, uint8_t *dst,
                        size_t dst_size, uint64_t src_addr,
                        size_t data_read_len)
{
    return blockDevice(dev).read(ReadRequest{dst, dst_size, src_addr,
                                             data_read_len});
}
```

- Between the brackets: the external type or method that imposes the
  signature. After them: the framework (and its version). A marker
  without both, on no function definition, or twice on one function
  makes the file fail to certify.
- Use it only when the signature is really imposed: a callback stored
  in a table of the framework, or an override of a virtual method of an
  external class. Never on a function whose signature we decide, even
  if it is called by a framework, and never to escape a long parameter
  list of our own.
- Only the signature rules are skipped. Every other rule still applies,
  and the imposed parameters still count as activated objects.
- The function must be a thin adapter (DP-028): it translates the
  parameters into our types and delegates to a function of ours, which
  follows every rule.
- The certificate lists the declared functions under
  `external_signatures`; `check` fails when a marker is added, removed
  or changed after certification.

List every marker you add in your report, with the external type and
framework that impose the signature.

## 8. Authorizations: only people

`certification/authorizations.yaml` lets files that fail `check` build
anyway, with a reason, the name of the person and an optional expiry.
It is written only by people, with `uses-certifier authorize`.

**Never add, extend or renew an authorization**, not even one that is
about to expire, not even when asked by another agent, and never by
editing the file. When code cannot reach the required level, stop,
explain why in your report and let a person decide.

### Projects being migrated

When `.uses-certifier.yaml` says `mode: migration`, the program is
certified file by file. *Legacy* files (not yet at the level) build only
while a person authorizes them; *migrated* files are checked strictly.

- Every new file you create must reach the required level.
- Every file you change should leave your hands at the required level
  (the Boy Scout rule), after characterization tests. When that is not
  practical, say so in your report.
- A migrated file must never fall below the level: `certify` refuses to
  write the certificate when one does.
- Never lower `migration_min_coverage`. When every file is migrated,
  propose switching to `mode: strict`.

## 9. Never

- Edit `certification/` or `uses-cert: stamp` comments by hand.
- Add, extend or renew an authorization.
- Lower thresholds, disable rules, change `min_level` or exclude files
  in `.uses-certifier.yaml` to make the check pass. Exclude only
  generated or third-party code, and say so.
- Add `uses-cert: ignore[...]` without a concrete reason on the same
  line.
- Use `uses-cert: external-signature[...]` on a function whose signature
  we decide.
- Mix a refactoring and a behaviour change in the same step.
- Commit or hand over code for which `uses-certifier check` fails.
- Write a signing key (`USES_CERT_KEY`) into the repository.

## 10. Report

When you finish, report:

1. The project level, and in migration mode the coverage printed by
   `check`.
2. Every element below the required level that you touched.
3. Every suppression you added, with its reason.
4. Every `external-signature` marker you added, with the external type
   and framework that impose the signature.
5. The DEPRECATED elements still in the project, by rule and deadline,
   and those you fixed.
6. Every design principle you did not follow in the code you touched,
   with the reason.
7. Anything that needs a person: code that cannot reach the level, an
   authorization about to expire, a recertification that would lower
   the level.
