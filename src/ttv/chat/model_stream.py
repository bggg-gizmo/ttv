"""Separate only explicitly supplied provider fields; never invent reasoning."""
def fields(delta):
    content=delta.get('content') or ''
    reasoning=delta.get('reasoning_content') or delta.get('reasoning') or ''
    if not isinstance(content,str) or not isinstance(reasoning,str):raise ValueError('Unsupported structured model stream field')
    return content,reasoning
