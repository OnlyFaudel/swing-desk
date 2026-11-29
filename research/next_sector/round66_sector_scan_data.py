"""Round 66 (2026-11-29): which sector does the desk's crash-rebound machine work on? Same tests on each candidate basket,
2008-2026, vs the S&P after 0.2% costs, entry the session after the signal, trades averaged per day (pattern_lab logic)."""
import pandas as pd
SECTORS = {
  "uranium_nuclear (ours)": ["CCJ","NXE","UEC","DNN","UUUU","LEU","BWXT","CEG","VST","TLN","OKLO","SMR","NNE"],
  "rare_earths_critical_minerals": ["MP","USAR","ALB","SQM","LAC","UAMY","NB","PPTA","TMC","CRML","FCX","SCCO","TECK","IDR","AMR"],
  "precious_metals_miners": ["NEM","B","AEM","KGC","AU","PAAS","AG","HL","CDE","EGO","IAG","SSRM","HMY","GFI","FSM"],
  "space": ["RKLB","ASTS","LUNR","PL","RDW","SPCE","IRDM","VSAT","BKSY","SATS","GSAT","MNTS"],
  "quantum": ["IONQ","RGTI","QBTS","QUBT","ARQQ"],
  "btc_miners_ai_hosts": ["MARA","RIOT","CLSK","IREN","CIFR","WULF","HUT","BITF","CORZ","APLD","BTDR"],
  "drones_defense_tech": ["KTOS","AVAV","RCAT","ONDS","UMAC","DPRO","LHX","NOC","LMT","HII","PLTR","MRCY"],
  "copper_industrial_metals": ["FCX","SCCO","TECK","HBM","BHP","RIO","CLF","AA","CENX","X"],
  "natural_gas_lng": ["EQT","RRC","AR","CNX","CTRA","LNG","EXE","KMI","WMB","TELL","NFE"],
  "biotech_smallmid": ["SRPT","EXEL","INCY","IONS","HALO","ALNY","BMRN","NBIX","UTHR","VKTX","CRSP","BEAM"],
}

def main():
    names = sorted({t for v in SECTORS.values() for t in v} | {"SPY","^VIX"})
    import yfinance as yf
    raw = yf.download(names, start="2007-01-01", auto_adjust=True, progress=False, threads=True)
    data = {}
    for t in names:
        try:
            d = pd.DataFrame({k: raw[k][t] for k in ("Open","High","Low","Close","Volume")}).dropna(subset=["Close"])
        except KeyError:
            continue
        if len(d) > 150:
            data[t] = d
    pd.to_pickle(data, "/tmp/sect/data.pkl")
    print("downloaded", len(data), "of", len(names), "missing", sorted(set(names) - set(data)))


if __name__ == "__main__":
    main()
