"""Scarica i prezzi PUBBLICI di Revolut X (nessuna chiave) e scrive sito/prezzi.json per la pagina.

Serie per ogni moneta, su griglia regolare (i buchi prendono la chiusura precedente):
  g  = 5 minuti, ultime 24 ore          (vista "giorno")
  h  = 1 ora,   ultimi 31 giorni        (viste "settimana" e "mese")
  q  = 4 ore,   ultimi 183 giorni       (viste "3 mesi" e "6 mesi")
  d  = 1 giorno, ultimi 365 giorni      (vista "anno")
Ogni serie è {"t0": inizio in ms, "dt": passo in ms, "v": [chiusure]}.
"""
import json, os, time, urllib.request

REVX = "https://revx.revolut.com/api/1.0/public/candles/{}-EUR?interval={}&since={}&until={}"
MONETE = ["BTC", "ETH", "ADA", "LTC", "SHIB"]
MIN, ORA, GIORNO = 60_000, 3_600_000, 86_400_000


def candele(coin, intervallo, since, until, blocco):
    out = {}
    t = since
    while t < until:
        u = min(t + blocco, until)
        for tentativo in range(3):
            try:
                req = urllib.request.Request(REVX.format(coin, intervallo, t, u), headers={"User-Agent": "grafici-ordini"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    for c in json.load(r).get("data", []):
                        out[int(c["start"])] = float(c["close"])
                break
            except Exception as e:
                print(coin, intervallo, "errore", type(e).__name__); time.sleep(3 * (tentativo + 1))
        t = u
        time.sleep(1.1)
    return out


def regolare(dati, dt, since, until):
    if not dati:
        return {"t0": since, "dt": dt, "v": []}
    t0 = since - since % dt
    ks = sorted(dati); i = 0; ultimo = dati[ks[0]]; v = []
    t = t0
    while t < until:
        while i < len(ks) and ks[i] <= t:
            ultimo = dati[ks[i]]; i += 1
        v.append(float(f"{ultimo:.6g}"))
        t += dt
    # togli l'inizio vuoto (prima della prima candela)
    salto = 0
    while salto < len(v) and t0 + salto * dt < ks[0]:
        salto += 1
    return {"t0": t0 + salto * dt, "dt": dt, "v": v[salto:]}


def main():
    ora = int(time.time() * 1000); ora -= ora % (5 * MIN)
    out = {"aggiornato": ora, "m": {}}
    for c in MONETE:
        g = candele(c, 5, ora - GIORNO, ora, GIORNO)
        h = candele(c, 60, ora - 183 * GIORNO, ora, 20 * GIORNO)
        d = candele(c, 1440, ora - 366 * GIORNO, ora, 400 * GIORNO)
        q = {k: v for k, v in h.items() if (k // ORA) % 4 == 3}       # chiusura di ogni blocco di 4 ore
        out["m"][c] = {"g": regolare(g, 5 * MIN, ora - GIORNO, ora),
                       "h": regolare({k: v for k, v in h.items() if k >= ora - 31 * GIORNO}, ORA, ora - 31 * GIORNO, ora),
                       "q": regolare(q, 4 * ORA, ora - 183 * GIORNO, ora),
                       "d": regolare(d, GIORNO, ora - 365 * GIORNO, ora)}
        print(c, {k: len(v["v"]) for k, v in out["m"][c].items()})
    os.makedirs("sito", exist_ok=True)
    with open("sito/prezzi.json", "w") as f:
        json.dump(out, f, separators=(",", ":"))


if __name__ == "__main__":
    main()
