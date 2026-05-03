import streamlit as st
import yfinance as yf

st.set_page_config(page_title="Stock Valuation Tool", layout="wide")

# Header
st.title("Welcome to FinSight")
st.subheader("Value any stock in minutes using professional financial models")
st.divider()

# Search UI
col1, col2, col3 = st.columns([1, 2, 1])

with col2:
    with st.form("search_form"):
        ticker = st.text_input(
            "Search for a stock",
            placeholder="e.g. Apple, AAPL, Tesla",
            label_visibility="hidden"
        )
        search_clicked = st.form_submit_button("🔍 Search", use_container_width=True)

    if search_clicked and ticker:
        try:
            search = yf.Search(ticker)
            results = search.quotes

            options = {}
            for r in results:
                name = r.get("shortname") or r.get("longname", "Unknown")
                symbol = r.get("symbol", "")
                if symbol:
                    options[f"{name} ({symbol})"] = symbol

            st.session_state["options"] = options
            st.session_state["search_quotes"] = results

        except Exception as e:
            st.error(f"Search failed: {e}")

# Auswahl anzeigen
if "options" in st.session_state and st.session_state["options"]:
    selected = st.selectbox(
        "Select a company",
        list(st.session_state["options"].keys())
    )

    if st.button("Analyse →"):
        st.session_state["ticker"] = st.session_state["options"][selected]
        st.switch_page("pages/overview.py")

st.divider()

# How it works
st.subheader("How It Works")

with st.expander("Step 1 — Search for a stock"):
    st.write("Enter a ticker like AAPL, TSLA, MSFT.")

with st.expander("Step 2 — Data is fetched automatically"):
    st.write("We use Yahoo Finance API via yfinance.")

with st.expander("Step 3 — Get insights"):
    st.write("You receive financial metrics instantly.")

st.divider()

# FAQ
st.subheader("FAQ")

with st.expander("Where does data come from?"):
    st.write("Yahoo Finance")

with st.expander("Is this financial advice?"):
    st.write("No.")

st.divider()
st.caption("⚠️ Educational purposes only")