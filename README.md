# btc2140

Simulador econômico bloco a bloco do Bitcoin sem subsídio de bloco, seguindo o
"Protocolo de Investigação Autônoma BTC-2140".

**Resultado:** nenhum modelo atende ao critério de convergência do protocolo.
Leia o [relatório](docs/RELATORIO.md), incluindo as limitações.

É um modelo de pesquisa. Não é software de consenso nem recomendação financeira.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `src/rules.rs` | regras inteiras de distribuição de taxas |
| `src/sim.rs` | consenso, hardware, demanda e agentes |
| `experiments/` | fases 1 a 4, análise e gerador do relatório |
| `results/` | dados brutos, histórico genético e log |
| `docs/` | relatório e figuras |

## Reproduzir

Requer Rust (sem dependências externas) e Python 3 com matplotlib.

```
cargo test --release
cargo build --release
python3 experiments/run_phases.py   # demora cerca de 30 minutos em 2 núcleos
python3 experiments/analyze.py
python3 experiments/report.py
```
