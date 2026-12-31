"""Isolated protocol adapter for the owner-authorized Harnessman browser hands."""
import json,os,queue,sys
from pathlib import Path
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def main():
    sys.path.insert(0, str(Path(sys.argv[1]) / 'site-packages'))
    os.environ['PLAYWRIGHT_BROWSERS_PATH'] = str(Path(sys.argv[1]) / 'chromium')
    from ttv.agents.harness_browser_hands import BrowserHands
    from ttv.agents.harness_browser_registry import BrowserToolRegistry
    hands = BrowserHands(queue.Queue(), profile_root=sys.argv[2], headless=True)
    registry = BrowserToolRegistry(hands)
    try:
        for line in sys.stdin:
            try:
                request = json.loads(line)
                result = registry.call(request['name'], request.get('arguments', {}))
                response = dict(ok=result.ok, text=result.text)
            except Exception as error:
                response = dict(ok=False, text=type(error).__name__ + ': ' + str(error))
            print('TTV_BROWSER ' + json.dumps(response), flush=True)
    finally:
        hands.stop()
        if hands.thread:
            hands.thread.join(timeout=5)


if __name__ == '__main__':
    main()
