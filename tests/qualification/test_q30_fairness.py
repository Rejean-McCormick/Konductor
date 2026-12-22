from konductor.ops.cells import fair_turns

def test_fair_turn_includes_small_tenant():
    jobs=[{"tenant":"a","run_id":str(i)} for i in range(10)]+[{"tenant":"b","run_id":"b"}]
    selected=fair_turns(jobs,["a","b"],2)
    assert {x["tenant"] for x in selected}=={"a","b"}
