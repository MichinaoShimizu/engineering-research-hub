"""Read-only structural checks for an isolated Jekyll output."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import urlsplit, unquote
import xml.etree.ElementTree as ET

NS={"a":"http://www.w3.org/2005/Atom"}
class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags=set()
    def handle_starttag(self,tag,attrs):
        self.tags.add(tag)

def check(site,url,topic,historical=False):
    u=urlsplit(url)
    prefix="/engineering-research-hub/"
    if u.scheme!="https" or u.netloc!="michinaoshimizu.github.io" or not u.path.startswith(prefix) or u.query or u.fragment:
        raise ValueError("unexpected article URL")
    rel=Path(unquote(u.path[len(prefix):]))
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:
        raise ValueError("invalid article path")
    path=site/rel
    if path.is_dir(): path=path/"index.html"
    page=Page()
    page.feed(path.read_text(encoding="utf-8"))
    if not {"html","title","body","h1"} <= page.tags:
        raise ValueError("incomplete article HTML")
    if not re.fullmatch(r"[a-z0-9-]+",topic):
        raise ValueError("invalid topic")
    for feed in (site/"feed.xml",site/"feed"/(topic+".xml")):
        root=ET.parse(feed).getroot()
        if root.tag!="{"+NS["a"]+"}feed":
            raise ValueError("invalid Atom feed")
        entries=root.findall("a:entry",NS)
        ids=[e.findtext("a:id",namespaces=NS) for e in entries]
        if any(not i for i in ids) or len(ids)!=len(set(ids)):
            raise ValueError("missing or duplicate feed IDs")
        matches=[e for e in entries if any(l.get("href")==url for l in e.findall("a:link",NS))]
        if not historical and len(matches)!=1:
            raise ValueError("article missing or duplicated in "+str(feed))
        for e in matches:
            if not e.findtext("a:published",namespaces=NS) or not e.findtext("a:updated",namespaces=NS):
                raise ValueError("missing feed timestamps")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("site",type=Path)
    p.add_argument("--article-url",required=True)
    p.add_argument("--topic",required=True)
    p.add_argument("--historical",action="store_true")
    a=p.parse_args()
    check(a.site,a.article_url,a.topic,a.historical)
    print("Rendered HTML and Atom structure passed; visual review still required.")
