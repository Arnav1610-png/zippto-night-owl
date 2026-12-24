"""Charts shared by the dashboard and the PDF report. Colour always means the same thing."""
import plotly.graph_objects as go

# Blue is the point (nights), grey is context (days), red is a loss. Pale red is money going out.
NIGHT, DAY, LOSS, COST = "#24588F", "#B4BCC7", "#C0392B", "#E5A79F"
INK, QUIET, GRID = "#16191D", "#59616B", "#E9ECEF"


def rupees(value, digits=0):
    sign = "\u2212" if value < 0 else ""
    return f"{sign}\u20b9{abs(value):,.{digits}f}"


def _style(fig, height=300, legend=False):
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=8, b=8), plot_bgcolor="white", paper_bgcolor="white",
        font=dict(family="Inter, Segoe UI, Arial, sans-serif", size=13, color=INK),
        showlegend=legend, bargap=0.45, barcornerradius=4,
        legend=dict(orientation="h", y=1.06, yanchor="bottom", x=0, title=None),
        hoverlabel=dict(bgcolor="white", font_color=INK))
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickfont_color=QUIET, automargin=True, fixedrange=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=True, zerolinecolor=QUIET, zerolinewidth=1,
                     tickfont_color=QUIET, automargin=True, fixedrange=True)
    return fig


def margin_by_band(rows, show_empty=True):
    """rows: hour_band and margin, one row per band that has orders."""
    colours = [LOSS if m < 0 else NIGHT if b == "00-04" else DAY
               for b, m in zip(rows.hour_band, rows.margin)]
    fig = go.Figure(go.Bar(
        x=rows.hour_band, y=rows.margin, marker_color=colours, cliponaxis=False,
        text=[rupees(m) for m in rows.margin], textposition="outside",
        customdata=rows.orders, hovertemplate="%{x}<br>%{text} per order<br>%{customdata:,} orders<extra></extra>"))
    _style(fig)
    low, high = min(0, rows.margin.min()), max(0, rows.margin.max())
    room = 0.15 * (high - low or 1)
    fig.update_yaxes(range=[low - room if low < 0 else 0, high + room], ticksuffix="")
    fig.update_xaxes(type="category", title="Hour of the day")
    if show_empty:
        order = ["00-04", "04-06", "06-12", "12-17", "17-22", "22-24"]
        fig.update_xaxes(categoryorder="array", categoryarray=order, range=[-0.5, 5.5])
        for band in set(order) - set(rows.hour_band):
            fig.add_annotation(x=band, y=0, yshift=12, text="no orders", showarrow=False, font_color=QUIET)
    return fig


def orders_by_week(rows):
    fig = go.Figure()
    for is_night, name, colour in ((True, "Night", NIGHT), (False, "Day", DAY)):
        part = rows[rows.is_night == is_night]
        if len(part):
            fig.add_bar(x=[d.strftime("%d<br>%b") for d in part.week_start], y=part.orders, name=name,
                        marker=dict(color=colour, line=dict(color="white", width=2)),
                        customdata=[d.strftime("%d %b") for d in part.week_start],
                        hovertemplate=f"Week of %{{customdata}}<br>{name}: %{{y:,}} orders<extra></extra>")
    fig.update_layout(barmode="stack")
    _style(fig, legend=True)
    fig.update_xaxes(type="category", title="Week starting", categoryorder="array",
                     categoryarray=[d.strftime("%d<br>%b") for d in sorted(rows.week_start.unique())], tickangle=0)
    return fig


def build_up(parts):
    """parts: (label, amount) pairs: income first, then costs, then what is left."""
    fig = go.Figure()
    level = 0
    for i, (label, value) in enumerate(parts):
        last = i == len(parts) - 1
        start = 0 if last else level
        colour = NIGHT if i == 0 else (LOSS if value < 0 else NIGHT) if last else COST
        fig.add_bar(x=[label], y=[value], base=[start], marker_color=colour, text=[rupees(value, 2)],
                    textposition="outside", cliponaxis=False, constraintext="none", textfont_size=12)
        level = start + value
    _style(fig)
    fig.update_layout(barmode="overlay")
    fig.update_xaxes(tickangle=0, tickvals=[p[0] for p in parts], ticktext=[p[0].replace(" ", "<br>") for p in parts])
    fig.update_yaxes(range=[min(0, parts[-1][1]) - 25, parts[0][1] * 1.15])
    return fig


def orders_against_break_even(cities):
    """cities: {name: (orders per store-night, orders needed)}. Bars start at the number needed."""
    ranked = sorted(cities.items(), key=lambda c: c[1][0] / c[1][1], reverse=True)
    names = [f"{city}<br>{now:.1f} of {needed:.1f} needed" for city, (now, needed) in ranked]
    gaps = [100 * (now / needed - 1) for _, (now, needed) in ranked]
    fig = go.Figure(go.Bar(
        y=names, x=gaps, orientation="h", marker_color=[LOSS if g < 0 else NIGHT for g in gaps],
        text=[f"{g:+.0f}%" for g in gaps], textposition="outside", cliponaxis=False,
        hovertemplate="%{y}<br>%{text} against break-even<extra></extra>"))
    _style(fig, 280)
    room = 0.22 * (max(gaps + [0]) - min(gaps + [0]))
    fig.update_xaxes(showticklabels=False, zeroline=False, range=[min(gaps + [0]) - room, max(gaps + [0]) + room])
    fig.update_yaxes(autorange="reversed", showgrid=False, zeroline=False)
    fig.add_vline(x=0, line=dict(color=INK, width=1.5, dash="dash"))
    fig.add_annotation(x=0, y=1, yref="paper", yanchor="bottom", text="Break-even", showarrow=False)
    fig.update_layout(margin_t=28)
    return fig


def by_date(rows, at_night=True):
    """rows: date, orders and total margin, for one store, one city or all of them."""
    when = "night" if at_night else "day"
    fig = go.Figure(go.Bar(
        x=rows.date, y=rows.total, marker_color=[LOSS if t < 0 else NIGHT if at_night else DAY for t in rows.total],
        customdata=[[f"{n:,}", rupees(t)] for n, t in zip(rows.orders, rows.total)],
        hovertemplate="%{x|%d %b}<br>%{customdata[0]} orders<br>%{customdata[1]}<extra></extra>"))
    _style(fig, 240)
    fig.update_layout(bargap=0.25, barcornerradius=2)
    fig.update_yaxes(tickformat=",", nticks=6, title=f"Margin for the {when}, \u20b9", title_font_color=QUIET)
    fig.update_xaxes(tickformat="%d %b", nticks=8)
    return fig


def lift_by_week(weekly):
    weeks = [w["week"] for w in weekly]
    lift = [w["lift"] for w in weekly]
    fig = go.Figure(go.Scatter(
        x=weeks, y=lift, mode="lines+markers", line=dict(color=NIGHT, width=2),
        marker=dict(size=10, color=NIGHT, line=dict(color="white", width=2)),
        error_y=dict(type="data", symmetric=False, color="#9DB5CE", thickness=2, width=0,
                     array=[w["high"] - w["lift"] for w in weekly],
                     arrayminus=[w["lift"] - w["low"] for w in weekly]),
        customdata=[[w["low"], w["high"]] for w in weekly],
        hovertemplate="Week %{x}: %{y:.1f}%<br>95% range %{customdata[0]:.1f}% to %{customdata[1]:.1f}%<extra></extra>"))
    _style(fig)
    # Labels sit above each range, so they never cross the line.
    fig.add_scatter(x=weeks, y=[w["high"] for w in weekly], mode="text", textposition="top center", textfont_size=11,
                    text=[f"{abs(v) if abs(v) < 0.05 else v:.1f}%" for v in lift], cliponaxis=False, hoverinfo="skip")
    fig.update_xaxes(title="Week since launch", tickvals=weeks, range=[0.5, 8.5])
    fig.update_yaxes(ticksuffix="%")
    return fig


def options(rows):
    """rows: list of (label, middle, low, high) in rupees. The value sits under each label."""
    names, middle, low, high = zip(*rows)
    labels = [f"{name}<br><b>{rupees(m / 1e5, 2) + ' lakh' if m else chr(0x20b9) + '0'}</b>" for name, m in zip(names, middle)]
    fig = go.Figure(go.Scatter(
        x=middle, y=labels, mode="markers",
        marker=dict(size=13, color=[LOSS if m < 0 else NIGHT for m in middle]),
        error_x=dict(type="data", symmetric=False, color=QUIET, thickness=2, width=0,
                     array=[h - m for m, h in zip(middle, high)],
                     arrayminus=[m - l for m, l in zip(middle, low)]),
        hovertemplate="%{y}<extra></extra>"))
    _style(fig, 54 * len(rows) + 50)
    fig.add_vline(x=0, line_color=INK, line_width=1, layer="below")
    fig.update_yaxes(autorange="reversed", tickfont_color=INK)
    # The labels carry the values, so the axis needs no numbers of its own.
    span = max(max(high), 0) - min(low)
    fig.update_xaxes(showticklabels=False, zeroline=False,
                     range=[min(low) - 0.08 * span, max(max(high), 0) + 0.08 * span])
    return fig


def forecast(weekly, predicted, miss):
    """weekly: actual orders for weeks 1-8; predicted: weeks 9-12."""
    fig = go.Figure()
    fig.add_scatter(x=list(range(1, 9)), y=weekly, mode="lines+markers", name="Actual",
                    line=dict(color=NIGHT, width=2), marker=dict(size=8),
                    hovertemplate="Week %{x}: %{y:,.0f}<extra></extra>")
    weeks = list(range(9, 13))
    fig.add_scatter(x=weeks + weeks[::-1], y=[p * (1 + miss) for p in predicted] + [p * (1 - miss) for p in predicted[::-1]],
                    fill="toself", fillcolor="rgba(36, 88, 143, 0.16)", line=dict(width=0), mode="lines",
                    name="95% range", hoverinfo="skip")
    fig.add_scatter(x=weeks, y=predicted, mode="lines", name="Forecast",
                    line=dict(color=NIGHT, width=2, dash="dash"),
                    hovertemplate="Week %{x}: %{y:,.0f}<extra></extra>")
    _style(fig, 300, legend=True)
    fig.update_xaxes(title="Week since launch", dtick=1)
    fig.update_xaxes(range=[0.6, 12.4])
    fig.update_yaxes(rangemode="tozero")
    return fig
