"""Desktop-only, user-initiated reading of one public HTTPS page."""
from html.parser import HTMLParser
import ipaddress
import socket
import urllib.parse
import urllib.request

class _Text(HTMLParser):
    def __init__(self):super().__init__();self.parts=[];self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style","noscript"):self.skip+=1
        elif tag in ("p","div","br","h1","h2","h3","li"):self.parts.append("\n")
    def handle_endtag(self,tag):
        if tag in ("script","style","noscript"):self.skip=max(0,self.skip-1)
    def handle_data(self,data):
        if not self.skip:self.parts.append(data)

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*_):raise ValueError("Open the final public HTTPS address directly")

def read_page(url):
    parsed=urllib.parse.urlsplit(url.strip())
    if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Enter a public HTTPS page address")
    addresses=socket.getaddrinfo(parsed.hostname,443,type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(item[4][0]).is_global for item in addresses):
        raise ValueError("Only public internet pages can be attached")
    opener=urllib.request.build_opener(_NoRedirect())
    request=urllib.request.Request(url,headers={"User-Agent":"TTV-desktop-reader/1.0","Accept":"text/html,text/plain"})
    with opener.open(request,timeout=15) as response:
        kind=response.headers.get_content_type()
        if kind not in ("text/html","text/plain"):raise ValueError("Choose an HTML or text page")
        data=response.read(512001)
        if len(data)>512000:raise ValueError("Page exceeds the 500 KiB reader limit")
        content=data.decode(response.headers.get_content_charset() or "utf-8",errors="replace")
    if kind=="text/html":
        parser=_Text();parser.feed(content);content=" ".join(" ".join(parser.parts).split())
    return f"\n\n[User-selected public page: {url}]\n{content[:50000]}\n[/End page]"
