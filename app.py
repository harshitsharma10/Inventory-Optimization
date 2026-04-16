import streamlit as st
import pandas as pd
import os
import requests
from data_loader import load_inventory
from agent import InventoryAgent

st.set_page_config(page_title="Inventory AI Agent", page_icon="📦", layout="wide")

# DISCLAIMER CONSTANT
DISCLAIMER = "⚠️ This recommendation is AI-generated for planning support only and should be reviewed by a human before any action is taken."

def check_ollama_status():
    """Checks if Ollama is running locally."""
    try:
        response = requests.get("http://localhost:11434", timeout=2)
        return response.status_code == 200
    except requests.exceptions.RequestException:
        return False

def style_decision(val):
    """Pandas styler function for Decision column."""
    color = ''
    if "Urgent Reorder" in val:
        color = 'red'
    elif "Reorder Soon" in val:
        color = 'goldenrod'
    elif "Overstock Risk" in val:
        color = 'darkorange'
    elif "Stock Healthy" in val:
        color = 'green'
    return f'color: {color}'

def main():
    # Detect Ollama
    ollama_running = check_ollama_status()
    if not ollama_running:
        st.warning("⚠️ Ollama LLM is not running. Showing rule-based decisions only. Start Ollama for AI explanations.")

    # --- Sidebar ---
    st.sidebar.title("⚙️ Inventory Agent Settings")
    uploaded_file = st.sidebar.file_uploader("Upload CSV", type=['csv'])
    model_choice = st.sidebar.selectbox("Select Ollama Model", ["llama3.2:3b-instruct-q4_K_M", "mistral"])
    show_raw = st.sidebar.checkbox("Show raw data", value=False)
    analyze_btn = st.sidebar.button("🔍 Analyze Inventory")

    # --- Main Panel ---
    st.title("📦 Inventory Optimization AI Agent")
    st.subheader("Decision Support for Inventory Planners")

    df = None
    default_data_path = os.path.join(os.path.dirname(__file__), "data", "inventory.csv")

    if analyze_btn:
        with st.spinner("Analyzing inventory deterministically..."):
            try:
                # Load Data
                if uploaded_file is not None:
                    temp_path = "temp_uploaded.csv"
                    with open(temp_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                    df = load_inventory(temp_path)
                    os.remove(temp_path)
                else:
                    if os.path.exists(default_data_path):
                        df = load_inventory(default_data_path)
                    else:
                        st.error("Default data file not found and no file uploaded.")
                        st.stop()
            except ValueError as ve:
                st.error(f"Data Loading Error: {ve}")
                st.stop()

            # Initialize Agent
            agent = InventoryAgent(model_name=model_choice)
            
            # Analyze All (Deterministic only)
            st.session_state['analysis_results'] = agent.analyze_all(df)
            st.session_state['llm_explanations'] = {}
            st.session_state['cached_model_choice'] = model_choice
            st.session_state['cached_df'] = df

    if 'analysis_results' in st.session_state:
        results = st.session_state['analysis_results']
        model_choice = st.session_state.get('cached_model_choice', 'llama3.2:3b-instruct-q4_K_M')
        cached_df = st.session_state.get('cached_df', pd.DataFrame())
        
        if show_raw and not cached_df.empty:
            st.write("### Raw Data")
            st.dataframe(cached_df)
            
        if not results:
            st.warning("No results to display.")
            st.stop()
            
        # Convert results back to DF for table features
        res_df = pd.DataFrame(results)

        # --- Section 1: Summary Dashboard ---
        st.markdown("---")
        col1, col2, col3, col4 = st.columns(4)
        total_skus = len(res_df)
        urgent = len(res_df[res_df['decision_label'] == 'Urgent Reorder'])
        overstock = len(res_df[res_df['decision_label'] == 'Overstock Risk'])
        healthy = len(res_df[res_df['decision_label'] == 'Stock Healthy'])

        col1.metric("Total SKUs Analyzed", total_skus)
        col2.metric("Urgent Reorders", urgent)
        col3.metric("Overstock Risks", overstock)
        col4.metric("Healthy Stock", healthy)

        # --- Section 2: Filterable Results Table ---
        st.markdown("---")
        st.write("### Filterable Results Table")
        
        decision_types = res_df['decision_label'].unique()
        selected_decisions = st.multiselect(
            "Filter by Decision Category",
            options=decision_types,
            default=decision_types
        )
        
        filtered_df = res_df[res_df['decision_label'].isin(selected_decisions)]
        
        display_cols = ['product_name', 'category', 'current_stock', 'days_remaining', 'decision_label', 'reorder_quantity']
        if not filtered_df.empty:
            styled_df = filtered_df[display_cols].copy()
            # Rename for display
            styled_df.columns = ['Product', 'Category', 'Stock', 'Days Left', 'Decision', 'Reorder Qty']
            
            # Apply styling
            st.dataframe(
                styled_df.style.map(style_decision, subset=['Decision']),
                use_container_width=True
            )
        else:
            st.info("No matching records found based on your filter.")

        # --- Section 3: Product Detail Expanders ---
        st.markdown("---")
        st.write("### Product Deep Dives")
        for res in filtered_df.to_dict('records'):
            label = f"{res['decision_emoji']} {res['product_name']} — {res['decision_label']}"
            with st.expander(label):
                if not res.get("data_complete", True):
                    st.caption("⚠️ Incomplete data — defaults applied")
                    
                c1, c2, c3 = st.columns(3)
                c1.metric("Current Stock", f"{res['current_stock']} units")
                c2.metric("Days Remaining", f"{res['days_remaining']:.1f} days")
                c3.metric("Reorder Qty", f"{res['reorder_quantity']} units")
                
                with st.expander("Formula Breakdown", expanded=False):
                    st.write(res["formula_explanation"])
                    
                pid = res.get('product_id', 'unknown')
                if pid in st.session_state.get('llm_explanations', {}):
                    st.info(f"**AI Explanation:**\n\n{st.session_state['llm_explanations'][pid]}")
                else:
                    if st.button("🤖 Generate AI Insight", key=f"btn_{pid}"):
                        with st.spinner("Generating insight..."):
                            agent = InventoryAgent(model_name=model_choice)
                            explanation = agent.generate_item_explanation(res)
                            if 'llm_explanations' not in st.session_state:
                                st.session_state['llm_explanations'] = {}
                            st.session_state['llm_explanations'][pid] = explanation
                            st.rerun()
                
                st.markdown(f"*{DISCLAIMER}*")

        # --- Section 4: Export ---
        st.markdown("---")
        csv = res_df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="⬇️ Download Report as CSV",
            data=csv,
            file_name='inventory_analysis_report.csv',
            mime='text/csv',
        )

if __name__ == "__main__":
    main()
