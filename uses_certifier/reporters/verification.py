# uses-cert: stamp-file GOLD D265-5A69-1CE5-1A43
"""Console report of a verification: notes, problems and outcome."""


# uses-cert: stamp GOLD 9B1C-B2DC-D368-E2EF
def _print_notes(result):
    """Notes and whole-certificate problems of a verification."""
    for note in result.notes:
        print(f"note: {note}")
    if not result.certificate_ok:
        print("CERTIFICATE ID DOES NOT MATCH ITS CONTENT")
    if not result.coverage_ok:
        print("MIGRATION COVERAGE BELOW THE REQUIRED MINIMUM")


# uses-cert: stamp GOLD 2A84-1AAE-BAAF-A125
def print_verify(result):
    """Print the outcome of a verification."""
    _print_notes(result)
    for kind, name, grant in result.authorized:
        print(f"AUTHORIZED   {kind} {name}: {grant.describe()}")
    for kind, names in result.problems.items():
        for name in names:
            print(f"{kind.upper():<12} {name}")
    counts = ", ".join(f"{kind}: {len(names)}"
                       for kind, names in result.problems.items())
    status = "OK" if result.ok else "FAILED"
    print(f"Certification check {status}. Valid: {result.valid}, {counts}, "
          f"authorized: {len(result.authorized)}")
