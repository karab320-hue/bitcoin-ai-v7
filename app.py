import streamlit as st
import sqlite3
from engine import fetch,score,pd,time
st.set_page_config(page_title='Bitcoin | Signal Lab',layout='wide')
st.caption('SIGNAL LAB    /    BTC–USD    •    PAPER RESEARCH')
st.title('Bitcoin direction')
st.write('Will the next interval close above the previous close? Coinbase spot prices. Ties count as down / flat.')
data=st.cache_data(max_entries=3)(fetch)
model=st.cache_data(max_entries=6)(score)
def et(t):
    return pd.to_datetime(t,unit='s',utc=True).tz_convert('America/New_York')

@st.fragment(run_every=15)
def dashboard():
    end=int(time.time())//300*300
    try:
        d=data(end)
        rows=[]
        for h in (15,5):
            start=end//(60*h)*(60*h)
            rows.append((h,start,*model(d.loc[:start],h)))
    except Exception as e:
        st.warning('WAIT • History unavailable or incomplete. Retrying automatically.')
        st.caption(str(e))
        return
    now=int(time.time())
    if now>=end+300:
        st.warning('Updating for the new interval…')
        return
    db=sqlite3.connect('paper.sqlite')
    with db:
        db.execute('CREATE TABLE IF NOT EXISTS paper(start INTEGER,h INTEGER,logged INTEGER,ref REAL,p REAL,signal TEXT,finish REAL,PRIMARY KEY(start,h))')
        for s,h in db.execute('SELECT start,h FROM paper WHERE finish IS NULL').fetchall():
            if s+h*60 in d.index:
                db.execute('UPDATE paper SET finish=? WHERE start=? AND h=?',(float(d.close[s+h*60]),s,h))
        for col,(h,s,v,signal,t,l,b,gate) in zip(st.columns(2),rows):
            ref=float(d.close[s])
            if now-s<60:
                db.execute('INSERT OR IGNORE INTO paper VALUES(?,?,?,?,?,?,NULL)',(s,h,now,ref,float(v.p),signal))
            with col.container(border=True):
                left=s+h*60-now
                st.subheader(f'{h} min  ·  {signal}')
                st.caption(f'{et(s):%H:%M} – {et(s+h*60):%H:%M} ET   •   {left//60}:{left%60:02} left at refresh')
                st.metric('Price to beat',f'${ref:,.2f}')
                st.write(f'🟢 Up **{v.p:.1%}**　 🔴 Down / flat **{1-v.p:.1%}**')
                st.progress(float(v.p))
                st.caption('Historical checks failed' if not gate else 'Both models agree and pass checks' if v.candidate else 'Weak or divided estimates')
                u=t[t.candidate]
                st.markdown('**7-day walk-forward test**')
                st.write(f'All windows · {t.hit.mean():.1%} correct of {len(t):,}')
                st.write(f'Always up · {t.up.mean():.1%}   /   Always down or flat · {1-t.up.mean():.1%}')
                st.write(f'Candidates · {len(u)} ({len(u)/len(t):.1%})' + (f' · {u.hit.mean():.1%} correct' if len(u) else ''))
                st.caption(f'Brier score · {l:.4f} vs {b:.4f} training rate and 0.2500 coin flip. Lower is better.')
                st.download_button('Download test CSV',t.to_csv(index_label='start_epoch'),f'test_{h}m.csv')
    log=pd.read_sql('SELECT * FROM paper ORDER BY start DESC',db)
    db.close()
    st.caption('Model estimates are uncalibrated. Updated every 15 seconds while open. Each forecast uses only candles completed by the start of its window.')
    chart=d.close.tail(72).copy()
    chart.index=et(chart.index)
    st.line_chart(chart,height=200)
    st.subheader('Forward paper record')
    st.caption('Only windows seen in the first minute are recorded. WAIT is excluded from call accuracy. Local storage may reset on redeploy. Export regularly.')
    done=log[log.finish.notna() & (log.signal!='WAIT')].copy()
    for h,group in done.groupby('h'):
        st.write(f'{h} min · {len(group)} calls · {((group.p>.5)==(group.finish>group.ref)).mean():.1%} correct')
    if done.empty: st.write('No completed calls yet.')
    st.download_button('Export paper CSV',log.to_csv(index=False),'bitcoin_paper.csv')
dashboard()
