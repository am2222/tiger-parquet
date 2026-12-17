"""The script that turns three failed days into one GitHub issue, run with a stand-in for `gh`."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / ".github/scripts/report.sh"
GH = """#!/usr/bin/env bash
while [ $# -gt 0 ]; do
  case "$1" in --jq) jq=$2; shift ;; *) args+=("$1") ;; esac
  shift
done
case "${args[0]} ${args[1]}" in
  "issue list") echo "$ISSUES" | command jq -r "$jq" ;;
  "run list") echo "$RUNS" | command jq -r "$jq" ;;
  "run view") echo "$JOBS" | command jq -r "$jq" ;;
  *) echo "${args[@]}" >> "$CALLS" ;;
esac
"""
OPEN = '[{"number": 7, "title": "Daily build keeps failing"}]'
FAILED = '{"conclusion": "failure"}'
GOOD = '{"conclusion": "success"}'

pytestmark = pytest.mark.skipif(shutil.which("jq") is None, reason="needs jq")


def report(tmp_path, result, runs="[]", issues="[]"):
    gh = tmp_path / "gh"
    gh.write_text(GH)
    gh.chmod(0o755)
    calls = tmp_path / "calls"
    calls.touch()
    env = {
        **os.environ,
        "PATH": f"{tmp_path}:{os.environ['PATH']}",
        "CALLS": str(calls),
        "RESULT": result,
        "RUNS": runs,
        "ISSUES": issues,
        "JOBS": '{"jobs": [{"name": "publish (tract)", "url": "u", "conclusion": "failure"},'
        ' {"name": "publish (state)", "url": "u", "conclusion": "success"}]}',
        "GITHUB_REPOSITORY": "o/r",
        "GITHUB_RUN_ID": "1",
        "GITHUB_SERVER_URL": "https://github.com",
    }
    subprocess.run([SCRIPT], env=env, check=True)
    return calls.read_text()


def test_the_third_failed_day_opens_an_issue_naming_what_failed(tmp_path):
    calls = report(tmp_path, "failure", f"[{FAILED}, {FAILED}]")
    assert calls.startswith("issue create") and "publish (tract)" in calls and "publish (state)" not in calls


@pytest.mark.parametrize("runs", ["[]", f"[{FAILED}]", f"[{FAILED}, {GOOD}]", f"[{GOOD}, {FAILED}]"])
def test_fewer_failed_days_stay_quiet(tmp_path, runs):
    assert report(tmp_path, "failure", runs) == ""


def test_an_open_issue_is_not_repeated(tmp_path):
    assert report(tmp_path, "failure", f"[{FAILED}, {FAILED}]", OPEN) == ""


def test_a_failure_to_list_the_datasets_counts(tmp_path):
    assert report(tmp_path, "skipped", f"[{FAILED}, {FAILED}]").startswith("issue create")


def test_a_good_run_closes_the_issue(tmp_path):
    assert report(tmp_path, "success", issues=OPEN).startswith("issue close 7")
    (tmp_path / "calls").unlink()
    assert report(tmp_path, "success") == ""
