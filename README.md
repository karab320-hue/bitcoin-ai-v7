# Bitcoin Signal Lab
Use Python 3.12. Unzip and open a terminal in this folder.

    python -m pip install -r requirements.txt
    python -m streamlit run app.py

For Streamlit hosting put app.py, engine.py and requirements.txt together in a new repository and select app.py. Keep V6 separate. No keys or orders. The app needs internet access to api.exchange.coinbase.com and writable local storage. All viewers share the same anonymous price log. Keep the dashboard active to record forecasts.

## How to read it
A logistic regression and an ensemble of randomized trees average their up estimates using 5-minute Coinbase BTC-USD candles, returns, EMA gaps, volatility, volume and candle shape. The reference is the last completed close. These prices do not model a Kalshi settlement or execution. A late view shows the original window forecast. CSV times are Unix seconds. Missing prices can remain unsettled after 21 days.

The test starts with nearly 14 days of history and retrains daily over seven unseen days. Live fitting uses all available completed examples within the rolling history. A candidate requires matching directions and at least 55% estimated support. WAIT remains until there are 100 candidates in seven days, their accuracy beats either constant direction on those candidates, and overall mean squared probability error beats both 50% and the training up rate. These heuristic checks do not establish statistical significance. Candidate results precede the gate. Use the separate forward log to evaluate actual calls. Repeated rolling tests overlap.

## Reproduce
Run python test_bot.py with the included sample.csv snapshot retrieved through the Coinbase Exchange endpoint, ending Dec 16 2026 at 08:35 Eastern. The feed was not independently verified. Columns in results.txt are minutes, windows, directional accuracy, up rate, candidates, candidate accuracy, Brier score, training-rate Brier score, gate and signal. The test also changes the last close to check earlier predictions stay unchanged. Running engine.py directly replaces sample.csv with a fresh snapshot. The dashboard never uses the sample.
