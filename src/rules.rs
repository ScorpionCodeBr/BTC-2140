//! Regras de consenso em aritmética inteira (satoshis). São a especificação
//! candidata a BIP; o simulador usa exatamente estas funções.

/// Saque do fundo: P_t = P_{t-1} + depósito; saque = floor(P_t / n).
pub fn pool_payout(pool: u64, deposit: u64, n: u64) -> (u64, u64) {
    let p = pool + deposit;
    let out = p / n.max(1);
    (p - out, out)
}

/// Parte imediata das taxas, com beta em pontos-base (0..=10000).
pub fn split_fees(fees: u64, beta_bps: u64) -> (u64, u64) {
    let now = (fees as u128 * beta_bps.min(10_000) as u128 / 10_000) as u64;
    (now, fees - now)
}

/// Taxa base em milisat/vB: B' = B * (1 + (usado - alvo) / (alvo * delta)).
pub fn next_base_fee(base_msat: u64, used_vb: u64, target_vb: u64, delta: u64) -> u64 {
    let diff = used_vb as i128 - target_vb as i128;
    let step = base_msat as i128 * diff / (target_vb.max(1) as i128 * delta.max(1) as i128);
    // piso de 500 msat/vB
    (base_msat as i128 + step).clamp(500, u64::MAX as i128) as u64
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn pool_conserves_value() {
        let mut p = 0;
        let (mut inp, mut out) = (0u64, 0u64);
        for i in 0..10_000u64 {
            let d = i * 7919 % 100_003;
            let (np, o) = pool_payout(p, d, 144);
            p = np;
            inp += d;
            out += o;
        }
        assert_eq!(inp, out + p);
    }
    #[test]
    fn split_conserves_value() {
        for f in [0u64, 1, 999, 123_456_789] {
            for b in [0u64, 1, 5000, 10_000] {
                let (a, c) = split_fees(f, b);
                assert_eq!(a + c, f);
            }
        }
    }
    #[test]
    fn base_fee_direction_and_floor() {
        assert!(next_base_fee(10_000, 2_000_000, 1_000_000, 8) > 10_000);
        assert!(next_base_fee(10_000, 0, 1_000_000, 8) < 10_000);
        assert_eq!(next_base_fee(10_000, 1_000_000, 1_000_000, 8), 10_000);
        assert_eq!(next_base_fee(500, 0, 1_000_000, 8), 500);
    }
    #[test]
    fn rules_edge_cases_and_bounds() {
        assert_eq!(pool_payout(1_000, 500, 0), (0, 1_500));
        assert_eq!(pool_payout(1_000, 500, 1), (0, 1_500));
        assert_eq!(split_fees(1_000, 20_000), (1_000, 0));
        assert_eq!(split_fees(u64::MAX, 10_000), (u64::MAX, 0));
        assert_eq!(next_base_fee(10_000, 0, 0, 0), 10_000);
        assert_eq!(next_base_fee(600, 0, 1_000_000, 1), 500);
        assert_eq!(next_base_fee(u64::MAX, 2_000_000, 1_000_000, 1), u64::MAX);
    }
}
