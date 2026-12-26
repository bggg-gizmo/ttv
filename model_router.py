"""Transparent capability routing between installed local models, with no downloads."""
import re


def capability(text):
    if re.search(r"\b(website|webpage|html|css|javascript|typescript|python|debug|programming|code|coding|react|flask|sql)\b",text,re.I):return "code"
    return "chat"


def choose(text,preferred,models,enabled=True,unrestricted_only=True):
    task=capability(text)
    if not enabled:return dict(model=preferred,capability=task,changed=False,reason="Manual model selection")
    if task!="code":return dict(model=preferred,capability=task,changed=False,reason="Selected conversation model")
    candidates=[m for m in models if m.get("kind")=="chat" and m.get("installed") and (not unrestricted_only or m.get("unrestricted"))]
    eligible=[m for m in candidates if task in m.get("capabilities",["chat"])]
    if not eligible:return dict(model=preferred,capability=task,changed=False,reason="No installed specialist; using selected model")
    ranked=sorted(eligible,key=lambda m:(-m.get("priority",0),m["id"]!=preferred))
    selected=ranked[0]
    return dict(model=selected["id"],name=selected["name"],capability=task,changed=selected["id"]!=preferred,
                reason=("Coding specialist" if task=="code" else "Conversation model")+" · "+selected["name"])
