"""Conservative explicit continuation intent; unrelated requests remain new turns."""
import re

def is_continuation(text):
    text=re.sub(r'\s+',' ',str(text).casefold().strip()).strip(' .!?')
    text=re.sub(r'^please\s+|\s+please$','',text)
    return text in {'continue','go on','keep going','carry on','resume','continue writing','continue the code',
        'continue your response','continue your last response','continue the previous response',
        'continue from where you left off','continue where you left off','finish the response','finish the code'}
