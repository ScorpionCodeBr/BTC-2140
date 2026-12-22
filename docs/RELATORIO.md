# Protocolo BTC-2140: relatório final

## Conclusão

**Nenhum modelo satisfaz o critério de prova cabal, portanto nenhum M\* é declarado vencedor.**

- **Com o teto de 21 milhões**, o melhor é o `M6_teto`: aprovado em 80% das execuções. Falha no corte abrupto e com taxas no nível atual (hardware ocioso), e quando o canal privado alcança todo o hash.
- **Sem o teto**, o `M6_cauda` passa em 100% dos limiares de eliminação. Na prática ele é o Bitcoin atual com ajuste de dificuldade por bloco e emissão perpétua: como β = 1, não há suavização e a janela N não tem efeito. A vantagem vem do orçamento extra: usa a emissão máxima permitida na busca (2 BTC por bloco, cerca de 0,5% ao ano). Ainda assim não converge, porque não domina os modelos com teto no eixo de escassez.
- **Nenhuma regra de distribuição de taxas cria orçamento de segurança.** Suavização e taxa base mudam os incentivos; o tamanho do orçamento vem da demanda ou da emissão.
- **M1 (Bitcoin sem mudanças) é o que mais falha**: reorganizações em quase todas as condições testadas.

Estas são conclusões sobre o simulador. Elas não provam como a rede real vai se comportar (ver Limitações).

![Aprovação](aprovacao.png)

## Modelos avaliados

| Modelo | N | β | Taxa base | Queima | Wmax/alvo | Cauda (BTC/bloco) | Dificuldade |
|---|---|---|---|---|---|---|---|
| M1 | 1 | 1,00 | não | não | 1,00 (fixo) | 0,0 | 2.016 blocos |
| M2 | 144 | 0,00 | não | não | 1,00 (fixo) | 0,0 | por bloco |
| M3 | 144 | 1,00 | sim | não | 2,00 | 0,0 | por bloco |
| M4 | 144 | 0,50 | sim | não | 1,50 | 0,0 | por bloco |
| M5 | 1 | 1,00 | sim | sim | 2,00 | 1,2 | por bloco |
| M6_teto | 99 | 0,50 | não | não | 1,00 (fixo) | 0,0 | por bloco |
| M6_cauda | 394 | 1,00 | não | não | 1,00 (fixo) | 2,0 | por bloco |

`M6_teto` e `M6_cauda` saíram de um algoritmo genético (150 gerações, 16 indivíduos).

## Fase 1: os paradoxos

| Paradoxo | Evidência medida | Resultado |
|---|---|---|
| 1. Murada termodinâmica | No corte abrupto restam 19% da energia e 3,5% do custo de ataque | reproduzido |
| 2. Hardware ocioso | Ocioso/ativo de 11,5 no corte abrupto e 1,8 na transição gradual | reproduzido |
| 3. Rede isolada | Receita de 0,021 BTC por bloco contra 0,152 | por construção, não é evidência |
| 4. Taxas altas | Custo de ataque de 0,47 BTC sobe a 13,9 BTC só com taxas por vB 40x as atuais | metade reproduzida (a perda de usuários não foi medida) |
| 5. Fee-sniping | Reorganizações de 4,0% sem pico e 5,5% com pico | reproduzido |

## Entregável 1: árvore de eliminação

| Modelo | 1ª violação (rodada) | Violações (% das execuções) | Aprovação | Classe |
|---|---|---|---|---|
| M1 | 11 | reorg > 0,5% (100%), ocioso/ativo > 1 (15%), ganho adversarial > 2% (90%), colapso (6%) | 0% | inviável |
| M2 | 11 | reorg > 0,5% (10%), ocioso/ativo > 1 (15%), vazios > 5% (5%), vazamento > 30% (100%), ganho adversarial > 2% (5%) | 0% | inviável |
| M3 | 11 | reorg > 0,5% (95%), ocioso/ativo > 1 (15%), ganho adversarial > 2% (80%) | 5% | inviável |
| M4 | 11 | reorg > 0,5% (25%), ocioso/ativo > 1 (15%), vazios > 5% (5%), vazamento > 30% (5%), ganho adversarial > 2% (5%) | 60% | condicionado |
| M5 | 11 | reorg > 0,5% (10%) | 90% | condicionado |
| M6_teto | evoluído (51-200) | reorg > 0,5% (5%), ocioso/ativo > 1 (15%), vazios > 5% (5%), vazamento > 30% (5%) | 80% | condicionado |
| M6_cauda | evoluído (51-200) | nenhuma | 100% | aprovado |

Fase 2: rodadas 11 a 50, 20 cenários, 20 mil blocos. Percentuais finais: sementes inéditas, 100 mil blocos, 20 sementes por cenário.

## Critérios de convergência

| Modelo | (a) ganho ≤ 0,5% | (b) reorg < 0,1% | (a) e (b) | (c) domina todos | Red team | Converge? |
|---|---|---|---|---|---|---|
| M1 | 10% | 0% | 0,0% | não | quebrado (até +8,3%) | **não** |
| M2 | 90% | 77% | 77,2% | não | resistiu 50 rodadas | **não** |
| M3 | 20% | 4% | 4,5% | não | quebrado (até +28,3%) | **não** |
| M4 | 89% | 53% | 51,5% | não | resistiu 50 rodadas | **não** |
| M5 | 95% | 80% | 80,0% | não | resistiu 50 rodadas | **não** |
| M6_teto | 99% | 85% | 85,0% | não | resistiu 50 rodadas | **não** |
| M6_cauda | 98% | 100% | 98,5% | não | resistiu 50 rodadas | **não** |

O red team testou só o cenário base. Por isso um modelo pode resistir a ele e ainda falhar em (a) nos cenários de estresse.

## Entregável 2: fronteira de Pareto

| Modelo | Seg ↑ | Est ↑ | Desc ↑ | Esc ↑ | Ext ↓ | U | Dominado por |
|---|---|---|---|---|---|---|---|
| M1 | 0,34 | 0,00 | 0,36 | 1,00 | 0,01 | 0,306 | ninguém |
| M2 | 0,34 | 0,85 | 0,94 | 1,00 | 0,37 | 0,552 | ninguém |
| M3 | 0,38 | 0,05 | 0,20 | 1,00 | 0,04 | 0,301 | ninguém |
| M4 | 0,35 | 0,63 | 0,98 | 1,00 | 0,24 | 0,523 | ninguém |
| M5 | 0,69 | 0,87 | 1,00 | 0,00 | 0,04 | 0,569 | M6_cauda |
| M6_teto | 0,34 | 0,92 | 1,00 | 1,00 | 0,24 | 0,596 | ninguém |
| M6_cauda | 0,90 | 1,00 | 1,00 | 0,00 | 0,01 | 0,668 | ninguém |

Eixos de 0 a 1. U usa pesos 0,30 / 0,25 / 0,15 / 0,15 / 0,15.

**Trade-off medido** (não é uma demonstração matemática): zerar a emissão preserva a escassez, mas deixa a segurança dependente da demanda. No cenário com taxas no nível atual, todos os modelos com teto violam o limite de hardware ocioso.

Como o eixo de escassez é binário, o critério (c) só poderia ser cumprido por um modelo com teto que também igualasse ou superasse todos os outros em todos os demais eixos, inclusive segurança.

### Quanto é mecanismo e quanto é emissão

| Cauda (BTC/bloco) | M6_cauda | M6_teto | M5 |
|---|---|---|---|
| 0,0 | 0% | 80% | 0% |
| 0,4 | 70% | 90% | 10% |
| 0,8 | 100% | 90% | 20% |
| 1,2 | 100% | 90% | 85% |
| 1,6 | 100% | 90% | 96% |
| 2,0 | 100% | 90% | 96% |

![Cauda](cauda.png)

O desenho do `M6_cauda` sem cauda não passa em nada: ele paga a taxa direto ao minerador (β = 1) e depende da emissão para conter o fee-sniping.

## Entregável 3: especificação dos candidatos

Não há M\*. Abaixo, os dois melhores candidatos, para quem quiser continuar a pesquisa. Não estão prontos para virar BIP.

| Regra | M6_teto | M6_cauda |
|---|---|---|
| Janela N | 99 | sem efeito (β = 1) |
| β (pontos-base) | 4972 | 10000 |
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

| Variação | M4 | M5 | M6_teto | M6_cauda |
|---|---|---|---|---|
| nominal | 60% | 85% | 80% | 100% |
| energia -50% | 70% | 85% | 90% | 100% |
| energia +50% | 60% | 85% | 80% | 100% |
| elasticidade -50% | 65% | 85% | 80% | 100% |
| elasticidade +50% | 60% | 85% | 80% | 100% |
| agressividade -50% | 86% | 97% | 85% | 100% |
| agressividade +50% | 10% | 80% | 34% | 100% |
| demanda -50% | 64% | 96% | 80% | 100% |
| demanda +50% | 66% | 20% | 85% | 100% |

Em aprovação, a vantagem do `M6_cauda` se mantém em todas. Já em U ela não é robusta: com energia a -50%, o `M6_teto` passa à frente (0,57 contra 0,55). O `M5` é frágil a mais demanda (quase sempre por reorganizações) e o `M4` e o `M6_teto`, a atacantes mais agressivos.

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
