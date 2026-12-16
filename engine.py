import time,requests
import pandas as pd
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import ExtraTreesClassifier
from threadpoolctl import threadpool_limits

def fetch(end):
    def batch(i):
        b=end-i*288*300
        for retry in range(3):
            try:
                r=requests.get('https://api.exchange.coinbase.com/products/BTC-USD/candles',
                    params=dict(granularity=300,start=b-86400,end=b),timeout=12)
                r.raise_for_status()
                return r.json()
            except Exception:
                if retry==2: raise
                time.sleep(1+retry)
    with ThreadPoolExecutor(3) as pool:
        df=pd.DataFrame(sum(pool.map(batch,range(21)),[]),columns=['t','low','high','open','close','vol'])
    df=df.drop_duplicates('t').set_index('t').reindex(range(end-21*86400,end,300))
    if not np.isfinite(df.values).all() or (df.close<=0).any(): raise ValueError('Incomplete feed')
    df.index+=300
    return df

if __name__=='__main__':
    fetch(int(time.time())//900*900).to_csv('sample.csv')

def score(d,h):
    c=d.close
    r=np.log(c).diff()
    x=pd.DataFrame({str(k):np.log(c/c.shift(k)) for k in (1,3,6,12,48)})
    for k in (5,9,20):
        x['ema'+str(k)]=c/c.ewm(span=k).mean()-1
    x['risk']=r.rolling(12).std()
    x['volume']=np.log1p(d.vol)-np.log1p(d.vol).rolling(24).mean()
    x['body']=(c-d.open)/(d.high-d.low+.01)
    x['spread']=(d.high-d.low)/c
    x=x.loc[x.index%(60*h)==0].dropna()
    y=(c.loc[x.index].diff().shift(-1)>0).astype(int)
    day=1440//h
    def predict(i,n):
        models=[make_pipeline(StandardScaler(),LogisticRegression(C=.02)),
            ExtraTreesClassifier(n_estimators=100,min_samples_leaf=50,max_depth=6,random_state=7)]
        with threadpool_limits(limits=1):
            a,b=[m.fit(x.iloc[:i],y.iloc[:i]).predict_proba(x.iloc[i:i+n])[:,1] for m in models]
        return pd.DataFrame(dict(linear=a,trees=b,p=(a+b)/2,base=y.iloc[:i].mean()),index=x.index[i:i+n])
    out=pd.concat([predict(len(x)-1-k*day,day) for k in range(7,0,-1)]+[predict(len(x)-1,1)])
    out['candidate']=((out.linear>.5)==(out.trees>.5)) & ((out.p-.5).abs()>=.05)
    hist=out.iloc[:-1].copy()
    hist['up']=y.loc[hist.index]
    hist['hit']=(hist.p>.5)==hist.up
    picks=hist[hist.candidate]
    loss=((hist.p-hist.up)**2).mean()
    baseline=((hist.base-hist.up)**2).mean()
    gate=len(picks)>=100 and picks.hit.mean()>max(picks.up.mean(),1-picks.up.mean()) and loss<min(.25,baseline)
    live=out.iloc[-1]
    call=('UP' if live.p>.5 else 'DOWN / FLAT') if gate and live.candidate else 'WAIT'
    return live,call,hist,loss,baseline,gate
