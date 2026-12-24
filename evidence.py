"""Replay a reviewed public query. No feed values enter the Knolo processes."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
RULESET = "57843d96bb3ba5f8ed741b115bd6d226f46734b71ddab3a76db5b55546745d96"
ROUTES = {"DECIMAL": "decimal", "WIDTH": "separator", "HEADER": "separator",
          "OK": "separator", "CSV_SYNTAX": "multiline"}


# Exact sentences in the reviewed notes. Avoid echoing example cell values.
EXCERPTS = {
    "decimal": "In the example feed the amount column uses a decimal comma with exactly two fractional digits and no grouping.",
    "separator": "Accept a delimiter only when the parsed header matches the expected names in order and each record has that width.",
    "multiline": "A literal double quote inside this feed is written twice.",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition):
    if not condition:
        raise ValueError("Evidence mismatch")


def replay(rule_id):
    raw = (ROOT / "rules.json").read_bytes()
    require(digest(raw) == RULESET)
    ruleset = json.loads(raw)
    rule, pin = ruleset["rules"][rule_id], ruleset["pack"]
    image = ROOT / "proof/files.v5"
    bundle = ROOT / rule["bundle"]
    note = (ROOT / rule["note"]).read_bytes()
    data = bundle.read_bytes()
    require(digest(image.read_bytes()) == pin["byteSha256"])
    require(digest(note) == rule["noteSha256"])
    require(digest(data) == rule["bundleSha256"])
    record = json.loads(data)["receipt"]
    require(record["query"] == rule["query"])
    require(record["returned"][0]["objectId"] == rule["objectId"])
    require(record["queryResult"]["hits"][0]["objectId"] == rule["objectId"])

    def cli(action):
        result = subprocess.run([ROOT / "node_modules/.bin/knolo", "receipt", action,
                                 bundle, "--pack", image], check=True, timeout=15,
                                stdin=subprocess.DEVNULL, capture_output=True)
        return json.loads(result.stdout)

    verified = cli("verify")
    require(verified["ok"] is True and verified["decision"] == "allow")
    require(verified["integrity"] == "record-and-replay")
    require(verified["receiptId"] == record["receiptId"])
    require(all(verified[key] == value for key, value in pin.items()))
    citation = cli("cite")
    require(citation["version"] == "knolo-verified-answer-v1")
    require(citation["pack"] == pin)
    require(citation["bundleSha256"] == "sha256-" + rule["bundleSha256"])
    require(EXCERPTS[rule_id].encode() in note)
    return dict(status="VERIFIED_RETRIEVAL", rule=rule_id, query=rule["query"],
                note=rule["note"], excerpt=EXCERPTS[rule_id],
                objectId=rule["objectId"], receipt=rule["bundle"], citation=citation)


def explain(code):
    if code not in ROUTES:
        return {"status": "NO_RULE"}
    try:
        return replay(ROUTES[code])
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, LookupError):
        return {"status": "UNVERIFIED"}
