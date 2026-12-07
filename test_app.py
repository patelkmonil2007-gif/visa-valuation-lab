from pathlib import Path
from streamlit.testing.v1 import AppTest
at=AppTest.from_file(str(Path(__file__).with_name('app.py')),default_timeout=20).run()
assert not at.exception
assert at.metric[2].value=='$207.31'
assert any(item.value == 'Five-year operating forecast' for item in at.subheader)
assert list(at.dataframe[0].value.index) == [2027, 2028, 2029, 2030, 2031]
at.slider[0].set_value(12.).run()
assert not at.exception
assert at.metric[2].value=='$216.68'
at.slider[0].set_value(10.)
at.slider[2].set_value(10.).run()
assert not at.exception
assert at.metric[2].value=='$177.62'
at.slider[2].set_value(9.).run()
assert not at.exception
assert at.metric[2].value=='$207.31'
print('PASS: default, growth change, discount change and reset.')
# Apply full-precision WACC, change inputs, reject invalid rates, restore manual mode.
at.checkbox[0].set_value(True).run()
assert not at.exception
expected_rate = (670869.11 * (.0529 + .7731699749573466 * .037) + 19400 * .0589 * .8) / (670869.11 + 19400)
from model import Assumptions, calculate
expected = calculate(Assumptions(discount=expected_rate))[1]['per_share']
assert at.metric[2].value == f'${expected:,.2f}'
assert at.slider[2].disabled
print(f'PASS: full-precision WACC {expected_rate:.6%}, value ${expected:.2f}.')
next(n for n in at.number_input if n.label == 'Debt credit spread (%)').set_value(1.).run()
assert not at.exception
assert at.metric[2].value != f'${expected:,.2f}'
for label in ['Treasury benchmark (%)', 'Historical beta', 'Debt credit spread (%)']:
    next(n for n in at.number_input if n.label == label).set_value(0.)
at.run()
assert not at.exception and len(at.error) == 1
at.checkbox[0].set_value(False).run()
assert not at.exception
assert at.metric[2].value == '$207.31'
assert not at.slider[2].disabled
print('PASS: WACC input response, invalid-rate message and return to manual 9%.')

# Equity controls affect shareholder value, not enterprise value.
reference_ev = at.metric[0].value
for label, amount in [('Government investments added ($ millions)',850.), ('Private investments added ($ millions)',1020.), ('Other nonoperating assets added ($ millions)',152.), ('Other shareholder claims subtracted ($ millions)',431.)]:
    next(n for n in at.number_input if n.label == label).set_value(amount)
at.selectbox[0].set_value('Estimated fair value ($19,400M)').run()
assert not at.exception
assert at.metric[0].value == reference_ev
from model import BaseData
_, bridge_result = calculate(Assumptions(government_investments=850, private_investments=1020, other_assets=152, other_claims=431), BaseData(debt=19400))
assert at.metric[2].value == f"${bridge_result['per_share']:,.2f}"
bridge_table = at.dataframe[1].value
assert abs(bridge_table.iloc[2:-1,0].sum() - bridge_table.iloc[-1,0]) < .05
print('PASS: equity adjustment controls, unchanged enterprise value, and bridge reconciliation.')
