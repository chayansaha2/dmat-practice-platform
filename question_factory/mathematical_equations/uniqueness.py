import hashlib
import json


def canonical_signature(question):
    data = {
        "equations": question["equations"],
        "variables": question["variables"],
        "coefficients": question["coefficients"]
    }

    return json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":")
    )


def fingerprint(question):
    return hashlib.sha256(
        canonical_signature(question).encode()
    ).hexdigest()


def is_unique(question, fingerprints):
    fp = fingerprint(question)

    if fp in fingerprints:
        return False, fp

    fingerprints.add(fp)

    return True, fp
