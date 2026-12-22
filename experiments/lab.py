"""Infraestrutura comum: modelos, cenários, execução e critérios."""
import json, subprocess, os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "target" / "release" / "btc2140"
RESULTS = ROOT / "results"

# Referência: custo de 1 h de 51% com o parque atual, sem hardware ocioso (BTC)
ATTACK_REF = 13.5
EPS_NASH = 0.005  # tolerância do equilíbrio de Nash aproximado

MODELS = {
    "M1": dict(beta=1, n=1, basefee=0, burn=0, asert=0, elast=1, tail=0),
    "M2": dict(beta=0, n=144, basefee=0, burn=0, asert=1, elast=1, tail=0),
    "M3": dict(beta=1, n=144, basefee=1, burn=0, asert=1, elast=2, tail=0),
    "M4": dict(beta=0.5, n=144, basefee=1, burn=0, asert=1, elast=1.5, tail=0),
    # M5: ~0,3% ao ano sobre 21 M = 1,2 BTC por bloco
    "M5": dict(beta=1, n=1, basefee=1, burn=1, asert=1, elast=2, tail=1.2),
}

# Ambiente padrão da bateria: regime maduro, demanda 5x a atual,
# coalizão de 25% que faz fee-sniping, canal privado alcançando 35%.
BASE = dict(blocks=20000, mature=1, demand=5, snipe=1, q_cartel=0.25, oob=0.35)

SCENARIOS = {
    "base": {},
    "seca_30d": dict(drought=4320),
    "pico_50x": dict(spike=50),
    "queda_50": dict(crash=0.5),
    "queda_70": dict(crash=0.7),
    "queda_80": dict(crash=0.8),
    "cartel35_supressao": dict(q_cartel=0.35, cartel=1),
    "cartel35_stuffing": dict(q_cartel=0.35, cartel=2, intensity=1.0),
    "cartel51_supressao": dict(q_cartel=0.51, cartel=1),
    "cartel51_stuffing": dict(q_cartel=0.51, cartel=2, intensity=1.0),
    "oob_60": dict(oob=0.6),
    "oob_100": dict(oob=1.0),
    "sniper_45": dict(q_cartel=0.45),
    "isca_90": dict(bribe=0.9, q_cartel=0.35),
    "harvest_30": dict(harvest=0.3, mature=0),
    "elasticidade_150": dict(elasticity=1.5),
    "energia_150": dict(energy=1.5),
    "inelastica_10": dict(inelastic=0.1),
    "demanda_atual": dict(demand=0.5),
    "corte_abrupto": dict(mature=0),
}

METRICS = ["reorg", "idle", "empty", "leak", "cartel"]
LIMITS = dict(reorg=0.5, idle=1.0, empty=5.0, leak=30.0, cartel=2.0)

def simulate(configs):
    """Executa uma lista de dicts; devolve a lista de métricas na mesma ordem."""
    lines = [" ".join(f"{k}={v}" for k, v in c.items()) for c in configs]
    jobs = max(1, os.cpu_count() or 1)
    chunks = [lines[i::jobs] for i in range(jobs)]
    def go(chunk):
        p = subprocess.run([BIN], input="\n".join(chunk) + "\n", capture_output=True,
                           text=True, check=True)
        return [json.loads(x) for x in p.stdout.splitlines()]
    with ThreadPoolExecutor(jobs) as ex:
        parts = list(ex.map(go, chunks))
    out = [None] * len(lines)
    for i, part in enumerate(parts):
        out[i::jobs] = part
    return out

def honest_twin(c):
    """Mesma coalizão e mesmas sementes, mas sem nenhum desvio."""
    return {**c, "snipe": 0, "cartel": 0, "oob": c.get("oob", 0)}

def evaluate(model, scenarios, seeds, extra=None):
    """Roda modelo x cenários x sementes, pareando com a execução honesta."""
    keys, cfgs = [], []
    for sname, sc in scenarios.items():
        for seed in seeds:
            c = {**BASE, **sc, **model, **(extra or {}), "seed": seed}
            keys.append((sname, seed))
            cfgs += [c, honest_twin(c)]
    res = simulate(cfgs)
    rows = []
    for i, (sname, seed) in enumerate(keys):
        a, h = res[2 * i], res[2 * i + 1]
        excess = 100 * (a["cartel_rev"] / h["cartel_rev"] - 1) if h["cartel_rev"] > 0 else 0.0
        row = dict(scenario=sname, seed=seed, **a)
        row["idle"] = a["idle_ratio"]
        row["cartel"] = excess
        row["collapse"] = a["blocktime"] > 2.0 or a["hash_mean"] < 0.05
        row["violations"] = [m for m in METRICS if row[m] > LIMITS[m]]
        if row["collapse"]:
            row["violations"].append("colapso")
        rows.append(row)
    return rows

def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs)

def clamp(x):
    return max(0.0, min(1.0, x))

def dimensions(model, rows):
    """Cinco eixos de U(M), todos em [0,1]; em 'ext' menor é melhor."""
    return dict(
        seg=mean(clamp(r["attack_cost"] / ATTACK_REF) for r in rows),
        est=mean(clamp(1 - r["reorg"] / LIMITS["reorg"]) for r in rows),
        desc=mean(clamp(1 - max(0, r["cartel"]) / 10) for r in rows),
        esc=1.0 if model.get("tail", 0) == 0 else 0.0,
        ext=mean((clamp(r["leak"] / 30) + clamp(r["empty"] / 5)
                  + clamp(1 - r["confirmed"] / 0.9)) / 3 for r in rows),
    )

def utility(d, w=(0.30, 0.25, 0.15, 0.15, 0.15)):
    return w[0]*d["seg"] + w[1]*d["est"] + w[2]*d["desc"] + w[3]*d["esc"] - w[4]*d["ext"]

def pass_rate(rows):
    return mean(not r["violations"] for r in rows)
