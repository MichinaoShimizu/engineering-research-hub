import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from check_rendered_site import check

class RenderedSiteTests(unittest.TestCase):
    def test_feed_and_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            site=Path(tmp)
            url="https://michinaoshimizu.github.io/engineering-research-hub/fixture.html"
            (site/"fixture.html").write_text("<html><title>fixture</title><body><h1>fixture</h1></body></html>")
            (site/"feed").mkdir()
            feed='<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>fixture</id><link href="'+url+'"/><published>2026-01-01T00:00:00Z</published><updated>2026-01-01T00:00:00Z</updated></entry></feed>'
            for p in (site/"feed.xml",site/"feed/engineering-organization.xml"): p.write_text(feed)
            check(site,url,"engineering-organization")
            (site/"feed.xml").write_text('<feed xmlns="http://www.w3.org/2005/Atom"/>')
            with self.assertRaises(ValueError): check(site,url,"engineering-organization")
            check(site,url,"engineering-organization",True)
