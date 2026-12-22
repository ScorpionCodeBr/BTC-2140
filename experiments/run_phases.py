"""Fases 1 a 4 do protocolo BTC-2140. Uso: python3 experiments/run_phases.py"""
import csv, json, random, time
from lab import *

LOG = []
def log(msg):
    print(msg, flush=True)
    LOG.append(msg)

def write_csv(name, rows):
    with open(RESULTS / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

# ---------------------------------------------------------------- Fase 1
def phase1():
    log("FASE 1: rodadas 1-10, baseline M1")
    seeds = range(1, 11)
    m1 = MODELS["M1"]
    common = dict(blocks=20000, demand=0.5, snipe=1, q_cartel=0.25)
    cases = {
        "pre_corte": dict(tail=3.125),
        "abrupto": dict(),
        "gradual": dict(gradual=1),
        "abrupto_picos": dict(spike=50, demand=5),
        "isolada": dict(demand=0.05),
        "demanda_10x": dict(demand=5),
        "demanda_20x": dict(demand=10),
        "demanda_40x": dict(demand=20),
    }
    cfgs, keys = [], []
    for name, extra in cases.items():
        for s in seeds:
            cfgs.append({**m1, **common, **extra, "seed": s})
            keys.append(name)
    res = simulate(cfgs)
    agg = {}
    for name in cases:
        rs = [r for k, r in zip(keys, res) if k == name]
        agg[name] = {m: mean(r[m] for r in rs) for m in rs[0]}
    ref, ab = agg["pre_corte"], agg["abrupto"]
    checks = {
        "P1 energia e custo de ataque caem juntos": dict(
            energia_restante=ab["energy"] / ref["energy"],
            custo_ataque_restante=ab["attack_cost"] / ref["attack_cost"],
            ok=ab["energy"] < 0.5 * ref["energy"] and ab["attack_cost"] < 0.5 * ref["attack_cost"]),
        "P2 hardware ocioso supera o ativo": dict(
            ocioso_ativo_abrupto=ab["idle_ratio"], ocioso_ativo_gradual=agg["gradual"]["idle_ratio"],
            ok=ab["idle_ratio"] > 1),
        "P3 rede isolada gera poucas taxas (por construção)": dict(
            receita_isolada_btc=agg["isolada"]["revenue"], receita_abrupto_btc=ab["revenue"],
            ok=agg["isolada"]["revenue"] < 0.25 * ab["revenue"]),
        "P4 segurança só volta com taxas muito altas": dict(
            custo_ataque_btc={k: agg[k]["attack_cost"] for k in ("abrupto", "demanda_10x", "demanda_20x", "demanda_40x")},
            referencia_btc=ref["attack_cost"],
            ok=agg["demanda_40x"]["attack_cost"] > 5 * ab["attack_cost"]),
        "P5 picos de taxa disparam reorganizações": dict(
            reorg_pct_sem_pico=ab["reorg"], reorg_pct_com_pico=agg["abrupto_picos"]["reorg"],
            ok=agg["abrupto_picos"]["reorg"] > max(0.5, ab["reorg"])),
    }
    for k, v in checks.items():
        log(f"  {'OK   ' if v['ok'] else 'FALHA'} {k}: {v}")
    return dict(aggregates=agg, checks=checks)

# ---------------------------------------------------------------- Fase 2
def phase2():
    log("FASE 2: rodadas 11-50, M1-M5, 20 cenários")
    out, allrows = {}, []
    for name, model in MODELS.items():
        rows = evaluate(model, SCENARIOS, range(11, 51))
        d = dimensions(model, rows)
        by_sc = {}
        for sc in SCENARIOS:
            rs = [r for r in rows if r["scenario"] == sc]
            by_sc[sc] = {m: mean(r[m] for r in rs) for m in
                         ["reorg", "idle", "empty", "leak", "cartel", "attack_cost", "confirmed", "hash_mean", "energy", "revenue"]}
            by_sc[sc]["pass"] = pass_rate(rs)
            first = {}
            for r in sorted(rs, key=lambda r: r["seed"]):
                for v in r["violations"]:
                    first.setdefault(v, r["seed"])
            by_sc[sc]["first_violation_round"] = first
        out[name] = dict(dims=d, U=utility(d), pass_rate=pass_rate(rows), scenarios=by_sc)
        allrows += [dict(model=name, **{**r, "violations": "|".join(r["violations"])}) for r in rows]
        log(f"  {name}: aprovação {100*pass_rate(rows):.1f}%  U={utility(d):.3f}  "
            + " ".join(f"{k}={v:.2f}" for k, v in d.items()))
    write_csv("fase2_execucoes.csv", allrows)
    return out

# ---------------------------------------------------------------- Fase 3
SPACE = dict(n=(12, 4032), beta=(0, 1), delta=(4, 64), elast=(1.2, 3.0),
             basefee=(0, 1), burn=(0, 1), tail=(0, 2.0))

def random_genome(rng, capped):
    g = {k: rng.uniform(*v) for k, v in SPACE.items()}
    return fix(g, capped)

def fix(g, capped):
    g = {k: min(max(v, SPACE[k][0]), SPACE[k][1]) for k, v in g.items() if k in SPACE}
    g["n"] = round(g["n"]); g["delta"] = round(g["delta"])
    g["beta"] = round(g["beta"], 4); g["elast"] = round(g["elast"], 3); g["tail"] = round(g["tail"], 3)
    g["basefee"] = int(g["basefee"] > 0.5)
    g["burn"] = int(g["burn"] > 0.5 and g["basefee"])
    if capped:
        g["tail"] = 0
    g["asert"] = 1
    return g

def fitness(g, seed):
    rows = evaluate(g, SCENARIOS, [seed], extra=dict(blocks=10000))
    d = dimensions(g, rows)
    return pass_rate(rows) + utility(d)

def evolve(capped, generations, pop_size=16):
    rng = random.Random(2140 + capped)
    defaults = {"delta": 8, "basefee": 0, "burn": 0}
    pop = [fix({**defaults, **m}, capped) for m in MODELS.values()]
    pop += [random_genome(rng, capped) for _ in range(pop_size - len(pop))]
    history = []
    for gen in range(generations):
        seed = 1000 + gen
        scored = sorted(((fitness(g, seed), i, g) for i, g in enumerate(pop)), reverse=True)
        history.append(dict(round=51 + gen, best=scored[0][0], **scored[0][2]))
        elite = [g for _, _, g in scored[:4]]
        children = []
        while len(children) < pop_size - len(elite):
            a, b = rng.sample([g for _, _, g in scored[:8]], 2)
            child = {k: (a[k] if rng.random() < 0.5 else b[k]) for k in SPACE}
            for k, (lo, hi) in SPACE.items():
                if rng.random() < 0.25:
                    child[k] += rng.gauss(0, (hi - lo) * 0.15)
            children.append(fix(child, capped))
        pop = elite + children
    # escolha final com sementes nunca usadas na evolução
    finalists = pop[:4]
    best = max(finalists, key=lambda g: mean(fitness(g, s) for s in range(9001, 9011)))
    return best, history

def phase3():
    log("FASE 3: rodadas 51-200, algoritmo genético (com e sem teto de 21 M)")
    out = {}
    for label, capped in (("M6_teto", True), ("M6_cauda", False)):
        t = time.time()
        best, hist = evolve(capped, 150)
        write_csv(f"fase3_{label}.csv", hist)
        out[label] = best
        log(f"  {label}: {best}  ({time.time()-t:.0f}s)")
    return out

# ---------------------------------------------------------------- Fase 4
RED = dict(q_cartel=(0.05, 0.45), cartel=(0, 2), intensity=(0.1, 2.0), bribe=(0, 1),
           margin=(0.3, 3.0), snipe=(0, 1))

def attack_config(vec):
    c = {k: min(max(v, RED[k][0]), RED[k][1]) for k, v in zip(RED, vec)}
    c["cartel"] = int(round(c["cartel"])); c["snipe"] = int(c["snipe"] > 0.5)
    return {k: round(v, 4) if isinstance(v, float) else v for k, v in c.items()}

def gains(model, attacks, seeds):
    sc = {str(i): a for i, a in enumerate(attacks)}
    rows = evaluate(model, sc, seeds, extra=dict(blocks=10000))
    return [mean(r["cartel"] for r in rows if r["scenario"] == str(i)) / 100 for i in range(len(attacks))]

def red_team(model, label, max_rounds=150, pop=24):
    """Método de entropia cruzada (busca de política, não é deep RL)."""
    rng = random.Random(77)
    lo = [v[0] for v in RED.values()]; hi = [v[1] for v in RED.values()]
    mu = [(a + b) / 2 for a, b in zip(lo, hi)]; sd = [(b - a) / 2 for a, b in zip(lo, hi)]
    streak, rnd, breaks, best_gain, best_attack = 0, 200, [], -1e9, None
    while streak < 50 and rnd - 200 < max_rounds:
        rnd += 1
        vecs = [[rng.gauss(m, s) for m, s in zip(mu, sd)] for _ in range(pop)]
        atks = [attack_config(v) for v in vecs]
        g = gains(model, atks, [3000 + rnd])
        order = sorted(range(pop), key=lambda i: -g[i])
        elite = [vecs[i] for i in order[:6]]
        mu = [mean(e[j] for e in elite) for j in range(len(mu))]
        sd = [max((mean((e[j] - mu[j]) ** 2 for e in elite)) ** 0.5, 0.05 * (hi[j] - lo[j])) for j in range(len(mu))]
        # confirmação fora da amostra antes de aceitar uma quebra
        cand = atks[order[0]]
        confirmed = gains(model, [cand], range(5001, 5021))[0]
        if confirmed > best_gain:
            best_gain, best_attack = confirmed, cand
        if confirmed > EPS_NASH:
            breaks.append(dict(round=rnd, gain=confirmed, attack=cand))
            streak = 0
        else:
            streak += 1
    res = dict(rounds=rnd - 200, survived=streak >= 50, breaks=len(breaks),
               best_gain_pct=100 * best_gain, best_attack=best_attack)
    log(f"  {label}: {res}")
    return res

def phase4(models):
    log("FASE 4: rodadas 201+, red team")
    return {name: red_team(m, name) for name, m in models.items()}

if __name__ == "__main__":
    RESULTS.mkdir(exist_ok=True)
    p1 = phase1()
    if not all(v["ok"] for v in p1["checks"].values()):
        log("Atenção: nem todos os paradoxos se reproduziram; ver fase1.")
    p2 = phase2()
    p3 = phase3()
    candidates = {**MODELS, **p3}
    log("Avaliação final com sementes inéditas, 100.000 blocos")
    final = {}
    for name, m in candidates.items():
        rows = evaluate(m, SCENARIOS, range(20001, 20021), extra=dict(blocks=100000))
        d = dimensions(m, rows)
        fails = {k: sum(k in r["violations"] for r in rows) / len(rows) for k in METRICS + ["colapso"]}
        final[name] = dict(params=m, dims=d, U=utility(d), pass_rate=pass_rate(rows), fail_rates=fails)
        log(f"  {name}: aprovação {100*pass_rate(rows):.1f}%  U={utility(d):.3f}")
    out = dict(phase1=p1, phase2=p2, phase3=p3, final=final)
    out["phase4"] = phase4(candidates)
    json.dump(out, open(RESULTS / "resultados.json", "w"), indent=1, ensure_ascii=False)
    (RESULTS / "log.txt").write_text("\n".join(LOG) + "\n")
