import unittest
from unittest.mock import Mock, patch
import io
import tempfile
from pathlib import Path
from urllib.error import HTTPError
from ttv.models.gguf_session import loading_budget_seconds, wait_for_ready, StartupLog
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


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class StartupDeadlineTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.process = Mock()
        self.process.poll.return_value = None
        self.progress = Mock()

    def await_ready(self, opener, budget=300, cancelled=lambda: False):
        return wait_for_ready(self.process, 12345, 'private-token', budget, self.progress, cancelled,
                              clock=self.clock, sleep=self.clock.sleep, opener=opener)

    def test_reference_7b_can_pass_after_old_600_attempt_limit(self):
        def opener(request, timeout):
            if self.clock.now < 143.3:
                raise HTTPError(request.full_url, 503, 'loading', {}, io.BytesIO(b''))
            response = Mock(status=200)
            return MockContext(response)
        result = self.await_ready(opener, loading_budget_seconds(4683081440, override=''))
        self.assertGreater(result['attempts'], 600)
        self.assertGreaterEqual(result['elapsed_seconds'], 143.3)
        self.assertGreater(result['budget_seconds'], result['elapsed_seconds'])
        self.assertTrue(any('local model initializing' in args[0][1] for args in self.progress.call_args_list))
        self.assertFalse(any('HTTP 503' in args[0][1] for args in self.progress.call_args_list))

    def test_budget_scales_and_override_is_bounded(self):
        with patch.dict('os.environ', {}, clear=True):
            small = loading_budget_seconds(1024**3)
            medium = loading_budget_seconds(4568085440)
            large = loading_budget_seconds(11186370912)
        self.assertGreaterEqual(small, 300)
        self.assertGreater(medium, small)
        self.assertGreater(large, medium)
        self.assertEqual(loading_budget_seconds(1, override='600'), 600)
        for invalid in ('0', '59', '3601', 'not-a-number'):
            with self.assertRaises(ValueError):
                loading_budget_seconds(1, override=invalid)

    def test_elapsed_deadline_not_poll_count(self):
        def opener(request, timeout):
            self.clock.now += timeout
            raise OSError('not ready')
        with self.assertRaisesRegex(RuntimeError, 'after 60s'):
            self.await_ready(opener, budget=60)
        self.assertAlmostEqual(self.clock.now, 60)

    def test_cancellation_during_startup(self):
        def opener(request, timeout):
            return MockContext(Mock(status=503))
        with self.assertRaises(InterruptedError):
            self.await_ready(opener, cancelled=lambda: self.clock.now >= 2)
        self.assertLess(self.clock.now, 2.3)

    def test_early_exit_is_reported(self):
        self.process.poll.return_value = 42
        opener = Mock()
        with self.assertRaisesRegex(RuntimeError, 'exit 42'):
            self.await_ready(opener)
        opener.assert_not_called()

    def test_diagnostic_tail_is_bounded_and_redacted(self):
        process = Mock(stdout=io.BytesIO(b'old line\n'*40 + b'private-token backend ready\n'))
        logger = StartupLog(process, 'private-token')
        logger._thread.join(2)
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp)/'gguf-startup-last.log'
            self.assertEqual(logger.finish('ready', destination=dest), dest)
            output = dest.read_text(encoding='utf-8')
            self.assertNotIn('private-token', output)
            self.assertIn('[redacted] backend ready', output)
            self.assertLessEqual(len(output.splitlines()), 33)
            self.assertIsNone(logger.finish('do not replace', destination=dest))
            self.assertEqual(dest.read_text(encoding='utf-8'), output)


class MockContext:
    def __init__(self, value):
        self.value = value

    def __enter__(self):
        return self.value

    def __exit__(self, *_):
        return False
