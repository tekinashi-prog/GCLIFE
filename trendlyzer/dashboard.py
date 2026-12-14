"""Render the report as a self-contained HTML file with an accessible SVG chart."""
from html import escape
from .stats import mean as fmean
from .timeseries import month_label

from .report import format_cell

CSS = """
*{box-sizing:border-box}body{margin:0 auto;padding:36px 5%;max-width:1180px;background:#f3f6f5;
color:#163346;font:16px/1.5 system-ui,sans-serif}header,section,article,details{background:white;
border:1px solid #d9e4e4;border-radius:14px;padding:20px;margin-bottom:12px}
header{background:#123747;color:white;padding:28px}strong{letter-spacing:2px;color:#79e3cd}
h1{font-size:clamp(26px,4vw,40px);line-height:1.14;margin:16px 0}
h2{font-size:21px;margin:0 0 10px}main{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
b{display:block;font-size:26px;color:#106e69}summary{cursor:pointer;font-weight:600}
h3{margin:14px 0 0;color:#106e69;font-size:25px}div{overflow:auto}summary:hover{color:#087c75}svg{display:block;min-width:630px;width:100%;font:14px system-ui;fill:#385766}
table{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums;margin-top:12px}
td,th{padding:9px;text-align:right;white-space:nowrap;border-bottom:1px solid #dae5e8}
td:first-child,th:first-child,td:nth-child(2){text-align:left}th{background:#e8f3f1}
td:last-child{white-space:normal}p{font-size:14px;color:#425f70;margin-bottom:0}
li{margin:7px 0}ul{padding-left:22px}h3{font-size:19px;margin:24px 0 12px}section h3{font-size:24px}
@media(max-width:720px){main{grid-template-columns:1fr 1fr}article,details,section{padding:12px}b{font-size:21px}}
"""


def _chart(series, future):
    """Plot readings and optional projections on the same linear scale."""
    values = list(series) + future
    low, high = min(values), max(values)
    if low == high:
        low, high = low - 1, high + 1
    xs = [80 + 808 * i / max(1, len(values) - 1) for i in range(len(values))]
    ys = [245 - 214 * (v - low) / (high - low) for v in values]
    points = [f"{x:.2f},{y:.2f}" for x, y in zip(xs, ys)]
    n = len(series)
    svg = ['<svg viewBox="0 0 960 290" role="img" aria-label="Observed values and optional forecasts">']
    for i in range(5):
        y = 245 - i * 53.5
        tick = low + (high - low) * i / 4
        svg.append(f'<path d="M80 {y}H888" stroke="#dce7e9"/>'
                   f'<text x="70" y="{y+5}" text-anchor="end">{tick:.5g}</text>')
    svg.append(f'<polyline fill="none" stroke="#087c75" stroke-width="3" points="{" ".join(points[:n])}"/>')
    if future:
        svg.append(f'<polyline fill="none" stroke="#bd5317" stroke-width="3" stroke-dasharray="6 4" '
                   f'points="{" ".join(points[n-1:])}"/>')
    calendar = series.first_month()
    for i, (x, y, value) in enumerate(zip(xs, ys, values)):
        label = escape(series.label(i)) if i < n else (month_label(calendar+i) if calendar is not None else f"+{i-n+1}")
        color = "#087c75" if i < n else "#bd5317"
        svg.append(f'<circle cx="{x}" cy="{y}" r="2.3" fill="{color}"><title>{label} · {value:g}</title></circle>')
    for i in sorted({round(j * (len(values)-1) / 5) for j in range(6)}):
        label = escape(series.label(i)[:15]) if i < n else (month_label(calendar+i) if calendar is not None else f"+{i-n+1} steps")
        svg.append(f'<text x="{xs[i]}" y="274" text-anchor="middle">{label}</text>')
    return "".join(svg) + "</svg>"


def _test_chart(scores, comparison, svg_only=False):
    """Compare reserved observations, the chosen forecast and a seasonal benchmark."""
    selected, naive = scores.rows
    actual = [row[1] for row in comparison.rows]
    predicted = [row[2] for row in comparison.rows]
    baseline = [row[3] for row in comparison.rows]
    low, high = min(actual + predicted + baseline), max(actual + predicted + baseline)
    span = high - low or 1
    x = [80 + 800*i/max(1,len(actual)-1) for i in range(len(actual))]
    worst = max(comparison.rows, key=lambda row: abs(row[4]))
    parts = ['<section id="assessment"><h2>How accurate was the forecast?</h2>',
             f'<p>{escape(scores.note)}</p><h3>RMSE &nbsp; {selected[2]:.2f} vs {naive[2]:.2f}</h3>',
             f'<p>Solid teal shows observations. Orange dashes show {escape(selected[0])}. '
             'Grey dots show the seasonal naive forecast.</p>',
             '<div><svg viewBox="0 0 960 295" role="img" aria-label="Reserved forecasts and actuals">']
    if svg_only:
        parts = [parts[-1].removeprefix("<div>")]
    for j in range(5):
        y = 240 - 52*j
        parts.append(f'<path d="M80 {y}H880" stroke="#dce7e9"/>'
                     f'<text x="70" y="{y+5}" text-anchor="end">{low+j*span/4:.5g}</text>')
    for data, color, dash in [(baseline, "#586a83", "3 6"), (actual, "#087c75", "none"),
                              (predicted, "#bd5317", "10 5")]:
        points = " ".join(f"{a:.2f},{240-208*(b-low)/span:.2f}" for a,b in zip(x,data))
        parts.append(f'<polyline points="{points}" stroke="{color}" stroke-width="3" '
                     f'stroke-dasharray="{dash}" fill="none"/>')
    for j in sorted({round(k*(len(actual)-1)/5) for k in range(6)}):
        date = escape(str(comparison.rows[j][0])[:14])
        parts.append(f'<text x="{x[j]}" y="276" text-anchor="middle">{date}</text>')
    if svg_only:
        return "".join(parts) + "</svg>"
    parts.append(f'</svg></div><p>Largest absolute error on {escape(str(worst[0]))}. '
                 f'The forecast was {worst[2]:,.2f} and the observation was {worst[1]:,.2f}.</p></section>')
    return "".join(parts)


def render_html(report, series):
    """Combine an overview chart with expandable tables, escaping all supplied text."""
    title = escape(report.title)
    future = next(([r[2] for r in t.rows] for t in report.tables if t.title == "Future forecast"), [])
    parts = [f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{title}</title>',
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             f'<style>{CSS}</style><body><header><strong>TRENDLYZER</strong><h1>{title}</h1>',
             '<br>'.join(map(escape, report.meta)), '</header><main>']
    for name, value in [('Readings', len(series)), ('Mean', round(fmean(series), 2)),
                        ('Peak', max(series)), ('Last observed', series[-1])]:
        parts.append(f'<article>{name}<b>{value:,}</b></article>')
    parts.append('</main>')
    if report.highlights:
        parts.append('<section><h2>What the data shows</h2><ul>')
        parts.extend(f'<li>{escape(line)}</li>' for line in report.highlights)
        parts.append('</ul><p>RMSE measures forecast error in the same units as the data. '
                     'Large misses count more heavily.</p></section>')
    parts.append('<section><h2>Observed values' + (' and forecast' if future else '') + '</h2>')
    parts.append('<div>' + _chart(series, future) + '</div>')
    if future:
        parts.append(f'<p>Solid teal shows observations. Dashed orange shows the next {len(future)} '
                     'point estimates. The horizontal axis continues in steps after the final observation.</p>')
    parts.append('</section>')
    tables = {t.title: t for t in report.tables}
    if "Reserved test results" in tables and "Forecasts on reserved dates" in tables:
        parts.append(_test_chart(tables["Reserved test results"], tables["Forecasts on reserved dates"]))
    groups = {
        "Key findings": "Understand the data",
        "Trend regression": "Check trends and seasonal patterns",
        "Analyzer results by smoother": "Compare smoothing methods",
        "Model selection on earlier windows": "Select and test forecasts",
        "Future forecast": "Explore future estimates",
    }
    parts.append('<h2>Supporting tables</h2><p>Select a heading to see the calculations.</p>')
    for i, table in enumerate(report.tables, 1):
        if table.title in groups:
            parts.append(f'<h3>{groups[table.title]}</h3>')
        opened = ' open' if table.title == "Analyzer results by smoother" else ''
        parts.append(f'<details{opened}><summary>{i}. {escape(table.title)}</summary><div><table><tr>')
        parts.extend(f'<th>{escape(str(h))}</th>' for h in table.headers)
        parts.append('</tr>')
        for row in table.rows:
            parts.append('<tr>' + ''.join(f'<td>{escape(format_cell(c))}</td>' for c in row) + '</tr>')
        parts.append('</table></div><p>' + escape(table.note) + '</p></details>')
    return ''.join(parts) + '</body></html>' 


def _standalone(title, legend, chart):
    """Place an existing dashboard SVG inside a labeled, white chart canvas."""
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="960" height="395" '
            'viewBox="0 0 960 395" font-family="DejaVu Sans, sans-serif" '
            'font-size="14" fill="#284659">'
            '<rect width="960" height="395" fill="white"/>'
            f'<text x="36" y="38" font-size="23" font-weight="bold">{escape(title)}</text>'
            f'<text x="36" y="67" font-size="15">{escape(legend)}</text>'
            + '<g transform="translate(0 83)">' + chart.partition(">")[2].removesuffix("</svg>")
            + '</g></svg>')


def chart_files(report, series):
    """Yield a history chart and, when available, a comparison on reserved dates."""
    tables = {t.title: t for t in report.tables}
    future = [r[2] for r in tables["Future forecast"].rows] if "Future forecast" in tables else []
    legend = "Solid teal shows observed values."
    if future:
        legend += f" Orange dashes show the next {len(future)} projections."
    yield "history.svg", _standalone(report.title, legend, _chart(series, future))
    if "Reserved test results" in tables and "Forecasts on reserved dates" in tables:
        scores = tables["Reserved test results"]
        comparison = tables["Forecasts on reserved dates"]
        legend = f"Teal shows actuals. Orange dashes show {scores.rows[0][0]}. Grey dots show last season."
        yield "reserved-test.svg", _standalone("Forecasts on reserved dates", legend,
                                               _test_chart(scores, comparison, svg_only=True))
