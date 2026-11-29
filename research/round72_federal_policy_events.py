"""Round 72 (Creator, thread 2: government and regulators).
How did our stocks react to federal nuclear/uranium policy decisions 2019-2026?
Day 0 = announcement day, day 1 = first full session after (most White House actions are signed after the close).
Excess return = stock minus SPY (minus URA for single uranium names where noted). Closes from Yahoo (auto-adjusted).
No look-ahead concern for a context table; n is tiny, so this is context for judgment, not a rule.
"""
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = ['CCJ','NXE','UEC','DNN','UUUU','URG','LEU','BWXT','CEG','VST','TLN','NRG','OKLO','SMR','NNE','LTBR','URA','XLU','SPY','GEV']
px = yf.download(T, start='2018-06-01', auto_adjust=True, progress=False)['Close']
idx = px.index

EV = [  # date, label, names
 ('2019-07-12', 'Trump rejects uranium Sec.232 import quota (memo Fri evening)', ['UUUU','URG','UEC','CCJ','DNN','NXE']),
 ('2024-05-13', 'Russian uranium import ban signed into law', ['LEU','CCJ','UEC','UUUU','DNN']),
 ('2024-11-15', 'Russia restricts enriched-uranium exports to the US', ['LEU','CCJ','UEC','UUUU']),
 ('2025-04-15', 'Sec.232 critical-minerals investigation ordered (evening)', ['UUUU','UEC','URG','CCJ','LEU']),
 ('2025-05-23', 'Four nuclear executive orders signed (Fri afternoon)', ['OKLO','SMR','NNE','LTBR','LEU','CCJ','BWXT','CEG','VST']),
 ('2025-11-07', 'Uranium added to the final US critical-minerals list', ['UUUU','UEC','URG','CCJ','DNN']),
 ('2026-01-14', 'Sec.232 proclamation: no tariffs, negotiate price floors', ['UUUU','UEC','URG','CCJ','DNN','NXE','LEU']),
 ('2026-10-06', 'DOE $4.2B conditional loan to Vistra uprates (Mon)', ['VST']),
 ('2026-10-27', 'DOE up to $5B conditional loan to Constellation uprates (Tue)', ['CEG']),
 ('2026-11-19', 'Senate passes permitting bill with nuclear amendments (62-33)', ['OKLO','SMR','NNE','LEU','BWXT']),
 # 2026 regulator milestones for single names (context)
 ('2026-08-05', 'Oklo Groves-1 reaches criticality (DOE pilot)', ['OKLO']),
 ('2026-09-25', 'FERC rejects Oklo complaint vs PJM (750 MW Virginia project)', ['OKLO']),
 ('2026-09-29', 'NRC construction permit for TVA Clinch River BWRX-300', ['GEV']),
 ('2026-10-26', 'NRC final rule: licensing designs already authorized by DOE/DoW', ['OKLO','NNE','LTBR']),
 ('2026-11-13', 'Orano Project Ike review slips to Jun 2027 (LEU rival)', ['LEU']),
]

def at(d):
    return idx.searchsorted(pd.Timestamp(d))

rows = []
for d, lab, names in EV:
    i = at(d)
    if i + 1 >= len(idx): continue
    for t in names:
        s = px[t]
        if not np.isfinite(s.iloc[i - 1]): continue
        def ex(a, b):
            if b >= len(idx): return np.nan
            return (s.iloc[b] / s.iloc[a] - 1) - (px.SPY.iloc[b] / px.SPY.iloc[a] - 1)
        rows.append(dict(date=d, event=lab[:46], t=t, d0=ex(i - 1, i), d1=ex(i, i + 1),
                         d0_5=ex(i - 1, i + 5), d1_20=ex(i + 1, i + 21)))
R = pd.DataFrame(rows)
pd.set_option('display.width', 200)
print((R.set_index(['date', 'event', 't']) * 100).round(1).to_string())
print('\nAverage by event (% vs SPY):')
print((R.groupby(['date', 'event'])[['d0', 'd1', 'd0_5', 'd1_20']].mean() * 100).round(1).to_string())
