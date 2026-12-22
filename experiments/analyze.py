"""Critérios de convergência, sensibilidade ±50%, ablação da cauda e figuras."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from lab import *

R = json.load(open(RESULTS / "resultados.json"))
FINAL = R["final"]

def convergence():
    """(a) ganho adversarial <= eps; (b) reorg < 0,1%; (c) domina estritamente."""
    out = {}
    for name, f in FINAL.items():
        rows = evaluate(f["params"], SCENARIOS, range(30001, 30021))
        a = mean(r["cartel"] <= 100 * EPS_NASH for r in rows)
        b = mean(r["reorg"] < 0.1 for r in rows)
        both = mean(r["cartel"] <= 100 * EPS_NASH and r["reorg"] < 0.1 for r in rows)
        out[name] = dict(a=a, b=b, a_e_b=both)
    keys = ["seg", "est", "desc", "esc", "ext"]
    def better(x, y):  # x domina y
        vx = [x[k] if k != "ext" else -x[k] for k in keys]
        vy = [y[k] if k != "ext" else -y[k] for k in keys]
        return all(p >= q - 1e-9 for p, q in zip(vx, vy)) and any(p > q + 1e-9 for p, q in zip(vx, vy))
    for name, f in FINAL.items():
        others = [o for o in FINAL if o != name]
        out[name]["dominado_por"] = [o for o in others if better(FINAL[o]["dims"], f["dims"])]
        out[name]["domina"] = [o for o in others if better(f["dims"], FINAL[o]["dims"])]
        out[name]["c"] = len(out[name]["domina"]) == len(others)
        out[name]["converge"] = out[name]["a_e_b"] >= 0.95 and out[name]["c"] and R["phase4"][name]["survived"]
    return out

def sensitivity():
    out = {}
    variations = {"nominal": {}}
    for key, field, base in [("energia", "energy", 1.0), ("elasticidade", "elasticity", 1.0),
                             ("agressividade", "aggr", 1.0), ("demanda", "demand", 5.0)]:
        for label, mult in (("-50%", 0.5), ("+50%", 1.5)):
            variations[f"{key} {label}"] = (field, mult)
    for name in ("M4", "M5", "M6_teto", "M6_cauda"):
        out[name] = {}
        for label, v in variations.items():
            sc = SCENARIOS
            if v:
                field, mult = v
                sc = {k: {**s, field: s.get(field, BASE.get(field, 1.0)) * mult} for k, s in SCENARIOS.items()}
            rows = evaluate(FINAL[name]["params"], sc, range(40001, 40011))
            out[name][label] = dict(aprovacao=pass_rate(rows), U=utility(dimensions(FINAL[name]["params"], rows)))
    return out

def ablation():
    """Varia só a emissão caudal, mantendo o resto de cada desenho."""
    out = {}
    for name in ("M6_cauda", "M6_teto", "M5"):
        out[name] = {}
        for tail in (0.0, 0.4, 0.8, 1.2, 1.6, 2.0):
            p = {**FINAL[name]["params"], "tail": tail}
            rows = evaluate(p, SCENARIOS, range(50001, 50011))
            out[name][str(tail)] = pass_rate(rows)
    return out

def figures():
    names = list(FINAL)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar(names, [100 * FINAL[n]["pass_rate"] for n in names], color="#3b6ea8")
    ax.axhline(95, color="#b33", ls="--", lw=1)
    ax.set_ylabel("% de execuções sem violação")
    ax.set_title("Aprovação nos limiares de eliminação (100 mil blocos)")
    fig.tight_layout(); fig.savefig(ROOT / "docs" / "aprovacao.png", dpi=130); plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    for name, v in R["ablacao"].items():
        ax.plot([float(t) for t in v], [100 * x for x in v.values()], marker="o", label=name)
    ax.set_xlabel("emissão caudal (BTC por bloco)"); ax.set_ylabel("% de aprovação"); ax.legend()
    ax.set_title("Efeito isolado da emissão caudal")
    fig.tight_layout(); fig.savefig(ROOT / "docs" / "cauda.png", dpi=130); plt.close(fig)

R["convergencia"] = convergence()
R["sensibilidade"] = sensitivity()
R["ablacao"] = ablation()
json.dump(R, open(RESULTS / "resultados.json", "w"), indent=1, ensure_ascii=False)
figures()
for k in ("convergencia", "sensibilidade", "ablacao"):
    print(k)
    for n, v in R[k].items():
        print(" ", n, json.dumps(v, ensure_ascii=False))
print("fase4")
for n, v in R["phase4"].items():
    print(" ", n, v)
print("falhas")
for n, f in FINAL.items():
    print(" ", n, f["params"], {k: round(v, 3) for k, v in f["fail_rates"].items()}, {k: round(v, 3) for k, v in f["dims"].items()})
print("fase2 primeiras violações")
for n, m in R["phase2"].items():
    print(" ", n, {s: (round(v["pass"], 2), v["first_violation_round"]) for s, v in m["scenarios"].items() if v["pass"] < 0.95})
