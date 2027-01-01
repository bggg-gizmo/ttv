"""Observed GGUF latency phases; never estimate token counts from characters."""
import time


class InferenceMetrics:
    def __init__(self,clock=time.monotonic):
        self.clock=clock;self.points={'started':clock()}
    def mark(self,name):self.points.setdefault(name,self.clock())
    def finish(self,usage):
        self.mark('finished');p=self.points
        def elapsed(a,b):return round(max(0,p[b]-p[a]),3) if a in p and b in p else None
        tokens=usage.get('completion_tokens')
        stream=elapsed('first_generated' if 'first_generated' in p else 'first_text','finished')
        return dict(backend_start_seconds=elapsed('started','backend_ready'),
            context_preparation_seconds=elapsed('backend_ready','context_ready'),
            first_visible_text_seconds=elapsed('request_sent','first_text'),
            first_reasoning_seconds=elapsed('request_sent','first_reasoning'),
            first_generated_seconds=elapsed('request_sent','first_generated' if 'first_generated' in p else 'first_text'),
            total_seconds=elapsed('started','finished'),completion_tokens=tokens,
            streamed_tokens_per_second=round((tokens-1)/stream,2) if isinstance(tokens,int) and tokens>1 and stream else None)
