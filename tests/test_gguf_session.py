import unittest
from unittest.mock import Mock
from ttv.models.gguf_session import TurnSession


class TurnTests(unittest.TestCase):
    def test_reuses_matching_model_and_context_and_releases_before_switch(self):
        session=TurnSession();a=Mock();a.poll.return_value=None;b=Mock();b.poll.return_value=None
        factory=Mock(return_value=dict(process=a,port=1,token='fixture'))
        session.acquire(('model-a',2048),factory);_,reused=session.acquire(('model-a',2048),factory)
        self.assertTrue(reused);self.assertEqual(factory.call_count,1)
        def replacement():
            a.terminate.assert_called_once();return dict(process=b,port=2,token='fixture')
        session.acquire(('model-b',2048),replacement);session.close();b.terminate.assert_called_once()
        self.assertIsNone(session.entry)
    def test_context_change_does_not_reuse_incompatible_backend(self):
        session=TurnSession();process=Mock();process.poll.return_value=None
        factory=Mock(side_effect=[dict(process=process),dict(process=Mock(poll=lambda:0))])
        session.acquire(('model',2048),factory);_,reused=session.acquire(('model',4096),factory)
        self.assertFalse(reused);process.terminate.assert_called_once();session.close()
