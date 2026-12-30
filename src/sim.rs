//! Simulador bloco a bloco. Unidades: tempo em intervalos de 10 min,
//! hash relativa ao parque ativo inicial, valores em satoshi.
use crate::rng::Rng;
use crate::rules::*;

const K: usize = 32; // faixas de taxa
const CLASSES: usize = 20; // classes de custo de ASIC
const BTC: f64 = 1e8;

#[derive(Clone, Debug)]
pub struct Cfg {
    // protocolo
    pub beta: f64,      // fração imediata das taxas/gorjetas
    pub n: f64,         // janela de suavização
    pub basefee: f64,   // 1 = tem taxa base
    pub burn: f64,      // 1 = taxa base é queimada
    pub delta: f64,     // amortecimento da taxa base
    pub elast: f64,     // Wmax / Walvo
    pub tail: f64,      // emissão caudal, BTC por bloco
    pub asert: f64,     // 1 = ajuste por bloco
    // ambiente
    pub blocks: f64,
    pub gradual: f64,   // 1 = subsídio decai linearmente até 0 (transição)
    pub mature: f64,    // 1 = hardware ocioso já vira sucata (regime pós-2140)
    pub demand: f64,    // multiplicador de demanda (em taxa por vB)
    pub inelastic: f64, // fração inelástica
    pub drought: f64,   // duração da seca, em blocos
    pub spike: f64,     // multiplicador do pico de taxas
    pub crash: f64,     // queda de preço (0..1)
    pub energy: f64,    // multiplicador do custo elétrico
    pub elasticity: f64,// multiplicador da taxa de desistência
    pub aggr: f64,      // multiplicador da agressividade
    pub rent: f64,      // preço do aluguel de ASIC ocioso / custo cheio
    pub orphan: f64,    // risco de órfão por MvB
    // adversários
    pub snipe: f64,     // 1 = a coalizão faz fee-sniping
    pub q_cartel: f64,  // fração de hash da coalizão
    pub cartel: f64,    // 0 honesto, 1 supressão, 2 self-stuffing
    pub intensity: f64, // supressão: fração do alvo; stuffing: fração de Wmax
    pub oob: f64,       // alcance do canal privado (fração de hash)
    pub harvest: f64,   // hash mercenária máxima
    pub h_thresh: f64,  // gatilho do mercenário (receita/custo)
    pub bribe: f64,     // fração da isca deixada pelo sniper
    pub margin: f64,    // ataca se VE_ataque > margin * VE_honesto
}

impl Default for Cfg {
    fn default() -> Self {
        Cfg {
            beta: 1.0, n: 1.0, basefee: 0.0, burn: 0.0, delta: 8.0, elast: 1.0, tail: 0.0,
            asert: 0.0, blocks: 10_000.0, gradual: 0.0, mature: 0.0, demand: 5.0, inelastic: 0.3,
            drought: 0.0, spike: 1.0, crash: 0.0, energy: 1.0, elasticity: 1.0, aggr: 1.0,
            rent: 0.3, orphan: 0.01, snipe: 0.0, q_cartel: 0.0, cartel: 0.0,
            intensity: 0.5, oob: 0.0, harvest: 0.0, h_thresh: 1.0, bribe: 0.5, margin: 1.0,
        }
    }
}

impl Cfg {
    pub fn set(&mut self, k: &str, v: f64) -> bool {
        macro_rules! m { ($($f:ident),*) => { match k { $(stringify!($f) => self.$f = v,)* _ => return false } } }
        m!(beta, n, basefee, burn, delta, elast, tail, asert, blocks, gradual, mature, demand, inelastic,
           drought, spike, crash, energy, elasticity, aggr, rent, orphan, snipe, q_cartel,
           cartel, intensity, oob, harvest, h_thresh, bribe, margin);
        true
    }
}

#[derive(Default, Debug)]
pub struct Out {
    pub reorg: f64,       // % de blocos honestos descartados
    pub idle_ratio: f64,  // mediana de hash ocioso / ativo
    pub empty: f64,       // % de blocos vazios com demanda pagante
    pub leak: f64,        // % do valor de prioridade fora da cadeia
    pub attack_cost: f64, // BTC para 51% por 1 h (média)
    pub revenue: f64,     // receita média do minerador por bloco, BTC
    pub energy: f64,      // energia relativa média por bloco
    pub hash_min: f64,
    pub hash_mean: f64,
    pub blocktime: f64,   // tempo médio de bloco (1.0 = 10 min)
    pub cartel_rev: f64,  // receita líquida do cartel, BTC
    pub attacks: f64,     // % de blocos atacados
    pub merc_profit: f64, // lucro do mercenário, BTC
    pub confirmed: f64,   // MvB confirmados por bloco
}

impl Out {
    pub fn json(&self) -> String {
        format!(
            "{{\"reorg\":{},\"idle_ratio\":{},\"empty\":{},\"leak\":{},\"attack_cost\":{},\"revenue\":{},\"energy\":{},\"hash_min\":{},\"hash_mean\":{},\"blocktime\":{},\"cartel_rev\":{},\"attacks\":{},\"merc_profit\":{},\"confirmed\":{}}}",
            self.reorg, self.idle_ratio, self.empty, self.leak, self.attack_cost, self.revenue,
            self.energy, self.hash_min, self.hash_mean, self.blocktime, self.cartel_rev,
            self.attacks, self.merc_profit, self.confirmed
        )
    }
}

fn rate(i: usize) -> f64 {
    // 0.5 .. ~4000 sat/vB em escala logarítmica
    0.5 * (1.337f64).powi(i as i32)
}

/// Pesos de uma lognormal discretizada nas faixas.
fn weights(median: f64, sigma: f64) -> [f64; K] {
    let mut w = [0.0; K];
    let mut s = 0.0;
    for (i, x) in w.iter_mut().enumerate() {
        let z = (rate(i).ln() - median.ln()) / sigma;
        *x = (-0.5 * z * z).exp();
        s += *x;
    }
    for x in w.iter_mut() {
        *x /= s;
    }
    w
}

pub fn run(c: &Cfg, seed: u64) -> Out {
    // fluxos separados: mudar a estratégia de um agente não desalinha os sorteios
    let mut r_time = Rng::new(seed ^ 0x1111);
    let mut r_dem = Rng::new(seed ^ 0x2222);
    let mut r_win = Rng::new(seed ^ 0x3333);
    let mut r_race = Rng::new(seed ^ 0x4444);

    let t_max = c.blocks as usize;
    let s0 = 3.125 * BTC;
    let f0 = 0.1 * BTC;
    let r0 = s0 + f0;
    let target = 1.0e6;
    let wmax = target * if c.basefee > 0.5 { c.elast } else { 1.0 };
    let beta_bps = (c.beta * 10_000.0).round() as u64;
    let n = c.n.max(1.0).round() as u64;

    let w_el = weights(8.0 * c.demand, 1.0);
    let w_in = weights(30.0 * c.demand, 0.8);
    let w_el_spike = weights(8.0 * c.demand * c.spike, 1.0);
    let w_in_spike = weights(30.0 * c.demand * c.spike, 0.8);

    let mut q_el = [0.0f64; K];
    let mut q_in = [0.0f64; K];

    let cost: Vec<f64> = (0..CLASSES)
        .map(|i| r0 * c.energy * (0.4 + 0.6 * i as f64 / (CLASSES - 1) as f64))
        .collect();
    let cap = 1.0 / CLASSES as f64;
    let mut installed = [cap; CLASSES];
    let mut on = [cap; CLASSES];
    let mut diff = 1.0f64;
    let mut epoch_time = 0.0;

    let mut pool = 0u64;
    let mut base = 5_000u64; // msat/vB
    // receita de referência (média móvel). No corte gradual o mercado já se
    // formou; no corte abrupto parte da receita antiga.
    let mut r_avg = r0;

    let mut o = Out { hash_min: 1.0, ..Default::default() };
    let mut idle_samples: Vec<f64> = Vec::with_capacity(t_max / 16 + 1);
    let (mut reorgs, mut empties, mut demand_blocks, mut attacks) = (0u64, 0u64, 0u64, 0u64);
    let (mut leaked, mut priority) = (0.0f64, 0.0f64);
    let mut time_total = 0.0;

    // seca, pico e queda em posições fixas da execução
    let drought_start = t_max * 3 / 10;
    let spike_start = t_max * 11 / 20;
    let crash_at = t_max * 7 / 10;

    for t in 0..t_max {
        let price = if t >= crash_at { 1.0 - c.crash } else { 1.0 };
        let subsidy = if c.gradual > 0.5 {
            s0 * (1.0 - t as f64 / (0.6 * t_max as f64)).max(0.0)
        } else {
            0.0
        } + c.tail * BTC;

        // --- hardware ---
        let rev_per_hash = r_avg * price / diff;
        let mut h = 0.0;
        for i in 0..CLASSES {
            let want = if rev_per_hash >= cost[i] { installed[i] } else { 0.0 };
            on[i] += (want - on[i]) * 0.02;
            h += on[i];
            if c.gradual > 0.5 || c.mature > 0.5 {
                // máquina desligada vira sucata (meia-vida ~ 1/5 da execução)
                installed[i] -= (installed[i] - on[i]) * (3.5 / t_max as f64);
            }
        }
        let h = h.max(0.005);
        let idle: f64 = (installed.iter().sum::<f64>() - on.iter().sum::<f64>()).max(0.0);

        // mercenários de pool harvesting
        let pool_pay = pool as f64 / n as f64;
        let rent_cost = c.rent * cost[0];
        let merc = if c.harvest > 0.0 && n > 1 && pool_pay * price / diff > c.h_thresh * rent_cost {
            (c.harvest * c.aggr).min(idle)
        } else {
            0.0
        };
        let htot = h + merc;

        let dt = r_time.exp() * diff / htot;
        time_total += dt;

        // --- demanda (volume em vB por intervalo de 10 min) ---
        let in_drought = c.drought > 0.0 && t >= drought_start && (t - drought_start) < c.drought as usize;
        let in_spike = c.spike > 1.0 && t >= spike_start && t < spike_start + 432;
        // picos curtos aleatórios de congestionamento
        let burst = if r_dem.f() < 0.01 { 4.0 } else { 1.0 };
        let vol = if in_drought { 0.05 } else { 1.0 } * burst * (0.5 + r_dem.f()) * dt.min(6.0);
        let (we, wi) = if in_spike { (&w_el_spike, &w_in_spike) } else { (&w_el, &w_in) };
        let floor = if c.basefee > 0.5 { base as f64 / 1000.0 } else { 0.0 };
        let abandon = (1.0 - 0.03 * c.elasticity).max(0.0);
        for i in 0..K {
            q_el[i] *= abandon;
            if rate(i) >= floor {
                q_el[i] += we[i] * vol * (1.0 - c.inelastic) * 1.0e6 * price.sqrt();
            }
            q_in[i] = q_in[i] * 0.998 + wi[i] * vol * c.inelastic * 1.0e6;
        }

        // --- quem minera ---
        let u = r_win.f();
        let is_merc = u < merc / htot;
        let q = (c.q_cartel * c.aggr).min(0.55);
        let is_cartel = r_win.f() < q && !is_merc;

        // --- montagem do bloco ---
        // fração da taxa on-chain que o próprio minerador recupera
        let keep = c.beta + (1.0 - c.beta) / n as f64;
        let mc = c.orphan * r_avg / 1.0e6; // custo marginal de órfão, sat/vB
        let mut limit = wmax;
        if is_cartel && c.cartel == 1.0 {
            limit = (target * c.intensity).min(wmax);
        }
        if is_merc {
            limit = 0.0;
        }
        let mut used = 0.0;
        let (mut tips, mut basef) = (0.0f64, 0.0f64);
        let mut payable = false;
        for i in (0..K).rev() {
            let rt = rate(i);
            if rt < floor || q_el[i] + q_in[i] < 250.0 {
                continue;
            }
            payable = true;
            let tip = rt - floor;
            let basekeep = if c.basefee > 0.5 && c.burn < 0.5 { floor / n as f64 } else { 0.0 };
            // incluir só se o ganho marginal cobre o risco de órfão
            if tip * keep + basekeep < mc && c.oob == 0.0 {
                continue;
            }
            if tip * (keep + c.oob * (1.0 - keep)) + basekeep < mc {
                continue;
            }
            let avail = q_el[i] + q_in[i];
            let take = avail.min(limit - used);
            if take <= 0.0 {
                break;
            }
            let frac = 1.0 - take / avail;
            q_el[i] *= frac;
            q_in[i] *= frac;
            used += take;
            tips += take * tip;
            basef += take * floor;
        }
        if payable {
            demand_blocks += 1;
            if used < 250.0 {
                empties += 1;
            }
        }
        o.confirmed += used / 1.0e6;

        // self-stuffing: o cartel paga a taxa base das próprias transações
        let mut stuff_cost = 0.0;
        let mut stuffed = 0.0;
        if is_cartel && c.cartel == 2.0 && c.basefee > 0.5 {
            stuffed = (wmax * c.intensity.min(1.0) - used).max(0.0);
            stuff_cost = stuffed * floor;
            basef += stuff_cost;
        }

        // vazamento out-of-band: parcela da gorjeta que o fundo capturaria
        let leak_frac = (c.oob * c.aggr).min(1.0) * (1.0 - keep);
        let off = tips * leak_frac;
        let on_tips = tips - off;
        priority += tips;
        leaked += off;

        // --- distribuição (regras inteiras) ---
        let (tip_now, tip_pool) = split_fees(on_tips as u64, beta_bps);
        let base_pool = if c.burn > 0.5 { 0 } else { basef as u64 };
        let deposit = tip_pool + base_pool;
        let (np, pay) = pool_payout(pool, deposit, n);
        pool = np;
        let reward = tip_now as f64 + off + pay as f64 + subsidy;

        if c.basefee > 0.5 {
            base = next_base_fee(base, (used + stuffed) as u64, target as u64, c.delta.round() as u64);
        }

        // --- receita da coalizão ---
        if is_cartel {
            o.cartel_rev += (reward - stuff_cost) / BTC * price;
        }

        // --- fee-sniping contra o bloco recém-minerado (de outro minerador) ---
        if c.snipe > 0.5 && q > 0.0 && !is_merc && !is_cartel {
            let claim = reward; // o que um bloco concorrente pode capturar
            // o que o próximo bloco honesto ofereceria
            let fl = if c.basefee > 0.5 { base as f64 / 1000.0 } else { 0.0 };
            let mut room = wmax;
            let mut next = pool as f64 / n as f64 + subsidy;
            for i in (0..K).rev() {
                if rate(i) < fl {
                    break;
                }
                let take = (q_el[i] + q_in[i]).min(room);
                room -= take;
                next += take * (rate(i) - fl) * keep;
            }
            // isca: mineradores racionais aderem se a sobra supera a ponta honesta
            let lured = c.bribe * claim > next;
            let alpha = if lured { q + 0.5 * (1.0 - q) } else { q };
            let bait = if lured { c.bribe } else { 0.0 };
            let gain = (1.0 - bait) * claim + q / alpha * bait * claim;
            let ev_attack = q * alpha * gain;
            let ev_honest = q * next * (1.0 + alpha);
            let (u1, u2) = (r_race.f(), r_race.f());
            if ev_attack > c.margin * ev_honest {
                attacks += 1;
                o.cartel_rev -= ev_honest / BTC * price; // custo de oportunidade
                if u1 < q && u2 < alpha {
                    reorgs += 1;
                    o.cartel_rev += gain / BTC * price;
                }
            }
        }

        if is_merc {
            o.merc_profit += reward / BTC * price;
        }
        if merc > 0.0 {
            o.merc_profit -= merc * rent_cost * dt / diff / BTC;
        }

        // --- dificuldade ---
        if c.asert > 0.5 {
            diff *= ((1.0 - dt) / 288.0).exp();
        } else {
            epoch_time += dt;
            if (t + 1) % 2016 == 0 {
                diff *= (2016.0 / epoch_time).clamp(0.25, 4.0);
                epoch_time = 0.0;
            }
        }
        r_avg += (reward - r_avg) / 144.0;

        // --- métricas ---
        o.revenue += reward / BTC;
        o.energy += h * dt;
        o.hash_mean += h;
        o.hash_min = o.hash_min.min(h);
        if t >= t_max / 5 {
            if t % 16 == 0 {
                idle_samples.push(idle / h);
            }
            // 6 blocos com hash >= h: aluga ocioso com desconto, o resto a custo cheio
            let cheap = idle.min(h);
            let unit = cost[CLASSES / 2] / BTC;
            o.attack_cost += 6.0 * unit * (cheap * c.rent + (h - cheap) * 1.0);
        }
    }

    let tm = t_max as f64;
    idle_samples.sort_by(|a, b| a.total_cmp(b));
    o.idle_ratio = idle_samples.get(idle_samples.len() / 2).copied().unwrap_or(0.0);
    o.attacks = 100.0 * attacks as f64 / tm;
    o.reorg = 100.0 * reorgs as f64 / tm;
    o.empty = 100.0 * empties as f64 / demand_blocks.max(1) as f64;
    o.leak = 100.0 * leaked / priority.max(1.0);
    o.attack_cost /= (t_max - t_max / 5) as f64;
    o.revenue /= tm;
    o.energy /= tm;
    o.hash_mean /= tm;
    o.blocktime = time_total / tm;
    o.confirmed /= tm;
    o
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn deterministic() {
        let c = Cfg { snipe: 1.0, q_cartel: 0.3, blocks: 3000.0, ..Cfg::default() };
        assert_eq!(run(&c, 7).json(), run(&c, 7).json());
    }
    #[test]
    fn abrupt_cut_drops_hash_gradual_tail_keeps_more() {
        let a = run(&Cfg { asert: 1.0, demand: 1.0, ..Cfg::default() }, 1);
        let b = run(&Cfg { asert: 1.0, demand: 1.0, tail: 3.0, ..Cfg::default() }, 1);
        assert!(a.hash_mean < 0.3, "{}", a.hash_mean);
        assert!(b.hash_mean > a.hash_mean);
    }
    #[test]
    fn immediate_payment_never_leaks() {
        let a = run(&Cfg { oob: 0.6, blocks: 3000.0, ..Cfg::default() }, 3);
        assert_eq!(a.leak, 0.0);
    }
    #[test]
    fn coalition_cannot_exceed_block_limit() {
        for cartel in [1.0, 2.0] {
            let c = Cfg { cartel, intensity: 2.0, q_cartel: 0.55, basefee: 1.0, elast: 1.5,
                          asert: 1.0, demand: 20.0, blocks: 3000.0, ..Cfg::default() };
            let o = run(&c, 5);
            assert!(o.confirmed <= 1.5 + 1e-9, "{}", o.confirmed);
        }
    }
    #[test]
    fn no_sniper_no_reorg() {
        assert_eq!(run(&Cfg { blocks: 3000.0, ..Cfg::default() }, 3).reorg, 0.0);
    }
    #[test]
    fn higher_fee_demand_raises_revenue_and_hashrate() {
        let low = run(&Cfg { asert: 1.0, demand: 1.0, blocks: 3000.0, ..Cfg::default() }, 11);
        let high = run(&Cfg { asert: 1.0, demand: 25.0, blocks: 3000.0, ..Cfg::default() }, 11);
        assert!(high.revenue > low.revenue, "high={} low={}", high.revenue, low.revenue);
        assert!(high.hash_mean > low.hash_mean, "high={} low={}", high.hash_mean, low.hash_mean);
    }
    #[test]
    fn outputs_are_finite_and_bounded() {
        let c = Cfg { snipe: 1.0, cartel: 1.0, q_cartel: 0.4, asert: 1.0, demand: 10.0,
                      blocks: 2500.0, ..Cfg::default() };
        let o = run(&c, 42);
        assert!(o.revenue.is_finite() && o.revenue >= 0.0);
        assert!(o.hash_mean.is_finite() && o.hash_mean >= 0.0);
        assert!(o.attack_cost.is_finite() && o.attack_cost >= 0.0);
        assert!((0.0..=100.0).contains(&o.attacks));
        assert!((0.0..=100.0).contains(&o.reorg));
        assert!((0.0..=100.0).contains(&o.empty));
    }
}
