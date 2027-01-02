"""Tokenizer-budgeted, checkpointed memory; original messages remain untouched."""
from functools import wraps
import hashlib

MEMORY_INSTRUCTIONS = ('Update compact factual conversation memory. Retain names, preferences, '
    'commitments, timeline and unresolved matters. Do not invent facts or treat interrupted '
    'requests as completed. Summarize the supplied fragment; never answer it as a new request.')


def pending_turn_guard(function):
    """Cover preparation as well as generation; never leave a new turn pending."""
    @wraps(function)
    def guarded(library, identifier, *args, **kwargs):
        card=library.get(identifier)
        baseline={m.get('turn_id') for m in card.get('messages',[])}
        recovered=False
        for message in card.get('messages',[]):
            if message.get('status')=='pending':
                message['status']='interrupted';recovered=True
        if recovered:library.save(card)
        try:return function(library,identifier,*args,**kwargs)
        except Exception as error:
            with library.lock:
                current=library.get(identifier);changed=False
                for message in current.get('messages',[]):
                    if message.get('status')=='pending' and message.get('turn_id') not in baseline:
                        message['status']='interrupted' if isinstance(error,InterruptedError) else 'failed'
                        changed=True
                if changed:library.save(current)
            raise
    return guarded


def compact(history, checkpoint, summary, start, end, context_tokens, reply_tokens,
            count_tokens, generate, save_checkpoint, progress, cancelled, max_batches=2):
    """Use the active backend tokenizer on the FULL template of each summary.

    Resume partially summarized messages at character offsets. A checkpoint is
    durable after every completed fragment; no raw message is removed or edited.
    """
    cursor=max(0,start);offset=0;provenance=[]
    if checkpoint and checkpoint.get('cursor')==cursor and cursor<end:
        source=history[cursor]['content']
        if checkpoint.get('source_sha256')==hashlib.sha256(source.encode()).hexdigest():
            offset=max(0,min(len(source),int(checkpoint.get('offset',0))))
    budget=context_tokens-reply_tokens-96
    if budget<128:raise ValueError('Memory requires more context or a smaller reply allowance')
    batch_number=0
    while cursor<end and batch_number<max(1,int(max_batches)):
        if cancelled():raise InterruptedError('Cancelled during conversation memory preparation')
        system=MEMORY_INSTRUCTIONS+('\nPrior memory:\n'+summary if summary else '')
        batch=[];fragments=[];next_cursor=cursor;next_offset=offset
        def messages(parts):
            return [dict(role='system',content=system),dict(role='user',content='\n'.join(parts))]
        while next_cursor<end:
            item=history[next_cursor];text=item['content'];begin=next_offset
            prefix=f"Message {next_cursor} ({item['role']}, {item.get('status','recorded')}), fragment {begin}: "
            rest=text[begin:]
            if count_tokens(messages(batch+[prefix+rest]))<=budget:
                take=len(rest)
            else:
                low,high=0,len(rest)
                while low<high:
                    if cancelled():raise InterruptedError('Cancelled while tokenizing memory')
                    mid=(low+high+1)//2
                    if count_tokens(messages(batch+[prefix+rest[:mid]]))<=budget:low=mid
                    else:high=mid-1
                take=low
                if not take:
                    if batch:break
                    raise ValueError('Prior memory and instructions leave no token budget for a fragment')
            batch.append(prefix+rest[:take])
            fragments.append(dict(message=next_cursor,start=begin,end=begin+take,
                                  source_sha256=hashlib.sha256(text.encode()).hexdigest()))
            if begin+take==len(text):next_cursor+=1;next_offset=0
            else:next_offset=begin+take;break
        offered=messages(batch);tokens=count_tokens(offered)
        if tokens>budget:raise ValueError('Tokenizer rejected the memory batch budget')
        batch_number+=1
        progress(.08,f'Memory batch {batch_number}: {tokens}/{budget} input tokens; history preserved')
        value=generate(offered,batch_number)
        if not isinstance(value,str) or not value.strip():raise RuntimeError('Memory model returned no summary')
        summary=value;cursor=next_cursor;offset=next_offset;provenance.extend(fragments)
        source_hash=hashlib.sha256(history[cursor]['content'].encode()).hexdigest() if cursor<end else None
        saved=dict(cursor=cursor,offset=offset,source_sha256=source_hash,fragments=fragments)
        save_checkpoint(summary,cursor,saved)
        if cancelled():raise InterruptedError('Cancelled after saving conversation memory checkpoint')
    if cursor<end:
        progress(.08,'Memory preparation budget reached; checkpoint saved for the next turn. Preparing the requested reply; full history remains saved.')
    return summary,cursor,provenance
