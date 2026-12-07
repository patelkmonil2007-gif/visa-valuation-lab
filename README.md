# Visa Valuation Lab
By Monil Patel

[Open the interactive dashboard](https://monil-patel-visa-lab.streamlit.app/)

An educational finance project built with Python, pandas, and Streamlit
to explore how growth, profitability, reinvestment, and discount rates
affect Visa's estimated business value.

## Features
- Five-year discounted cash flow forecast
- Editable operating and valuation assumptions
- Calculated WACC and manual discount-rate scenarios
- Enterprise-value sensitivity analysis
- Optional shareholder-value adjustments
- Historical financial results and documented sources

## Method
Forecast unlevered free cash flow, discount it to present value,
and add a terminal value with an explicit reinvestment assumption.
Adjust enterprise value for cash, selected investments, debt,
and other claims to estimate value per equivalent share.

## Scope and limitations
This is an educational prototype, not an investment recommendation
or final price target. The retrospective valuation date is
September 30, 2026, using later-published FY2026 data.

Several forecast assumptions remain illustrative. Operating cash
requirements, employee-award dilution, and some equity adjustments
require further research. There is no live market-data feed.

## Run locally
Install Python 3.12, then run:

    pip install -r requirements.txt
    python -m streamlit run app.py
    ## Excel validation
[Download the formula-based Excel workbook](Visa_DCF_Validation.xlsx).

The workbook reproduces the baseline five-year DCF using spreadsheet
formulas. At a 9% discount rate, its results match the Python app:
$396.17 billion enterprise value and $207.31 per equivalent share.

This checks calculation consistency, not the accuracy of forecast
assumptions. Optional shareholder adjustments and the WACC calculation
are outside this workbook's scope.
