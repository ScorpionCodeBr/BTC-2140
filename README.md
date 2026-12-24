# BTC-2140

**English** · [Português](README.pt-BR.md) · [Español](README.es.md)

## English

A block-by-block economic simulator of Bitcoin in a world with no block subsidy, built following the **"BTC-2140 Autonomous Investigation Protocol"**.

When the block subsidy ends — around the year 2140 — miners will be paid only from transaction fees. This project asks a simple, hard question: *can fees alone sustain Bitcoin's security, and under what conditions?* To answer it, the simulator works through the economy one block at a time, modelling fee distribution rules, demand, hardware, and agent behaviour, and then tests each model against the convergence criterion defined in advance by the protocol — not against an opinion formed after the results are in.

**Result: no model tested meets the protocol's convergence criterion.** That is a finding about the models tested, under the assumptions they use — not a verdict on Bitcoin itself. Read the [full report](docs/RELATORIO.md), **including its limitations**, before drawing any conclusion.

This is a research model. It is **not** consensus software, and it is **not** financial advice.

## Português

Um simulador econômico do Bitcoin, bloco a bloco, em um mundo sem subsídio de bloco, construído seguindo o **"Protocolo de Investigação Autônoma BTC-2140"**.

Quando o subsídio de bloco terminar — por volta do ano 2140 —, os mineradores serão pagos apenas com as taxas de transação. Este projeto faz uma pergunta simples e difícil: *as taxas, sozinhas, conseguem sustentar a segurança do Bitcoin — e em que condições?* Para respondê-la, o simulador percorre a economia um bloco de cada vez, modelando as regras de distribuição das taxas, a demanda, o hardware e o comportamento dos agentes, e depois testa cada modelo contra o critério de convergência definido de antemão pelo protocolo — não contra uma opinião formada depois de ver os resultados.

**Resultado: nenhum modelo testado atende ao critério de convergência do protocolo.** Isso é uma conclusão sobre os modelos testados, sob as premissas que eles usam — não um veredito sobre o Bitcoin em si. Leia o [relatório completo](docs/RELATORIO.md), **incluindo as limitações**, antes de tirar qualquer conclusão.

É um modelo de pesquisa. **Não** é software de consenso nem recomendação financeira.

## Español

Un simulador económico de Bitcoin, bloque a bloque, en un mundo sin subsidio de bloque, construido siguiendo el **«Protocolo de Investigación Autónoma BTC-2140»**.

Cuando termine el subsidio de bloque — alrededor del año 2140 —, los mineros recibirán su pago únicamente de las comisiones por transacción. Este proyecto plantea una pregunta simple y difícil: *¿pueden las comisiones por sí solas sostener la seguridad de Bitcoin, y en qué condiciones?* Para responderla, el simulador recorre la economía un bloque a la vez, modelando las reglas de distribución de las comisiones, la demanda, el hardware y el comportamiento de los agentes, y después somete cada modelo al criterio de convergencia definido de antemano por el protocolo — no a una opinión formada después de ver los resultados.

**Resultado: ningún modelo probado cumple el criterio de convergencia del protocolo.** Es una conclusión sobre los modelos probados, bajo los supuestos que utilizan — no un veredicto sobre Bitcoin en sí. Lea el [informe completo](docs/RELATORIO.md), **incluidas sus limitaciones**, antes de sacar cualquier conclusión.

Es un modelo de investigación. **No** es software de consenso ni una recomendación financiera.

## Structure

| Path | Contents |
|---|---|
| `src/rules.rs` | Integer rules for distributing fees |
| `src/sim.rs` | Consensus, hardware, demand, and agents |
| `experiments/` | Phases 1 to 4, analysis, and the report generator |
| `results/` | Raw data, genetic history, and log |
| `docs/` | Report and figures |

## Reproduce

Requires Rust (no external dependencies) and Python 3 with matplotlib.

```
cargo test --release
cargo build --release
python3 experiments/run_phases.py   # takes about 30 minutes on 2 cores
python3 experiments/analyze.py
python3 experiments/report.py
```
