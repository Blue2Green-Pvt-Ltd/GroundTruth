"""Record the demo clips from the real app, driven by a script (no hand recording).

    python tools/record/record.py                 # every clip
    python tools/record/record.py D01 P02         # only these clips (state builds up in order, so run from the start for a clean take)

Starts its own copy of GroundTruth on port 8810 with a fresh copy of the evidence pack (your own app,
database and uploads are not touched), then clicks through each beat in Chrome with a visible cursor and
writes one MP4 per beat to recordings/. Frames come from Chrome's screencast, so the picture is the page
itself (1920x1080 desk, 430x932 @2x phone). Answers are live: waits are recorded and cut in the edit.
"""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request

from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "recordings")
STATE = os.path.join(ROOT, ".cache", "record")
FF = r"C:\Users\arya2\Arya Code\videoCreation\node_modules\@remotion\compositor-win32-x64-msvc\ffmpeg.exe"
PORT = 8810
BASE = f"http://localhost:{PORT}"
A = lambda *p: os.path.join(ROOT, "assets", *p)

CURSOR_JS = r"""
(() => {
  if (window.__cur) return;
  const touch = matchMedia('(pointer: coarse)').matches || navigator.maxTouchPoints > 0;
  const c = document.createElement('div');
  c.id = '__cur';
  c.style.cssText = 'position:fixed;left:0;top:0;z-index:2147483647;pointer-events:none;will-change:transform;transition:opacity .2s';
  c.innerHTML = touch
    ? '<div style="width:34px;height:34px;margin:-17px 0 0 -17px;border-radius:50%;background:rgba(15,17,21,.22);border:2px solid rgba(255,255,255,.9);box-shadow:0 2px 8px rgba(0,0,0,.25)"></div>'
    : '<svg width="26" height="26" viewBox="0 0 24 24" style="filter:drop-shadow(0 2px 3px rgba(0,0,0,.35))"><path d="M4 2.5l15 9-6.6 1.5 3.8 7.2-2.6 1.3-3.8-7.3L4.6 19z" fill="#0F1115" stroke="#fff" stroke-width="1.4" stroke-linejoin="round"/></svg>';
  let x = innerWidth * 0.62, y = innerHeight * 0.58;
  const put = () => c.style.transform = `translate(${x}px,${y}px)`;
  const mount = () => { if (!document.body) return requestAnimationFrame(mount); document.body.appendChild(c); put(); };
  mount();
  if (touch) c.style.opacity = '0';
  window.__cur = {
    move(tx, ty, ms) {
      if (touch) { x = tx; y = ty; put(); c.style.opacity = '1'; return new Promise(r => setTimeout(r, 120)); }
      const x0 = x, y0 = y, t0 = performance.now();
      return new Promise(res => { const step = now => { const k = Math.min(1, (now - t0) / ms), e = k < .5 ? 4*k*k*k : 1 - Math.pow(-2*k + 2, 3) / 2;
        x = x0 + (tx - x0) * e; y = y0 + (ty - y0) * e; put(); k < 1 ? requestAnimationFrame(step) : res(); }; requestAnimationFrame(step); });
    },
    tap() {
      const r = document.createElement('div');
      r.style.cssText = `position:fixed;left:${x}px;top:${y}px;width:12px;height:12px;margin:-6px 0 0 -6px;border-radius:50%;border:2px solid #0F1115;background:rgba(212,255,58,.55);z-index:2147483646;pointer-events:none;transition:all .45s ease-out`;
      document.body.appendChild(r); requestAnimationFrame(() => { r.style.transform = 'scale(4.2)'; r.style.opacity = '0'; });
      setTimeout(() => r.remove(), 500);
      if (touch) setTimeout(() => c.style.opacity = '0', 420);
    }
  };
})();
"""


# ------------------------------------------------------------------ server
def start_server():
    if os.path.exists(STATE):
        shutil.rmtree(STATE)
    ev = os.path.join(STATE, "evidence")
    shutil.copytree(os.path.join(ROOT, "evidence", "kestrel-dc1"), ev, ignore=shutil.ignore_patterns("inbox"))
    env = dict(os.environ, GT_EVIDENCE=ev, GT_DB=os.path.join(STATE, "gt.db"), GT_JOURNAL=os.path.join(STATE, "journal.db"),
               GT_CACHE=os.path.join(ROOT, ".cache"), GT_PORT=str(PORT), PYTHONIOENCODING="utf-8")
    print("reading the evidence pack (cached model calls)...")
    subprocess.run([sys.executable, "-m", "groundtruth", "ingest"], cwd=ROOT, env=env, check=True, stdout=subprocess.DEVNULL)
    log = open(os.path.join(STATE, "server.log"), "w")
    srv = subprocess.Popen([sys.executable, "-m", "groundtruth.web"], cwd=ROOT, env=env, stdout=log, stderr=log)
    for _ in range(120):
        try:
            urllib.request.urlopen(BASE + "/api/blueprint", timeout=2)
            return srv
        except Exception:
            time.sleep(0.5)
    srv.kill()
    sys.exit("server did not start; see " + os.path.join(STATE, "server.log"))


def api(path):
    return json.load(urllib.request.urlopen(BASE + path, timeout=30))


# ------------------------------------------------------------------ capture
class Rec:
    """Chrome screencast frames -> MP4 at 30 fps (each frame held until the next one)."""

    def __init__(self, page, size):
        self.page, self.size = page, size
        self.cdp = page.context.new_cdp_session(page)
        self.frames = []
        self.cdp.on("Page.screencastFrame", self._frame)

    def _frame(self, p):
        self.frames.append((p["metadata"]["timestamp"], p["data"]))
        try:
            self.cdp.send("Page.screencastFrameAck", {"sessionId": p["sessionId"]})
        except Exception:
            pass

    def start(self):
        self.frames = []
        self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": self.size[0], "maxHeight": self.size[1],
                                               "everyNthFrame": 1})
        self.page.wait_for_timeout(300)

    def stop(self, name):
        self.page.wait_for_timeout(200)
        end = time.time()
        self.cdp.send("Page.stopScreencast")
        if not self.frames:
            print("  no frames for", name); return
        ts = [f[0] for f in self.frames]
        gaps = sorted(b - a for a, b in zip(ts, ts[1:]))
        print(f"  fastest 10% of frame gaps: {1 / max(gaps[len(gaps) // 10], 1e-3):.0f} fps" if len(gaps) > 10 else "")
        tmp = tempfile.mkdtemp(dir=STATE)
        import base64
        lines = []
        for i, (ts, data) in enumerate(self.frames):
            f = os.path.join(tmp, f"{i:05d}.jpg")
            open(f, "wb").write(base64.b64decode(data))
            nxt = self.frames[i + 1][0] if i + 1 < len(self.frames) else max(end, ts + 0.1)
            lines += [f"file '{f.replace(os.sep, '/')}'", f"duration {max(nxt - ts, 0.001):.4f}"]
        lines.append(lines[-2])   # concat demuxer: repeat the last file so its duration counts
        open(os.path.join(tmp, "list.txt"), "w").write("\n".join(lines))
        os.makedirs(OUT, exist_ok=True)
        out = os.path.join(OUT, name + ".mp4")
        subprocess.run([FF, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "list.txt"),
                        "-vf", f"scale={self.size[0]}:{self.size[1]}:flags=lanczos,format=yuv420p", "-r", "30", "-fps_mode", "cfr",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-movflags", "+faststart", out], check=True)
        shutil.rmtree(tmp, ignore_errors=True)
        print(f"  wrote recordings/{name}.mp4  ({end - self.frames[0][0]:.1f} s, {len(self.frames)} frames)")


class Shot:
    """A page plus human-paced helpers: move the cursor to an element, then act."""

    def __init__(self, page, size):
        self.p, self.rec = page, Rec(page, size)

    def wait(self, s):
        self.p.wait_for_timeout(int(s * 1000))

    def go(self, path, settle=1.6):
        self.p.goto(BASE + path, wait_until="networkidle")
        self.p.evaluate("document.fonts.ready")
        self.wait(settle)

    def to(self, sel, ms=700, nth=0):
        loc = self.p.locator(sel).nth(nth)
        loc.scroll_into_view_if_needed()
        b = loc.bounding_box()
        self.p.evaluate("([x,y,ms]) => window.__cur.move(x,y,ms)", [b["x"] + b["width"] / 2, b["y"] + b["height"] / 2, ms])
        return loc

    def click(self, sel, nth=0, ms=700, pause=0.25):
        loc = self.to(sel, ms, nth)
        self.wait(pause)
        self.p.evaluate("window.__cur.tap()")
        loc.click()

    def upload(self, sel, path, nth=0):
        loc = self.to(sel, 700, nth)
        self.wait(0.3)
        self.p.evaluate("window.__cur.tap()")
        with self.p.expect_file_chooser() as fc:
            loc.click()
        fc.value.set_files(path)

    def type(self, sel, text):
        self.click(sel)
        self.p.locator(sel).press_sequentially(text, delay=38)

    def scroll(self, y, el=None, s=1.4):
        js = f"document.querySelector('{el}').scrollTo({{top:{y},behavior:'smooth'}})" if el else f"window.scrollTo({{top:{y},behavior:'smooth'}})"
        self.p.evaluate(js)
        self.wait(s)

    def until(self, sel, timeout=150):
        self.p.locator(sel).first.wait_for(state="visible", timeout=timeout * 1000)


# ------------------------------------------------------------------ beats (in recording order: state builds up)
def D01_dashboard(d):
    d.go("/#dashboard", settle=0.2)
    d.rec.start(); d.wait(4.5)
    d.to(".ring, #ringv", 900); d.wait(1.2)
    d.scroll(520); d.wait(1.5); d.scroll(1100); d.wait(1.8); d.scroll(0); d.wait(1)


def D02_blueprint_ch2(d):
    d.go("/#blueprint&item=CH-2", settle=0.3)
    d.rec.start(); d.wait(3.5)
    d.scroll(400, "#sbody"); d.wait(2); d.scroll(0, "#sbody")
    d.click("#sclose"); d.wait(0.8)
    d.click(".bpside .slab[data-level=L4]"); d.wait(3)
    d.click(".bpside .slab[data-level=L3]"); d.wait(2)


def D03_tonight_rfi(d):
    d.go("/#tonight", settle=0.3)
    d.rec.start(); d.wait(3)
    d.scroll(700); d.wait(1.5)
    d.click(".card:has-text('UPS-B1') [data-draft]"); d.wait(1.8)
    d.click("#rail a[data-p=approvals]"); d.wait(2.2)
    d.click("[data-act][data-v=approve]"); d.wait(3)


def D04_payments_invoice(d):
    d.go("/#payments", settle=0.3)
    d.rec.start(); d.wait(3)
    d.to("tr[data-po='PO-118']", 900); d.wait(0.8)
    d.click("tr[data-po='PO-121']"); d.wait(2.5)
    d.scroll(450, "#sbody", 2); d.wait(2.5); d.scroll(1000, "#sbody", 2); d.wait(2)


def _ask_desk(d, q, name_wait=150):
    d.go("/#dashboard", settle=1.5)
    d.rec.start(); d.wait(0.8)
    d.type("#q", q); d.wait(0.4)
    d.p.keyboard.press("Enter")
    d.until("#sbody .sub", name_wait); d.wait(3)
    d.scroll(600, "#sbody", 2); d.wait(2.5); d.scroll(1400, "#sbody", 2); d.wait(2)


def D05_ask_commission(d):
    _ask_desk(d, "Can we commission the L3 chilled water loop tomorrow? If not, what's blocking it?")


def D06_ask_trap(d):
    _ask_desk(d, "What's the serial number of CRAH-302?")


def D07_ask_firepump(d):
    _ask_desk(d, "Is there a fire pump anywhere on site?")


def D08_ask_invoice(d):
    _ask_desk(d, "How much of AeroFlux's invoice AFX-INV-2611 is safe to pay, and why not all of it?")


def D09_skills(d):
    d.go("/#skills", settle=0.3)
    d.rec.start(); d.wait(3)
    if d.p.locator("[data-pb]").count():
        d.click("[data-pb]"); d.wait(2.5)
    else:
        d.wait(2)


def P01_room_p301(m):
    m.go("/m/room/P-301", settle=0.3)
    m.rec.start(); m.wait(3)
    m.scroll(500); m.wait(2); m.scroll(1100); m.wait(2); m.scroll(1800); m.wait(2)


def _mission(m, room, photo):
    m.go("/m#missions", settle=0.3)
    m.rec.start(); m.wait(2)
    card = f".card:has(.tag:text-is('{room}'))"
    if not m.p.locator(card).count():
        print(f"  no mission card for {room}; using the first card"); card = ".card"
    m.upload(f"{card} label.big", photo)
    m.until(f"{card} [id^=up] .mail, {card} [id^=up] .bad", 150); m.wait(3.5)


def P02_mission_b301(m):
    _mission(m, "B-301", A("mission_photos", "IMG_20261207_092500.jpg"))


def P03_mission_p301(m):
    _mission(m, "P-301", A("mission_photos", "IMG_20261207_153000.jpg"))


def D10_dashboard_after(d):
    d.go("/#dashboard", settle=0.2)
    d.rec.start(); d.wait(4.5); d.click("#rail a[data-p=tonight]"); d.wait(3)


def _gate(m, ticket, load):
    m.go("/m", settle=0.3)
    m.rec.start(); m.wait(1.5)
    m.click("a.hero"); m.wait(1.2)
    m.upload("label.big", A("gate_demo", ticket)); m.wait(1.2)
    m.upload("label.big", A("gate_demo", load), nth=1); m.wait(1.2)
    m.click("#go")
    m.until(".verdict", 150); m.wait(3)
    m.scroll(500); m.wait(2.5); m.scroll(1200); m.wait(2.5)


def P04_gate_dt0462(m):
    _gate(m, "TICKET_DT-0462.jpg", "IMG_20261207_113100.jpg")


def P05_gate_dt0465(m):
    _gate(m, "TICKET_DT-0465.jpg", "IMG_20261207_144600.jpg")


def P06_gate_dt0466(m):
    _gate(m, "TICKET_DT-0466.jpg", "IMG_20261207_161200.jpg")


ORDER = [D01_dashboard, D02_blueprint_ch2, D04_payments_invoice, D05_ask_commission, D06_ask_trap, D07_ask_firepump,
         D08_ask_invoice, D09_skills, D03_tonight_rfi, P01_room_p301, P02_mission_b301, P03_mission_p301, D10_dashboard_after,
         P04_gate_dt0462, P05_gate_dt0465, P06_gate_dt0466]


def main(only):
    srv = start_server()
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(channel="chrome", args=["--hide-scrollbars", "--font-render-hinting=none"])
            dc = b.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
            mc = b.new_context(viewport={"width": 430, "height": 932}, device_scale_factor=2, is_mobile=True, has_touch=True)
            for c in (dc, mc):
                c.add_init_script(CURSOR_JS)
            desk, phone = Shot(dc.new_page(), (1920, 1080)), Shot(mc.new_page(), (860, 1864))
            for beat in ORDER:
                name = beat.__name__
                if only and not any(name.startswith(o) for o in only):
                    continue
                print(name)
                s = phone if name.startswith("P") else desk
                try:
                    beat(s)
                    s.rec.stop(name)
                except Exception as e:
                    print("  FAILED:", str(e).splitlines()[0])
                    try: s.rec.cdp.send("Page.stopScreencast")
                    except Exception: pass
                    s.p.screenshot(path=os.path.join(OUT, name + "_FAILED.png"))
            b.close()
    finally:
        srv.kill()


if __name__ == "__main__":
    main(sys.argv[1:])
