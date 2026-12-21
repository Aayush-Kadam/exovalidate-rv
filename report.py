import json
from pathlib import Path
p=Path(__file__).parent
runs=json.loads((p/'results.json').read_text())['runs']
page="""<!doctype html><meta charset=utf-8><title>ExoValidate | K2-24</title>
<style>body{font:17px/1.55 system-ui;color:#132e43;margin:5% auto;padding:0 18px;max-width:880px}h1{font-size:2.3em;line-height:1.1}small{letter-spacing:2px;color:#186858}table{width:100%;font-size:15px;border-collapse:collapse;text-align:right}td,th{padding:7px;border-bottom:1px solid #cedbdd}tr.flip{background:#fff0de;color:#833800}aside{border-left:4px solid teal;padding:12px;background:#edf7f4}</style>
<small>EXOVALIDATE &nbsp; / &nbsp; RETROSPECTIVE TEST 2.1.0</small>
<h1>K2-24 &nbsp;·&nbsp; How stable is the ranking?</h1>
<aside>The two-period forecast wins on every full test set. No single day reverses that ranking. Pairs reverse it in four configurations, highlighted below.</aside>
<p>Δ is the joint log predictive density of two fixed-period sinusoids minus that of a constant. Positive favors the sinusoids. J and R are assumed white jitter and correlated noise amplitude in m/s. Each pair removes two entire integer day bins from scoring only.</p>
<table><tr><th>Train / test</th><th>J</th><th>R</th><th>Full Δ</th><th>Min Δ after pair</th><th>Flips / pairs</th><th>Lowest pair</th></tr>"""
for a in runs:
    b=a['levels'][1]
    page+=f"""<tr class="{'flip' if b['reversals'] else ''}"><td>{a['train']} / {a['test']}</td><td>{a['jitter']}</td><td>{a['red']}</td><td>{a['delta']:.2f}</td><td>{b['low'][0]:.2f}</td><td>{b['reversals']} / {b['subsets']}</td><td>{', '.join(b['low'][1])}</td></tr>"""
    if b['reversals']:print(b)
page+="""</table><p>Day labels use the original RadVel time offset. The splits overlap. These stress tests do not estimate a false-alarm probability or justify deleting measurements. See README.md for methods and provenance.</p>"""
(p/'report.html').write_text(page,encoding='utf-8')
