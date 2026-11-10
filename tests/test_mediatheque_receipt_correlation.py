"""Unsigned Médiathèque receiver receipt must be correlated, never promoted to canon."""
from __future__ import annotations
import hashlib
import importlib.util
import json
import uuid
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "encyk/00_system/tools/scope-builder/scripts/verify_mediatheque_receipt.py"
spec = importlib.util.spec_from_file_location("verify_mediatheque_receipt", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def _handoff():
    sha = "sha256:" + "a" * 64
    h = {
        "contract": "encyk.source-evidence-handoff/2.0.0",
        "scope_key": "pilot", "snapshot_id": "snap1", "created_at": "2026-11-09T16:00:00Z",
        "files": [{"role": "frozen_scope", "path": "evidence/freeze.json", "sha256": sha, "bytes": 15}],
    }
    identity = {k:v for k,v in h.items() if k != "created_at"}
    h["handoff_id"] = "handoff-" + hashlib.sha256(module._canonical(identity)).hexdigest()[:20]
    return h


def _receipt(h):
    ver = str(uuid.uuid4())
    return {
        "format": module.RECEIPT_FORMAT, "status": "accepted", "handoff_id": h["handoff_id"],
        "contract": module.HANDOFF_CONTRACT, "payload_sha256": "sha256:" + hashlib.sha256(module._canonical(h)).hexdigest(),
        "source_uuid": str(uuid.uuid4()), "snapshot_uuid": str(uuid.uuid4()),
        "snapshot_id": "encyk:pilot:snap1", "scope_key": "pilot", "visibility": "private",
        "semantic_identity_assigned": False,
        "representations": [{"role":"frozen_scope","path":"evidence/freeze.json","bytes":15,"sha256":"a"*64,
                             "version_uuid":ver,"locator":"koa-media://version/"+ver}],
    }


def test_receipt_matches_without_claiming_authority():
    h = _handoff()
    result = module.correlate(h, _receipt(h))
    assert result["status"] == "correlated_unsigned_receipt"
    assert result["receiver_receipt_authenticated"] is False
    assert result["stored_bytes_verified_here"] is False


@pytest.mark.parametrize("field,value", [
    ("status", "rejected"), ("visibility", "public"), ("semantic_identity_assigned", True),
    ("scope_key", "other"), ("payload_sha256", "sha256:" + "b"*64),
    ("source_uuid", "not-a-uuid"), ("snapshot_id", "encyk:other:snap1"),
])
def test_receipt_rejects_unverifiable_claims(field, value):
    h = _handoff()
    receipt = _receipt(h)
    receipt[field] = value
    with pytest.raises(module.ReceiptCorrelationError):
        module.correlate(h, receipt)


def test_receipt_rejects_wrong_version_locator():
    h = _handoff()
    receipt = _receipt(h)
    receipt["representations"][0]["locator"] = "koa-media://version/" + str(uuid.uuid4())
    with pytest.raises(module.ReceiptCorrelationError):
        module.correlate(h, receipt)
