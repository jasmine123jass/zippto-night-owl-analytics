# Zippto Night Owl Analytics

An end-to-end business analytics project investigating whether late night food delivery orders are profitable and whether free delivery improves business performance.

**Live Dashboard:** https://zippto-night-owl-analytics-lkp8jrz9t25pio5f6mubry.streamlit.app/

## Project Overview

This project analyses Zippto's food delivery operations to understand the profitability of late night orders, identify differences across cities and hours, and evaluate the impact of a free delivery experiment.

The analysis uses transaction data, customer assignments, operating costs, and delivery information to support business decisions.

## Key Findings

- Analysed **316,981 delivered, non-test orders**.
- Late-night orders accounted for **16.89%** of delivered orders since launch.
- Average night contribution margin was **-₹24.36 per order**.
- Average day contribution margin was **+₹94.88 per order**.
- Night on-time delivery rate was **80.31%**, compared with **66.58%** during the day.
- Free delivery increased night orders per assigned customer by **14.85%**.
- The free-delivery group's contribution margin was substantially lower than the control group's.
- The conversion-rate difference between the experiment groups was not statistically significant.

## Project Modules

1. Data cleaning and validation
2. Order-level unit economics
3. City and hourly profitability analysis
4. Analysis of 12 business questions
5. Free-delivery experiment analysis
6. Interactive Streamlit dashboard
7. Business recommendations and final reports

## Technology Stack

- Python
- Pandas and NumPy
- SciPy
- Plotly
- Streamlit
- SQL

## Run Locally

Clone the repository:

```bash
git clone https://github.com/jasmine123jass/zippto-night-owl-analytics.git
cd zippto-night-owl-analytics
```

Create and activate a virtual environment:

```bash
python -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the dashboard:

```bash
streamlit run dashboard/app.py
```

## Methodology

- Standardised city names and timestamps to Indian Standard Time.
- Removed duplicate transactions and selected canonical order records.
- Excluded test orders from delivered order metrics.
- Linked refunds to their original orders.
- Calculated order level contribution margins using the supplied revenue and operating cost assumptions.
- Compared night and day performance across cities and hours.
- Evaluated the free delivery experiment using customer level metrics and statistical tests.

## Limitations

- Findings depend on the supplied dataset and its quality.
- Profitability estimates rely on the operating cost assumptions provided.
- Experiment findings apply to the observed experiment period.
- The weekly experiment trend measures orders per assigned customer, including customers with no night orders.

## Business Recommendation

The analysis indicates that late night orders are currently unprofitable on average. Although free delivery increased order frequency, it also worsened contribution margin per assigned customer.

A universal free delivery rollout is therefore not recommended under the current cost structure. Targeted experiments and city level profitability improvements should be evaluated before expanding the offer.

## Author

GitHub: https://github.com/jasmine123jass