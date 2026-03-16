import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="COVID-19 Country Dashboard",
    page_icon="📊",
    layout="wide"
)

DATA_URL = "https://raw.githubusercontent.com/CSSEGISandData/COVID-19/master/csse_covid_19_data/csse_covid_19_time_series/time_series_covid19_confirmed_global.csv"


@st.cache_data
def load_data():
    df = pd.read_csv(DATA_URL)

    country_df = df.groupby("Country/Region").sum(numeric_only=True)

    for col in ["Lat", "Long"]:
        if col in country_df.columns:
            country_df = country_df.drop(columns=col)

    long_df = country_df.reset_index().melt(
        id_vars="Country/Region",
        var_name="Date",
        value_name="Cumulative Cases"
    )

    long_df["Date"] = pd.to_datetime(long_df["Date"])
    long_df = long_df.sort_values(["Country/Region", "Date"])

    long_df["Daily Cases"] = (
        long_df.groupby("Country/Region")["Cumulative Cases"]
        .diff()
        .fillna(long_df["Cumulative Cases"])
    )

    long_df["Daily Cases"] = long_df["Daily Cases"].clip(lower=0)

    return long_df


data = load_data()
all_countries = sorted(data["Country/Region"].unique())

st.title("COVID-19 Country Dashboard")
st.write("This web app displays COVID-19 case trends for user-selected countries.")
st.caption("Data source: JHU CSSE COVID-19 Time Series Data")

st.subheader("User Controls")

country_text = st.text_input(
    "Enter countries separated by commas",
    value="US, India, China"
)

selected_countries = [c.strip() for c in country_text.split(",") if c.strip()]

valid_countries = [c for c in selected_countries if c in all_countries]
invalid_countries = [c for c in selected_countries if c not in all_countries]

if invalid_countries:
    st.warning("These countries were not found and will be ignored: " + ", ".join(invalid_countries))

if not valid_countries:
    st.error("Please enter at least one valid country name, such as US, India, or China.")
    st.stop()

case_type = st.radio(
    "Choose data type",
    ["Cumulative Cases", "Daily Cases"],
    horizontal=True
)

min_date = data["Date"].min().date()
max_date = data["Date"].max().date()

col1, col2 = st.columns(2)

with col1:
    start_date = st.date_input(
        "Start date",
        value=min_date,
        min_value=min_date,
        max_value=max_date
    )

with col2:
    end_date = st.date_input(
        "End date",
        value=max_date,
        min_value=min_date,
        max_value=max_date
    )

if start_date > end_date:
    st.error("Start date must be earlier than or equal to end date.")
    st.stop()

filtered_data = data[
    (data["Country/Region"].isin(valid_countries)) &
    (data["Date"].dt.date >= start_date) &
    (data["Date"].dt.date <= end_date)
].copy()

if filtered_data.empty:
    st.warning("No data are available for the selected options.")
    st.stop()

st.subheader("Current Selection")
st.write(f"**Countries:** {', '.join(valid_countries)}")
st.write(f"**Case type:** {case_type}")
st.write(f"**Date range:** {start_date} to {end_date}")

st.subheader(f"{case_type} Over Time")

chart_data = filtered_data.pivot(
    index="Date",
    columns="Country/Region",
    values=case_type
)

st.line_chart(chart_data, use_container_width=True)

st.subheader("Latest Available Value for Selected Countries")

latest_summary = (
    filtered_data.sort_values("Date")
    .groupby("Country/Region")
    .tail(1)[["Country/Region", "Date", case_type]]
    .sort_values(case_type, ascending=False)
    .rename(columns={
        "Country/Region": "Country",
        "Date": "Latest Date"
    })
)

st.dataframe(latest_summary, use_container_width=True)

st.subheader("Quick Summary")

metric_cols = st.columns(len(valid_countries))
for i, country in enumerate(valid_countries):
    country_latest = latest_summary[latest_summary["Country"] == country]
    if not country_latest.empty:
        value = int(country_latest[case_type].iloc[0])
        metric_cols[i].metric(country, f"{value:,}")

st.subheader("Filtered Data Table")

table_data = filtered_data[["Country/Region", "Date", "Cumulative Cases", "Daily Cases"]].copy()
table_data = table_data.rename(columns={"Country/Region": "Country"})

st.dataframe(table_data, use_container_width=True)

csv_data = table_data.to_csv(index=False).encode("utf-8")

st.download_button(
    label="Download filtered data as CSV",
    data=csv_data,
    file_name="covid_filtered_data.csv",
    mime="text/csv"
)

# Commented out IPython magic to ensure Python compatibility.
# %%writefile requirements.txt
# streamlit
# pandas
