# BTC-2140

[English](README.md) · **Português** · [Español](README.es.md)

Um simulador econômico do Bitcoin, bloco a bloco, em um mundo sem subsídio de bloco, construído seguindo o **"Protocolo de Investigação Autônoma BTC-2140"**.

Quando o subsídio de bloco terminar — por volta do ano 2140 —, os mineradores serão pagos apenas com as taxas de transação. Este projeto faz uma pergunta simples e difícil: *as taxas, sozinhas, conseguem sustentar a segurança do Bitcoin — e em que condições?* Para respondê-la, o simulador percorre a economia um bloco de cada vez, modelando as regras de distribuição das taxas, a demanda, o hardware e o comportamento dos agentes, e depois testa cada modelo contra o critério de convergência definido de antemão pelo protocolo — não contra uma opinião formada depois de ver os resultados.

**Resultado: nenhum modelo testado atende ao critério de convergência do protocolo.** Isso é uma conclusão sobre os modelos testados, sob as premissas que eles usam — não um veredito sobre o Bitcoin em si. Leia o [relatório completo](docs/RELATORIO.md), **incluindo as limitações**, antes de tirar qualquer conclusão.

É um modelo de pesquisa. **Não** é software de consenso nem recomendação financeira.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `src/rules.rs` | Regras inteiras de distribuição de taxas |
| `src/sim.rs` | Consenso, hardware, demanda e agentes |
| `experiments/` | Fases 1 a 4, análise e gerador do relatório |
| `results/` | Dados brutos, histórico genético e log |
| `docs/` | Relatório e figuras |

## Reproduzir

Requer Rust (sem dependências externas) e Python 3 com matplotlib.

```
cargo test --release
cargo build --release
python3 experiments/run_phases.py   # demora cerca de 30 minutos em 2 núcleos
python3 experiments/analyze.py
python3 experiments/report.py
```
