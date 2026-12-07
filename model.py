"""Independent educational Visa DCF. Dollar amounts are USD millions."""
from dataclasses import dataclass, asdict, replace
import math
import pandas as pd

SOURCE = 'https://d18rn0p25nwr6d.cloudfront.net/CIK-0001403161/6d43a75a-f15b-4455-b507-a8132440be5a.pdf'
@dataclass(frozen=True)
class Assumptions:
    growth: float = .10
    margin: float = .61
    tax: float = .20
    depreciation: float = .03
    capex: float = .04
    working_capital: float = .02
    discount: float = .09
    terminal_growth: float = .03
    terminal_return: float = .20
    cash_reserve: float = 0
    government_investments: float = 0
    private_investments: float = 0
    other_assets: float = 0
    other_claims: float = 0

@dataclass(frozen=True)
class BaseData:
    revenue: float = 45903
    cash: float = 12938
    debt: float = 22071
    shares: float = 1867
    year: int = 2026


def calculate(a=Assumptions(), base=BaseData()):
    """Pure calculation: no notebook state, I/O, UI or mutable global inputs."""
    if not all(math.isfinite(x) for x in [*asdict(a).values(), *asdict(base).values()]):
        raise ValueError('All inputs must be finite numbers.')
    if base.revenue <= 0 or base.shares <= 0 or base.cash < 0 or base.debt < 0:
        raise ValueError('Revenue and shares must be positive; cash and debt nonnegative.')
    if a.growth <= -1 or not 0 <= a.margin <= 1 or not 0 <= a.tax <= 1:
        raise ValueError('Growth must exceed -100%; margin and tax must be between 0% and 100%.')
    if a.depreciation < 0 or a.capex < 0 or not 0 <= a.cash_reserve <= base.cash:
        raise ValueError('Check capital spending, depreciation and operating cash reserve.')
    if not 0 <= a.terminal_growth < a.discount:
        raise ValueError('Discount rate must exceed nonnegative terminal growth.')
    if a.terminal_return <= a.terminal_growth:
        raise ValueError('Terminal return must exceed terminal growth in this prototype.')
    if min(a.government_investments, a.private_investments, a.other_assets, a.other_claims) < 0:
        raise ValueError('Investment values, other assets and other claims must be nonnegative.')
    revenue = base.revenue
    rows = []
    forecast_years = 5
    # Illustrative linear transition: year 1 uses growth; year 5 reaches terminal growth.
    for t in range(1, forecast_years + 1):
        annual_growth = a.growth + (a.terminal_growth - a.growth) * (t - 1) / (forecast_years - 1)
        previous = revenue
        revenue *= 1 + annual_growth
        ebit = revenue * a.margin
        nopat = ebit * (1 - a.tax)
        da = revenue * a.depreciation
        capex = revenue * a.capex
        wc = (revenue - previous) * a.working_capital
        fcf = nopat + da - capex - wc
        rows.append(dict(Year=base.year+t, Revenue=revenue, Revenue_growth_pct=annual_growth * 100, EBIT=ebit, NOPAT=nopat,
                         Depreciation=da, Capex=capex, Working_capital_increase=wc,
                         UFCF=fcf, PV=fcf / (1 + a.discount)**t))
    frame = pd.DataFrame(rows).set_index('Year')
    terminal_nopat = rows[-1]['NOPAT'] * (1 + a.terminal_growth)
    reinvestment = terminal_nopat * a.terminal_growth / a.terminal_return
    terminal_fcf = terminal_nopat - reinvestment
    pv_terminal = terminal_fcf / (a.discount-a.terminal_growth) / (1+a.discount)**forecast_years
    pv_forecast = frame.PV.sum()
    ev = pv_forecast + pv_terminal
    equity = (ev + base.cash - a.cash_reserve - base.debt
              + a.government_investments + a.private_investments + a.other_assets - a.other_claims)
    summary = dict(debt_used=float(base.debt), excess_cash=float(base.cash-a.cash_reserve),
                   investments_added=float(a.government_investments+a.private_investments),
                   other_assets=float(a.other_assets), other_claims=float(a.other_claims), enterprise_value=float(ev), preliminary_equity=float(equity),
                   per_share=float(equity/base.shares), pv_forecast=float(pv_forecast),
                   pv_terminal=float(pv_terminal), terminal_share=float(pv_terminal/ev) if ev else float('nan'),
                   terminal_fcf=float(terminal_fcf), terminal_reinvestment=float(reinvestment))
    return frame, summary


def sensitivity(a):
    rates = [.08, .09, .10]
    growths = [.02, .03, .04]
    return pd.DataFrame([[calculate(replace(a, discount=r, terminal_growth=g))[1]['enterprise_value']/1000
                          for g in growths] for r in rates],
                        index=pd.Index(['8%', '9%', '10%'], name='Discount rate'),
                        columns=pd.Index(['2%', '3%', '4%'], name='Terminal growth'))
