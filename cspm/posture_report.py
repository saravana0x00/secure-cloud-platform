"""Turn a Checkov JSON export into a risk-ranked security posture report in markdown.

WHAT THIS SCRIPT DOES
    Checkov is a scanner that reads Terraform files and checks them against security rules.
    It can save its results as a JSON file. This script reads that file and writes a short,
    readable markdown report with three parts:
        1. A scorecard: passed, failed and skipped checks for each module (folder).
        2. Open findings: the checks that failed, ordered so the riskiest categories come first.
        3. Accepted risks: the checks that were skipped on purpose, with the reason written
           in the code next to the resource.

HOW TO RUN IT
    python cspm/posture_report.py results_json.json -o report.md

EXIT CODE
    0 when no check failed, 1 when at least one failed. A pipeline can use this to fail a build.

IT USES ONLY PYTHON'S STANDARD LIBRARY, so nothing needs to be installed.
"""

# argparse reads options typed on the command line, such as the file name and -o.
import argparse

# json converts the text inside the Checkov results file into Python lists and dictionaries.
import json

# sys gives access to the program's standard output and lets us set the exit code.
import sys

# ---------------------------------------------------------------------------------------
# RISK CATEGORIES
# ---------------------------------------------------------------------------------------
# Open-source Checkov often leaves the "severity" field empty, so the findings cannot be
# ranked by severity. Instead, each check is placed in a category by looking for keywords
# in its name. The ORDER OF THIS LIST IS THE RANKING: the first category is the riskiest
# and appears first in the report. This is a heuristic (a rule of thumb). A short keyword
# can match inside a longer, unrelated word, so a check can end up in the wrong category.
CATEGORIES = [
    # Each entry is (category name, tuple of lowercase keywords that put a check in it).
    # Data that anyone on the internet can reach is the highest risk, so it is listed first.
    ("Public exposure", ("public", "anonymous")),
    # Missing or weak encryption comes next.
    ("Encryption", ("encrypt", "kms", "customer managed key", "tls", "https", "ssl")),
    # Who is allowed to do what: identities, roles, keys and permissions.
    ("Identity and access", ("iam", "identity", "role", "privilege", "rbac", "access key", "shared key", "sas", "permission")),
    # Missing logs make an incident impossible to investigate.
    ("Logging and audit", ("log", "audit")),
    # Network separation and firewalls.
    ("Network isolation", ("network", "security group", "private endpoint", "vpc", "subnet", "firewall")),
    # Resilience matters, but it is the least urgent category here.
    ("Recovery and resilience", ("versioning", "replication", "lifecycle", "backup", "soft delete", "purge", "recovery", "retention")),
]

# Any check whose name matches none of the keywords above is filed under this name.
OTHER = "Other"

# RANK maps each category name to its position: Public exposure = 0, Encryption = 1, and so on.
# Sorting by this number is what puts the riskiest findings at the top of the report.
RANK = {name: position for position, (name, _) in enumerate(CATEGORIES)}

# "Other" gets the last position, so uncategorised findings appear after all the others.
RANK[OTHER] = len(CATEGORIES)


def categorize(check_name):
    """Return the risk category for a check, based on keywords in its name."""
    # Lower-case the name once so that "Public" and "public" are treated the same.
    lowered = check_name.lower()
    # Go through the categories in ranking order and stop at the first one that matches.
    for name, words in CATEGORIES:
        # any(...) is True if at least one keyword appears anywhere inside the check name.
        if any(word in lowered for word in words):
            return name
    # No keyword matched, so the check goes into the catch-all category.
    return OTHER


def module_of(file_path):
    """Return the module (top-level folder) that a file belongs to, for grouping."""
    # Checkov reports paths like "/azure-baseline/main.tf". Windows may use backslashes,
    # so turn them into forward slashes first, then split the path into its parts.
    # The "if part" filter drops the empty piece that comes from the leading slash.
    parts = [part for part in file_path.replace("\\", "/").split("/") if part]
    # A path with a folder and a file name belongs to the folder (the first part).
    # A bare file name has no folder, so it is grouped under "(root)".
    return parts[0] if len(parts) > 1 else "(root)"


def load_runs(path):
    """Read the Checkov JSON file and return a list with one entry per scanned framework."""
    # Open the file as UTF-8 text. The "with" block closes the file automatically afterwards.
    with open(path, encoding="utf-8") as handle:
        # Parse the JSON text into Python lists and dictionaries.
        data = json.load(handle)
    # Checkov writes a single object when it scanned one framework (for example Terraform)
    # and a list of objects when it scanned several. Wrap a single object in a list so the
    # rest of the script can always loop over the result.
    return data if isinstance(data, list) else [data]


def collect(runs):
    """Group all results by module and keep only the fields the report needs.

    Returns a dictionary like:
        {"azure-baseline": {"passed": 30, "failed": [finding, ...], "skipped": [finding, ...]}}
    """
    # This dictionary is built up as the results are read. It starts empty.
    modules = {}
    # One "run" is the scan output for one framework, such as Terraform.
    for run in runs:
        # The results section holds the lists of passed, failed and skipped checks.
        # Use an empty dictionary if it is missing, so a malformed file cannot crash the script.
        results = run.get("results", {})
        # Go through the three kinds of result Checkov can report.
        for kind in ("passed_checks", "failed_checks", "skipped_checks"):
            # "or []" handles a section that is missing or null, so the loop simply does nothing.
            for check in results.get(kind) or []:
                # Find this module's entry, or create a new empty one the first time the module
                # is seen. setdefault returns the existing entry if one is already stored.
                entry = modules.setdefault(
                    module_of(check.get("file_path", "")),
                    {"passed": 0, "failed": [], "skipped": []},
                )
                # Passed checks only need counting. Their details are not used in the report.
                if kind == "passed_checks":
                    entry["passed"] += 1
                    # Skip the rest of this loop pass and move on to the next check.
                    continue
                # For failed and skipped checks, keep a small record of what the report needs.
                item = {
                    # The rule's ID, for example CKV_AWS_144.
                    "check_id": check.get("check_id", ""),
                    # The rule's description in plain English.
                    "check_name": check.get("check_name", ""),
                    # The resource that triggered the rule, for example aws_s3_bucket.data.
                    "resource": check.get("resource", ""),
                    # The risk category, worked out from the check name using the keywords above.
                    "category": categorize(check.get("check_name", "")),
                    # The severity Checkov gave, if any. It is often empty (None).
                    "severity": check.get("severity"),
                    # For a skipped check, the written reason from the "#checkov:skip" comment.
                    # (check.get("check_result") or {}) guards against a missing result block.
                    "reason": (check.get("check_result") or {}).get("suppress_comment", "").strip(),
                }
                # File the record under "failed" or "skipped" depending on the kind of result.
                entry["failed" if kind == "failed_checks" else "skipped"].append(item)
    # Hand back the grouped results.
    return modules


def cell(text):
    """Make text safe to place inside one cell of a markdown table."""
    # A pipe character would be read as the start of a new column, so escape it with a
    # backslash. A line break would split the table row in two, so replace it with a space.
    return str(text).replace("|", "\\|").replace("\n", " ")


def pass_rate(passed, failed, skipped):
    """Return the share of checks that passed, as a percentage string such as '94%'."""
    # Skipped checks are counted in the total but NOT as passes. Accepting a risk is a
    # legitimate decision, but it is not the same as meeting the control, and counting it
    # as a pass would make the number look better than the reality.
    total = passed + failed + skipped
    # Avoid dividing by zero when a module has no results at all.
    return "n/a" if total == 0 else f"{100 * passed / total:.0f}%"


def render(modules):
    """Build the whole report as one markdown string."""
    # The report is built as a list of lines and joined together at the end.
    lines = ["# Security posture report", ""]

    # ---- Section 1: the scorecard, one row per module ---------------------------------
    lines += ["## Scorecard", "", "| Module | Passed | Failed | Skipped | Pass rate |", "|---|---|---|---|---|"]
    # sorted(...) puts the modules in alphabetical order so the report is the same every run.
    for name in sorted(modules):
        m = modules[name]
        # The failed and skipped entries are lists, so their lengths are the counts.
        failed, skipped = len(m["failed"]), len(m["skipped"])
        # Add one table row for this module.
        lines.append(f"| {cell(name)} | {m['passed']} | {failed} | {skipped} | {pass_rate(m['passed'], failed, skipped)} |")

    # ---- Section 2: open findings, ranked by risk -------------------------------------
    # Flatten all failed findings from all modules into one list of (module, finding) pairs,
    # then sort it: first by category rank (riskiest first), then by module name, then by ID.
    # The sort order makes the report identical every time it is run on the same data.
    findings = sorted(
        ((name, item) for name, m in modules.items() for item in m["failed"]),
        key=lambda pair: (RANK[pair[1]["category"]], pair[0], pair[1]["check_id"]),
    )
    lines += ["", "## Open findings, highest risk first", ""]
    if findings:
        lines += ["| Category | Module | Check | Resource | Severity |", "|---|---|---|---|---|"]
        for name, item in findings:
            # "not set" is shown when Checkov gave no severity, which keeps the cell readable.
            lines.append(
                f"| {cell(item['category'])} | {cell(name)} | {cell(item['check_id'])}: {cell(item['check_name'])} "
                f"| {cell(item['resource'])} | {cell(item['severity'] or 'not set')} |"
            )
    else:
        # Say so explicitly. An empty section would look like something went wrong.
        lines.append("None.")

    # ---- Section 3: accepted risks, with the written reasons --------------------------
    # Same flattening as above for the skipped checks, sorted by module, check ID and resource.
    accepted = sorted(
        ((name, item) for name, m in modules.items() for item in m["skipped"]),
        key=lambda pair: (pair[0], pair[1]["check_id"], pair[1]["resource"]),
    )
    lines += ["", "## Accepted risks", ""]
    if accepted:
        lines += ["| Module | Check | Resource | Reason |", "|---|---|---|---|"]
        for name, item in accepted:
            # A skip with no written reason is itself worth noticing, so say so in the report.
            lines.append(
                f"| {cell(name)} | {cell(item['check_id'])} | {cell(item['resource'])} "
                f"| {cell(item['reason'] or 'no reason recorded')} |"
            )
    else:
        lines.append("None.")

    # ---- Section 4: how the numbers were produced, and what they do not show ----------
    lines += [
        "",
        "## Method and limits",
        "",
        "- Findings are ranked by category using keywords in the check name, because severity is often not set. "
        "This is a heuristic and can misfile a check.",
        "- The pass rate counts skipped checks as not passed: accepting a risk is a decision, not meeting the control.",
        "- This reads a static scan of the Terraform code. It says nothing about what is actually deployed.",
        # An empty string at the end adds a final line break after the last bullet.
        "",
    ]
    # Join all the lines with line breaks to produce one block of markdown text.
    return "\n".join(lines)


def main():
    """Read the command line, build the report, output it, and return the exit code."""
    # Describe the command line options. argparse also creates the --help text from these.
    parser = argparse.ArgumentParser(description="Risk-ranked posture report from Checkov JSON.")
    # The first argument is required: the path to the Checkov JSON file.
    parser.add_argument("results", help="path to a Checkov JSON export")
    # The output file is optional. Without -o, the report is printed to the screen.
    parser.add_argument("-o", "--output", help="write the report to this file instead of printing it")
    # Read what was actually typed on the command line.
    args = parser.parse_args()

    # Step 1: read the file and group the results by module.
    modules = collect(load_runs(args.results))
    # Step 2: turn the grouped results into markdown text.
    report = render(modules)
    # Step 3: write the report to a file if -o was given, otherwise print it.
    if args.output:
        # UTF-8 keeps any special characters in resource names intact on Windows.
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(report)
    else:
        sys.stdout.write(report)

    # Exit code 1 if any module has at least one failed check, otherwise 0.
    # In report mode a pipeline can use this to fail a build on open findings.
    return 1 if any(m["failed"] for m in modules.values()) else 0


# This block runs only when the file is started directly (python posture_report.py ...),
# and not when another file imports it, for example in a test.
if __name__ == "__main__":
    # Run main() and pass its return value to the operating system as the exit code.
    sys.exit(main())