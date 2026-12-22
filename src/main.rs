//! Lê uma configuração por linha da entrada padrão ("chave=valor ... seed=N")
//! e escreve um JSON por linha.
use std::io::{BufRead, Write};

fn main() {
    let out = std::io::stdout();
    let mut out = out.lock();
    for line in std::io::stdin().lock().lines() {
        let line = line.expect("entrada inválida");
        let mut c = btc2140::sim::Cfg::default();
        let mut seed = 1u64;
        for kv in line.split_whitespace() {
            let (k, v) = kv.split_once('=').expect("use chave=valor");
            if k == "seed" {
                seed = v.parse().expect("seed inválida");
            } else if !c.set(k, v.parse().expect("número inválido")) {
                panic!("parâmetro desconhecido: {k}");
            }
        }
        writeln!(out, "{}", btc2140::sim::run(&c, seed).json()).unwrap();
    }
}
