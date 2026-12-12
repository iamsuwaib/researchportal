#!/usr/bin/env python3
"""Manual check of live redirects and tags (run by the url-check workflow). Follows nothing; prints each hop."""
import http.client, re, sys, urllib.parse

URLS = sys.argv[1:] or [
    "http://researchscholarships.org/", "http://researchscholarships.org/phd", "http://researchscholarships.org/phd.html",
    "http://www.researchscholarships.org/", "https://www.researchscholarships.org/phd",
    "https://researchscholarships.org/phd.html", "https://researchscholarships.org/phd", "https://researchscholarships.org/phd/",
    "https://researchscholarships.org/index.html", "https://researchscholarships.org/",
    "https://researchscholarships.org/positions/phd-in-political-science-fall-2027-entry-yale-university.html",
    "https://researchscholarships.org/positions/phd-in-political-science-fall-2027-entry-yale-university",
    "https://researchscholarships.org/guides/index.html", "https://researchscholarships.org/guides/",
    "https://researchscholarships.org/guides", "https://researchscholarships.org/services.html",
    "https://researchscholarships.org/sitemap.xml", "https://researchscholarships.org/no-such-page",
]


def hop(url):
    u = urllib.parse.urlsplit(url)
    C = http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection
    c = C(u.netloc, timeout=20)
    c.request("GET", (u.path or "/") + (f"?{u.query}" if u.query else ""), headers={"User-Agent": "Mozilla/5.0 url-check"})
    r = c.getresponse()
    body = r.read(400_000).decode("utf-8", "replace") if r.status == 200 else ""
    return r.status, r.getheader("Location"), body


for start in URLS:
    url, chain = start, []
    for _ in range(6):
        st, loc, body = hop(url)
        chain.append(f"{st}")
        if loc and 300 <= st < 400:
            url = urllib.parse.urljoin(url, loc)
            chain.append(f"-> {url}")
            continue
        break
    can = re.search(r'rel="canonical" href="([^"]+)"', body)
    og = re.search(r'property="og:url" content="([^"]+)"', body)
    print(f"{start}\n    {' '.join(chain)}\n    canonical={can.group(1) if can else '-'} og={og.group(1) if og else '-'}")
