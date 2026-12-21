"""Generate docs/flow.svg — animated medallion flow (SMIL, self-contained).
Edit this script, not the SVG. Run: python docs/build-flow.py"""
stages = [
    ("BRONZE", "raw orders", "+ lineage"),
    ("SILVER", "clean · dedupe", "quarantine bad rows"),
    ("GOLD", "revenue aggregates", "Parquet + DuckDB"),
    ("RAG", "TF-IDF retrieval", "citations"),
    ("ASK", "FastAPI /ask", "Pages demo"),
]
W, H, bw, bh, y = 1080, 300, 172, 96, 96
gap = (W - 80 - bw * len(stages)) / (len(stages) - 1)
xs = [40 + i * (bw + gap) for i in range(len(stages))]
p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Inter,system-ui,sans-serif">',
     '<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#0b7a6e"/>'
     '<stop offset="1" stop-color="#14b8a6"><animate attributeName="stop-color" '
     'values="#14b8a6;#0e9484;#14b8a6" dur="4s" repeatCount="indefinite"/></stop></linearGradient></defs>',
     f'<rect width="{W}" height="{H}" fill="#0a2e2a"/>',
     '<text x="40" y="48" fill="#eafffb" font-size="24" font-weight="700">Medallion Lakehouse + RAG</text>',
     '<text x="40" y="72" fill="#8fd8cc" font-size="14">data flows bronze to gold, answers come back with citations</text>']
# connectors + moving dots
for i in range(len(stages) - 1):
    x1, x2, cy = xs[i] + bw, xs[i + 1], y + bh / 2
    p.append(f'<line x1="{x1}" y1="{cy}" x2="{x2}" y2="{cy}" stroke="#2b5a54" stroke-width="3" stroke-dasharray="6 6">'
             f'<animate attributeName="stroke-dashoffset" from="24" to="0" dur="1s" repeatCount="indefinite"/></line>')
    for d in (0, 0.5):
        p.append(f'<circle r="5" fill="#2dd4bf"><animateMotion dur="1.6s" begin="{i*0.35+d}s" repeatCount="indefinite" '
                 f'path="M{x1},{cy} L{x2},{cy}"/></circle>')
# stages, pulse in sequence
for i, (t, a, b) in enumerate(stages):
    x = xs[i]
    p.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" fill="#0f3d37" stroke="url(#g)" stroke-width="2">'
             f'<animate attributeName="stroke-width" values="2;5;2" dur="3.5s" begin="{i*0.7}s" repeatCount="indefinite"/></rect>')
    p.append(f'<circle cx="{x+18}" cy="{y+24}" r="5" fill="#2dd4bf"><animate attributeName="opacity" '
             f'values="0.25;1;0.25" dur="3.5s" begin="{i*0.7}s" repeatCount="indefinite"/></circle>')
    p.append(f'<text x="{x+32}" y="{y+30}" fill="#eafffb" font-size="17" font-weight="700">{t}</text>')
    p.append(f'<text x="{x+18}" y="{y+58}" fill="#bfe6df" font-size="13">{a}</text>')
    p.append(f'<text x="{x+18}" y="{y+78}" fill="#8fd8cc" font-size="12">{b}</text>')
p.append('<text x="40" y="248" fill="#8fd8cc" font-size="13">GitHub Actions refreshes the pipeline daily 08:00 IST</text>')
p.append('<circle cx="40" cy="272" r="4" fill="#2dd4bf"><animate attributeName="opacity" values="1;0.2;1" dur="1.6s" repeatCount="indefinite"/></circle>')
p.append('<text x="54" y="277" fill="#bfe6df" font-size="13">live on GitHub Pages, no paid API key</text></svg>')
open(__file__.replace("build-flow.py", "flow.svg"), "w").write("\n".join(p))
print("docs/flow.svg written")
