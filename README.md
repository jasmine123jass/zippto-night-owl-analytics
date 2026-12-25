# Zippto Night Owl Analytics

## Project Overview
An end-to-end analytics project investigating whether late-night food delivery orders are profitable.

## Key Findings
- Analysed 316,981 delivered, non-test orders.
- Late-night orders represented 16.89% of delivered orders since launch.
- Average night contribution margin: -₹24.36 per order.
- Average day contribution margin: +₹94.88 per order.
- Night on-time delivery: 80.31%.
- Day on-time delivery: 66.58%.
- Free delivery increased order frequency, but reduced overall contribution margin.

## Project Modules
- Data cleaning and validation
- Unit economics and profitability analysis
- City and hourly analysis
- 12 business questions
- Free-delivery experiment analysis
- Interactive Streamlit dashboard

## Technology Stack
Python, Pandas, NumPy, SciPy, Plotly, Streamlit and SQL.

## Project Structure
- `src/` - Analysis and data-cleaning scripts
- `dashboard/` - Streamlit dashboard
- `data/processed/` - Processed datasets
- `outputs/` - Analysis results
- `reports/` - Final reports
- `sql/` - SQL queries

## Run Locally
Install dependencies:

`pip install -r requirements.txt`

Start the dashboard:

`streamlit run dashboard/app.py`

## Methodology
The project standardises timestamps and city names, removes duplicate transactions, excludes test orders from delivered-order metrics, and accounts for refunds and operating costs.

## Limitations
Findings depend on the supplied dataset and cost assumptions. Experiment results should be interpreted within the observed experiment period.
