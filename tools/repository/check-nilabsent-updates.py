"""Notify maintainers when Nilabsent changes, without importing upstream code."""
import json
import os
import subprocess
from pathlib import Path


def api(endpoint, *options):
    output = subprocess.check_output(["gh", "api", *options, endpoint], text=True)
    return json.loads(output)


def main():
    repository = os.environ["GITHUB_REPOSITORY"]
    baseline = json.loads(Path(".internal/firmware/dependencies/manifests/nilabsent-watch.json").read_text())
    source = "nilabsent/padavan-ng"
    builder = "nilabsent/padavan-ng-builder"
    head = api(f"repos/{source}/commits/master")["sha"]
    release = api(f"repos/{builder}/releases/latest")
    tag = release["tag_name"]
    title = f"Nilabsent update: {head[:12]} / {tag}"
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as summary:
        summary.write(f"- Source revision: `{head}`\n- Builder release: `{tag}`\n")
    if (head, tag) == (baseline["source_revision"], baseline["builder_release"]):
        return

    pages = api(f"repos/{repository}/issues?state=all&per_page=100", "--paginate", "--slurp")
    if any(issue["title"] == title and "pull_request" not in issue for page in pages for issue in page):
        return
    body = (
        f"Source revision: https://github.com/{source}/commit/{head}\n\n"
        f"Changes from reviewed source: https://github.com/{source}/compare/{baseline['source_revision']}...{head}\n\n"
        f"Builder release: https://github.com/{builder}/releases/tag/{tag}\n\n"
        "Review for WR1200JS first. Promote only verified updates to recipient boards."
    )
    subprocess.run(
        ["gh", "api", "--method", "POST", f"repos/{repository}/issues", "--input", "-"],
        input=json.dumps({"title": title, "body": body}), text=True, check=True,
        stdout=subprocess.DEVNULL,
    )


if __name__ == "__main__":
    main()
