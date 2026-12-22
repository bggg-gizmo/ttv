"""Local GGUF chat and persistent editable character cards; no cloud calls."""
from __future__ import annotations
import json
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


from render_guard import serialized

@serialized
def complete(messages, model_id="qwen-15b", progress=lambda *_:None, cancelled=lambda:False,
             temperature=.75, max_tokens=512):
    from studio_models import MODELS, installed, model_path, llama_server
    from studio_models import engines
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
    with socket.socket() as probe:
        probe.bind(("127.0.0.1",0))
        port = probe.getsockname()[1]
    token = secrets.token_urlsafe(32)
    command = [str(binary),"--model",str(model_file),"--host","127.0.0.1",
               "--port",str(port),"--api-key",token,"--n-gpu-layers","0",
               "--ctx-size","4096","--threads",str(max(1,min(6,(os.cpu_count() or 4)-1))),
               "--parallel","1","--batch-size","128","--no-webui","--no-warmup"]
    env=os.environ.copy()
    windows=Path(env.get("SystemRoot","C:/Windows"))
    env["PATH"]=os.pathsep.join((str(binary.parent),str(windows/"System32"),str(windows)))
    env["CUDA_VISIBLE_DEVICES"]="-1"
    progress(.03,"Loading GGUF model on CPU")
    process=subprocess.Popen(command,env=env,cwd=binary.parent,stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    def check():
        if cancelled():
            raise InterruptedError("Chat cancelled")
        if process.poll() is not None:
            raise RuntimeError(f"GGUF backend stopped ({process.returncode}). Check the selected model and CPU runtime.")
    try:
        ready=False
        for _ in range(600):
            check()
            try:
                req=urllib.request.Request(f"http://127.0.0.1:{port}/health",headers={"Authorization":"Bearer "+token})
                with urllib.request.urlopen(req,timeout=1) as r:
                    ready=r.status==200
                if ready:break
            except (OSError,urllib.error.URLError):
                time.sleep(.1)
        if not ready:raise RuntimeError("GGUF backend did not become ready in one minute")
        # Bound history rather than allowing a long conversation to overflow KV memory.
        first=messages[0] if messages and messages[0]["role"]=="system" else None
        history=messages[1:] if first else list(messages)
        history=list(history)
        while len(history)>1 and sum(len(m["content"]) for m in history)>8500:
            history.pop(0)
        if first:history.insert(0,dict(first,content=first["content"][:5500]))
        payload=json.dumps(dict(messages=history,temperature=float(temperature),max_tokens=min(1024,int(max_tokens)),stream=False)).encode()
        response_queue=queue.Queue()
        def request():
            try:
                req=urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",payload,
                        headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"})
                with urllib.request.urlopen(req,timeout=900) as r:result=json.load(r)
                response_queue.put((True,result["choices"][0]["message"]["content"]))
            except Exception as error:response_queue.put((False,error))
        threading.Thread(target=request,daemon=True).start()
        progress(.2,"Writing the reply locally")
        while True:
            check()
            try:ok,value=response_queue.get(timeout=.2)
            except queue.Empty:continue
            if not ok:raise RuntimeError(str(value))
            progress(1.,"Reply ready")
            return value
    finally:
        if process.poll() is None:
            process.terminate()
            try:process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill();process.wait(timeout=5)


class PersonaLibrary:
    def __init__(self,root):
        self.root=Path(root)
        self.root.mkdir(parents=True,exist_ok=True)
        self.lock=threading.RLock()

    def _path(self,identifier):
        if len(identifier)!=32 or any(c not in "0123456789abcdef" for c in identifier):
            raise ValueError("Invalid persona ID")
        return self.root/(identifier+".json")

    def list(self):
        with self.lock:
            return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(self.root.glob("*.json"))]

    def get(self,identifier):
        with self.lock:return json.loads(self._path(identifier).read_text(encoding="utf-8"))

    def save(self,card):
        with self.lock:
            identifier=card.get("id") or uuid.uuid4().hex
            target=self._path(identifier)
            old=self.get(identifier) if target.exists() else {}
            result={**old,**{k:card[k] for k in ("name","description","personality","scenario","first_mes","mes_example","image") if k in card}}
            result.update(id=identifier,name=str(result.get("name") or "New character")[:100])
            for key in ("description","personality","scenario","first_mes","mes_example"):
                result[key]=str(result.get(key,""))[:12000]
            result.setdefault("messages",[])
            if "messages" in card:
                if not isinstance(card["messages"], list):
                    raise ValueError("Conversation messages must be a list")
                result["messages"] = []
                for message in card["messages"][-2000:]:
                    if not isinstance(message, dict) or message.get("role") not in ("user", "assistant"):
                        raise ValueError("Conversation messages must have user or assistant roles")
                    result["messages"].append({"role": message["role"], "content": str(message.get("content", ""))[:12000]})
            partial=target.with_suffix(".partial")
            partial.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
            partial.replace(target)
            return result

    def generate(self,context,instructions,model_id,progress,cancelled,image=""):
        text=complete([
            {"role":"system","content":"Create a fictional roleplay character. Return ONLY JSON with keys name, description, personality, scenario, first_mes, mes_example. Give specific appearance, backstory, motivations and distinct dialogue. The image context is its generation prompt or a user description; do not claim to have visually inspected a photo."},
            {"role":"user","content":f"Image context: {context[:6000]}\nExtra instructions: {instructions[:4000]}"}
        ],model_id,progress,cancelled,max_tokens=768)
        try:card=json.loads(text[text.index("{"):text.rindex("}")+1])
        except (ValueError,TypeError):
            raise RuntimeError("The model returned an invalid character card. Retry, select the larger model, or enter a persona manually.")
        if not isinstance(card,dict):raise ValueError("The model returned no character card")
        card["image"]=image
        return self.save(card)

    def chat(self,identifier,text,model_id,progress,cancelled,role="user"):
        card=self.get(identifier)
        if not text.strip():raise ValueError("Enter a message")
        system=(f"Roleplay as {card['name']}. Stay consistent with this editable character card.\n"
                f"Appearance/backstory: {card.get('description','')}\nPersonality: {card.get('personality','')}\n"
                f"Scenario: {card.get('scenario','')}\nDialogue examples: {card.get('mes_example','')}")
        history=list(card.get("messages",[]))
        if not history and card.get("first_mes"):history.append(dict(role="assistant",content=card["first_mes"]))
        offered=text if role=="user" else "[Narrator instruction] "+text
        history.append(dict(role="user",content=offered[:8000]))
        reply=complete([dict(role="system",content=system)]+history,model_id,progress,cancelled)
        history.append(dict(role="assistant",content=reply))
        card["messages"]=history
        with self.lock:
            target=self._path(identifier)
            partial=target.with_suffix(".partial")
            partial.write_text(json.dumps(card,ensure_ascii=False,indent=2),encoding="utf-8")
            partial.replace(target)
        return card
