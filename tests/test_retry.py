from app.core.retry import backoff_delay
class Fixed:
    @staticmethod
    def uniform(a,b): return 0
def test_exponential_backoff_and_cap():
    assert backoff_delay(1,2,60,0)==2
    assert backoff_delay(2,2,60,0)==4
    assert backoff_delay(10,2,60,0)==60
def test_jitter_is_bounded():
    x=backoff_delay(2,2,60,.2)
    assert 3.2 <= x <= 4.8
