from konductor.adapters.ops.telemetry import Telemetry

def test_minimized_metric_shape():
    t=Telemetry();t.record("worker-tick","SUCCEEDED")
    row=t.metrics()[0]
    assert set(row)=={"event","code","profile","count"}
