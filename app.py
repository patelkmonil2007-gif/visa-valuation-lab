"""Run with: python -m streamlit run app.py"""
from dataclasses import asdict
from pathlib import Path
import json
import pandas as pd
import streamlit as st
from model import Assumptions, calculate, sensitivity, SOURCE, BaseData

st.set_page_config(page_title='Visa | Valuation Lab', page_icon='📊', layout='wide')
st.caption('MONIL PATEL  /  INDEPENDENT FINANCE PROJECT')
st.title('Visa Valuation Lab')
st.write('Explore how growth, profitability and reinvestment shape business value.')
st.warning('Educational prototype · Illustrative assumptions and incomplete equity adjustments. Not a final price target.')
st.caption('Retrospective valuation date: September 30, 2026. Uses later-published FY2026 data; not a point-in-time backtest. Independent project, not affiliated with Visa.')
with st.sidebar:
    st.header('Explore assumptions')
    growth = st.slider('Initial revenue growth (%)', 0., 20., 10., .5)
    margin = st.slider('Operating margin (%)', 50., 70., 61., .5)
    use_wacc = st.checkbox('Use calculated WACC', value=False)
    discount = st.slider('Discount rate (%)', 6., 14., 9., .5, disabled=use_wacc)
    terminal = st.slider('Terminal growth (%)', 0., 5., 3., .5)
    with st.expander('Tax, reinvestment and cash', expanded=False):
        tax = st.slider('Tax rate (%)', 0., 40., 20., .5)
        da = st.slider('Depreciation / revenue (%)', 0., 10., 3., .5)
        capex = st.slider('Capital spending / revenue (%)', 0., 15., 4., .5)
        wc = st.slider('Working capital / revenue increase (%)', -20., 20., 2., 1.)
        roc = st.slider('Terminal return on new capital (%)', 6., 40., 20., 1.)
        reserve = st.number_input('Operating cash reserve ($ millions)', min_value=0., max_value=12938., value=0., step=500.)
    with st.expander('Shareholder-value adjustments', expanded=False):
        st.caption('USD millions. Optional scenarios; zero means excluded, not worthless. Defaults preserve the earlier baseline.')
        government_investments = st.number_input('Government investments added ($ millions)', min_value=0., value=0., step=50.)
        st.caption('Reported fair value: $850M. Add only the portion treated as nonoperating and available beyond operating liquidity needs.')
        private_investments = st.number_input('Private investments added ($ millions)', min_value=0., value=0., step=50.)
        st.caption('Reported carrying amount: $1,020M. This is not a verified sale value; consider taxes, liquidity and strategic operating use.')
        debt_basis = st.selectbox('Debt value used in equity bridge', ['Carrying amount ($22,071M)', 'Estimated fair value ($19,400M)'])
        other_assets = st.number_input('Other nonoperating assets added ($ millions)', min_value=0., value=0., step=50.)
        other_claims = st.number_input('Other shareholder claims subtracted ($ millions)', min_value=0., value=0., step=50.)
        st.caption('Review hedge assets/liabilities, taxes and legal obligations separately. Do not add restricted cash or customer collateral, or subtract claims already captured in forecast cash flows.')
    with st.expander('WACC inputs', expanded=False):
        risk_free = st.number_input('Treasury benchmark (%)', min_value=0., max_value=20., value=5.29, step=.01)
        beta = st.number_input('Historical beta', min_value=0., max_value=5., value=0.7731699749573466, step=.01, format='%.4f')
        erp = st.number_input('Equity risk premium (%)', min_value=0., max_value=20., value=3.70, step=.05)
        spread = st.number_input('Debt credit spread (%)', min_value=0., max_value=20., value=.60, step=.05)
        debt_tax = st.number_input('Debt tax benefit assumption (%)', min_value=0., max_value=50., value=20., step=.5)
    st.caption('WACC inputs are editable estimates. The debt tax benefit is separate from the operating tax assumption.')
    st.caption('All controls are modeling assumptions. Historical inputs remain fixed.')
# Market-value weights use a simplified as-converted equity proxy at the valuation date.
wacc_equity = 359.33 * 1867
wacc_debt = 19400.
equity_weight = wacc_equity / (wacc_equity + wacc_debt)
debt_weight = 1 - equity_weight
cost_equity = (risk_free + beta * erp) / 100
cost_debt = (risk_free + spread) / 100
calculated_wacc = equity_weight * cost_equity + debt_weight * cost_debt * (1 - debt_tax / 100)
if use_wacc:
    discount = calculated_wacc * 100
st.sidebar.caption(f'Calculated WACC: {calculated_wacc:.4%}. Active discount rate: {discount:.4f}%.' )
wacc_snapshot = dict(applied=use_wacc, treasury_pct=risk_free, beta=beta, erp_pct=erp,
    debt_spread_pct=spread, debt_tax_pct=debt_tax, equity_market_proxy_millions=wacc_equity,
    debt_fair_value_millions=wacc_debt, equity_weight=equity_weight, debt_weight=debt_weight,
    cost_equity=cost_equity, cost_debt=cost_debt, calculated_wacc=calculated_wacc)

a = Assumptions(growth/100, margin/100, tax/100, da/100, capex/100, wc/100, discount/100, terminal/100, roc/100, reserve, government_investments, private_investments, other_assets, other_claims)
base = BaseData(debt=19400. if debt_basis.startswith('Estimated') else 22071.)
try:
    forecast, result = calculate(a, base)
except ValueError as exc:
    st.error(str(exc))
    st.stop()
c1,c2,c3 = st.columns(3)
c1.metric('Enterprise value', f"${result['enterprise_value']/1000:,.2f}B")
c2.metric('Preliminary equity', f"${result['preliminary_equity']/1000:,.2f}B")
c3.metric('Preliminary value / equivalent share', f"${result['per_share']:,.2f}")
st.caption(f"{result['terminal_share']:.1%} of enterprise value comes from terminal value. Share denominator: 1,867 million rounded Class A-equivalent shares, including convertible preferred; additional employee dilution excluded.")
forecast_tab, history_tab, sensitivity_tab, wacc_tab, method_tab = st.tabs(['Forecast & value', 'Historical results', 'Sensitivity', 'WACC research', 'Method & sources'])
with forecast_tab:
    st.subheader('Five-year operating forecast')
    st.caption('USD billions in chart; USD millions in table except Revenue_growth_pct (%). EBIT is operating income; NOPAT is operating profit after tax.')
    st.caption('Illustrative transition: revenue growth moves evenly from the initial rate in 2027 to the terminal rate in 2031. Margins and forecast reinvestment ratios remain fixed; terminal reinvestment uses a separate return-on-capital assumption from 2032.')
    chart = forecast[['Revenue','UFCF']].div(1000).copy()
    chart.index = chart.index.astype(str)
    st.bar_chart(chart, color=['#1538C9','#0D9488'], stack=False)
    st.caption('Revenue and unlevered free cash flow (UFCF) are shown side by side, not added together.')
    st.dataframe(forecast.round(2), width='stretch')
    st.subheader('Value bridge · USD millions')
    bridge = pd.Series({'Forecast cash flows, present value':result['pv_forecast'],
                       'Terminal value, present value':result['pv_terminal'],
                       'Enterprise value':result['enterprise_value'],
                       'Add: assumed excess cash':12938-reserve,
                       'Add: government investments (selected)':government_investments,
                       'Add: private investments (selected)':private_investments,
                       'Add: other nonoperating assets':other_assets,
                       'Subtract: selected debt value':-base.debt,
                       'Subtract: other shareholder claims':-other_claims,
                       'Preliminary equity':result['preliminary_equity']},name='USD millions')
    st.dataframe(bridge.round(2), width='stretch')
    st.caption(f'Debt basis: {debt_basis}. These optional adjustments change equity value only. WACC market weights remain fixed at the valuation date.')
    st.markdown('[Investment and debt references: Visa FY2026 10-K, Note 6](https://www.sec.gov/Archives/edgar/data/1403161/000140316126000134/v-20260930.htm). Government investments: $850M fair value; private investments: $1,020M carrying amount; senior notes: $19,400M estimated fair value. Inputs are scenario choices, not completed adjustments.')
    st.caption('Avoid double counting: forecast EBIT excludes investment income, but investments may still support operations. Other assets and claims require matching review of related liabilities and future cash flows. Preferred shares are already included in the equivalent-share denominator.')
    st.download_button('Download current forecast (CSV)',forecast.to_csv(), 'visa_forecast.csv','text/csv')
    st.download_button('Download assumptions and results (JSON)',json.dumps({'status':'illustrative prototype','valuation_date':'2026-09-30','source':SOURCE,'assumptions':asdict(a),'wacc':wacc_snapshot,'base_data':asdict(base),'debt_basis':debt_basis,'results':result},indent=2),'visa_model_snapshot.json','application/json')
with history_tab:
    history=pd.read_csv(Path(__file__).parent/'historical.csv',index_col=0)
    st.subheader('Reported history · FY2024–FY2026')
    st.caption('Financial amounts in USD millions; ratios in percent. Fiscal years end September 30.')
    st.dataframe(history.round(2),width='stretch')
    st.write('The notebook traces the 2025 operating-expense increase and the 2026 cash-flow change. Litigation provisions accounted for 57.14% of the 2025 expense increase; the accrued-litigation cash-flow adjustment is not the same as total legal cash payments.')
with sensitivity_tab:
    st.subheader('Enterprise value sensitivity · USD billions')
    st.caption('Rows vary the discount rate; columns vary terminal growth. Changing terminal growth also changes the five-year revenue-growth path. All other controls retain their current values. This is not a probability interval.')
    st.dataframe(sensitivity(a).round(2),width='stretch')
with wacc_tab:
    st.subheader('Preliminary cost of capital')
    st.metric('Calculated WACC', f'{calculated_wacc:.4%}')
    st.write(f'Active discount rate: **{discount:.4f}%**. Enable **Use calculated WACC** in the sidebar to apply the full-precision result.')
    st.dataframe(pd.DataFrame({
        'Component': ['Cost of equity', 'Cost of debt before tax', 'Cost of debt after assumed tax benefit', 'Equity weight', 'Debt weight'],
        'Value': [f'{cost_equity:.2%}', f'{cost_debt:.2%}', f'{cost_debt*(1-debt_tax/100):.2%}', f'{equity_weight:.2%}', f'{debt_weight:.2%}']
    }), hide_index=True, width='stretch')
    st.write('Cost of equity = Treasury benchmark + beta × equity risk premium. Cost of debt proxy = Treasury benchmark + AA credit spread. WACC = equity weight × cost of equity + debt weight × cost of debt × (1 − debt tax benefit rate).')
    st.markdown('**Default-input evidence (September 30, 2026):**\n'
        '- [Treasury yield curve](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?field_tdr_date_value=2026&field_tdr_date_value_month=202609&type=daily_treasury_yield_curve): 10-year benchmark 5.29%.\n'
        '- Historical beta 0.77317: 60 monthly Visa adjusted returns versus the S&P 500 price index, October 2021–September 2026, using Yahoo Finance data. SPY dividend-adjusted cross-check: 0.77051. Approximate conventional 95% interval: 0.51–1.03.\n'
        '- [NYU ERP example, page 7](https://pages.stern.nyu.edu/~adamodar/pdfiles/blog/MktandAI2026.pdf): 3.70% cash-payout premium paired with the unadjusted Treasury benchmark. Other ERP methods give different estimates.\n'
        '- [FRED AA spread](https://fred.stlouisfed.org/data/BAMLC0A2CAA): 0.60 percentage points. This broad-rating proxy plus a 10-year Treasury yield is not a quoted Visa bond yield.\n'
        '- [Visa February 2026 debt offering](https://www.sec.gov/Archives/edgar/data/1403161/000162828026005073/visainc-fwp2026.htm): Aa3/AA- ratings at issuance.\n'
        '- [Visa FY2026 10-K](https://www.sec.gov/Archives/edgar/data/1403161/000140316126000134/v-20260930.htm): estimated senior-note fair value $19.4B; closing stock price $359.33; rounded as-converted shares 1,867M. Equity proxy is $670.87B.\n'
        '- Debt tax benefit of 20% is an assumption, not a verified marginal tax rate.')
    st.info('Preliminary research estimate. Historical beta, ERP method, debt proxy, tax benefit and simplified share-class weights need judgment. WACC uses debt fair value; the equity bridge defaults to $22.071B carrying debt and offers a separate fair-value scenario. Review related hedge adjustments before adopting that scenario.')
    st.caption('Market weights remain fixed at the valuation date. These inputs are not live quotes. Download the JSON snapshot under Forecast & value to retain the active inputs and WACC calculation.')
with method_tab:
    st.subheader('How the model works')
    st.write("The illustrative forecast starts with 10% revenue growth, below the historical growth rates displayed for FY2025 (11.34%) and FY2026 (14.76%). Growth gradually declines to 3% by FY2031. Operating margin remains at 61%, close to the displayed FY2026 margin of 61.24%. These describe the default settings; changing the controls changes the forecast. These are modeling assumptions, not company guidance. The pace of growth moderation and constant margin remain uncertain.")
    st.write("Other default assumptions: the 20% operating tax rate is an illustrative forecast assumption, compared with a reported FY2026 effective tax rate of approximately 16.34%. Depreciation and amortization of 3% of revenue approximates the historical 3.06%; capital spending of 4% exceeds historical property, equipment and technology purchases of approximately 3.64% of revenue. Working-capital investment of 2% of incremental revenue and a 20% terminal return on new capital are unverified scenario assumptions. At 3% terminal growth, the latter implies a 15% terminal reinvestment rate. A zero operating cash reserve treats all reported cash and cash equivalents as excess; operating cash requirements remain unassessed. These statements describe the default settings.")
    st.markdown('1. Forecast revenue and operating profit for 2027–2031, with annual growth moving evenly from the initial rate to terminal growth.\n2. Calculate UFCF = EBIT × (1 − tax) + depreciation − capital spending − additional working capital.\n3. Discount annual cash flows at year-end.\n4. From 2032, terminal reinvestment = terminal NOPAT × growth / return on new capital. Terminal value is discounted back five years.\n5. Add discounted terminal value to forecast present value.\n6. Add assumed excess cash, selected investments, and other non-operating assets; subtract the selected debt value and other claims; then divide by equivalent shares.')
    st.write('The revised terminal method is the only valuation method used by this app. The notebook retains the earlier three-year forecast for learning and comparison; its outputs will differ from this five-year version.')
    st.markdown(f'[Visa FY2026 Form 10-K]({SOURCE}) — printed pages 58 (balance sheet), 59 (income statement), 64 (cash flow), and 88 (as-converted shares). Inputs were transcribed from the notebook and are not live data.')
    st.subheader('Before treating this as finished research')
    st.markdown('- Review the preliminary WACC research, including beta, ERP choice, debt proxy and marginal tax benefit.\n- Research growth, margins, tax and working-capital assumptions.\n- Support the illustrative five-year growth transition and review the remaining change to terminal reinvestment.\n- Review operating cash needs, investments, litigation claims and other equity adjustments without double counting.\n- Address employee-award dilution and the rounding of converted shares.\n- Extend the completed baseline Excel cross-check to additional scenarios and add peer comparisons.')
    st.caption('Stock-based compensation remains an expense in operating profit; it is not separately added back in the forecast. No live share-price comparison or buy/sell conclusion is provided.')
