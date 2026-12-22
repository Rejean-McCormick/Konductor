"""Explicit local DTO to normative ABI projections."""
from konductor.contracts.abi import validate
from konductor.contracts.canonical import digest
from konductor.contracts.ids import ref
def event_envelope(run_id,row):
    return validate("RuntimeEvent",{"event_id":row["event_id"],"event_sequence":row["seq"],"type":row["event_type"],"schema_version":"2.0","run_id":run_id,
            "timestamp":row["ts"],"payload_ref":ref("event-payload",row["event_id"],"2.0",digest(row["payload"])),"trace_id":run_id})
