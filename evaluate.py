"""Evaluate gemaraproj/go-gemara against go-gemara-ci-controls.yaml and write a Gemara EvaluationLog.

Every assessment requirement in the control catalog is checked through the public GitHub REST API.
Set GITHUB_TOKEN for a higher rate limit. Output: logs/evaluation-log.yaml

    python evaluate.py
"""

import base64
import datetime
import json
import os
import re
import urllib.request

import yaml

REPO = "gemaraproj/go-gemara"
ORG_DOT_GITHUB = "gemaraproj/.github"
HERE = os.path.dirname(os.path.abspath(__file__))
OSI = {"Apache-2.0", "MIT", "BSD-2-Clause", "BSD-3-Clause", "MPL-2.0", "GPL-2.0", "GPL-3.0", "LGPL-3.0", "ISC"}


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def api(path):
    req = urllib.request.Request("https://api.github.com/" + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "gemara-dogfood-evaluate"})
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def file_exists(repo, *paths):
    return [p for p in paths if api(f"repos/{repo}/contents/{p}") is not None]


def workflows():
    out = {}
    for f in api(f"repos/{REPO}/contents/.github/workflows") or []:
        if f["name"].endswith((".yml", ".yaml")):
            text = base64.b64decode(api(f["url"].split("api.github.com/", 1)[1])["content"]).decode()
            out[f["name"]] = yaml.safe_load(text) or {}
    return out


def triggers(wf):
    on = wf.get("on", wf.get(True))  # PyYAML reads a bare `on:` key as True
    if isinstance(on, str):
        return {on}
    return set(on or [])


class Check:
    """Runs one assessment requirement and records it as an AssessmentLog."""

    def __init__(self, ar, plan, description, applicability):
        self.ar, self.plan, self.description, self.applicability = ar, plan, description, applicability
        self.steps, self.evidence = [], []

    def run(self, fn):
        start = now()
        result, message = fn(self)
        return {
            "requirement": {"reference-id": "GEMARA.GOSDK.CI", "entry-id": self.ar},
            "plan": {"reference-id": "GEMARA.GOSDK.POL", "entry-id": self.plan},
            "description": self.description,
            "result": result,
            "message": message,
            "applicability": self.applicability,
            "steps": self.steps,
            "steps-executed": len(self.steps),
            "start": start,
            "end": now(),
            "confidence-level": "High",
            "evidence": self.evidence,
        }

    def proof(self, eid, payload, description):
        self.evidence.append({"id": eid, "type": "GitHub REST API response", "collected-at": now(),
                              "payload": payload, "description": description})


def main():
    rules = api(f"repos/{REPO}/rules/branches/main") or []
    types = sorted({r["type"] for r in rules})
    checks = [c for r in rules if r["type"] == "required_status_checks"
              for c in r["parameters"]["required_status_checks"]]
    contexts = [c["context"] for c in checks]
    wfs = workflows()
    release = api(f"repos/{REPO}/releases/latest") or {}
    repo = api(f"repos/{REPO}")
    main_sha = api(f"repos/{REPO}/commits/main")["sha"]

    def ar_ci01_1(c):
        c.steps += ["Read the repository rules that apply to main", "Look for pull_request, non_fast_forward and deletion rules"]
        c.proof("EV-CI01-1", {"rule-types": types}, "Rule types active on main")
        missing = [t for t in ("pull_request", "non_fast_forward", "deletion") if t not in types]
        return ("Failed", f"Missing rules: {', '.join(missing)}") if missing else \
            ("Passed", "main requires pull requests and blocks force pushes and deletion")

    def ar_ci01_2(c):
        c.steps += ["Read the required_status_checks rule on main"]
        c.proof("EV-CI01-2", {"required-status-checks": contexts}, "Required status checks on main")
        return ("Passed", f"Required checks: {', '.join(contexts)}") if contexts else ("Failed", "No required status checks")

    def ar_ci02_1(c):
        c.steps += ["Read every workflow", "Find one triggered by pull_request that runs the Go test suite"]
        hits = [n for n, wf in wfs.items() if "pull_request" in triggers(wf)
                and re.search(r"go test|make test", json.dumps(wf))]
        c.proof("EV-CI02-1", {"workflows": sorted(wfs), "pull-request-test-workflows": hits}, "Workflows and the ones that test pull requests")
        return ("Passed", f"Tests run on pull requests in {', '.join(hits)}") if hits else ("Failed", "No workflow tests pull requests")

    def ar_ci02_2(c):
        c.steps += ["Read the required status checks on main", "Look for a DCO check"]
        c.proof("EV-CI02-2", {"required-status-checks": contexts}, "Required status checks on main")
        return ("Passed", "DCO is a required status check") if "DCO" in contexts else ("Failed", "DCO is not required")

    def ar_ci03_1(c):
        c.steps += ["Read every workflow", "Check for permissions at workflow level or on every job"]
        bad = [n for n, wf in wfs.items() if "permissions" not in wf
               and not all("permissions" in j for j in (wf.get("jobs") or {}).values())]
        c.proof("EV-CI03-1", {"workflows": sorted(wfs), "without-permissions": bad}, "Workflows that leave token permissions at the default")
        return ("Failed", f"No permissions set in {', '.join(bad)}") if bad else ("Passed", f"All {len(wfs)} workflows declare permissions")

    def ar_ci04_1(c):
        tag = release.get("tag_name", "")
        c.steps += ["Read the latest release", "Check its tag is a semantic version"]
        c.proof("EV-CI04-1", {"tag": tag, "url": release.get("html_url", "")}, "Latest release")
        return ("Passed", f"Latest release {tag} has a semantic version tag") if re.fullmatch(r"v?\d+\.\d+\.\d+", tag) \
            else ("Failed", f"Tag {tag!r} is not a semantic version")

    def ar_ci04_2(c):
        body = release.get("body") or ""
        c.steps += ["Read the latest release notes"]
        c.proof("EV-CI04-2", {"tag": release.get("tag_name", ""), "notes-length": len(body)}, "Length of the latest release notes")
        return ("Passed", "The latest release has change notes") if body.strip() else ("Failed", "The latest release has no notes")

    def ar_ci05_1(c):
        tag = release.get("tag_name", "")
        ref = api(f"repos/{REPO}/git/ref/tags/{tag}") or {}
        kind = (ref.get("object") or {}).get("type")
        verified = False
        if kind == "tag":
            verified = bool((api(f"repos/{REPO}/git/tags/{ref['object']['sha']}") or {}).get("verification", {}).get("verified"))
        assets = [a["name"] for a in release.get("assets", [])]
        signed_assets = [a for a in assets if re.search(r"\.(sig|asc|pem|sigstore(\.json)?|intoto\.jsonl)$", a)]
        c.steps += ["Read the latest release tag object", "Check for a verified tag signature", "Look for signature or provenance assets"]
        c.proof("EV-CI05-1", {"tag": tag, "tag-object-type": kind, "tag-signature-verified": verified,
                              "assets": assets, "signature-assets": signed_assets}, "Signature state of the latest release")
        if verified or signed_assets:
            return "Passed", f"{tag} is verifiable"
        return "Failed", f"{tag} is a {'lightweight' if kind == 'commit' else 'unsigned'} tag with no signature or signed manifest"

    def ar_ci06_1(c):
        spdx = (repo.get("license") or {}).get("spdx_id")
        found = file_exists(REPO, "LICENSE", "LICENSE.md", "COPYING")
        c.steps += ["Read the detected license", "Look for a LICENSE or COPYING file"]
        c.proof("EV-CI06-1", {"spdx": spdx, "files": found}, "License detection")
        return ("Passed", f"{spdx} in {found[0]}") if found and spdx in OSI else ("Failed", f"License {spdx}, files {found}")

    def ar_ci06_2(c):
        found = file_exists(REPO, "CONTRIBUTING.md", ".github/CONTRIBUTING.md", "docs/CONTRIBUTING.md")
        c.steps += ["Look for a contribution guide"]
        c.proof("EV-CI06-2", {"files": found}, "Contribution guide files")
        return ("Passed", f"Found {found[0]}") if found else ("Failed", "No contribution guide")

    def ar_ci06_3(c):
        local = file_exists(REPO, "SECURITY.md", ".github/SECURITY.md", "docs/SECURITY.md")
        org = file_exists(ORG_DOT_GITHUB, "SECURITY.md")
        c.steps += ["Look for SECURITY.md in the repository", "Look for SECURITY.md in the organization .github repository"]
        c.proof("EV-CI06-3", {"repository": local, "organization": [f"{ORG_DOT_GITHUB}/{p}" for p in org]}, "Security policy files")
        if local:
            return "Passed", f"Found {local[0]}"
        if org:
            return "Passed", f"No SECURITY.md in the repository; the organization policy {ORG_DOT_GITHUB}/SECURITY.md applies"
        return "Failed", "No security policy found"

    change, release_app = ["GEMARA.GOSDK.CI.APP.CHANGE"], ["GEMARA.GOSDK.CI.APP.RELEASE"]
    plan = {
        "CI01": ("Changes reach main only through checked pull requests", [
            ("GEMARA.GOSDK.CI01.AR01", "GEMARA.GOSDK.POL.AP01", "Pull requests required, no force push or deletion", change, ar_ci01_1),
            ("GEMARA.GOSDK.CI01.AR02", "GEMARA.GOSDK.POL.AP02", "Status checks required before merge", change, ar_ci01_2)]),
        "CI02": ("Tests and sign-off on every change", [
            ("GEMARA.GOSDK.CI02.AR01", "GEMARA.GOSDK.POL.AP03", "Go tests run on pull requests", change, ar_ci02_1),
            ("GEMARA.GOSDK.CI02.AR02", "GEMARA.GOSDK.POL.AP04", "DCO is a required check", change, ar_ci02_2)]),
        "CI03": ("Workflows declare their permissions", [
            ("GEMARA.GOSDK.CI03.AR01", "GEMARA.GOSDK.POL.AP05", "Every workflow sets permissions", change, ar_ci03_1)]),
        "CI04": ("Releases are identifiable and documented", [
            ("GEMARA.GOSDK.CI04.AR01", "GEMARA.GOSDK.POL.AP06", "Latest release has a semantic version", release_app, ar_ci04_1),
            ("GEMARA.GOSDK.CI04.AR02", "GEMARA.GOSDK.POL.AP07", "Latest release has notes", release_app, ar_ci04_2)]),
        "CI05": ("Releases can be verified", [
            ("GEMARA.GOSDK.CI05.AR01", "GEMARA.GOSDK.POL.AP08", "Latest release is signed", release_app, ar_ci05_1)]),
        "CI06": ("License, contribution guide and security contacts are published", [
            ("GEMARA.GOSDK.CI06.AR01", "GEMARA.GOSDK.POL.AP09", "OSI license file", release_app, ar_ci06_1),
            ("GEMARA.GOSDK.CI06.AR02", "GEMARA.GOSDK.POL.AP10", "Contribution guide", release_app, ar_ci06_2),
            ("GEMARA.GOSDK.CI06.AR03", "GEMARA.GOSDK.POL.AP11", "Security policy with contacts", release_app, ar_ci06_3)]),
    }

    evaluations = []
    for cid, (name, ars) in plan.items():
        logs = [Check(ar, p, d, app).run(fn) for ar, p, d, app, fn in ars]
        results = {lg["result"] for lg in logs}
        result = "Failed" if "Failed" in results else "Passed"
        failed = [lg["requirement"]["entry-id"] for lg in logs if lg["result"] == "Failed"]
        evaluations.append({
            "name": name, "result": result,
            "message": f"Failed: {', '.join(failed)}" if failed else f"All {len(logs)} requirements passed",
            "control": {"reference-id": "GEMARA.GOSDK.CI", "entry-id": f"GEMARA.GOSDK.{cid}"},
            "assessment-logs": logs,
        })

    stamp = now()
    log = {
        "metadata": {
            "id": "GEMARA.GOSDK.EVAL", "type": "EvaluationLog", "gemara-version": "1.6.0",
            "description": f"Evaluation of {REPO} against the go-gemara CI and release controls.",
            "version": stamp[:10], "date": stamp,
            "author": {"id": "evaluate-py", "name": "evaluate.py", "type": "Software",
                       "uri": "https://github.com/bhuvan-somisetty/gemara-dogfood-go-sdk/blob/main/evaluate.py"},
            "mapping-references": [
                {"id": "GEMARA.GOSDK.CI", "title": "go-gemara CI and Release Controls", "version": "0.1.0",
                 "url": "https://github.com/bhuvan-somisetty/gemara-dogfood-go-sdk/releases/download/v0.3.0/go-gemara-ci-controls.yaml"},
                {"id": "GEMARA.GOSDK.POL", "title": "go-gemara SDK Delivery Policy", "version": "0.1.0",
                 "url": "https://github.com/bhuvan-somisetty/gemara-dogfood-go-sdk/releases/download/v0.3.0/go-gemara-policy.yaml"},
            ],
        },
        "target": {"id": REPO, "name": "go-gemara", "type": "Software", "version": main_sha,
                   "uri": f"https://github.com/{REPO}", "environment": "main branch"},
        "result": "Failed" if any(e["result"] == "Failed" for e in evaluations) else "Passed",
        "evaluations": evaluations,
    }
    os.makedirs(os.path.join(HERE, "logs"), exist_ok=True)
    with open(os.path.join(HERE, "logs", "evaluation-log.yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write("# Written by evaluate.py. Do not edit by hand.\n")
        yaml.safe_dump(log, f, sort_keys=False, allow_unicode=True, width=110)
    for e in evaluations:
        print(f"{e['result']:7} {e['control']['entry-id']}  {e['message']}")


if __name__ == "__main__":
    main()
