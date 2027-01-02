"""Local GGUF chat and persistent editable character cards; no cloud calls."""
from __future__ import annotations
import json
from datetime import datetime
import os
from pathlib import Path
import queue
import secrets
import socket
import subprocess
import threading
import time
import urllib.error
import urllib.request
import uuid


from ttv.core.render_guard import serialized
from ttv.models.gguf_session import reuse_within_turn
from ttv.chat.conversation_memory import pending_turn_guard


def continuation_suffix(previous,reply):
    """Remove exact replay/overlap only; never claim to detect paraphrased repetition."""
    if reply.startswith(previous):return reply[len(previous):]
    for size in range(min(len(previous),len(reply),4096),31,-1):
        if previous.endswith(reply[:size]):return reply[size:]
    if previous.count('```')%2 and reply.startswith('```'):
        import re
        reply=re.sub(r'^```[A-Za-z0-9_+-]+[^\n]*\n','',reply,count=1)
    return reply

@serialized
def complete(messages, model_id="qwen-15b", progress=lambda *_:None, cancelled=lambda:False,
             temperature=.75, max_tokens=512, context_tokens=8192, return_metadata=False,
             on_chunk=None,on_reasoning=None,private_root=None,thinking_enabled=True,prepare_messages=None):
    progress=progress or (lambda *_:None)
    context_tokens=max(1024,min(16384,int(context_tokens)))
    max_tokens=max(32,min(4096,int(max_tokens)))
    if model_id.startswith('trained:'):
        if private_root is None:raise ValueError('Select the trained adapter through its local studio')
        from ttv.training.model_training import generate
        result=generate(private_root,model_id,messages,progress,cancelled,on_chunk,max_tokens,context_tokens,temperature)
        return result if return_metadata else result['text']
    from ttv.models.studio_models import MODELS, installed, model_path, llama_server
    from ttv.models.studio_models import engines
    if model_id.startswith("gguf:"):
        name=model_id.removeprefix("gguf:")
        if Path(name).name!=name or not name.lower().endswith(".gguf"):
            raise ValueError("Invalid GGUF model ID")
        model_file=engines()/"gguf/models"/name
    else:
        model_file=model_path(model_id) if model_id in MODELS else Path("__missing__")
    if not model_file.is_file() or (not model_id.startswith("gguf:") and (model_id not in MODELS or MODELS[model_id]["kind"] != "chat" or not installed(model_id))):
        raise ValueError("Install a GGUF chat model in Models first")
    binary = llama_server()
    if not binary.is_file():
        raise ValueError("Install the CPU GGUF backend in Models first")
    from ttv.models.gguf_resources import load_plan,cpu_launch_flags,reasoning_launch_flags,prepare_reasoning_messages
    resources=load_plan(model_file)
    cpu_flags=cpu_launch_flags(model_id)
    resources['cpu_launch_flags']=cpu_flags
    messages,thinking_disabled=prepare_reasoning_messages(model_id,messages,thinking_enabled)
    reasoning_flags=reasoning_launch_flags(model_id,max_tokens,thinking_disabled)
    resources['reasoning_launch_flags']=reasoning_flags
    resources['thinking_disabled']=thinking_disabled
    with socket.socket() as probe:
        probe.bind(("127.0.0.1",0))
        port = probe.getsockname()[1]
    token = secrets.token_urlsafe(32)
    command = [str(binary),"--model",str(model_file),"--host","127.0.0.1",
               "--port",str(port),"--api-key",token,"--n-gpu-layers","0",
               "--ctx-size",str(context_tokens),"--threads",str(max(1,min(6,(os.cpu_count() or 4)-1))),
               "--parallel","1",*cpu_flags,*reasoning_flags,"--no-webui","--no-warmup"]
    env=os.environ.copy()
    windows=Path(env.get("SystemRoot","C:/Windows"))
    env["PATH"]=os.pathsep.join((str(binary.parent),str(windows/"System32"),str(windows)))
    env["CUDA_VISIBLE_DEVICES"]="-1"
    progress(.03,f"Loading exact selected GGUF on CPU · {resources['shards']} file(s), {resources['model_bytes']/2**30:.2f} GiB weights")
    from ttv.core.inference_metrics import InferenceMetrics
    metrics=InferenceMetrics()
    from ttv.models.gguf_session import current,stop,loading_budget_seconds,wait_for_ready,StartupLog,ResourceGuard
    budget=loading_budget_seconds(resources['model_bytes'])
    session=current()
    def launch():
        process=subprocess.Popen(command,env=env,cwd=binary.parent,stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            logger=StartupLog(process,token)
        except Exception:
            stop(process)
            raise
        return dict(process=process,port=port,token=token,startup_log=logger,resource_guard=ResourceGuard(process))
    if session:
        entry,reused=session.acquire((str(binary.resolve()),str(model_file.resolve()),context_tokens,tuple(reasoning_flags)),launch)
        if reused:progress(.03,'Reusing the same local model within this conversation turn')
    else:
        entry,reused=launch(),False
    process=entry['process'];port=entry['port'];token=entry['token']
    logger=None if reused else entry['startup_log']
    guard=entry['resource_guard']
    def check():
        if cancelled():
            raise InterruptedError("Chat cancelled")
        guard.check()
        if process.poll() is not None:
            raise RuntimeError(f"GGUF backend stopped ({process.returncode}). Check the selected model and CPU runtime.")
    try:
        try:
            startup=wait_for_ready(process,port,token,budget,progress,cancelled,resource_check=guard.check)
        except Exception as error:
            if session:session.close()
            else:stop(process)
            activity=list(getattr(process,'_ttv_startup_activity',[]))
            path=logger.finish(f'GGUF startup failed: {error}\nBounded worker activity: '+json.dumps(activity)) if logger else None
            if path and not isinstance(error,InterruptedError):
                raise RuntimeError(f'{error} Startup diagnostics: {path}') from error
            raise
        if logger:
            logger.finish(f'GGUF startup ready: {startup}')
        resources['startup']=startup
        metrics.mark('backend_ready')
        def post(path,data):
            replies=queue.Queue(maxsize=1)
            def request_json():
                try:
                    req=urllib.request.Request(f"http://127.0.0.1:{port}"+path,json.dumps(data).encode(),
                        headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"})
                    with urllib.request.urlopen(req,timeout=30) as response:replies.put((True,json.load(response)))
                except Exception as error:replies.put((False,error))
            threading.Thread(target=request_json,daemon=True).start()
            while True:
                check()
                try:ok,value=replies.get(timeout=.1)
                except queue.Empty:continue
                if not ok:raise value
                return value
        def token_count(offered,strict=False):
            try:
                rendered=post("/apply-template",dict(messages=offered,add_generation_prompt=True))["prompt"]
                return len(post("/tokenize",dict(content=rendered,add_special=True))["tokens"])
            except (OSError,ValueError,KeyError):
                if strict:raise RuntimeError('The active backend tokenizer is required for automatic memory')
                return sum(len(m["content"].encode("utf-8"))+20 for m in offered)+32
        if prepare_messages is not None:
            memory_started=time.monotonic()
            messages=prepare_messages(lambda offered:token_count(offered,strict=True))
            resources['memory_preparation_seconds']=round(time.monotonic()-memory_started,3)
            messages,_=prepare_reasoning_messages(model_id,messages,thinking_enabled)
            check()
        history,context_info=fit_context(messages,token_count,context_tokens,max_tokens)
        metrics.mark('context_ready')
        progress(.18,f"Context {context_info['tokens']}/{context_tokens} tokens; {context_info['omitted_messages']} older messages outside this window; full history remains saved")
        payload=json.dumps(dict(messages=history,temperature=float(temperature),max_tokens=max_tokens,stream=True,
                                stream_options={"include_usage":True})).encode()
        response_queue=queue.Queue()
        def request():
            try:
                req=urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",payload,
                        headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"})
                pieces=[];reasoning=[];usage={};events=0
                metrics.mark('request_sent')
                with urllib.request.urlopen(req,timeout=900) as response:
                    for line in response:
                        if cancelled():raise InterruptedError("Chat cancelled")
                        if not line.startswith(b"data:"):continue
                        offered=line[5:].strip()
                        if offered==b"[DONE]":break
                        item=json.loads(offered)
                        if item.get("usage"):usage=item["usage"]
                        for choice in item.get("choices",[]):
                            from ttv.chat.model_stream import fields
                            delta,provided_reasoning=fields(choice.get('delta',{}))
                            if provided_reasoning:
                                metrics.mark('first_generated');metrics.mark('first_reasoning')
                                reasoning.append(provided_reasoning)
                                if on_reasoning:on_reasoning(provided_reasoning)
                            if delta:
                                metrics.mark('first_generated');metrics.mark('first_text')
                                pieces.append(delta);events+=1
                                if on_chunk:on_chunk(delta)
                        if events and events%8==0:progress(.2,f"Generating reply · {sum(map(len,pieces))} characters received")
                value="".join(pieces)
                if not value.strip():
                    if reasoning:raise RuntimeError(f"The model returned reasoning ({sum(map(len,reasoning))} characters) but no final reply; increase the reply-token allowance.")
                    raise RuntimeError("The model returned an empty reply")
                from ttv.core.optional_engines import _process_memory
                performance=dict(metrics.finish(usage),**_process_memory(process))
                response_queue.put((True,dict(text=value,reasoning=''.join(reasoning),usage=usage,context=context_info,performance=performance,resources=resources)))
            except Exception as error:response_queue.put((False,error))
        threading.Thread(target=request,daemon=True).start()
        progress(.2,"Writing the reply locally")
        while True:
            check()
            try:ok,value=response_queue.get(timeout=.2)
            except queue.Empty:continue
            if not ok:raise RuntimeError(str(value))
            progress(1.,"Reply ready")
            return value if return_metadata else value["text"]
    except BaseException:
        # Release this turn's owned worker BEFORE potentially slow USB history
        # recovery writes. Cancelling preparation/streaming must not leave it alive.
        if session:session.close()
        raise
    finally:
        if not session:stop(process)


def fit_context(messages,token_count,context_tokens,max_tokens):
    """Keep the system/memory and newest complete turns; never truncate message text."""
    history=[dict(role=m["role"],content=str(m["content"])) for m in messages]
    budget=int(context_tokens)-int(max_tokens)-96
    if budget<128:raise ValueError("Increase the context size or reduce the reply limit")
    system=history[:1] if history and history[0]["role"]=="system" else []
    body=history[len(system):];omitted=0
    while True:
        offered=system+body;tokens=token_count(offered)
        if tokens<=budget:return offered,dict(tokens=tokens,limit=context_tokens,omitted_messages=omitted)
        if len(body)<=1:raise ValueError("The system prompt, pinned memory and latest message exceed the context window. Increase context size or shorten them.")
        remove=2 if len(body)>2 and body[0]["role"]=="user" and body[1]["role"]=="assistant" else 1
        body=body[remove:];omitted+=remove


class PersonaLibrary:
    def __init__(self,root):
        self.root=Path(root)
        self.root.mkdir(parents=True,exist_ok=True)
        self.lock=threading.RLock()

    def _path(self,identifier):
        if len(identifier)!=32 or any(c not in "0123456789abcdef" for c in identifier):
            raise ValueError("Invalid persona ID")
        return self.root/(identifier+".json")

    def instruction_paths(self,identifier):
        self._path(identifier)  # validate the identifier before touching a path
        paths={name:self.root/(identifier+"."+name) for name in ("agent.md","soul.md")}
        defaults={"agent.md":"# Agent instructions\nFollow the user's requests and keep conversation context.\n",
                  "soul.md":"# Voice and personality\nDescribe the character's voice, manner and boundaries here.\n"}
        for name,path in paths.items():
            if not path.exists():path.write_text(defaults[name],encoding="utf-8")
        return paths

    def list(self):
        with self.lock:
            return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(self.root.glob("*.json"))]

    def get(self,identifier):
        with self.lock:return json.loads(self._path(identifier).read_text(encoding="utf-8"))

    def save_draft(self,identifier,text,attachment=None,attachment_text=None):
        self._path(identifier)
        from ttv.agents.local_agents import atomic
        with self.lock:
            atomic(self.root/'drafts'/(identifier+'.json'),dict(text=str(text),attachment=str(attachment) if attachment else None,
                attachment_text=attachment_text))

    def get_draft(self,identifier):
        self._path(identifier);path=self.root/'drafts'/(identifier+'.json')
        with self.lock:return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}

    def clear_draft(self,identifier):
        self._path(identifier)
        with self.lock:(self.root/'drafts'/(identifier+'.json')).unlink(missing_ok=True)

    def save(self,card):
        with self.lock:
            identifier=card.get("id") or uuid.uuid4().hex
            target=self._path(identifier)
            old=self.get(identifier) if target.exists() else {}
            result={**old,**{k:card[k] for k in ("name","description","personality","scenario","first_mes","mes_example","image","mode","system_prompt","memory","summary","summarized_count","memory_checkpoint","memory_provenance","memory_batches_per_turn","auto_memory","context_tokens","max_tokens","temperature","model","context_info","usage","performance","user_avatar","routing","allow_handoffs","unrestricted_only","last_route","thinking_enabled") if k in card}}
            result.update(id=identifier,name=str(result.get("name") or "New character")[:100])
            for key in ("description","personality","scenario","first_mes","mes_example"):
                result[key]=str(result.get(key,""))[:12000]
            result.setdefault("messages",[])
            if "messages" in card:
                if not isinstance(card["messages"], list):
                    raise ValueError("Conversation messages must be a list")
                result["messages"] = []
                for message in card["messages"]:
                    if not isinstance(message, dict) or message.get("role") not in ("user", "assistant"):
                        raise ValueError("Conversation messages must have user or assistant roles")
                    result["messages"].append({"role": message["role"], "content": str(message.get("content", "")), **{k:message[k] for k in ("model","capability","sender","turn_id","status","partial","continuation","continuation_count","model_reasoning","artifact_delivery") if k in message}})
            partial=target.with_suffix(".partial")
            partial.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
            partial.replace(target)
            return result

    def generate(self,context,instructions,model_id,progress,cancelled,image=""):
        text=complete([
            {"role":"system","content":"Create a fictional roleplay character. Return ONLY JSON with keys name, first_mes, description, personality, scenario, mes_example. Write first_mes as the character's substantial opening line. Give specific appearance, backstory, motivations and distinct dialogue. The image context is its generation prompt or a user description; do not claim to have visually inspected a photo."},
            {"role":"user","content":f"Image context: {context[:6000]}\nExtra instructions: {instructions[:4000]}"}
        ],model_id,progress,cancelled,max_tokens=1024,**({'private_root':self.root.parent} if model_id.startswith('trained:') else {}))
        try:card=json.loads(text[text.index("{"):text.rindex("}")+1])
        except (ValueError,TypeError):
            raise RuntimeError("The model returned an invalid character card. Retry, select the larger model, or enter a persona manually.")
        if not isinstance(card,dict):raise ValueError("The model returned no character card")
        name=str(card.get("name") or "New character").strip()
        opening=str(card.get("first_mes") or "").strip()
        if not opening:
            opening=f"Hello, I'm {name}. {str(card.get('description') or context).strip()[:300]} What brings you here?"
        card["first_mes"]=opening
        card["messages"]=[dict(role="assistant",content=opening,sender=name,model=model_id)]
        card["mode"]="persona"
        card["image"]=image
        return self.save(card)

    @reuse_within_turn
    @pending_turn_guard
    def chat(self,identifier,text,model_id,progress,cancelled,role="user",on_chunk=None,continuation=False,on_reasoning=None,on_memory=None):
        card=self.get(identifier)
        if not text.strip():raise ValueError("Enter a message")
        from ttv.models.gguf_resources import split_thinking_control
        preference,prompt=split_thinking_control(text)
        if role=="user" and preference is not None and not prompt.strip():
            return self.save(dict(card,thinking_enabled=preference))
        from ttv.chat.conversation_intent import is_continuation
        if not continuation and role=='user' and is_continuation(text) and card.get('messages') and card['messages'][-1]['role']=='assistant':continuation=True
        task_text=next((m['content'] for m in reversed(card.get('messages',[])) if m['role']=='user'),text) if continuation else text
        from ttv.chat.artifact_delivery import request_plan,prompt_guidance
        artifact_plan=request_plan(task_text) if role=='user' else None
        from ttv.chat.model_router import choose
        from ttv.models.studio_models import catalogue
        # The selected model owns the turn unless this conversation explicitly
        # enables coding handoffs. Older routing flags never opt a user in.
        route=choose(task_text,model_id,catalogue(),card.get("allow_handoffs",False),card.get("unrestricted_only",True))
        inference_model=route["model"]
        progress(.02,"Model route: "+route["reason"])
        context_tokens=max(1024,min(16384,int(card.get("context_tokens",8192))))
        memory=str(card.get("memory",""))
        history=list(card.get("messages",[]))
        previous=history[-1]['content'] if continuation and history and history[-1]['role']=='assistant' else None
        if continuation and not previous:raise ValueError('There is no assistant reply to continue')
        if card.get("mode")!="chat" and not history and card.get("first_mes"):
            history.append(dict(role="assistant",content=card["first_mes"]))
        offered=text if role=="user" else "[Narrator instruction] "+text
        turn_id=uuid.uuid4().hex
        history.append(dict(role="user",content=offered,turn_id=turn_id,status="pending"))
        if continuation:history[-1]['continuation']=True
        # Commit the submitted turn before summarization or inference can fail.
        with self.lock:
            current=self.get(identifier);current.update(messages=history,model=model_id,last_route=route)
            self.save(current)
        summarized=int(card.get("summarized_count",0));summary=str(card.get("summary",""))
        memory_needed=card.get("auto_memory",True) and len(history)-summarized>12 and sum(len(m["content"].encode()) for m in history[summarized:])>context_tokens*2
        # The adapter worker has its own tokenizer/runtime protocol. Preserve its
        # existing summarization path; the new live-GGUF callback must not silently
        # skip memory for trained models that do not enter this backend.
        if memory_needed and inference_model.startswith('trained:'):
            cursor=summarized;end=len(history)-8
            while cursor<end:
                batch=[];used=0
                while cursor<end and (not batch or used+len(history[cursor]['content'].encode())<context_tokens*2):
                    batch.append(history[cursor]);used+=len(history[cursor]['content'].encode());cursor+=1
                progress(.08,'Updating persistent trained-model conversation memory')
                summary=complete([dict(role='system',content='Update a compact factual memory. Do not invent facts. Prior memory: '+summary),
                                  dict(role='user',content='\n'.join(m['role']+': '+m['content'] for m in batch))],
                                 inference_model,progress,cancelled,max_tokens=768,context_tokens=context_tokens,private_root=self.root.parent)
                summarized=cursor
                with self.lock:
                    saved=self.get(identifier);saved.update(summary=summary,summarized_count=summarized);self.save(saved)
            memory_needed=False
        if card.get("mode")=="chat":
            system=str(card.get("system_prompt") or "You are a capable conversational assistant. Maintain continuity and follow the user's chosen style and instructions.")
        else:
            system=(f"Roleplay as {card['name']}. Maintain continuity with this editable character card and conversation.\n"
                    f"Appearance/backstory: {card.get('description','')}\nPersonality: {card.get('personality','')}\n"
                    f"Scenario: {card.get('scenario','')}\nDialogue examples: {card.get('mes_example','')}")
        if memory:system+="\nPinned user memory (retain these facts):\n"+memory
        system+="\nCurrent local date and time: "+datetime.now().astimezone().isoformat(timespec="seconds")
        for name,path in self.instruction_paths(identifier).items():
            instructions=path.read_text(encoding="utf-8")
            if len(instructions)>16000:raise ValueError(name+" exceeds 16,000 characters")
            system+="\n"+name+" (editable local instructions):\n"+instructions
        if route["capability"]=="code":system+="\nFor this coding task, provide a usable implementation, complete files and practical instructions, maintaining the conversation facts.\n"
        system+=prompt_guidance(artifact_plan)
        if continuation:
            system+='\nContinue the final assistant response from its exact stopping point. Output only its missing suffix, preserving any open code fence. Do not restart or repeat completed text. The application appends this suffix to the existing response.'
        from ttv.chat.local_knowledge import KnowledgeStore
        knowledge,selected=KnowledgeStore(self.root.parent/'knowledge').context(task_text,budget=min(6000,context_tokens))
        if knowledge:
            system+='\nRelevant user-taught knowledge (retrieval, not weight training):\n'+knowledge
            progress(.09,'Using local knowledge / skills: '+', '.join(item['name'] for item in selected))
        partial=[];provided_reasoning=[]
        def streamed(chunk):
            partial.append(chunk)
            if on_chunk:on_chunk(chunk)
        def reasoning_chunk(chunk):
            provided_reasoning.append(chunk)
            if on_reasoning:on_reasoning(chunk)
        reply_tokens=max(32,min(4096,int(card.get('max_tokens',768))))
        thinking=bool(card.get('thinking_enabled',True)) if preference is None else preference
        def prepare(token_count):
            nonlocal summary,summarized
            from ttv.chat.conversation_memory import compact
            def checkpoint(value,cursor,state):
                nonlocal summary,summarized
                summary=value;summarized=cursor
                with self.lock:
                    current=self.get(identifier)
                    current.update(summary=value,summarized_count=cursor,memory_checkpoint=state,
                                   memory_provenance=current.get('memory_provenance',[])+state['fragments'])
                    self.save(current)
            def generate(offered,batch):
                counts={'answer':0,'reasoning':0}
                def stream_phase(kind,chunk):
                    counts[kind]+=len(chunk)
                    if on_memory:on_memory(kind,batch,chunk)
                    progress(.08,f'Memory batch {batch}: {kind} {counts[kind]} characters; final answer not started')
                return complete(offered,inference_model,
                    lambda f,m:progress(.08,f'Memory batch {batch}: {m}'),cancelled,
                    max_tokens=reply_tokens,context_tokens=context_tokens,thinking_enabled=thinking,
                    on_chunk=lambda c:stream_phase('answer',c),on_reasoning=lambda c:stream_phase('reasoning',c),
                    **({'private_root':self.root.parent} if inference_model.startswith('trained:') else {}))
            summary,summarized,_=compact(history,card.get('memory_checkpoint'),summary,summarized,len(history)-8,
                context_tokens,reply_tokens,token_count,generate,checkpoint,progress,cancelled,
                max_batches=max(1,min(16,int(card.get('memory_batches_per_turn',2)))))
            return [dict(role='system',content=system+'\nEarlier conversation memory:\n'+summary)]+history[summarized:]
        try:
            result=complete([dict(role="system",content=system+('\nEarlier conversation memory:\n'+summary if summary else ''))]+history[summarized:],inference_model,progress,cancelled,
                            **({'prepare_messages':prepare} if memory_needed else {}),
                            context_tokens=context_tokens,max_tokens=int(card.get("max_tokens",768)),temperature=float(card.get("temperature",.75)),return_metadata=True,on_chunk=streamed,on_reasoning=reasoning_chunk,**({'private_root':self.root.parent} if inference_model.startswith('trained:') else {}),**({'thinking_enabled':False} if not card.get('thinking_enabled',True) else {}))
        except Exception as error:
            status="interrupted" if isinstance(error,InterruptedError) else "failed"
            history[-1]["status"]=status
            if continuation:
                history.pop();history[-1].update(content=previous+continuation_suffix(previous,''.join(partial)),status=status,partial=True)
                if provided_reasoning:history[-1]['model_reasoning']=history[-1].get('model_reasoning','')+'\n'+''.join(provided_reasoning)
            elif partial or provided_reasoning:
                history.append(dict(role="assistant",content="".join(partial),model=inference_model,
                                    sender=card["name"],turn_id=turn_id,status=status,partial=True,model_reasoning=''.join(provided_reasoning)))
            with self.lock:
                current=self.get(identifier)
                current.update(messages=history,summary=summary,summarized_count=summarized,last_route=route)
                self.save(current)
            raise
        reply=result["text"] if isinstance(result,dict) else result
        if continuation:
            history.pop()
            history[-1].update(content=previous+continuation_suffix(previous,reply),model=inference_model,status='complete',partial=False,
                continuation_count=int(history[-1].get('continuation_count',0))+1)
        else:
            history[-1]["status"]="complete"
            history.append(dict(role="assistant",content=reply,model=inference_model,turn_id=turn_id,status='complete',capability=route["capability"],sender="Coding assistant" if route["capability"]=="code" else card["name"]))
        with self.lock:
            current=self.get(identifier)
            current.update(messages=history,summary=summary,summarized_count=summarized,model=model_id,last_route=route)
            reasoning=result.get('reasoning','') if isinstance(result,dict) else ''.join(provided_reasoning)
            if reasoning:history[-1]['model_reasoning']=(history[-1].get('model_reasoning','')+'\n' if continuation and history[-1].get('model_reasoning') else '')+reasoning
            if isinstance(result,dict):
                current['context_info']=result.get('context',{});current['usage']=result.get('usage',{});current['performance']=result.get('performance',{})
            saved=self.save(current)
        if artifact_plan:
            from ttv.chat.artifact_delivery import for_reply
            delivery=for_reply(artifact_plan,history[-1]['content'])
            with self.lock:
                saved=self.get(identifier);saved['messages'][-1]['artifact_delivery']=delivery
                saved=self.save(saved)
        return saved
