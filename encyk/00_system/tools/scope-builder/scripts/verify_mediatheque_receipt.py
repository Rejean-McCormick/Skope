"""Correlate a trusted local Médiathèque acceptance receipt with an EncyK v2 handoff.

The receipt is unsigned. Matching fields proves consistency only, not the
receiver's identity or storage integrity. No network, persistence or canon write.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import uuid
from pathlib import Path

HANDOFF_CONTRACT = "encyk.source-evidence-handoff/2.0.0"
RECEIPT_FORMAT = "koa.encyk-source-handoff-receipt/1.0.0"


class ReceiptCorrelationError(ValueError):
    pass


def _canonical(value: dict) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def correlate(handoff: dict, receipt: dict) -> dict:
    """Validate exact handoff identity and representation mapping (no I/O)."""
    if not isinstance(handoff, dict) or not isinstance(receipt, dict):
        raise ReceiptCorrelationError("Handoff and receipt must be JSON objects")
    if handoff.get("contract") != HANDOFF_CONTRACT or receipt.get("contract") != HANDOFF_CONTRACT:
        raise ReceiptCorrelationError("Unsupported handoff/receipt contract")
    identity = {k: v for k, v in handoff.items() if k not in ("created_at", "handoff_id")}
    hid = "handoff-" + hashlib.sha256(_canonical(identity)).hexdigest()[:20]
    if handoff.get("handoff_id") != hid or receipt.get("handoff_id") != hid:
        raise ReceiptCorrelationError("Handoff identity mismatch")
    if receipt.get("format") != RECEIPT_FORMAT or receipt.get("status") not in ("accepted", "already_accepted"):
        raise ReceiptCorrelationError("Not a recognized positive Médiathèque acceptance receipt")
    if receipt.get("payload_sha256") != "sha256:" + hashlib.sha256(_canonical(handoff)).hexdigest():
        raise ReceiptCorrelationError("Receipt is not bound to the exact handoff manifest")
    if receipt.get("scope_key") != handoff.get("scope_key"):
        raise ReceiptCorrelationError("Scope mismatch")
    expected_snapshot_id = f"encyk:{handoff.get('scope_key')}:{handoff.get('snapshot_id')}"
    if receipt.get("snapshot_id") != expected_snapshot_id:
        raise ReceiptCorrelationError("Source snapshot identity mismatch")
    if receipt.get("visibility") != "private" or receipt.get("semantic_identity_assigned") is not False:
        raise ReceiptCorrelationError("Receipt claims unsupported public/canonical authority")
    for field in ("source_uuid", "snapshot_uuid"):
        try:
            uuid.UUID(str(receipt[field]))
        except (ValueError, KeyError, AttributeError) as exc:
            raise ReceiptCorrelationError(f"Malformed receiver {field}") from exc
    original = ([] if "scope_config" not in handoff else [handoff["scope_config"]]) + handoff.get("files", [])
    if not isinstance(original, list) or not all(isinstance(e, dict) for e in original):
        raise ReceiptCorrelationError("Invalid original file entries")
    incoming = receipt.get("representations")
    if not isinstance(incoming, list) or len(incoming) != len(original):
        raise ReceiptCorrelationError("Receipt representation count mismatch")
    expected = {}
    for item in original:
        role = item.get("role")
        if not isinstance(role, str) or role in expected or not isinstance(item.get("path"), str):
            raise ReceiptCorrelationError("Duplicate or missing source representation role")
        expected[role] = item
    seen = set()
    for rep in incoming:
        if not isinstance(rep, dict):
            raise ReceiptCorrelationError("Malformed receiver representation")
        role = rep.get("role")
        if role in seen or role not in expected:
            raise ReceiptCorrelationError("Unknown/duplicate receiver role")
        seen.add(role)
        src = expected[role]
        if any((rep.get("path") != src["path"], rep.get("bytes") != src.get("bytes"),
                rep.get("sha256") != str(src.get("sha256", ""))[7:])):
            raise ReceiptCorrelationError("Receiver representation differs from source evidence")
        if not re.fullmatch(r"[0-9a-f]{64}", str(rep.get("sha256", ""))):
            raise ReceiptCorrelationError("Invalid receiver digest")
        try:
            version = uuid.UUID(str(rep["version_uuid"]))
        except (KeyError, ValueError, AttributeError) as exc:
            raise ReceiptCorrelationError("Invalid version UUID") from exc
        if rep.get("locator") != "koa-media://version/" + str(version):
            raise ReceiptCorrelationError("Invalid receiver version locator")
    return {
        "status": "correlated_unsigned_receipt",
        "handoff_id": hid,
        "contract": HANDOFF_CONTRACT,
        "representation_count": len(incoming),
        "receiver_receipt_authenticated": False,
        "stored_bytes_verified_here": False,
        "semantic_identity_assigned": False,
        "next_gate": "Confirm the receipt and stored-byte hashes against the selected Médiathèque instance",
    }


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--handoff", required=True, type=Path)
    p.add_argument("--receipt", required=True, type=Path)
    args = p.parse_args()
    try:
        handoff = json.loads(args.handoff.read_text(encoding="utf-8"))
        receipt = json.loads(args.receipt.read_text(encoding="utf-8"))
        result = correlate(handoff, receipt)
    except (OSError, UnicodeError, ValueError, TypeError) as exc:
        print(json.dumps({"status": "rejected", "reason": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
