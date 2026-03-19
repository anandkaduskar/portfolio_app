import streamlit as st
import pandas as pd
import plotly.express as px
import os

# Set page configuration
st.set_page_config(page_title="Investment Portfolio Tracker", layout="wide")

# Function to load data without caching for real-time updates
def load_data():
    if os.path.exists('portfolio.csv'):
        df = pd.read_csv('portfolio.csv')
        # Ensure numeric columns are actually numeric
        df['Cost'] = pd.to_numeric(df['Cost'], errors='coerce').fillna(0)
        df['Valuation'] = pd.to_numeric(df['Valuation'], errors='coerce').fillna(0)
        
        # Calculate derived columns
        df['Profit/Loss'] = df['Valuation'] - df['Cost']
        df['ROI %'] = (df['Profit/Loss'] / df.apply(lambda x: x['Cost'] if x['Cost'] != 0 else 1, axis=1)) * 100
        return df
    else:
        st.error("portfolio.csv not found!")
        return pd.DataFrame()

def main():
    st.title("📊 Portfolio Manager & Tracker")
    
    # Initialize session state for the dataframe
    if 'df' not in st.session_state:
        st.session_state.df = load_data()

    # --- Sidebar Filters ---
    st.sidebar.header("Filter for Dashboard")
    
    unique_owners = st.session_state.df["Owner"].unique() if not st.session_state.df.empty else []
    unique_ports = st.session_state.df["Portfolio"].unique() if not st.session_state.df.empty else []
    
    owners = st.sidebar.multiselect("Select Owner", options=unique_owners, default=unique_owners)
    portfolios = st.sidebar.multiselect("Select Portfolio", options=unique_ports, default=unique_ports)

    # Tabs for different views
    tab1, tab2 = st.tabs(["📈 Dashboard", "⚙️ Manage Data"])

    with tab2:
        st.subheader("Edit Investment Data")
        st.info("You can edit cells, add rows at the bottom, or select rows and press 'Delete' on your keyboard.")
        
        # Data Editor for the full dataframe
        edited_df = st.data_editor(
            st.session_state.df, 
            num_rows="dynamic", 
            use_container_width=True,
            key="portfolio_editor"
        )

        if st.button("💾 Save Changes to CSV"):
            try:
                # Remove the derived columns before saving to keep CSV clean (optional)
                save_df = edited_df.drop(columns=['Profit/Loss', 'ROI %'], errors='ignore')
                save_df.to_csv('portfolio.csv', index=False)
                
                # Update session state and provide feedback
                st.session_state.df = load_data()
                st.success("Changes saved successfully! The dashboard has been updated.")
                st.rerun()
            except Exception as e:
                st.error(f"Error saving file: {e}")

    with tab1:
        # Filtered View for Dashboard
        mask = (st.session_state.df["Owner"].isin(owners)) & (st.session_state.df["Portfolio"].isin(portfolios))
        filtered_df = st.session_state.df[mask]

        if filtered_df.empty:
            st.warning("No data matches the selected filters.")
        else:
            # --- KPI Metrics ---
            total_cost = filtered_df["Cost"].sum()
            total_valuation = filtered_df["Valuation"].sum()
            total_pl = filtered_df["Profit/Loss"].sum()
            roi = (total_pl / total_cost * 100) if total_cost != 0 else 0

            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Total Investment", f"₹{total_cost:,.2f}")
            col2.metric("Current Valuation", f"₹{total_valuation:,.2f}")
            col3.metric("Profit / Loss", f"₹{total_pl:,.2f}", delta=f"{total_pl:,.2f}")
            col4.metric("Total ROI %", f"{roi:.2f}%")

            st.divider()

            # --- Visualizations ---
            st.subheader("Asset Allocation")
            c1, c2 = st.columns(2)
            
            with c1:
                fig_cat = px.pie(filtered_df, values='Valuation', names='Category', title='By Category', hole=0.4)
                st.plotly_chart(fig_cat, use_container_width=True)
                
                fig_type = px.bar(
                    filtered_df.groupby('Type')['Valuation'].sum().reset_index().sort_values('Valuation'),
                    x='Valuation', y='Type', orientation='h', title='Allocation by Type'
                )
                st.plotly_chart(fig_type, use_container_width=True)

            with c2:
                fig_owner = px.pie(filtered_df, values='Valuation', names='Owner', title='By Owner', hole=0.4)
                st.plotly_chart(fig_owner, use_container_width=True)
                
                fig_pl = px.bar(
                    filtered_df.groupby('Sub Type')['Profit/Loss'].sum().reset_index().sort_values('Profit/Loss'),
                    x='Profit/Loss', y='Sub Type', orientation='h', 
                    title='Profit/Loss by Sub-Type', color='Profit/Loss',
                    color_continuous_scale='RdYlGn'
                )
                st.plotly_chart(fig_pl, use_container_width=True)

if __name__ == "__main__":
    main()