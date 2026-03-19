import streamlit as st
from streamlit_gsheets import GSheetsConnection
import pandas as pd
import plotly.express as px

# Set page configuration
st.set_page_config(page_title="Cloud Portfolio Manager", layout="wide")

st.title("📊 Google Sheets Portfolio Tracker")

# 1. Create the connection
# Note: You'll define the 'spreadsheet' URL in your Streamlit Secrets later
conn = st.connection("gsheets", type=GSheetsConnection)

# 2. Function to load data from Google Sheets
def load_data():
    # Setting ttl=0 ensures we always get the latest data when refreshing
    df = conn.read(ttl=0)
    # Basic Cleaning & Calculations
    df = df.dropna(subset=['Cost', 'Valuation'])
    df['Cost'] = pd.to_numeric(df['Cost'], errors='coerce').fillna(0)
    df['Valuation'] = pd.to_numeric(df['Valuation'], errors='coerce').fillna(0)
    df['Profit/Loss'] = df['Valuation'] - df['Cost']
    df['ROI %'] = (df['Profit/Loss'] / df.apply(lambda x: x['Cost'] if x['Cost'] != 0 else 1, axis=1)) * 100
    return df

# Initialize session state for data
if 'df' not in st.session_state:
    st.session_state.df = load_data()

# --- Sidebar Filters ---
st.sidebar.header("Filters")
unique_owners = st.session_state.df["Owner"].unique()
owners = st.sidebar.multiselect("Select Owner", options=unique_owners, default=unique_owners)

# Tabs
tab1, tab2 = st.tabs(["📈 Dashboard", "⚙️ Manage Cloud Data"])

with tab2:
    st.subheader("Edit Data in Google Sheets")
    st.write("Changes made here will be synced back to your Google Sheet.")
    
    # Data Editor
    edited_df = st.data_editor(st.session_state.df, num_rows="dynamic", use_container_width=True)

    if st.button("💾 Sync Changes to Google Sheets"):
        # We only want to save the base columns (exclude our calculated P/L and ROI)
        save_df = edited_df.drop(columns=['Profit/Loss', 'ROI %'], errors='ignore')
        conn.update(data=save_df)
        st.success("Google Sheet updated!")
        st.session_state.df = load_data() # Refresh state
        st.rerun()

with tab1:
    # Filtered View
    filtered_df = st.session_state.df[st.session_state.df["Owner"].isin(owners)]

    if not filtered_df.empty:
        # Metrics
        c1, c2, c3, c4 = st.columns(4)
        total_cost = filtered_df["Cost"].sum()
        total_val = filtered_df["Valuation"].sum()
        total_pl = filtered_df["Profit/Loss"].sum()
        avg_roi = (total_pl / total_cost * 100) if total_cost != 0 else 0

        c1.metric("Total Investment", f"₹{total_cost:,.0f}")
        c2.metric("Current Value", f"₹{total_val:,.0f}")
        c3.metric("Net Profit", f"₹{total_pl:,.0f}", delta=f"{total_pl:,.0f}")
        c4.metric("Portfolio ROI", f"{avg_roi:.2f}%")

        # Visuals
        st.divider()
        col_left, col_right = st.columns(2)
        
        with col_left:
            st.plotly_chart(px.pie(filtered_df, values='Valuation', names='Category', title='By Category'), use_container_width=True)
            st.plotly_chart(px.bar(filtered_df.groupby('Type')['Valuation'].sum().reset_index(), x='Type', y='Valuation', title='By Type'), use_container_width=True)

        with col_right:
            st.plotly_chart(px.pie(filtered_df, values='Valuation', names='Owner', title='By Owner'), use_container_width=True)
            st.plotly_chart(px.bar(filtered_df.groupby('Sub Type')['Profit/Loss'].sum().reset_index(), x='Sub Type', y='Profit/Loss', title='P/L by Sub Type', color='Profit/Loss', color_continuous_scale='RdYlGn'), use_container_width=True)