"""Gera docs/RELATORIO.md a partir de results/resultados.json."""
import json
from lab import *

R = json.load(open(RESULTS / "resultados.json"))
F, C, P4 = R["final"], R["convergencia"], R["phase4"]
pc = lambda x, d=0: f"{100*x:.{d}f}%".replace(".", ",")
nm = lambda x, d=2: f"{x:.{d}f}".replace(".", ",")

def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(map(str, r)) + " |" for r in rows])

agg, chk = R["phase1"]["aggregates"], R["phase1"]["checks"]
p1 = table(["Paradoxo", "Evidência medida", "Resultado"], [
    ["1. Murada termodinâmica", f"No corte abrupto restam {pc(chk['P1 energia e custo de ataque caem juntos']['energia_restante'])} da energia e {pc(chk['P1 energia e custo de ataque caem juntos']['custo_ataque_restante'],1)} do custo de ataque", "reproduzido"],
    ["2. Hardware ocioso", f"Ocioso/ativo de {nm(agg['abrupto']['idle_ratio'],1)} no corte abrupto e {nm(agg['gradual']['idle_ratio'],1)} na transição gradual", "reproduzido"],
    ["3. Rede isolada", f"Receita de {nm(agg['isolada']['revenue'],3)} BTC por bloco contra {nm(agg['abrupto']['revenue'],3)}", "por construção, não é evidência"],
    ["4. Taxas altas", f"Custo de ataque de {nm(agg['abrupto']['attack_cost'])} BTC sobe a {nm(agg['demanda_40x']['attack_cost'],1)} BTC só com taxas por vB 40x as atuais", "metade reproduzida (a perda de usuários não foi medida)"],
    ["5. Fee-sniping", f"Reorganizações de {nm(agg['abrupto']['reorg'],1)}% sem pico e {nm(agg['abrupto_picos']['reorg'],1)}% com pico", "reproduzido"],
])

models = table(["Modelo", "N", "β", "Taxa base", "Queima", "Wmax/alvo", "Cauda (BTC/bloco)", "Dificuldade"], [
    [k, f["params"]["n"], nm(f["params"]["beta"]), "sim" if f["params"]["basefee"] else "não",
     "sim" if f["params"]["burn"] else "não",
     nm(f["params"]["elast"]) if f["params"]["basefee"] else "1,00 (fixo)",
     nm(f["params"]["tail"], 1), "por bloco" if f["params"]["asert"] else "2.016 blocos"]
    for k, f in F.items()])

elim_rows = []
names = {"reorg": "reorg > 0,5%", "idle": "ocioso/ativo > 1", "empty": "vazios > 5%",
         "leak": "vazamento > 30%", "cartel": "ganho adversarial > 2%", "colapso": "colapso"}
for k, f in F.items():
    fails = ", ".join(f"{names[m]} ({pc(v)})" for m, v in f["fail_rates"].items() if v > 0) or "nenhuma"
    if k in R["phase2"]:
        rounds = [r for s in R["phase2"][k]["scenarios"].values() for r in s["first_violation_round"].values()]
        first = min(rounds) if rounds else "nunca"
    else:
        first = "evoluído (51-200)"
    verdict = "aprovado" if f["pass_rate"] >= 0.95 else ("condicionado" if f["pass_rate"] >= 0.5 else "inviável")
    elim_rows.append([k, first, fails, pc(f["pass_rate"]), verdict])
elim = table(["Modelo", "1ª violação (rodada)", "Violações (% das execuções)", "Aprovação", "Classe"], elim_rows)

conv = table(["Modelo", "(a) ganho ≤ 0,5%", "(b) reorg < 0,1%", "(a) e (b)", "(c) domina todos", "Red team", "Converge?"], [
    [k, pc(c["a"]), pc(c["b"]), pc(c["a_e_b"], 1), "sim" if c["c"] else "não",
     "resistiu 50 rodadas" if P4[k]["survived"] else f"quebrado (até +{nm(P4[k]['best_gain_pct'],1)}%)",
     "sim" if c["converge"] else "**não**"] for k, c in C.items()])

pareto = table(["Modelo", "Seg ↑", "Est ↑", "Desc ↑", "Esc ↑", "Ext ↓", "U", "Dominado por"], [
    [k, *[nm(F[k]["dims"][d]) for d in ("seg", "est", "desc", "esc", "ext")], nm(F[k]["U"], 3),
     ", ".join(C[k]["dominado_por"]) or "ninguém"] for k in F])

S = R["sensibilidade"]
sens = table(["Variação", *S], [[v, *[pc(S[m][v]["aprovacao"]) for m in S]] for v in S["M4"]])
A = R["ablacao"]
abl = table(["Cauda (BTC/bloco)", *A], [[t.replace(".", ","), *[pc(A[m][t]) for m in A]] for t in A["M5"]])

n_conv = sum(c["converge"] for c in C.values())
assert n_conv == 0, "o texto abaixo supõe que nenhum modelo convergiu; revise-o"

text = f"""# Protocolo BTC-2140: relatório final

## Conclusão

**Nenhum modelo satisfaz o critério de prova cabal, portanto nenhum M\\* é declarado vencedor.**

- **Com o teto de 21 milhões**, o melhor é o `M6_teto`: aprovado em {pc(F['M6_teto']['pass_rate'])} das execuções. Falha no corte abrupto e com taxas no nível atual (hardware ocioso), e quando o canal privado alcança todo o hash.
- **Sem o teto**, o `M6_cauda` passa em {pc(F['M6_cauda']['pass_rate'])} dos limiares de eliminação. Na prática ele é o Bitcoin atual com ajuste de dificuldade por bloco e emissão perpétua: como β = 1, não há suavização e a janela N não tem efeito. A vantagem vem do orçamento extra: usa a emissão máxima permitida na busca (2 BTC por bloco, cerca de 0,5% ao ano). Ainda assim não converge, porque não domina os modelos com teto no eixo de escassez.
- **Nenhuma regra de distribuição de taxas cria orçamento de segurança.** Suavização e taxa base mudam os incentivos; o tamanho do orçamento vem da demanda ou da emissão.
- **M1 (Bitcoin sem mudanças) é o que mais falha**: reorganizações em quase todas as condições testadas.

Estas são conclusões sobre o simulador. Elas não provam como a rede real vai se comportar (ver Limitações).

![Aprovação](aprovacao.png)

## Modelos avaliados

{models}

`M6_teto` e `M6_cauda` saíram de um algoritmo genético (150 gerações, 16 indivíduos).

## Fase 1: os paradoxos

{p1}

## Entregável 1: árvore de eliminação

{elim}

Fase 2: rodadas 11 a 50, 20 cenários, 20 mil blocos. Percentuais finais: sementes inéditas, 100 mil blocos, 20 sementes por cenário.

## Critérios de convergência

{conv}

O red team testou só o cenário base. Por isso um modelo pode resistir a ele e ainda falhar em (a) nos cenários de estresse.

## Entregável 2: fronteira de Pareto

{pareto}

Eixos de 0 a 1. U usa pesos 0,30 / 0,25 / 0,15 / 0,15 / 0,15.

**Trade-off medido** (não é uma demonstração matemática): zerar a emissão preserva a escassez, mas deixa a segurança dependente da demanda. No cenário com taxas no nível atual, todos os modelos com teto violam o limite de hardware ocioso.

Como o eixo de escassez é binário, o critério (c) só poderia ser cumprido por um modelo com teto que também igualasse ou superasse todos os outros em todos os demais eixos, inclusive segurança.

### Quanto é mecanismo e quanto é emissão

{abl}

![Cauda](cauda.png)

O desenho do `M6_cauda` sem cauda não passa em nada: ele paga a taxa direto ao minerador (β = 1) e depende da emissão para conter o fee-sniping.

## Entregável 3: especificação dos candidatos

Não há M\\*. Abaixo, os dois melhores candidatos, para quem quiser continuar a pesquisa. Não estão prontos para virar BIP.

| Regra | M6_teto | M6_cauda |
|---|---|---|
| Janela N | {F['M6_teto']['params']['n']} | sem efeito (β = 1) |
| β (pontos-base) | {round(F['M6_teto']['params']['beta']*10000)} | {round(F['M6_cauda']['params']['beta']*10000)} |
| Taxa base | não | não |
| δ | sem efeito | sem efeito |
| Tamanho do bloco | 1.000.000 vB | 1.000.000 vB |
| Emissão por bloco | 0 | 200.000.000 sat |

Equações inteiras (implementadas e testadas em `src/rules.rs`), para o bloco t com taxas F_t em satoshis:

```
agora_t   = floor(F_t * beta_bps / 10000)
deposito  = F_t - agora_t
saque_t   = floor((P_(t-1) + deposito) / N)
P_t       = P_(t-1) + deposito - saque_t
receita_t = agora_t + saque_t + cauda
```

Taxa base (usada em M3, M4 e M5; os candidatos M6 não a usam):

```
B_(t+1) = max(500, B_t + B_t * (usado_t - alvo) / (alvo * delta))   # milisat/vB, divisão truncada
```

Dificuldade: ajuste exponencial por bloco, no estilo ASERT, com constante de tempo de 288 blocos. **O simulador usa ponto flutuante aqui**; uma versão inteira (como a aserti3-2d) ainda precisa ser escrita.

## Entregável 4: reprodutibilidade e sensibilidade

```
cargo test --release
cargo build --release
python3 experiments/run_phases.py
python3 experiments/analyze.py
python3 experiments/report.py
```

Sementes fixas no código. Aprovação com cada fator variado em ±50%:

{sens}

Em aprovação, a vantagem do `M6_cauda` se mantém em todas. Já em U ela não é robusta: com energia a -50%, o `M6_teto` passa à frente ({nm(S['M6_teto']['energia -50%']['U'])} contra {nm(S['M6_cauda']['energia -50%']['U'])}). O `M5` é frágil a mais demanda (quase sempre por reorganizações) e o `M4` e o `M6_teto`, a atacantes mais agressivos.

## Limitações

Em ordem de peso sobre as conclusões:

1. **A cauda não custa nada no modelo.** A diluição não afeta o preço do ativo. Isso favorece `M5` e `M6_cauda`.
2. **Parâmetros supostos, não estimados:** demanda, adesão ao canal privado, custo de órfão, custo elétrico e aluguel de ASIC ocioso. A base usa taxas por vB 5x as atuais.
3. **Fee-sniping simplificado:** disputa de dois blocos com metade dos mineradores seguindo a isca. Não há selfish mining, reorganizações longas nem gasto duplo; o ataque de 51% é apenas orçado.
4. **Ganho adversarial** soma fee-sniping e manipulação de bloco; o protocolo pedia só o cartel de taxa base.
5. **Red team** por entropia cruzada, não aprendizado por reforço profundo; até 150 rodadas, só no cenário base.
6. **Hardware externo não modelado:** só conta o ocioso da própria rede. ASICs SHA-256 de outras redes piorariam o quadro. Algoritmo próprio e checkpoints não foram simulados.
7. **Mempool agregada** em 32 faixas de taxa, sem transações individuais.
8. **Blocos vazios** quase não detectam free-riding parcial (blocos com poucas transações).
9. O cenário `harvest_30` roda sem sucateamento de hardware, como o corte abrupto.

## Próximos passos

Calibrar a demanda com dados reais da mempool; fazer o preço reagir à emissão; resolver o fee-sniping como processo de decisão de Markov.
"""
(ROOT / "docs" / "RELATORIO.md").write_text(text)
