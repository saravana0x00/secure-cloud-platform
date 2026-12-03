"""Unit tests for posture_report.py.

WHAT A UNIT TEST IS
    A unit test is a small function that runs a piece of code with a known input and checks that
    the output is what we expect. If the code is later changed in a way that breaks the
    expected behaviour, the test fails and the pull request cannot be merged.

HOW PYTEST FINDS AND RUNS THESE TESTS
    pytest looks for files named test_*.py, and inside them for functions whose names start
    with "test_". It runs each one. A test passes if it finishes without an error, and fails
    if an "assert" line inside it turns out to be false.

THESE TESTS NEED NO SCANNER AND NO NETWORK
    Each test builds a small Checkov-style result in memory (or in a temporary file) and checks
    what the script does with it. They run in a fraction of a second.
"""

# json is used to write sample Checkov results to a temporary file, and to read them back.
import json

# sys lets one test replace the command line the script sees (sys.argv).
import sys

# Import the script under test and give it the short name "report".
# This works because the script sits in the same folder as this file.
import posture_report as report


# ---------------------------------------------------------------------------------------
# HELPER FUNCTIONS (these are not tests, because their names do not start with "test_")
# ---------------------------------------------------------------------------------------

def check(check_id, name, file_path, resource, reason=None, severity=None):
    """Build one result in the shape Checkov uses, with only the fields the script reads.

    If a reason is given, the result is built as a SKIPPED check carrying that written reason.
    Without a reason, it is built as a PASSED check.
    """
    # Choose the result label: "SKIPPED" when a reason was given (even an empty one), else "PASSED".
    # "is not None" matters here: an empty string "" is still a skip, just one with no reason.
    result = {"result": "SKIPPED" if reason is not None else "PASSED"}
    # Only skipped checks carry the written justification, stored under "suppress_comment".
    if reason is not None:
        result["suppress_comment"] = reason
    # Return the check as a dictionary with the same field names Checkov uses in its JSON file.
    return {
        "check_id": check_id,        # the rule's ID, for example CKV_AWS_144
        "check_name": name,          # the rule's description in plain English
        "file_path": file_path,      # which file the resource is in, used to find the module
        "resource": resource,        # the resource that triggered the rule
        "severity": severity,        # usually None, because Checkov often leaves it empty
        "check_result": result,      # the result label and, for a skip, the written reason
    }


def run(passed=(), failed=(), skipped=()):
    """Wrap lists of results in the structure of one Checkov run (one scanned framework)."""
    return {
        # Checkov names the framework that was scanned; here it is always Terraform.
        "check_type": "terraform",
        # The three result lists. list(...) turns the default empty tuples into real lists.
        "results": {
            "passed_checks": list(passed),
            "failed_checks": list(failed),
            "skipped_checks": list(skipped),
        },
    }


# ---------------------------------------------------------------------------------------
# TESTS FOR categorize(): does a check name land in the right risk category?
# ---------------------------------------------------------------------------------------

def test_public_access_is_public_exposure():
    # The word "public" in a check name should put it in the highest-risk category.
    assert report.categorize("S3 Bucket allows public READ access") == "Public exposure"


def test_encryption_check_is_encryption():
    # "encrypted" and "KMS" are keywords for the Encryption category.
    assert report.categorize("Ensure the bucket is encrypted with KMS") == "Encryption"


def test_unmatched_check_goes_to_other():
    # A name with none of the known keywords must fall into the catch-all category.
    assert report.categorize("Ensure something unrelated is set") == report.OTHER


def test_public_exposure_ranks_above_encryption_and_other_ranks_last():
    # RANK holds each category's position. A lower number means higher risk, shown first.
    assert report.RANK["Public exposure"] < report.RANK["Encryption"]
    # "Other" must have the largest number, so uncategorised findings appear after all others.
    assert report.RANK[report.OTHER] == max(report.RANK.values())


# ---------------------------------------------------------------------------------------
# TESTS FOR module_of(): is a file path turned into the right module name?
# ---------------------------------------------------------------------------------------

def test_module_is_the_first_folder():
    # Checkov reports paths that start with a slash; the first folder is the module name.
    assert report.module_of("/azure-baseline/main.tf") == "azure-baseline"


def test_module_handles_windows_backslashes():
    # On Windows the path may use backslashes. The function must treat them like slashes.
    # The doubled backslash is how Python writes one literal backslash inside a string.
    assert report.module_of("\\aws-landing-zone\\s3.tf") == "aws-landing-zone"


def test_file_without_a_folder_is_root():
    # A bare file name has no folder to group by, so it is placed under "(root)".
    assert report.module_of("main.tf") == "(root)"


# ---------------------------------------------------------------------------------------
# TESTS FOR pass_rate() and cell(): small formatting helpers
# ---------------------------------------------------------------------------------------

def test_pass_rate_counts_skipped_as_not_passed():
    # 52 of 56 checks passed, so 93 percent. If skipped checks were counted as passes,
    # the answer would be 100 percent, which would hide the accepted risks.
    assert report.pass_rate(52, 0, 4) == "93%"


def test_pass_rate_with_no_checks_is_not_applicable():
    # With no checks at all there is nothing to divide by, so the function must not crash.
    assert report.pass_rate(0, 0, 0) == "n/a"


def test_cell_escapes_pipes_and_line_breaks():
    # A pipe would start a new table column, and a line break would split the row.
    # "\\|" is a backslash followed by a pipe; the line break becomes a space.
    assert report.cell("a|b\nc") == "a\\|b c"


# ---------------------------------------------------------------------------------------
# TESTS FOR load_runs(): reading the Checkov JSON file
# tmp_path is a pytest feature: it gives each test its own empty temporary folder,
# which pytest deletes later, so nothing is left behind.
# ---------------------------------------------------------------------------------------

def test_load_runs_wraps_a_single_object_in_a_list(tmp_path):
    # Build a path inside the temporary folder and write one run (not a list) into it.
    path = tmp_path / "single.json"
    path.write_text(json.dumps(run()), encoding="utf-8")
    # The script must still return a list, so later code can always loop over the result.
    assert len(report.load_runs(str(path))) == 1


def test_load_runs_keeps_a_list_as_it_is(tmp_path):
    # When Checkov scans several frameworks, the file holds a list; two runs in means two out.
    path = tmp_path / "multi.json"
    path.write_text(json.dumps([run(), run()]), encoding="utf-8")
    assert len(report.load_runs(str(path))) == 2


# ---------------------------------------------------------------------------------------
# TESTS FOR collect(): grouping results by module
# ---------------------------------------------------------------------------------------

def test_collect_groups_counts_by_module():
    # Two passed checks in two different modules, plus one failed check in the first module.
    modules = report.collect([
        run(
            passed=[check("A", "Ensure encryption", "/aws/s3.tf", "r1"),
                    check("B", "Ensure https", "/azure/main.tf", "r2")],
            failed=[check("C", "Bucket allows public access", "/aws/s3.tf", "r3")],
        )
    ])
    # The "aws" module should have one pass and one failure, and "azure" one pass.
    assert modules["aws"]["passed"] == 1
    assert len(modules["aws"]["failed"]) == 1
    assert modules["azure"]["passed"] == 1


def test_collect_keeps_the_written_reason_for_a_skip():
    # The reason is written with extra spaces around it, as if typed carelessly.
    modules = report.collect([
        run(skipped=[check("D", "Ensure replication", "/aws/s3.tf", "r4", reason="  too costly  ")])
    ])
    # The script must keep the reason and trim the spaces off both ends.
    assert modules["aws"]["skipped"][0]["reason"] == "too costly"


def test_collect_tolerates_missing_sections():
    # A run with no "results" section at all must not crash the script.
    # With nothing to group, the result is simply an empty dictionary.
    assert report.collect([{"check_type": "terraform"}]) == {}


# ---------------------------------------------------------------------------------------
# TESTS FOR render(): the markdown text of the report
# ---------------------------------------------------------------------------------------

def test_render_shows_none_when_nothing_failed_or_was_accepted():
    # One passed check and nothing else.
    modules = report.collect([run(passed=[check("A", "Ensure encryption", "/aws/s3.tf", "r1")])])
    text = report.render(modules)
    # The scorecard heading must be present.
    assert "## Scorecard" in text
    # "None." appears twice: once under open findings and once under accepted risks.
    assert text.count("None.") == 2


def test_render_ranks_public_exposure_before_logging():
    # Two failed checks are given in the "wrong" order: logging first, public exposure second.
    modules = report.collect([
        run(failed=[
            check("L", "Ensure logging is enabled", "/aws/s3.tf", "r1"),
            check("P", "Bucket allows public access", "/aws/s3.tf", "r2"),
        ])
    ])
    text = report.render(modules)
    # In the report text, the higher-risk category must appear earlier (lower position).
    assert text.index("Public exposure") < text.index("Logging and audit")


def test_render_reports_a_skip_without_a_reason():
    # A skip whose written reason is empty is itself a finding worth noticing.
    modules = report.collect([run(skipped=[check("D", "Ensure replication", "/aws/s3.tf", "r4", reason="")])])
    assert "no reason recorded" in report.render(modules)


# ---------------------------------------------------------------------------------------
# TESTS FOR main(): the command-line behaviour and the exit code
# monkeypatch is a pytest feature that replaces a value for one test and puts it back after.
# ---------------------------------------------------------------------------------------

def write_results(tmp_path, failed):
    """Write a small Checkov results file into the temporary folder and return its path."""
    path = tmp_path / "results.json"
    path.write_text(
        # One run with one passed check, plus whatever failed checks the test asks for.
        json.dumps([run(
            passed=[check("A", "Ensure encryption", "/aws/s3.tf", "r1")],
            failed=failed,
        )]),
        encoding="utf-8",
    )
    return path


def test_main_exits_zero_when_nothing_failed(tmp_path, monkeypatch):
    # No failed checks in the input file.
    path = write_results(tmp_path, failed=[])
    # Pretend the script was started from the command line with the file and "-o out.md".
    monkeypatch.setattr(sys, "argv", ["posture_report.py", str(path), "-o", str(tmp_path / "out.md")])
    # Exit code 0 means "nothing failed", which lets a pipeline carry on.
    assert report.main() == 0
    # The report file must also have been written, and must start with the report title.
    assert "Security posture report" in (tmp_path / "out.md").read_text(encoding="utf-8")


def test_main_exits_one_when_a_check_failed(tmp_path, monkeypatch):
    # One failed check in the input file.
    path = write_results(tmp_path, failed=[check("P", "Bucket allows public access", "/aws/s3.tf", "r2")])
    monkeypatch.setattr(sys, "argv", ["posture_report.py", str(path), "-o", str(tmp_path / "out.md")])
    # Exit code 1 means "something failed", which lets a pipeline stop the build.
    assert report.main() == 1