import time
from app.core.security import signature_for, verify_signature
def test_valid_signature():
    body=b'{"type":"test"}'; ts=str(int(time.time())); sig=signature_for(body,ts,"secret")
    assert verify_signature(body,ts,sig,"secret")[0]
def test_bad_signature_rejected():
    assert verify_signature(b"x",str(int(time.time())),"sha256=bad","secret")[1]=="signature_mismatch"
def test_expired_timestamp_rejected():
    ts=str(int(time.time())-1000); sig=signature_for(b"x",ts,"secret")
    assert verify_signature(b"x",ts,sig,"secret",300)[1]=="timestamp_outside_tolerance"
