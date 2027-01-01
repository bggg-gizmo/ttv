import unittest
from ttv.core.inference_metrics import InferenceMetrics


class MetricsTests(unittest.TestCase):
    def test_observed_phases_and_usage_based_stream_rate(self):
        now=[0.];m=InferenceMetrics(lambda:now[0])
        for name,value in [('backend_ready',2),('context_ready',3),('request_sent',4),('first_text',6)]:
            now[0]=value;m.mark(name)
        now[0]=7;m.mark('first_text');now[0]=10
        result=m.finish({'completion_tokens':9})
        self.assertEqual(result['backend_start_seconds'],2)
        self.assertEqual(result['context_preparation_seconds'],1)
        self.assertEqual(result['first_visible_text_seconds'],2)
        self.assertEqual(result['streamed_tokens_per_second'],2)
    def test_missing_token_usage_does_not_invent_throughput(self):
        result=InferenceMetrics(lambda:1.).finish({})
        self.assertIsNone(result['streamed_tokens_per_second']);self.assertIsNone(result['first_visible_text_seconds'])

    def test_reasoning_tokens_use_first_generated_time_not_late_final_text(self):
        now=[0.];m=InferenceMetrics(lambda:now[0])
        for name,value in [('backend_ready',2),('context_ready',3),('request_sent',4),('first_generated',5),('first_reasoning',5),('first_text',15)]:
            now[0]=value;m.mark(name)
        now[0]=16
        result=m.finish({'completion_tokens':12})
        self.assertEqual(result['first_reasoning_seconds'],1)
        self.assertEqual(result['first_visible_text_seconds'],11)
        self.assertEqual(result['streamed_tokens_per_second'],1)
