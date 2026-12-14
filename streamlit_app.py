import streamlit as st
import pandas as pd
import altair as alt
import plotly.express as px

# Page configuration
st.set_page_config(
    page_title="US Poverty & Median Income Dashboard (2010)",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

alt.themes.enable("dark")

# CSS styling for metric cards and compact layout
st.markdown("""
<style>
[data-testid="block-container"] {
    padding-left: 2rem;
    padding-right: 2rem;
    padding-top: 1rem;
    padding-bottom: 1rem;
}
[data-testid="stMetric"] {
    background-color: #393939;
    text-align: center;
    padding: 15px 0;
    border-radius: 8px;
}
[data-testid="stMetricLabel"] {
    display: flex;
    justify-content: center;
    align-items: center;
}
</style>
""", unsafe_allow_html=True)

# Load and clean est10all.xls (headers on row 3 -> header=2)
@st.cache_data
def load_data():
    df = pd.read_excel("est10all.xls", sheet_name="est10ALL", header=2)
    df.columns = df.columns.str.strip()

    numeric_cols = [
        "State FIPS", "County FIPS",
        "Poverty Estimate All Ages", "Poverty Percent All Ages",
        "Poverty Estimate Under Age 18", "Poverty Percent Under Age 18",
        "Poverty Estimate Ages 5-17", "Poverty Percent Ages 5-17",
        "Median Household Income"
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=["State FIPS", "County FIPS"])
    return df

df_raw = load_data()

# Separate State-level rows (County FIPS == 0 and State FIPS > 0) vs County-level rows (County FIPS > 0)
df_states = df_raw[(df_raw["County FIPS"] == 0) & (df_raw["State FIPS"] > 0)].copy()
df_counties = df_raw[df_raw["County FIPS"] > 0].copy()

# Sidebar
with st.sidebar:
    st.title("📊 US Poverty & Income (2010)")

    metric_options = {
        "Poverty Percent (All Ages)": "Poverty Percent All Ages",
        "Poverty Percent (Under Age 18)": "Poverty Percent Under Age 18",
        "Poverty Estimate (All Ages)": "Poverty Estimate All Ages",
        "Median Household Income ($)": "Median Household Income"
    }
    selected_metric_label = st.selectbox("Select indicator", list(metric_options.keys()))
    selected_col = metric_options[selected_metric_label]

    state_list = ["All States (US Overview)"] + sorted(df_states["Name"].unique().tolist())
    selected_state = st.selectbox("Filter by state", state_list)

    color_theme_list = [
        "reds", "blues", "viridis", "plasma", "inferno",
        "magma", "cividis", "greens", "turbo"
    ]
    selected_color_theme = st.selectbox("Select a color theme", color_theme_list)

# Filter data based on selection
if selected_state == "All States (US Overview)":
    df_table = df_states[["Name", "Postal", selected_col, "Median Household Income"]].sort_values(
        by=selected_col, ascending=False
    )
    table_title = "#### Top States"
else:
    state_postal = df_states[df_states["Name"] == selected_state]["Postal"].values[0]
    df_table = df_counties[df_counties["Postal"] == state_postal][
        ["Name", selected_col, "Median Household Income"]
    ].sort_values(by=selected_col, ascending=False)
    table_title = f"#### Counties in {selected_state}"

# Plots
def make_choropleth(input_df, input_column, input_label, input_color_theme):
    choropleth = px.choropleth(
        input_df,
        locations="Postal",
        color=input_column,
        locationmode="USA-states",
        hover_name="Name",
        color_continuous_scale=input_color_theme,
        scope="usa",
        labels={input_column: input_label}
    )
    choropleth.update_layout(
        template="plotly_dark",
        plot_bgcolor="rgba(0, 0, 0, 0)",
        paper_bgcolor="rgba(0, 0, 0, 0)",
        margin=dict(l=0, r=0, t=0, b=0),
        height=350
    )
    return choropleth

def make_bar_chart(input_df, input_column, input_label, input_color_theme):
    top_15 = input_df.nlargest(15, input_column)
    chart = alt.Chart(top_15).mark_bar().encode(
        x=alt.X(f"{input_column}:Q", title=input_label),
        y=alt.Y("Name:N", sort="-x", title=""),
        color=alt.Color(
            f"{input_column}:Q",
            legend=None,
            scale=alt.Scale(scheme=input_color_theme)
        ),
        tooltip=["Name", input_column]
    ).properties(height=300)
    return chart

def make_donut(pct_value, label_text, color_choice):
    chart_color = ["#E74C3C", "#781F16"] if color_choice == "red" else ["#27AE60", "#12783D"]
    source = pd.DataFrame({"Topic": ["", label_text], "% value": [100 - pct_value, pct_value]})
    source_bg = pd.DataFrame({"Topic": ["", label_text], "% value": [100, 0]})

    plot = alt.Chart(source).mark_arc(innerRadius=45, cornerRadius=25).encode(
        theta="% value",
        color=alt.Color("Topic:N", scale=alt.Scale(domain=[label_text, ""], range=chart_color), legend=None),
    ).properties(width=130, height=130)

    text = plot.mark_text(
        align="center", color="#29b5e8", font="Lato", fontSize=28, fontWeight=700, fontStyle="italic"
    ).encode(text=alt.value(f"{pct_value:.1f}%"))

    plot_bg = alt.Chart(source_bg).mark_arc(innerRadius=45, cornerRadius=20).encode(
        theta="% value",
        color=alt.Color("Topic:N", scale=alt.Scale(domain=[label_text, ""], range=chart_color), legend=None),
    ).properties(width=130, height=130)

    return plot_bg + plot + text

# Dashboard Main Panel (3 Columns)
col = st.columns((1.6, 4.4, 2.2), gap="medium")

with col[0]:
    st.markdown("#### Highest / Lowest")

    highest_row = df_table.iloc[0]
    lowest_row = df_table.iloc[-1]

    if "Income" in selected_metric_label or "Estimate" in selected_metric_label:
        high_val = f"${highest_row[selected_col]:,.0f}" if "Income" in selected_metric_label else f"{highest_row[selected_col]:,.0f}"
        low_val = f"${lowest_row[selected_col]:,.0f}" if "Income" in selected_metric_label else f"{lowest_row[selected_col]:,.0f}"
    else:
        high_val = f"{highest_row[selected_col]:.1f}%"
        low_val = f"{lowest_row[selected_col]:.1f}%"

    st.metric(label=f"Highest: {highest_row['Name']}", value=high_val)
    st.metric(label=f"Lowest: {lowest_row['Name']}", value=low_val)

    st.markdown("#### Poverty Rates")
    us_row = df_raw[df_raw["State FIPS"] == 0].iloc[0]
    if selected_state == "All States (US Overview)":
        all_age_pct = us_row["Poverty Percent All Ages"]
        child_pct = us_row["Poverty Percent Under Age 18"]
    else:
        st_row = df_states[df_states["Name"] == selected_state].iloc[0]
        all_age_pct = st_row["Poverty Percent All Ages"]
        child_pct = st_row["Poverty Percent Under Age 18"]

    donut_col = st.columns((0.2, 1, 0.2))
    with donut_col[1]:
        st.write("All Ages")
        st.altair_chart(make_donut(all_age_pct, "All Ages", "green"))
        st.write("Under Age 18")
        st.altair_chart(make_donut(child_pct, "Under 18", "red"))

with col[1]:
    st.markdown(f"#### US Map: {selected_metric_label}")
    choropleth = make_choropleth(df_states, selected_col, selected_metric_label, selected_color_theme)
    st.plotly_chart(choropleth, use_container_width=True)

    st.markdown(f"#### Top 15 Comparison ({selected_state})")
    bar_chart = make_bar_chart(df_table, selected_col, selected_metric_label, selected_color_theme)
    st.altair_chart(bar_chart, use_container_width=True)

with col[2]:
    st.markdown(table_title)
    st.dataframe(
        df_table,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Name": st.column_config.TextColumn("Area"),
            "Median Household Income": st.column_config.NumberColumn("Median Income", format="$%d"),
        }
    )

    with st.expander("About", expanded=True):
        st.write("""
            - **Data:** U.S. Census Bureau (`est10all.xls` — 2010 Poverty & Median Income Estimates).
            - **Visuals:** Plotly Choropleth Map & Altair Bar/Donut Charts.
        """)