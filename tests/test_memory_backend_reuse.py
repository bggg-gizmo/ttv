"""Actual complete/session orchestration with simulated HTTP/tokenizer responses.

No model runs. This is wiring evidence, not inference acceptance.
"""
import io
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from ttv.chat.persona_chat import PersonaLibrary


class MemoryBackendReuseTests(unittest.TestCase):
    def test_actual_completion_cancel_closes_worker_before_history_recovery(self):
        for phase in ('loading','tokenizing','generation'):
            with self.subTest(phase=phase),tempfile.TemporaryDirectory() as folder:
                home=Path(folder);binary=home/'fixture.exe';binary.write_bytes(b'not executable')
                weight=home/'fixture.gguf';weight.write_bytes(b'not loaded')
                library=PersonaLibrary(home/'personas');card=library.save(dict(name='Fixture',mode='chat',messages=[],auto_memory=False))
                reached=threading.Event();released=threading.Event();cancel=threading.Event();errors=[];recovered=[]
                class Worker:
                    pid=None
                    def __init__(self):self.returncode=None;self.stdout=io.BytesIO(b'fixture\n')
                    def poll(self):return self.returncode
                    def terminate(self):self.returncode=1;released.set()
                    def wait(self,timeout=None):return self.returncode
                    def kill(self):self.terminate()
                child=Worker()
                class Response(io.BytesIO):status=200
                class PendingStream(Response):
                    def __iter__(self):
                        reached.set();released.wait(5)
                        return iter([b'data: [DONE]\n'])
                def urlopen(request,timeout=None):
                    url=request.full_url
                    if url.endswith('/health'):
                        response=Response(b'{}')
                        if phase=='loading':response.status=503;reached.set()
                        return response
                    data=json.loads(request.data)
                    if url.endswith('/apply-template'):
                        if phase=='tokenizing':reached.set();released.wait(5)
                        return Response(json.dumps(dict(prompt='synthetic prompt')).encode())
                    if url.endswith('/tokenize'):return Response(b'{"tokens":[1,2,3]}')
                    if url.endswith('/v1/chat/completions'):return PendingStream()
                    raise AssertionError(url)
                original_save=library.save
                def save(value):
                    if any(m.get('status')=='interrupted' for m in value.get('messages',[])):
                        self.assertIsNotNone(child.poll(),'History recovery ran before worker shutdown')
                        recovered.append(True)
                    return original_save(value)
                def run():
                    try:library.chat(card['id'],'preserve synthetic request','coder-7b-unrestricted',lambda *_:None,cancel.is_set)
                    except BaseException as error:errors.append(error)
                with patch.object(library,'save',side_effect=save),patch('ttv.models.studio_models.catalogue',return_value=[]),patch('ttv.models.studio_models.installed',return_value=True),patch('ttv.models.studio_models.model_path',return_value=weight),patch('ttv.models.studio_models.llama_server',return_value=binary),patch('ttv.models.gguf_resources.load_plan',return_value=dict(model_bytes=4683081440,shards=3)),patch('ttv.chat.persona_chat.subprocess.Popen',return_value=child),patch('ttv.chat.persona_chat.urllib.request.urlopen',side_effect=urlopen):
                    thread=threading.Thread(target=run);thread.start()
                    try:
                        self.assertTrue(reached.wait(3));started=time.monotonic();cancel.set();thread.join(3)
                        self.assertFalse(thread.is_alive());self.assertLess(time.monotonic()-started,3)
                        self.assertTrue(any(isinstance(e,InterruptedError) for e in errors),errors)
                        self.assertTrue(recovered);self.assertEqual(library.get(card['id'])['messages'][-1]['status'],'interrupted')
                    finally:cancel.set();released.set();thread.join(5)

    def test_selected_model_thinking_and_reply_budget_reuse_one_owned_worker(self):
        for model in ('coder-7b-unrestricted','qwen35-27b-uncensored-iq3xxs'):
            for thinking in (False,True):
                with self.subTest(model=model,thinking=thinking),tempfile.TemporaryDirectory() as folder:
                    home=Path(folder);binary=home/'fixture.exe';binary.write_bytes(b'never executed')
                    weight=home/'fixture.gguf';weight.write_bytes(b'GGUF fixture never loaded')
                    library=PersonaLibrary(home/'personas')
                    history=[dict(role='user' if i%2==0 else 'assistant',content='synthetic memory fact '*180) for i in range(82)]
                    card=library.save(dict(name='Fixture',mode='chat',messages=history,summarized_count=64,
                        context_tokens=2048,max_tokens=512,thinking_enabled=thinking,auto_memory=True,allow_handoffs=False))
                    launched=[];requests=[]
                    class Worker:
                        pid=None
                        def __init__(self):self.returncode=None;self.stdout=io.BytesIO(b'fixture initialization\n')
                        def poll(self):return self.returncode
                        def terminate(self):self.returncode=1
                        def wait(self,timeout=None):return self.returncode
                        def kill(self):self.returncode=1
                    class Response(io.BytesIO):status=200
                    def popen(argv,**kwargs):
                        process=Worker();launched.append((process,argv));return process
                    def urlopen(request,timeout=None):
                        url=request.full_url
                        if url.endswith('/health'):return Response(b'{}')
                        body=json.loads(request.data)
                        if url.endswith('/apply-template'):return Response(json.dumps(dict(prompt=json.dumps(body['messages']))).encode())
                        if url.endswith('/tokenize'):return Response(json.dumps(dict(tokens=list(range(len(body['content'])//4+20)))).encode())
                        if url.endswith('/v1/chat/completions'):
                            requests.append(body)
                            is_memory=body['messages'][0]['content'].startswith('Update compact factual conversation memory')
                            delta=dict(content='saved synthetic facts' if is_memory else 'synthetic final answer')
                            if thinking and model.startswith('qwen35'):delta['reasoning_content']='synthetic provider reasoning'
                            event=dict(choices=[dict(delta=delta)])
                            return Response(('data: '+json.dumps(event)+'\n'+'data: [DONE]\n').encode())
                        raise AssertionError(url)
                    resources=dict(model_bytes=11186387808 if '27b' in model else 4683081440,shards=7 if '27b' in model else 3)
                    with patch('ttv.models.studio_models.catalogue',return_value=[]),patch('ttv.models.studio_models.installed',return_value=True),patch('ttv.models.studio_models.model_path',return_value=weight),patch('ttv.models.studio_models.llama_server',return_value=binary),patch('ttv.models.gguf_resources.load_plan',return_value=resources),patch('ttv.chat.persona_chat.subprocess.Popen',side_effect=popen),patch('ttv.chat.persona_chat.urllib.request.urlopen',side_effect=urlopen),patch('ttv.core.optional_engines._process_memory',return_value={}):
                        result=library.chat(card['id'],'synthetic request',model,lambda *_:None,lambda:False)
                    self.assertEqual(len(launched),1)
                    self.assertIsNotNone(launched[0][0].poll())
                    self.assertEqual(len(requests),3)
                    self.assertTrue(all(r['max_tokens']==512 for r in requests))
                    self.assertEqual(result['messages'][-1]['content'],'synthetic final answer')
                    self.assertEqual(result['messages'][-1]['model'],model)
                    if not thinking:self.assertIn('--reasoning',launched[0][1])
                    if thinking and '27b' in model:
                        args=launched[0][1];self.assertEqual(args[args.index('--reasoning-budget')+1],'256')
                        self.assertTrue(result['messages'][-1]['model_reasoning'])
