You are a senior Python engineer. Build a clean, production-ready Python script that fetches historical stock price data from the Financial Modeling Prep (FMP) API and saves it to a CSV file.

### Requirements:

- Use the FMP endpoint: `/api/v3/historical-price-full/{ticker}`
- Input parameters:
  - `ticker` (string, e.g. "AAPL")
  - `api_key` (string) - they api key is in the .env file FMP_API_KEY
  - optional: `from_date`, `to_date`

- Use `requests` for API calls
- Use `pandas` for data processing and CSV export

### Functionality:

1. Fetch historical daily closing price data
2. Handle API errors properly (status codes, missing data, invalid ticker)
3. Convert JSON response into a pandas DataFrame
4. Sort data chronologically (ascending by date)
5. Save data to CSV file named `{ticker}_historical_prices.csv`

### Code Quality:

- Modular structure (use functions)
- Include docstrings
- Add basic logging or print statements for status
- Handle edge cases (empty response, API limit, connection error)

# Add a button on UI

- right of the stock ticker on the overview page add a button "import historical data"
- if button is pushed, the fetching starts and the historical data is put into the csv.file

### Bonus (if possible):

- Add support for multiple tickers (list input)
- Add retry mechanism for failed API calls
- Create output folder if it doesn't exist

### Output:

- Provide full working Python code
- Include example usage at the bottom
