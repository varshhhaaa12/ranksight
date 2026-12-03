"""A small fake website served through httpx.MockTransport - tests never touch the network."""
import httpx

LONG_META = "Acme Shop sells handmade ceramic mugs and bowls, shipped worldwide with free returns."  # 84 chars


def page(title=None, meta=None, body="", extra_head=""):
    t = f"<title>{title}</title>" if title is not None else ""
    m = f'<meta name="description" content="{meta}">' if meta is not None else ""
    return f"<html><head>{t}{m}{extra_head}</head><body>{body}</body></html>"


SITE = {
    "/": (200, page("Acme Shop – Handmade Ceramic Mugs and Bowls", LONG_META,
                    '<h1>Handmade ceramics</h1><h2>Bestsellers</h2><h3>Mugs</h3>'
                    '<img src="/hero.jpg" alt="Blue glazed ceramic mug on a wooden table">'
                    '<img src="/spacer.gif" alt="">'
                    '<a href="/pricing">Pricing</a> <a href="/about">About</a> <a href="/old-page">Old</a>'
                    '<a href="/flaky">Flaky</a> <a href="/moved">Moved</a> <a href="https://external.com/x">Ext</a>')),
    "/pricing": (200, page("Pricing", None,
                           '<h2>Plans</h2><h4>Basic</h4><img src="/plan.png"><img src="/IMG_2041.jpg" alt="IMG_2041.jpg">'
                           '<a href="/">Home</a> <a href="/about">About</a>')),
    "/about": (200, page("Acme Shop – Handmade Ceramic Mugs and Bowls", LONG_META,
                         '<h1>About us</h1><h1>Our story</h1><a href="/pricing">Pricing</a>')),
    "/old-page": (404, "<html><body>Not found</body></html>"),
    "/flaky": (503, "busy"),
    "/moved": (301, "/about"),
}


def handler(site=SITE):
    def respond(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /admin\n", headers={"content-type": "text/plain"})
        if path not in site:
            return httpx.Response(404, text="nope", headers={"content-type": "text/html"})
        status, body = site[path]
        if status in (301, 302):
            return httpx.Response(status, headers={"location": f"https://acme-shop.com{body}"})
        return httpx.Response(status, text=body, headers={"content-type": "text/html; charset=utf-8"})
    return respond


def transport(site=SITE) -> httpx.MockTransport:
    return httpx.MockTransport(handler(site))
