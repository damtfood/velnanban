"""FVG (Fair Value Gap) + SMC (Smart Money Concepts: market structure, BOS) detection.
PDF வைத்து code செய்யப்பட்டது. 2015-2026 Nifty 5-min backtest (standalone): 2015-21 தோராயம் flat,
2022-26-ல் சுமார் 50-55% சரி, +0.5 முதல் +2.4 points/trade (3 point cost கழித்து, RR 2-3). App-ன்
Strict rule (+11 முதல் +18/trade)-ஐ விட பலவீனமானது — எனவே இது trade trigger அல்ல, ஒரு கூடுதல்
வாக்கு (Final-ல்) + தகவல் பெட்டி மட்டும்."""

import numpy as np, pandas as pd

def swings(h,l,w=3):
    sh=np.zeros(len(h),bool); sl=np.zeros(len(l),bool)
    for i in range(w,len(h)-w):
        if h[i]==h[i-w:i+w+1].max(): sh[i]=True
        if l[i]==l[i-w:i+w+1].min(): sl[i]=True
    return sh,sl

def detect(o,h,l,c,swing_w=3):
    n=len(c)
    fvg_bull = np.r_[False,False, (l[2:] > h[:-2])]      # candle i-2 high < candle i low
    fvg_bear = np.r_[False,False, (h[2:] < l[:-2])]
    sh,sl = swings(h,l,swing_w)
    # ஒரு swing, w bar கழித்துத்தான் "confirm" ஆகும் (future data இல்லாமல்): value-ஐ w பின்
    # தள்ளியே அறியப்படுவதாக வை, இல்லையென்றால் backtest-ல் எதிர்கால தகவலை பயன்படுத்தியது ஆகும்.
    last_sh=np.full(n,np.nan); last_sl=np.full(n,np.nan)
    cur_h=cur_l=np.nan
    for i in range(n):
        j=i-swing_w
        if j>=0 and sh[j]: cur_h=h[j]
        if j>=0 and sl[j]: cur_l=l[j]
        last_sh[i]=cur_h; last_sl[i]=cur_l
    bos_up = c > np.r_[np.nan,last_sh[:-1]]
    bos_dn = c < np.r_[np.nan,last_sl[:-1]]
    return dict(fvg_bull=fvg_bull, fvg_bear=fvg_bear, bos_up=bos_up, bos_dn=bos_dn, sh=sh, sl=sl, last_sh=last_sh, last_sl=last_sl)

def backtest(b, rr=2, max_age=40, require_bos=True):
    o,h,l,c=[b[k].to_numpy(float) for k in ('Open','High','Low','Close')]
    d=detect(o,h,l,c)
    out=[]
    bull_zones=[]; bear_zones=[]   # (i_formed, top, bot) unfilled
    pos=None
    days=b.index.date
    for i in range(3,len(c)):
        if days[i]!=days[i-1]: pos=None; bull_zones=[]; bear_zones=[]
        if d['fvg_bull'][i]: bull_zones.append([i,h[i-2],l[i]])     # gap zone [bottom=cand i-2 high, top=cand i low]
        if d['fvg_bear'][i]: bear_zones.append([i,h[i],l[i-2]])    # gap zone [bottom=cand i high, top=cand i-2 low]
        bull_zones=[z for z in bull_zones if i-z[0]<=max_age and (z[0]==i or l[i]>z[1])]   # tapped fully -> remove (filled)
        bear_zones=[z for z in bear_zones if i-z[0]<=max_age and (z[0]==i or h[i]<z[2])]
        if pos is None:
            bos = d['bos_up'][i] if require_bos else True
            if bos:
                for z in list(bull_zones):
                    mean=(z[1]+z[2])/2
                    if l[i]<=mean<=h[i]:     # tapped 50% fill (mean threshold, per PDF)
                        risk=mean-z[1]
                        if risk>0:
                            pos=[1,mean,z[1],mean+rr*risk]; bull_zones.remove(z); break
            bos = d['bos_dn'][i] if require_bos else True
            if pos is None and bos:
                for z in list(bear_zones):
                    mean=(z[1]+z[2])/2
                    if l[i]<=mean<=h[i]:
                        risk=z[2]-mean
                        if risk>0:
                            pos=[-1,mean,z[2],mean-rr*risk]; bear_zones.remove(z); break
        elif pos:
            s,ent,sl_,tg=pos
            hit_sl=(l[i]<=sl_) if s==1 else (h[i]>=sl_)
            hit_tg=(h[i]>=tg) if s==1 else (l[i]<=tg)
            if hit_sl or hit_tg:
                out.append((days[i],(sl_ if hit_sl else tg - ent)*s if False else ((sl_ if hit_sl else tg)-ent)*s))
                pos=None
    return pd.DataFrame(out,columns=['day','pts'])



def state(b, max_age=40, min_gap_frac=0.05):
    """Live snapshot (இப்போதைய bar வரை): திறந்த FVG zones, market structure, derived call."""
    o, h, l, c = (b[k].to_numpy(dtype=float) for k in ("Open", "High", "Low", "Close"))
    n = len(c)
    if n < 20:
        return None
    d = detect(o, h, l, c)
    i = n - 1
    min_gap = min_gap_frac * float(pd.Series(h - l).tail(50).mean() or 1)
    bull, bear = [], []
    for j in range(max(0, i - max_age), i + 1):
        if d["fvg_bull"][j] and (l[j] - h[j - 2]) >= min_gap:
            bull.append([j, h[j - 2], l[j]])
        if d["fvg_bear"][j] and (l[j - 2] - h[j]) >= min_gap:
            bear.append([j, h[j], l[j - 2]])
    bull = [z for z in bull if i - z[0] <= max_age and (z[0] == i or l[:i + 1][z[0]:].min() > z[1])]
    bear = [z for z in bear if i - z[0] <= max_age and (z[0] == i or h[:i + 1][z[0]:].max() < z[2])]
    struct = "UP" if d["bos_up"][i] else "DOWN" if d["bos_dn"][i] else ("UP" if not np.isnan(d["last_sh"][i]) and c[i] > d["last_sl"][i] else "SIDE")
    price = c[i]
    near_bull = min(bull, key=lambda z: abs(price - (z[1] + z[2]) / 2), default=None)
    near_bear = min(bear, key=lambda z: abs(price - (z[1] + z[2]) / 2), default=None)
    call = "WAIT"
    if struct == "UP" and near_bull and near_bull[1] <= price <= near_bull[2] * 1.002:
        call = "CE"
    elif struct == "DOWN" and near_bear and near_bear[1] * 0.998 <= price <= near_bear[2]:
        call = "PE"
    zone_txt = lambda z: None if not z else dict(bottom=round(float(z[1]), 2), top=round(float(z[2]), 2),
                                                  mean=round(float(z[1] + z[2]) / 2, 2), age=int(i - z[0]))
    return dict(call=call, structure=struct, bull_zones=int(len(bull)), bear_zones=int(len(bear)),
                nearest_bull=zone_txt(near_bull), nearest_bear=zone_txt(near_bear), price=round(float(price), 2))
