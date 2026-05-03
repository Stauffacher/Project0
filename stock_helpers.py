import yfinance as yf


def search_stocks(query):
    search = yf.Search(query)
    return search.quotes


def get_stock_info(ticker):
    stock = yf.Ticker(ticker)
    return stock.info
