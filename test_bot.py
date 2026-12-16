from engine import *
d=pd.read_csv('sample.csv',index_col=0)
assert len(d)==6048 and (np.diff(d.index)==300).all()
for h in [5,15]:
    live,call,t,l,b,g=score(d,h)
    assert len(t)==7*1440//h and t.index.max()+h*60==live.name
    u=t[t.candidate]
    print(h,len(t),t.hit.mean(),t.up.mean(),len(u),u.hit.mean(),l,b,g,call)
    altered=d.copy()
    altered.iloc[-1,3]*=1.01
    assert score(altered,h)[2].p.equals(t.p)
