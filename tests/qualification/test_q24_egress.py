"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_local_data_not_eligible_remote():
    from konductor.agent.profiles import Profile,Profiles
    profiles=Profiles();profiles.add(Profile("remote","2.0","remote",("audit-docs",),5000,500,("export-approved",),"example.invalid",1,False))
    assert not profiles.eligible("audit-docs",input_tokens=100,output_tokens=100,data_classes={"local"},destinations={"example.invalid"},maximum_cost=100,local_only=False)
