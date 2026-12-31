"""Angel SmartWebSocket 2.0 (LTP). Socket இல்லை / தடைபட்டால் feed.py பழைய REST polling-லேயே ஓடும்."""
import datetime as dt, json, struct, threading, time
import angel as N
import engine as E

URL = "wss://smartapisocket.angelone.in/smart-stream"
EXCHANGE = {"NSE": 1, "NFO": 2, "BSE": 3, "BFO": 4}
last = 0.0          # கடைசி tick வந்த நேரம் (monotonic)


def parse(data):
    """(exchange, token, விலை). தெரியாத packet என்றால் None."""
    if not isinstance(data, (bytes, bytearray)) or len(data) < 51:
        return None
    exch = next((k for k, v in EXCHANGE.items() if v == data[1]), None)
    token = bytes(data[2:27]).split(b"\0")[0].decode()
    price = struct.unpack_from("<q", data, 43)[0] / 100
    return (exch, token, price) if exch and price > 0 else None


def run(keys, wanted, on_price):
    """wanted() -> {(exchange, token)}; on_price(exchange, token, price)."""
    global last
    try:
        import websocket
    except ImportError:
        return
    while True:
        conn = None
        try:
            k = keys()            # Settings-ல் key மாறினால் புதிய key
            N.login(k)
            if not N.session.get("feed"):
                raise OSError("feed token இல்லை")
            conn = websocket.create_connection(URL, timeout=5, header=[
                "Authorization: Bearer " + N.session["jwt"].removeprefix("Bearer "),
                "x-api-key: " + k["api_key"], "x-client-code: " + k["client_code"],
                "x-feed-token: " + N.session["feed"]])
            sent, ping, day = set(), time.monotonic(), dt.datetime.now(E.IST).date()
            while dt.datetime.now(E.IST).date() == day:
                if new := wanted() - sent:
                    groups = {}
                    for exch, token in new:
                        groups.setdefault(EXCHANGE[exch], []).append(token)
                    conn.send(json.dumps({"action": 1, "params": {"mode": 1, "tokenList": [
                        {"exchangeType": e, "tokens": t} for e, t in groups.items()]}}))
                    sent |= new
                if time.monotonic() - ping > 10:
                    conn.send("ping")
                    ping = time.monotonic()
                try:
                    data = conn.recv()
                except websocket.WebSocketTimeoutException:
                    continue
                if not data:
                    raise OSError("socket மூடியது")
                if tick := parse(data):
                    last = time.monotonic()
                    on_price(*tick)
        except Exception:
            time.sleep(10)
        finally:
            if conn:
                conn.close()


def start(keys, wanted, on_price):
    threading.Thread(target=run, args=(keys, wanted, on_price), daemon=True).start()
