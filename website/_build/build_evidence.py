"""Write _build/fragments/evidence.before.html from evidence_data.py.

Code references are resolved to file:line in the repository at build time, so the links follow the code.
The build stops if a referenced piece of code is missing, or if the water chemical potential recomputed
from the NIST-JANAF numbers disagrees with the value in mofwulff.py."""
import html, re
from pathlib import Path
from evidence_data import ENTRIES

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
GH = "https://github.com/Radha-Krishna-19/fyp/blob/main/"
LABEL = {"proven": ("Proven here", "good"), "literature": ("Established in the literature", "brand"),
         "benchmark": ("Shown on benchmarks", "warn"), "open": ("Not yet tested", "bad")}
e = html.escape


def line_of(path, text):
    for i, l in enumerate((REPO / path).read_text(encoding="utf-8").splitlines(), 1):
        if text in l:
            return i
    raise SystemExit(f"evidence: '{text}' not found in {path}")


def water_working():
    """dmu(T) = [H(T) - H(0)] - T S(T) for steam at 1 bar (JANAF H-064), then minus the Gibbs energy of
    vaporisation to reach the liquid (JANAF H-063 and H-064 Gibbs energies of formation)."""
    T, dH, S = 298.15, 9.904, 188.834e-3                      # kJ/mol, kJ/mol/K
    g_gas, g_liq = -228.582, -237.141                          # kJ/mol
    kj_to_ev = 1 / 96.4853
    vap = (dH - T * S) * kj_to_ev
    dg_vap = g_gas - g_liq
    liq = (dH - T * S - dg_vap) * kj_to_ev
    code = (REPO / "code/morphology/pipeline_walkthrough/mofwulff.py").read_text()
    in_code = float(re.search(r'"liquid_298K":\s*(-?[\d.]+)', code).group(1))
    if abs(liq - in_code) > 5e-4:
        raise SystemExit(f"evidence: liquid water dmu {liq:.4f} eV differs from mofwulff.py {in_code}")
    return (f"Steam, 298.15 K, 1 bar: [H(T) - H(0)] - T S = 9.904 - 298.15 × 0.188834 = {dH - T * S:.3f} kJ/mol = {vap:.4f} eV. "
            f"Liquid: subtract the Gibbs energy of vaporisation, -228.582 - (-237.141) = {dg_vap:.3f} kJ/mol, giving {liq:.4f} eV. "
            f"mofwulff.py uses {in_code} eV; its comment cites 8.547 kJ/mol for the vaporisation term, the JANAF tables give {dg_vap:.3f}; "
            f"the difference is {abs(liq - in_code):.5f} eV per water; with 4 waters on 2 × 408.28 Å2 it moves gamma{{110}} of ZIF-8 by "
            f"{4 * abs(liq - in_code) / (2 * 408.28) * 16.0218:.6f} J/m2, so 0.0565 J/m2 is unchanged.")


def entry_html(x):
    lab, kind = LABEL[x["status"]]
    rows = []
    if x["sources"]:
        rows.append("<dt>Source</dt><dd>" + "<br>".join(f'<a href="{e(u)}">{e(t)}</a>' for t, u in x["sources"]) + "</dd>")
    if x["code"]:
        links = []
        for p, t in x["code"]:
            n = line_of(p, t)
            links.append(f'<a href="{GH}{p}#L{n}">{e(p.split("/")[-1])}, line {n}</a>')
        rows.append("<dt>Our code</dt><dd>" + "; ".join(links) + " (opens on GitHub)</dd>")
    run = water_working() if x["run"] == "DMU_WORKING" else x["run"]
    rows.append(f"<dt>Our result</dt><dd>{e(run)}</dd>")
    rows.append(f"<dt>Checked by</dt><dd>{e(x['check'])}</dd>")
    return (f'<div class="ev-entry" id="{x["id"]}"><div class="ev-head"><span class="ev-id">{x["id"]}</span>'
            f'<span class="ev-status ev-{kind}">{lab}</span></div><p class="ev-claim">{e(x["claim"])}</p>'
            f'<dl class="ev-dl">{"".join(rows)}</dl></div>')


def write():
    ids = [x["id"] for x in ENTRIES]
    assert len(ids) == len(set(ids)), "duplicate evidence id"
    counts = {k: sum(x["status"] == k for x in ENTRIES) for k in LABEL}
    css = """<style>
.ev-entry{border:1px solid var(--border);border-radius:6px;padding:14px 16px;margin:0 0 14px;background:var(--surface-0);scroll-margin-top:80px}
.ev-entry:target{border-color:var(--hl);box-shadow:0 0 0 3px var(--hl-soft)}
.ev-head{display:flex;gap:10px;align-items:center;margin-bottom:6px}
.ev-id{font-family:var(--mono);font-weight:700;background:var(--hl-soft);padding:1px 8px;border-radius:4px}
.ev-status{font-family:var(--sans);font-size:13px;padding:1px 8px;border-radius:4px;border:1px solid currentColor}
.ev-good{color:var(--good)}.ev-brand{color:var(--brand)}.ev-warn{color:var(--warn)}.ev-bad{color:var(--bad,var(--warn))}
.ev-claim{margin:4px 0 8px;font-weight:600;max-width:var(--measure)}
.ev-dl{display:grid;grid-template-columns:7.5em minmax(0,1fr);gap:4px 12px;margin:0;font-size:15px}
.ev-dl dt{font-family:var(--sans);color:var(--text-3)}.ev-status{white-space:nowrap}.ev-dl dd{margin:0;overflow-wrap:anywhere}
@media(max-width:600px){.ev-dl{grid-template-columns:minmax(0,1fr)}.ev-dl dt{margin-top:6px}}
</style>
"""
    intro = f"""<h2 class="section-title" id="ev-how" data-toc="How to read it"><span class="stitle-num">1</span>How to Read This Register</h2>
<p class="sd">Every claim on the page <a href="pipeline_code.html">The pipeline, with its code</a> carries a tag such as <b>E5</b>. Press the tag to come here. Each entry shows, in this order: the claim in plain words, the publication behind it, the line of our code that does it, the result our run produced, and the automated test that fails if that result ever changes.</p>
<p class="sd">Each claim has one of four labels, so it is always clear how far the evidence goes:</p>
<div class="table-wrap"><table class="data-table"><thead><tr><td>Label</td><td>What it means</td><td>Claims</td></tr></thead><tbody>
<tr><td><span class="ev-status ev-good">Proven here</span></td><td class="dt-note">Our own run shows it, and an automated test checks it every time the site is built.</td><td class="n">{counts['proven']}</td></tr>
<tr><td><span class="ev-status ev-brand">Established in the literature</span></td><td class="dt-note">A known result, cited to its original publication.</td><td class="n">{counts['literature']}</td></tr>
<tr><td><span class="ev-status ev-warn">Shown on benchmarks</span></td><td class="dt-note">Holds on the MOFs we tested it on; not yet shown for all MOFs.</td><td class="n">{counts['benchmark']}</td></tr>
<tr><td><span class="ev-status ev-bad">Not yet tested</span></td><td class="dt-note">An open question, stated openly. The <a href="future_plan.html">Future plan</a> says how it will be tested.</td><td class="n">{counts['open']}</td></tr>
</tbody></table></div>
<p class="sd">Every publication below was checked online before it was listed. Line numbers point to the current code on GitHub and are found again each time the site is built, so they follow the code when it changes.</p>
<h2 class="section-title" id="ev-list" data-toc="The claims"><span class="stitle-num">2</span>The Claims and Their Evidence</h2>
"""
    out = HERE / "fragments" / "evidence.before.html"
    out.write_text(css + intro + "\n".join(entry_html(x) for x in ENTRIES) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    print(write())
