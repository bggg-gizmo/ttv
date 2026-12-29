"""Durable local operation receipts; no model or external service is required.

The caller must authorize commands separately. This module grants no permissions.
Command text and environment values are deliberately not persisted.
"""
from __future__ import annotations
from datetime import datetime, timezone
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import uuid


def now(): return datetime.now(timezone.utc).isoformat()


class ExecutionJournal:
    def __init__(self, root):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True)
        with self.connect() as db:
            db.execute('CREATE TABLE IF NOT EXISTS operations (id TEXT PRIMARY KEY, record TEXT NOT NULL)')

    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.root/'journal.sqlite3',timeout=30)
        db.execute('PRAGMA synchronous=FULL')
        try:
            with db: yield db
        finally: db.close()

    def save(self, record):
        with self.connect() as db:
            db.execute('INSERT OR REPLACE INTO operations VALUES (?,?)',
                       (record['id'],json.dumps(record,ensure_ascii=False)))

    def records(self):
        with self.connect() as db:
            return [json.loads(row[0]) for row in db.execute('SELECT record FROM operations ORDER BY rowid')]

    def start(self, requirement, label, argv):
        # The digest identifies the command without storing credentials in arguments.
        identifier=uuid.uuid4().hex
        record=dict(id=identifier,requirement=requirement,label=label,state='RUNNING',
                    started=now(),finished=None,exit_code=None,monitor_pid=os.getpid(),child_pid=None,
                    command_sha256=hashlib.sha256(json.dumps(list(argv)).encode()).hexdigest(),
                    log=identifier+'.log',artifacts=[],failure=None)
        self.save(record)
        return record

    def snapshot(self, destination):
        destination=Path(destination);destination.parent.mkdir(parents=True,exist_ok=True)
        temp=destination.with_name(destination.name+'.'+uuid.uuid4().hex+'.partial')
        records=self.records()
        with temp.open('w',encoding='utf-8') as stream:
            json.dump(dict(updated=now(),operations=records,
                           incomplete=[r['id'] for r in records if r['state'] in ('QUEUED','RUNNING')]),stream,indent=2)
            stream.flush();os.fsync(stream.fileno())
        temp.replace(destination)

    def enqueue(self,requirement,label,argv):
        record=dict(id=uuid.uuid4().hex,requirement=requirement,label=label,state='QUEUED',
            queued=now(),started=None,finished=None,exit_code=None,monitor_pid=None,child_pid=None,
            command_sha256=hashlib.sha256(json.dumps(list(argv)).encode()).hexdigest(),
            artifacts=[],failure=None)
        record['log']=record['id']+'.log';self.save(record)
        self.snapshot(self.root/'checkpoint.json');return record

    def run(self, requirement, label, argv, *, cwd=None, timeout=None, artifacts=(),queued_id=None):
        if queued_id is None:record=self.start(requirement,label,argv)
        else:
            with self.connect() as db:
                db.execute('BEGIN IMMEDIATE')
                row=db.execute('SELECT record FROM operations WHERE id=?',(queued_id,)).fetchone()
                if row is None:raise ValueError('Queued operation does not exist')
                record=json.loads(row[0])
                digest=hashlib.sha256(json.dumps(list(argv)).encode()).hexdigest()
                if record['state']!='QUEUED' or record['command_sha256']!=digest:
                    raise ValueError('Queued operation already claimed or command differs')
                record.update(state='RUNNING',started=now(),monitor_pid=os.getpid())
                db.execute('INSERT OR REPLACE INTO operations VALUES (?,?)',(record['id'],json.dumps(record,ensure_ascii=False)))
        process=None
        try:
            with (self.root/record['log']).open('wb') as log:
                process=subprocess.Popen(list(argv),cwd=cwd,stdin=subprocess.DEVNULL,
                    stdout=log,stderr=subprocess.STDOUT,
                    creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                record['child_pid']=process.pid;self.save(record)
                try: code=process.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    process.kill();process.wait();record['failure']='Command timeout'
                    code=process.returncode
                except BaseException:
                    process.kill();process.wait();raise
            record.update(exit_code=code,state='SUCCEEDED' if code==0 else 'FAILED')
            for path in map(Path,artifacts):
                if not path.is_file():
                    record.update(state='FAILED',failure='Expected artifact missing: '+path.name)
                    continue
                digest=hashlib.sha256()
                with path.open('rb') as stream:
                    for block in iter(lambda:stream.read(4*1024**2),b''):digest.update(block)
                record['artifacts'].append(dict(name=path.name,bytes=path.stat().st_size,sha256=digest.hexdigest()))
        except BaseException as error:
            # Error class only: exception strings may contain private command arguments.
            record.update(state='INTERRUPTED' if isinstance(error,(KeyboardInterrupt,SystemExit)) else 'FAILED',
                          failure=type(error).__name__)
            raise
        finally:
            record['finished']=now();self.save(record)
            self.snapshot(self.root/'checkpoint.json')
        return record
