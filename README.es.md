# BTC-2140

[English](README.md) · [Português](README.pt-BR.md) · **Español**

Un simulador económico de Bitcoin, bloque a bloque, en un mundo sin subsidio de bloque, construido siguiendo el **«Protocolo de Investigación Autónoma BTC-2140»**.

Cuando termine el subsidio de bloque — alrededor del año 2140 —, los mineros recibirán su pago únicamente de las comisiones por transacción. Este proyecto plantea una pregunta simple y difícil: *¿pueden las comisiones por sí solas sostener la seguridad de Bitcoin, y en qué condiciones?* Para responderla, el simulador recorre la economía un bloque a la vez, modelando las reglas de distribución de las comisiones, la demanda, el hardware y el comportamiento de los agentes, y después somete cada modelo al criterio de convergencia definido de antemano por el protocolo — no a una opinión formada después de ver los resultados.

**Resultado: ningún modelo probado cumple el criterio de convergencia del protocolo.** Es una conclusión sobre los modelos probados, bajo los supuestos que utilizan — no un veredicto sobre Bitcoin en sí. Lea el [informe completo](docs/RELATORIO.md), **incluidas sus limitaciones**, antes de sacar cualquier conclusión.

Es un modelo de investigación. **No** es software de consenso ni una recomendación financiera.

## Estructura

| Ruta | Contenido |
|---|---|
| `src/rules.rs` | Reglas enteras de distribución de comisiones |
| `src/sim.rs` | Consenso, hardware, demanda y agentes |
| `experiments/` | Fases 1 a 4, análisis y generador del informe |
| `results/` | Datos brutos, historial genético y registro |
| `docs/` | Informe y figuras |

## Reproducir

Requiere Rust (sin dependencias externas) y Python 3 con matplotlib.

```
cargo test --release
cargo build --release
python3 experiments/run_phases.py   # tarda unos 30 minutos en 2 núcleos
python3 experiments/analyze.py
python3 experiments/report.py
```
