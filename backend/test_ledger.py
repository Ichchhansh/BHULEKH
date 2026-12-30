from datetime import datetime
from types import SimpleNamespace

from ledger import BhulekhLedgerEngine, calculate_merkle_root, calculate_sha256


def test_sha256_uses_utf8_bytes():
    assert calculate_sha256("bhulekh") == "4943177b64c74b173b7ac015d60bdf92dd76453141474e09c5eca77a3f4387e4"


def test_merkle_root_handles_empty_and_odd_leaf_counts():
    assert calculate_merkle_root([]) == calculate_sha256("EMPTY_TREE")
    leaves = [calculate_sha256(value) for value in ("a", "b", "c")]
    expected = calculate_sha256(calculate_sha256(leaves[0] + leaves[1]) + calculate_sha256(leaves[2] + leaves[2]))
    assert calculate_merkle_root(leaves) == expected


def test_empty_ledger_is_valid():
    assert BhulekhLedgerEngine.verify_ledger_chain([])["status"] == "EMPTY_LEDGER"


def test_created_genesis_block_verifies():
    block = BhulekhLedgerEngine.create_block(
        block_index=0, parcel_id="parcel-1", event_type="CREATED",
        payload={"status": "verified"}, previous_hash="0" * 64,
        officer_signatures=[], custom_timestamp=datetime(2026, 1, 1, 12, 0, 0),
    )
    assert BhulekhLedgerEngine.verify_ledger_chain([SimpleNamespace(**block)])["is_valid"] is True


def test_payload_tampering_is_reported():
    block = BhulekhLedgerEngine.create_block(
        block_index=0, parcel_id="parcel-1", event_type="CREATED",
        payload={"status": "verified"}, previous_hash="0" * 64,
        officer_signatures=[], custom_timestamp=datetime(2026, 1, 1, 12, 0, 0),
    )
    altered = dict(block)
    altered["payload_json"] = '{"status": "tampered"}'
    result = BhulekhLedgerEngine.verify_ledger_chain([SimpleNamespace(**altered)])
    assert result["is_valid"] is False
    assert result["error_type"] == "PAYLOAD_TAMPERED"



def test_non_sequential_block_index_is_rejected():
    timestamp = datetime(2026, 1, 1, 12, 0, 0)
    genesis = BhulekhLedgerEngine.create_block(
        block_index=0, parcel_id="parcel-1", event_type="CREATED",
        payload={"status": "verified"}, previous_hash="0" * 64,
        officer_signatures=[], custom_timestamp=timestamp,
    )
    second = BhulekhLedgerEngine.create_block(
        block_index=2, parcel_id="parcel-1", event_type="UPDATED",
        payload={"status": "updated"}, previous_hash=genesis["block_hash"],
        officer_signatures=[], custom_timestamp=timestamp,
    )
    result = BhulekhLedgerEngine.verify_ledger_chain([
        SimpleNamespace(**genesis), SimpleNamespace(**second)
    ])
    assert result["is_valid"] is False
    assert result["error_type"] == "INVALID_BLOCK_INDEX"


def test_broken_previous_hash_link_is_rejected():
    timestamp = datetime(2026, 1, 1, 12, 0, 0)
    genesis = BhulekhLedgerEngine.create_block(
        block_index=0, parcel_id="parcel-1", event_type="CREATED",
        payload={"status": "verified"}, previous_hash="0" * 64,
        officer_signatures=[], custom_timestamp=timestamp,
    )
    second = BhulekhLedgerEngine.create_block(
        block_index=1, parcel_id="parcel-1", event_type="UPDATED",
        payload={"status": "updated"}, previous_hash="F" * 64,
        officer_signatures=[], custom_timestamp=timestamp,
    )
    result = BhulekhLedgerEngine.verify_ledger_chain([
        SimpleNamespace(**genesis), SimpleNamespace(**second)
    ])
    assert result["is_valid"] is False
    assert result["error_type"] == "BROKEN_HASH_CHAIN"



def test_merkle_root_rejects_malformed_leaf_digest():
    import pytest

    with pytest.raises(ValueError, match="valid SHA-256"):
        calculate_merkle_root(["not-a-digest"])


def test_genesis_requires_zero_previous_hash():
    timestamp = datetime(2026, 1, 1, 12, 0, 0)
    block = BhulekhLedgerEngine.create_block(
        block_index=0, parcel_id="parcel-1", event_type="CREATED",
        payload={"status": "verified"}, previous_hash="0" * 64,
        officer_signatures=[], custom_timestamp=timestamp,
    )
    block["previous_hash"] = "1" * 64
    result = BhulekhLedgerEngine.verify_ledger_chain([SimpleNamespace(**block)])
    assert result["is_valid"] is False
    assert result["error_type"] == "INVALID_GENESIS_BLOCK"


def test_block_header_tampering_is_detected():
    timestamp = datetime(2026, 1, 1, 12, 0, 0)
    block = BhulekhLedgerEngine.create_block(
        block_index=0, parcel_id="parcel-1", event_type="CREATED",
        payload={"status": "verified"}, previous_hash="0" * 64,
        officer_signatures=[], custom_timestamp=timestamp,
    )
    block["nonce"] += 1
    result = BhulekhLedgerEngine.verify_ledger_chain([SimpleNamespace(**block)])
    assert result["is_valid"] is False
    assert result["error_type"] == "INVALID_BLOCK_HASH"
