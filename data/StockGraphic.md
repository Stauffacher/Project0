You are a senior Python developer. Build a Streamlit app that loads historical stock price data from a CSV file and visualizes it as a time series chart when a button is clicked.

### Context:

- The CSV file already exists and contains the following columns:
  `date, open, high, low, close, adjClose, volume`
- We want to plot:
  - X-axis: `date`
  - Y-axis: `close` (stock price)

### Requirements:

1. Use Streamlit for the UI
2. Load the CSV file using pandas
3. Convert the `date` column to a proper datetime format
4. Sort the data chronologically (ascending by date)

### UI Behavior:

- Display a title like: "Stock Price Viewer"
- Add a button labeled: "Show Graphic"
- Only when the button is clicked:
  - Display a line chart of the stock prices

### Visualization:

- Use either:
  - `st.line_chart` OR
  - `matplotlib` (preferred for more control)

- Ensure:
  - X-axis shows date
  - Y-axis shows `close` price
  - The chart is clean and readable

### Code Quality:

- Structure code clearly (no messy inline logic)
- Add comments explaining each step
- Handle potential errors:
  - missing file
  - empty CSV
  - missing columns

### Bonus (if possible):

- Add a file uploader (`st.file_uploader`) so the user can upload a CSV dynamically
- Display the first few rows of the data before plotting

### Output:

- Provide a complete, runnable Streamlit script
- Include instructions on how to run it:
  `streamlit run app.py`
