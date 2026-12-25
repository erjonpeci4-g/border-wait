"""One polite way to read a web page, used by every fetcher."""
import socket
import time
import urllib.error
import urllib.request

AGENT = "Mozilla/5.0 (compatible; border-wait/1.0)"

_real = socket.getaddrinfo
socket.getaddrinfo = lambda h, p, f=0, *a, **k: _real(h, p, socket.AF_INET, *a, **k)  # IPv6 hangs on some networks


def fetch(url, tries=3, wait=4, timeout=25):
    """Return the page as bytes. Waits longer after each failure, gives up at once on 'not found'."""
    for n in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404) or n + 1 == tries:
                raise
        except OSError:
            if n + 1 == tries:
                raise
        time.sleep(wait * 2 ** n)
