import os

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from dash import (
    Dash,
    dcc,
    html,
    dash_table,
    Input,
    Output
)

from config import (
    START_DATE,
    END_DATE
)

from src.load.queries import (
    get_daily_sales,
    get_state_performance,
    get_category_performance
)


# =====================================================
# DASHBOARD CONFIGURATION
# =====================================================

app = Dash(__name__)

app.title = "E-Commerce Intelligence"

server = app.server

COLORS = {
    "background": "#F4F7FB",
    "surface": "#FFFFFF",
    "navy": "#142B49",
    "blue": "#2563EB",
    "teal": "#0D9488",
    "orange": "#F59E0B",
    "text": "#172B4D",
    "muted": "#64748B",
    "border": "#E2E8F0",
    "red": "#DC2626"
}


# =====================================================
# FILTER OPTIONS
# =====================================================

states = get_state_performance()

categories = get_category_performance()

state_options = [
    {"label": "All Brazilian States", "value": "ALL"}
] + [
    {
        "label": f"{row.state_name} ({row.state_code})",
        "value": row.state_code
    }
    for row in states.sort_values("state_name")
    .itertuples()
]

category_options = [
    {"label": "All Product Categories", "value": "ALL"}
] + [
    {
        "label": category,
        "value": category
    }
    for category in sorted(
        categories["product_category"].unique()
    )
]


# =====================================================
# REUSABLE UI COMPONENTS
# =====================================================

def kpi_card(title, component_id, subtitle):

    return html.Div([
        html.Div(
            title,
            style={
                "fontSize": "13px",
                "fontWeight": "600",
                "color": COLORS["muted"],
                "textTransform": "uppercase",
                "letterSpacing": "0.5px"
            }
        ),

        html.Div(
            id=component_id,
            style={
                "fontSize": "30px",
                "fontWeight": "750",
                "color": COLORS["navy"],
                "marginTop": "12px"
            }
        ),

        html.Div(
            subtitle,
            style={
                "fontSize": "12px",
                "color": COLORS["muted"],
                "marginTop": "8px"
            }
        )

    ], style={
        "background": COLORS["surface"],
        "border": f"1px solid {COLORS['border']}",
        "borderRadius": "12px",
        "padding": "22px",
        "boxShadow": "0 3px 10px rgba(0,0,0,0.04)"
    })


def chart_card(graph_id):

    return html.Div([
        dcc.Graph(
            id=graph_id,
            config={
                "displaylogo": False,
                "responsive": True
            }
        )
    ], style={
        "background": COLORS["surface"],
        "borderRadius": "12px",
        "padding": "12px",
        "border": f"1px solid {COLORS['border']}",
        "marginBottom": "20px",
        "boxShadow": "0 3px 10px rgba(0,0,0,0.04)"
    })


def format_currency(value):

    return f"R$ {value:,.2f}"


def style_figure(fig, height=400):

    fig.update_layout(
        template="plotly_white",
        height=height,
        font={
            "family": "Arial",
            "size": 13,
            "color": COLORS["text"]
        },
        title_font={
            "size": 18,
            "color": COLORS["navy"]
        },
        margin={
            "l": 65,
            "r": 30,
            "t": 75,
            "b": 55
        },
        paper_bgcolor=COLORS["surface"],
        plot_bgcolor=COLORS["surface"],
        legend={
            "orientation": "h",
            "y": -0.20
        }
    )

    return fig


# =====================================================
# DASHBOARD LAYOUT
# =====================================================

app.layout = html.Div([

    # Header

    html.Div([

        html.Div(
            "DSC620 | DATA ENGINEERING",
            style={
                "fontSize": "12px",
                "letterSpacing": "2px",
                "color": "#94B7E5",
                "fontWeight": "bold"
            }
        ),

        html.H1(
            "E-Commerce Sales & Holiday Intelligence",
            style={
                "fontSize": "32px",
                "margin": "12px 0"
            }
        ),

        html.P(
            "Brazilian marketplace performance and "
            "calendar-related purchasing patterns",
            style={
                "color": "#D5E4F5",
                "fontSize": "15px"
            }
        ),

        html.Div(
            f"Analytical period: {START_DATE} to {END_DATE}",
            style={
                "fontSize": "13px",
                "color": "#B9D0EC"
            }
        )

    ], style={
        "background": COLORS["navy"],
        "color": "white",
        "padding": "32px",
        "borderRadius": "14px",
        "marginBottom": "24px"
    }),

    # Filters

    html.Div([

        html.H3(
            "Analysis Filters",
            style={
                "marginTop": 0,
                "color": COLORS["navy"]
            }
        ),

        html.Div([

            html.Div([

                html.Label(
                    "Brazilian State",
                    style={"fontWeight": "600"}
                ),

                dcc.Dropdown(
                    id="state-filter",
                    options=state_options,
                    value="ALL",
                    clearable=False
                )

            ]),

            html.Div([

                html.Label(
                    "Product Category",
                    style={"fontWeight": "600"}
                ),

                dcc.Dropdown(
                    id="category-filter",
                    options=category_options,
                    value="ALL",
                    clearable=False
                )

            ]),

            html.Div([

                html.Label(
                    "Purchase Date Range",
                    style={"fontWeight": "600"}
                ),

                html.Br(),

                dcc.DatePickerRange(
                    id="date-filter",
                    min_date_allowed=START_DATE,
                    max_date_allowed=END_DATE,
                    start_date=START_DATE,
                    end_date=END_DATE,
                    display_format="YYYY-MM-DD"
                )

            ])

        ], style={
            "display": "grid",
            "gridTemplateColumns":
                "repeat(auto-fit, minmax(260px, 1fr))",
            "gap": "20px"
        }),

        dcc.Checklist(
            id="carnival-filter",
            options=[
                {
                    "label": " Exclude Carnival days",
                    "value": "exclude"
                }
            ],
            value=[],
            style={
                "marginTop": "18px",
                "fontSize": "14px"
            }
        )

    ], style={
        "background": COLORS["surface"],
        "padding": "24px",
        "borderRadius": "12px",
        "border": f"1px solid {COLORS['border']}",
        "marginBottom": "24px"
    }),

    # KPI cards

    html.Div([

        kpi_card(
            "Total Item Revenue",
            "kpi-revenue",
            "BRL, excluding freight"
        ),

        kpi_card(
            "Delivered Orders",
            "kpi-orders",
            "Distinct order identifiers"
        ),

        kpi_card(
            "Calendar Days",
            "kpi-days",
            "Including zero-sales dates"
        ),

        kpi_card(
            "National Holidays",
            "kpi-holidays",
            "Eligible public holiday dates"
        )

    ], style={
        "display": "grid",
        "gridTemplateColumns":
            "repeat(auto-fit, minmax(220px, 1fr))",
        "gap": "18px",
        "marginBottom": "24px"
    }),

    # Time series

    chart_card("revenue-trend"),

    chart_card("orders-trend"),

    # Holiday comparison charts

    html.Div([

        chart_card("holiday-revenue"),

        chart_card("holiday-orders")

    ], style={
        "display": "grid",
        "gridTemplateColumns":
            "repeat(auto-fit, minmax(400px, 1fr))",
        "gap": "20px"
    }),

    # Comparison table

    html.Div([

        html.H3(
            "Holiday Comparison Summary",
            style={"color": COLORS["navy"]}
        ),

        html.P(
            "Daily averages use the number of eligible "
            "calendar days, not the number of transactions."
        ),

        dash_table.DataTable(
            id="holiday-table",
            columns=[
                {
                    "name": "Day Classification",
                    "id": "holiday_group"
                },
                {
                    "name": "Calendar Days",
                    "id": "calendar_days"
                },
                {
                    "name": "Total Orders",
                    "id": "total_orders"
                },
                {
                    "name": "Average Daily Orders",
                    "id": "avg_daily_orders"
                },
                {
                    "name": "Total Revenue (BRL)",
                    "id": "total_revenue"
                },
                {
                    "name": "Average Daily Revenue (BRL)",
                    "id": "avg_daily_revenue"
                }
            ],
            style_table={
                "overflowX": "auto"
            },
            style_header={
                "backgroundColor": COLORS["navy"],
                "color": "white",
                "fontWeight": "bold",
                "padding": "14px"
            },
            style_cell={
                "fontFamily": "Arial",
                "fontSize": "13px",
                "padding": "14px",
                "textAlign": "left",
                "border": "1px solid #E2E8F0",
                "whiteSpace": "normal",
                "height": "auto"
            },
            style_data_conditional=[
                {
                    "if": {"row_index": "odd"},
                    "backgroundColor": "#F8FAFC"
                }
            ]
        )

    ], style={
        "background": COLORS["surface"],
        "padding": "24px",
        "borderRadius": "12px",
        "marginBottom": "20px"
    }),

    # Interpretation

    html.Div(
        id="analytical-insight",
        style={
            "background": "#E8F1FF",
            "borderLeft": "5px solid #2563EB",
            "padding": "22px",
            "borderRadius": "8px",
            "marginBottom": "20px",
            "lineHeight": "1.7"
        }
    ),

    # Footer

    html.Div([

        html.P(
            "Data sources: Olist Brazilian E-Commerce "
            "Dataset and Nager.Date Holiday API."
        ),

        html.P(
            "Revenue represents item prices for delivered "
            "orders. Regional holiday coverage is incomplete. "
            "Observed differences do not establish causality."
        ),

        html.P(
            "Lebanese American University | DSC620 "
            "Data Engineering | Fall 2026"
        )

    ], style={
        "fontSize": "12px",
        "color": COLORS["muted"],
        "textAlign": "center",
        "padding": "16px"
    })

], style={
    "backgroundColor": COLORS["background"],
    "fontFamily": "Arial, sans-serif",
    "color": COLORS["text"],
    "padding": "25px",
    "maxWidth": "1700px",
    "margin": "auto"
})


# =====================================================
# DASHBOARD CALLBACK
# =====================================================

@app.callback(

    Output("kpi-revenue", "children"),
    Output("kpi-orders", "children"),
    Output("kpi-days", "children"),
    Output("kpi-holidays", "children"),

    Output("revenue-trend", "figure"),
    Output("orders-trend", "figure"),
    Output("holiday-revenue", "figure"),
    Output("holiday-orders", "figure"),

    Output("holiday-table", "data"),

    Output("analytical-insight", "children"),

    Input("state-filter", "value"),
    Input("category-filter", "value"),
    Input("date-filter", "start_date"),
    Input("date-filter", "end_date"),
    Input("carnival-filter", "value")

)

def update_dashboard(
    state,
    category,
    start_date,
    end_date,
    carnival_option
):

    daily = get_daily_sales(
        state=state,
        category=category,
        start_date=start_date,
        end_date=end_date
    )

    if "exclude" in (carnival_option or []):

        daily = daily.loc[
            daily["is_carnival"] == 0
        ].copy()

    # KPI calculations

    revenue = daily["daily_revenue"].sum()

    orders = daily["daily_orders"].sum()

    days = len(daily)

    holiday_days = int(
        daily["is_national_holiday"].sum()
    )

    # Daily revenue trend

    revenue_fig = px.line(
        daily,
        x="date",
        y="daily_revenue",
        title="Daily Item Revenue",
        labels={
            "date": "Purchase Date",
            "daily_revenue": "Revenue (BRL)"
        },
        color_discrete_sequence=[
            COLORS["blue"]
        ]
    )

    holidays = daily.loc[
        daily["is_national_holiday"] == 1
    ]

    revenue_fig.add_scatter(
        x=holidays["date"],
        y=holidays["daily_revenue"],
        mode="markers",
        name="National Public Holiday",
        marker={
            "size": 9,
            "color": COLORS["orange"]
        }
    )

    revenue_fig.update_layout(
        hovermode="x unified"
    )

    revenue_fig = style_figure(
        revenue_fig,
        height=430
    )

    # Daily order trend

    orders_fig = px.line(
        daily,
        x="date",
        y="daily_orders",
        title="Daily Distinct Delivered Orders",
        labels={
            "date": "Purchase Date",
            "daily_orders": "Distinct Orders"
        },
        color_discrete_sequence=[
            COLORS["teal"]
        ]
    )

    orders_fig.add_scatter(
        x=holidays["date"],
        y=holidays["daily_orders"],
        mode="markers",
        name="National Public Holiday",
        marker={
            "size": 9,
            "color": COLORS["orange"]
        }
    )

    orders_fig = style_figure(
        orders_fig,
        height=400
    )

    # Calendar-based daily averages

    summary = (
        daily.groupby("holiday_group")
        .agg(
            calendar_days=("date", "size"),
            total_orders=("daily_orders", "sum"),
            total_revenue=("daily_revenue", "sum"),
            avg_daily_orders=("daily_orders", "mean"),
            avg_daily_revenue=("daily_revenue", "mean")
        )
        .reset_index()
    )

    holiday_colors = {
        "National Public Holiday": COLORS["orange"],
        "Non-Holiday": COLORS["blue"]
    }

    # Holiday revenue chart

    holiday_revenue_fig = px.bar(
        summary,
        x="holiday_group",
        y="avg_daily_revenue",
        color="holiday_group",
        color_discrete_map=holiday_colors,
        text="calendar_days",
        title="Average Daily Revenue by Day Type",
        hover_data=[
            "calendar_days",
            "total_revenue"
        ],
        labels={
            "holiday_group": "Day Type",
            "avg_daily_revenue": "Average Revenue (BRL)"
        }
    )

    holiday_revenue_fig.update_traces(
        texttemplate="%{text} days",
        textposition="outside"
    )

    holiday_revenue_fig.update_layout(
        showlegend=False
    )

    holiday_revenue_fig = style_figure(
        holiday_revenue_fig
    )

    # Holiday order chart

    holiday_orders_fig = px.bar(
        summary,
        x="holiday_group",
        y="avg_daily_orders",
        color="holiday_group",
        color_discrete_map=holiday_colors,
        text="calendar_days",
        title="Average Daily Orders by Day Type",
        hover_data=[
            "calendar_days",
            "total_orders"
        ],
        labels={
            "holiday_group": "Day Type",
            "avg_daily_orders": "Average Orders"
        }
    )

    holiday_orders_fig.update_traces(
        texttemplate="%{text} days",
        textposition="outside"
    )

    holiday_orders_fig.update_layout(
        showlegend=False
    )

    holiday_orders_fig = style_figure(
        holiday_orders_fig
    )

    # Analytical insight

    indexed = summary.set_index("holiday_group")

    insight = [
        html.H4("Interpretation"),
        html.P(
            "The selected dates contain "
            f"{holiday_days} national public holidays "
            f"and {days - holiday_days} other days."
        )
    ]

    required_groups = {
        "National Public Holiday",
        "Non-Holiday"
    }

    if required_groups.issubset(indexed.index):

        national = indexed.loc[
            "National Public Holiday"
        ]

        other = indexed.loc[
            "Non-Holiday"
        ]

        if other["avg_daily_revenue"] > 0:

            revenue_difference = (
                national["avg_daily_revenue"]
                / other["avg_daily_revenue"] - 1
            ) * 100

            insight.append(
                html.P(
                    "Average daily holiday revenue "
                    f"differed by {revenue_difference:+.2f}% "
                    "relative to other days."
                )
            )

        if other["avg_daily_orders"] > 0:

            orders_difference = (
                national["avg_daily_orders"]
                / other["avg_daily_orders"] - 1
            ) * 100

            insight.append(
                html.P(
                    "Average daily holiday order volume "
                    f"differed by {orders_difference:+.2f}% "
                    "relative to other days."
                )
            )

    else:

        insight.append(
            html.P(
                "The selected period does not contain "
                "both comparison groups."
            )
        )

    insight.append(
        html.P(
            "These are descriptive associations, "
            "not evidence of holiday causality."
        )
    )

    # Table formatting

    table = summary.copy()

    for column in [
        "total_revenue",
        "avg_daily_revenue",
        "avg_daily_orders"
    ]:

        table[column] = table[column].map(
            lambda value: f"{value:,.2f}"
        )

    return (
        format_currency(revenue),
        f"{int(orders):,}",
        f"{days:,}",
        f"{holiday_days:,}",
        revenue_fig,
        orders_fig,
        holiday_revenue_fig,
        holiday_orders_fig,
        table.to_dict("records"),
        insight
    )


# =====================================================
# STANDALONE EXECUTION
# =====================================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=int(os.environ.get("PORT", "8050")),
        debug=False
    )
