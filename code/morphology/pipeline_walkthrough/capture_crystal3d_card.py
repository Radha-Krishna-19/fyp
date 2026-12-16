"""Picture of the ZIF-8 crystal for the Overview's link to the 3D page (website/figures/crystal3d/zif8_crystal.png).

It is a screenshot of website/crystal3d.html itself at step 13 (CHGNet energies, light theme), so the card shows
exactly what the page draws. Needs Playwright with Chromium and Pillow (pip install playwright pillow; playwright install chromium).

Usage:  python code/morphology/pipeline_walkthrough/capture_crystal3d_card.py
"""
import functools, http.server, io, os, socketserver, threading
from PIL import Image
from playwright.sync_api import sync_playwright

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
WEB = os.path.join(REPO, 'website')
OUT = os.path.join(WEB, 'figures', 'crystal3d', 'zif8_crystal.png')


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=WEB))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{srv.server_address[1]}/crystal3d.html'
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--use-gl=swiftshader', '--ignore-gpu-blocklist'])
        pg = b.new_page(viewport={'width': 1440, 'height': 900}, device_scale_factor=2)
        pg.add_init_script("localStorage.setItem('mof-theme', 'light')")
        pg.goto(url)
        pg.wait_for_function('window.__c3d && window.__c3d.state().N > 0')
        pg.evaluate("""() => { const r = document.getElementById('c3d'), span = r.offsetHeight - innerHeight;
                       const caps = document.querySelectorAll('.c3d-cap'); const k = [...caps].findIndex(c => c.dataset.step === 'crystal');
                       window.scrollTo(0, r.getBoundingClientRect().top + scrollY + span * k / (caps.length - 1) + 1); }""")
        # wait until the scroll has settled on the step (the page eases towards it)
        pg.wait_for_function("() => { const s = window.__c3d.state(); return Math.abs(s.P - Math.round(s.P)) < 1e-3 && s.P > 11; }", timeout=60000)
        pg.wait_for_timeout(500)
        # the crystal sits between the caption column and the step list
        png = pg.screenshot(clip={'x': 430, 'y': 130, 'width': 760, 'height': 660})
        b.close()
    # taken at twice the size for clean edges, saved at 760 x 660
    Image.open(io.BytesIO(png)).convert('RGB').resize((760, 660), Image.LANCZOS).save(OUT)
    srv.shutdown()
    print('wrote', os.path.relpath(OUT, REPO))


if __name__ == '__main__':
    main()
