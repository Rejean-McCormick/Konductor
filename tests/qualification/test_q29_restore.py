"""Deferred synthetic qualification check; not executed during construction."""
import pytest
from konductor.contracts.errors import KonductorError,ErrorCode
from konductor.contracts.canonical import loads
from konductor.contracts.ids import ref
from konductor.protocol.commands import mission_command,run_command

def test_backup_tamper_detection(case,admit,tmp_path):
    from konductor.ops.backup import backup_local,verify_backup
    rt,p,_=case;rid=admit();rt.kernel.run_until_blocked(p,rid)
    path=tmp_path/"backup";backup_local(rt,path)
    assert verify_backup(path)["valid"]
    with (path/"state.sqlite3").open("ab") as stream:stream.write(b"tamper")
    with pytest.raises(KonductorError):verify_backup(path)
