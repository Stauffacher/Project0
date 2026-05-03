Build a new feature in an existing **Streamlit application** called:

## **"Stock Price Simulation"**

---

## 1. Goal

Implement a **Monte Carlo simulation of stock prices using Geometric Brownian Motion (GBM)** based on historical data from a CSV file.

---

## 2. Page Structure (Streamlit)

- Add a new section/page titled: **"Stock Price Simulation"**
- If using multi-page Streamlit:
  - Create a new file: `stock_price_simulation.py` inside `/pages`

- Otherwise:
  - Add a new section using `st.sidebar` navigation

---

## 3. Data Handling

- Load CSV file (either:
  - preloaded file, or
  - via `st.file_uploader`)

- Assume columns:
  - `Date`
  - `Close` (or `Adj Close`)

- Convert `Date` to datetime and sort ascending

---

## 4. Parameter Estimation

Compute **log returns**:

r*t = ln(S_t / S*{t-1})

Then estimate:

- **Drift (μ)**:
  - μ_daily = mean(r_t)
  - μ_annual = μ_daily \* 252

- **Volatility (σ)**:
  - σ_daily = std(r_t)
  - σ_annual = σ_daily \* sqrt(252)

- Initial price:
  - S₀ = last observed price

---

## 5. UI Controls (Streamlit Widgets)

### Simulation Count

```python
n_simulations = st.selectbox(
    "Number of Simulations",
    [1000, 5000, 10000]
)
```

### Time Horizon

```python
years = st.selectbox(
    "Simulation Horizon (Years)",
    [1, 2, 3, 4, 5]
)
```

### Run Button

```python
run_simulation = st.button("Run Simulation")
```

---

## 6. Monte Carlo Simulation (GBM)

Use:

S\_{t+1} = S_t _ exp((μ - 0.5 _ σ²) _ Δt + σ _ sqrt(Δt) \* ε)

Where:

- ε ~ N(0,1)
- Δt = 1 / 252
- Total steps = years \* 252

Implementation details:

- Use NumPy for vectorized simulation
- Shape: `(time_steps, n_simulations)`

---

## 7. Visualization

- Use `st.line_chart` or `matplotlib` / `plotly`
- Show:
  - Multiple simulated paths
  - Optionally limit displayed paths (e.g. first 100 for performance)

- X-axis: Time steps
- Y-axis: Price

Optional:

- Highlight mean trajectory

---

## 8. Display Model Assumptions

Show clearly in the UI:

```python
st.subheader("Model Assumptions")

st.write(f"Drift (μ): {mu_annual:.4f}")
st.write(f"Volatility (σ): {sigma_annual:.4f}")
st.write("Time step: 1/252 (daily)")
st.write("Model: Geometric Brownian Motion")
st.write("Random shocks: ε ~ N(0,1)")
```

---

## 9. Code Structure

Organize cleanly:

- `utils/gbm.py`
  - function to estimate μ and σ
  - function to run simulation

- `pages/stock_price_simulation.py`
  - UI logic
  - plotting

---

## 10. Performance Considerations

- Use NumPy vectorization (no Python loops)
- Limit plotted paths for rendering efficiency
- Optionally cache results:

```python
@st.cache_data
```

---

## 11. Optional Enhancements

- Add percentile bands (5%, 50%, 95%)
- Histogram of final prices
- CSV upload for different stocks
- Seed control for reproducibility

---

## Deliverable

A working Streamlit page where users can:

- Upload or use stock data
- Select simulation parameters
- Run a GBM Monte Carlo simulation
- Visualize simulated price paths
- See clearly which assumptions (μ, σ) are used

Ensure:

- Clean, modular Python code
- Correct financial computations
- Responsive UI
