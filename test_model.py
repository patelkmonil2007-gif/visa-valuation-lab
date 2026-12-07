import unittest
from dataclasses import replace
from model import calculate, Assumptions, BaseData, sensitivity

class ModelTests(unittest.TestCase):
    def test_five_year_forecast_and_independent_value(self):
        f, r = calculate()
        self.assertEqual(list(f.index), [2027, 2028, 2029, 2030, 2031])
        revenue, forecast_pv = 45903.0, 0.0
        for year, growth in zip(f.index, [.10, .0825, .065, .0475, .03]):
            previous = revenue
            revenue *= 1 + growth
            nopat = revenue * .61 * .80
            cash_flow = nopat - revenue * .01 - (revenue - previous) * .02
            forecast_pv += cash_flow / 1.09 ** (year - 2026)
            self.assertAlmostEqual(f.loc[year, 'Revenue_growth_pct'], growth * 100)
            self.assertAlmostEqual(f.loc[year, 'Revenue'], revenue)
            self.assertAlmostEqual(f.loc[year, 'UFCF'], cash_flow)
        terminal_cash_flow = nopat * 1.03 * .85
        terminal_pv = terminal_cash_flow / .06 / 1.09 ** 5
        self.assertAlmostEqual(r['pv_terminal'], terminal_pv)
        self.assertAlmostEqual(r['enterprise_value'], forecast_pv + terminal_pv)
        self.assertAlmostEqual(r['per_share'], (forecast_pv + terminal_pv - 9133) / 1867)

    def test_growth_path_endpoints(self):
        for initial in [0, .03, .12, .20]:
            f, _ = calculate(Assumptions(growth=initial))
            self.assertAlmostEqual(f.Revenue_growth_pct.iloc[0], initial * 100)
            self.assertAlmostEqual(f.Revenue_growth_pct.iloc[-1], 3)
            self.assertEqual(len(f), 5)

    def test_sensitivity_uses_selected_assumptions(self):
        a = Assumptions(growth=.12, margin=.60, cash_reserve=1000)
        table = sensitivity(a)
        self.assertEqual(table.shape, (3, 3))
        for rate in [.08, .09, .10]:
            for growth in [.02, .03, .04]:
                expected = calculate(replace(a, discount=rate, terminal_growth=growth))[1]['enterprise_value'] / 1000
                self.assertAlmostEqual(table.loc[f'{rate:.0%}', f'{growth:.0%}'], expected)

    def test_equity_adjustments(self):
        f, r = calculate()
        for field, amount, sign in [('government_investments',850,1),('private_investments',1020,1),('other_assets',152,1),('other_claims',431,-1)]:
            changed, result = calculate(replace(Assumptions(), **{field:amount}))
            self.assertTrue(f.equals(changed))
            self.assertEqual(r['enterprise_value'], result['enterprise_value'])
            self.assertAlmostEqual(result['preliminary_equity'] - r['preliminary_equity'], sign*amount)
            with self.assertRaises(ValueError): calculate(replace(Assumptions(), **{field:-1}))
            with self.assertRaises(ValueError): calculate(replace(Assumptions(), **{field:float('nan')}))
        _, result = calculate(Assumptions(government_investments=850, private_investments=1020, other_assets=152, other_claims=431), BaseData(debt=19400))
        self.assertAlmostEqual(result['preliminary_equity'] - r['preliminary_equity'], 850+1020+152-431+2671)

    def test_known_answer(self):
        # Perpetual $100 annual operating cash flow discounted at 10% = $1,000.
        a=Assumptions(growth=0,margin=1,tax=0,depreciation=0,capex=0,working_capital=0,discount=.1,terminal_growth=0)
        _,r=calculate(a,BaseData(revenue=100,cash=0,debt=0,shares=10))
        self.assertAlmostEqual(r['enterprise_value'],1000)
        self.assertAlmostEqual(r['per_share'],100)
    def test_reserve_and_dilution(self):
        _,r=calculate();_,s=calculate(Assumptions(cash_reserve=1000))
        self.assertAlmostEqual(r['preliminary_equity']-s['preliminary_equity'],1000)
        self.assertAlmostEqual(calculate(base=BaseData(shares=3734))[1]['per_share'],r['per_share']/2)
    def test_rate_direction(self):
        self.assertGreater(calculate(Assumptions(discount=.08))[1]['enterprise_value'],calculate(Assumptions(discount=.10))[1]['enterprise_value'])
    def test_invalid_inputs(self):
        for patch in [dict(growth=float('nan')),dict(discount=.03),dict(terminal_return=.02),dict(cash_reserve=20000),dict(tax=2),dict(growth=-1)]:
            with self.assertRaises(ValueError):calculate(replace(Assumptions(),**patch))
    def test_zero_shares(self):
        with self.assertRaises(ValueError):calculate(base=BaseData(shares=0))
    def test_reconciliation(self):
        f,r=calculate()
        self.assertAlmostEqual(r['enterprise_value'],f.PV.sum()+r['pv_terminal'])
        self.assertAlmostEqual(r['preliminary_equity'],r['enterprise_value']+12938-22071)

if __name__=='__main__':unittest.main()
