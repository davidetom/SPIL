"""
Run pulita su singola istanza reale OSM di Fabriano (N=3932) SENZA gamma e SENZA k_scala.

- Scenario: solo utenze reali OSM (user_scenario=None, seed=42).
- Griglia frequenze: X_VALUES = [0.5, 1.0, ..., 6.0] (12 valori).
- Legge di carico sub-lineare Q_ru(X_r) e parametri calibrati attivi in Generazione_Dati.py.
- Algoritmi: Greedy e Clarke-Wright valutati in modo puro (nessun peso gamma, nessun k_scala).

Output salvati in src/risultati_fabriano_istanza_singola/:
  - fabriano_osm_istanza_singola.csv
  - report_istanza_singola.md
"""

from __future__ import annotations

import csv
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

# Risoluzione path rispetto a src/
TESTING_DIR = Path(__file__).resolve().parent
SRC_DIR = TESTING_DIR.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from Generazione_Dati import generate_real_data, fattore_riempimento
from Greedy import build_routes as greedy_build_routes
from ClarkeWright import build_routes as cw_build_routes
from main import (
    X_VALUES,
    GRAPHML_PATH,
    UTENTI_JSON,
    calcola_worker_ottimali,
)

OUTPUT_DIR = SRC_DIR / "risultati_fabriano_istanza_singola"
CSV_PATH = OUTPUT_DIR / "fabriano_osm_istanza_singola.csv"
REPORT_PATH = OUTPUT_DIR / "report_istanza_singola.md"

CSV_FIELDS = [
    "rifiuto",
    "X_r",
    "algoritmo",
    "camion_giro",
    "camion_sett",
    "n_utenti_serviti",
    "km_giro",
    "km_sett",
    "ore_giro",
    "ore_sett",
    "F_insoddis",
    "F_costo_fisso",
    "F_viaggio",
    "F_lavoro",
    "F_costi",
    "somma_grezza",
    "sat_fisica",
    "sat_tempo",
    "is_pareto_algo",
    "algo_time_sec",
]


def _calcola_metriche_pure(
    data: dict,
    r: str,
    X_r: float,
    routes_result: dict,
) -> dict:
    """Calcola tutte le grandezze fisiche ed economiche grezze (senza gamma e senza k_scala)."""
    n_users = data["n_users"]
    user_types = data["user_types"]
    x_star = data["x_star"]
    alpha = data["alpha"]
    beta = data["beta"]
    cd = data["cd"]
    cm = data["cm"]
    c_fixed_r = data["c_fixed"][r]
    C_r = data["C"][r]
    L = data["L"]

    dist_np = data["dist_matrix"].astype(np.float32)

    routes = routes_result["routes"]
    n_vehicles = int(routes_result["n_vehicles"])
    loads = routes_result["loads"]
    times = routes_result["times"]

    # Insoddisfazione utenti (grezza)
    F_insoddis = 0.0
    for u_idx in range(n_users):
        t_u = user_types[u_idx]
        delta = X_r - x_star[(r, t_u)]
        if delta < 0:
            F_insoddis += alpha * (-delta)
        elif delta > 0:
            F_insoddis += beta * delta

    # Distanza e tempi per singolo giro e settimanali
    km_giro = 0.0
    n_utenti_serviti = 0
    for route in routes:
        arr = np.asarray(route, dtype=np.int32)
        km_giro += float(np.sum(dist_np[arr[:-1], arr[1:]]))
        n_utenti_serviti += max(0, len(route) - 2)

    km_sett = X_r * km_giro
    minuti_giro = float(sum(times))
    ore_giro = minuti_giro / 60.0
    ore_sett = X_r * ore_giro

    # Componenti economiche settimanali (euro)
    F_costo_fisso = float(c_fixed_r * n_vehicles * X_r)
    F_viaggio = float(cd * km_sett)
    F_lavoro = float(cm * minuti_giro * X_r)
    F_costi = F_costo_fisso + F_viaggio + F_lavoro
    somma_grezza = F_insoddis + F_costi

    # Saturazione media flotta
    if n_vehicles > 0:
        sat_fisica = (float(sum(loads)) / (n_vehicles * C_r)) * 100.0
        sat_tempo = (minuti_giro / (n_vehicles * L)) * 100.0
    else:
        sat_fisica = 0.0
        sat_tempo = 0.0

    return {
        "camion_giro": n_vehicles,
        "camion_sett": round(n_vehicles * X_r, 4),
        "n_utenti_serviti": n_utenti_serviti,
        "km_giro": round(km_giro, 6),
        "km_sett": round(km_sett, 6),
        "ore_giro": round(ore_giro, 6),
        "ore_sett": round(ore_sett, 6),
        "F_insoddis": round(F_insoddis, 6),
        "F_costo_fisso": round(F_costo_fisso, 6),
        "F_viaggio": round(F_viaggio, 6),
        "F_lavoro": round(F_lavoro, 6),
        "F_costi": round(F_costi, 6),
        "somma_grezza": round(somma_grezza, 6),
        "sat_fisica": round(sat_fisica, 4),
        "sat_tempo": round(sat_tempo, 4),
    }


def _eval_worker(args: tuple) -> dict:
    """Valuta una singola coppia (rifiuto, X_r, algoritmo) senza gamma e senza k_scala."""
    data, r, X_r, algo_key = args
    t0 = time.perf_counter()
    # gamma=0.0 e k_scala=1.0 annullano completamente qualunque pesatura interna
    if algo_key == "greedy":
        routes_res = greedy_build_routes(data, r, X_r, gamma=0.0, k_scala=1.0)
    elif algo_key == "clarke_wright":
        routes_res = cw_build_routes(data, r, X_r, gamma=0.0, k_scala=1.0)
    else:
        raise ValueError(f"Algoritmo sconosciuto: {algo_key}")
    elapsed = time.perf_counter() - t0

    metrics = _calcola_metriche_pure(data, r, X_r, routes_res)
    return {
        "rifiuto": r,
        "X_r": X_r,
        "algoritmo": algo_key,
        **metrics,
        "is_pareto_algo": False,
        "algo_time_sec": round(elapsed, 4),
    }


def _marca_pareto(rows: list[dict], waste_types: list[str]) -> None:
    """Marca le soluzioni non dominate (F_costi, F_insoddis) per ogni (rifiuto, algoritmo)."""
    for r in waste_types:
        for algo in ("greedy", "clarke_wright"):
            subset = [row for row in rows if row["rifiuto"] == r and row["algoritmo"] == algo]
            for i, a in enumerate(subset):
                dominated = False
                for j, b in enumerate(subset):
                    if i == j:
                        continue
                    if (
                        b["F_costi"] <= a["F_costi"] + 1e-9
                        and b["F_insoddis"] <= a["F_insoddis"] + 1e-9
                        and (
                            b["F_costi"] < a["F_costi"] - 1e-9
                            or b["F_insoddis"] < a["F_insoddis"] - 1e-9
                        )
                    ):
                        dominated = True
                        break
                a["is_pareto_algo"] = not dominated


def _scrivi_report_markdown(data: dict, rows: list[dict], total_elapsed: float) -> None:
    """Genera un report Markdown conciso e pronto per il ricevimento."""
    waste_types = data["waste_types"]
    user_types = data["user_types"]
    counts = {t: int(np.sum(np.asarray(user_types) == t)) for t in data["user_type_list"]}
    n_users = data["n_users"]

    lines: list[str] = []
    lines.append("# Istanza Singola Fabriano OSM — Analisi Pura (senza $\\gamma$ e senza $k_{\\text{scala}}$)")
    lines.append("")
    lines.append("## 1. Configurazione dell'istanza")
    lines.append(f"- **Rete stradale:** Fabriano reale OSM ($N = {n_users}$ utenze residenziali, deposito Via V. Bachelet 15)")
    lines.append(
        "- **Mix reale utenze:** "
        + ", ".join(f"`{t}` = {counts[t]} ({counts[t] / n_users * 100:.1f}%)" for t in data["user_type_list"])
    )
    lines.append(f"- **Griglia frequenze:** $\\mathcal{{X}} = {X_VALUES}$ ({len(X_VALUES)} valori)")
    lines.append(
        "- **Legge di carico sub-lineare:** $Q_{ru}(X_r) = W_{r t_u} \\cdot \\max(0.10, 0.95 - 0.25 \\ln(X_r + 0.5))$ "
        f"($\\phi(0.5)={fattore_riempimento(0.5)*100:.1f}\\% \\to \\phi(6.0)={fattore_riempimento(6.0)*100:.1f}\\%$)"
    )
    lines.append(
        f"- **Parametri calibrati:** $c_d = {data['cd']:.2f}$ €/km, $c_m = {data['cm']:.2f}$ €/min, "
        f"$L = {data['L']:.0f}$ min, $\\alpha = {data['alpha']:.1f}$, $\\beta = {data['beta']:.1f}$"
    )
    lines.append("- **Aggregazione pesata:** disattivata (nessun $\\gamma$, nessun $k_{\\text{scala}}$)")
    lines.append(f"- **Tempo totale esecuzione:** {total_elapsed:.2f} s")
    lines.append("")

    # Verifica utenze servite
    min_served = min(r["n_utenti_serviti"] for r in rows)
    lines.append(f"- **Copertura utenze:** minimo servito = `{min_served}/{n_users}` su tutte le {len(rows)} valutazioni.")
    lines.append("")

    lines.append("## 2. Sintesi Fronti di Pareto e Minimo della Somma Grezza ($F_{\\text{insoddis}} + F_{\\text{costi}}$)")
    lines.append("")
    lines.append(
        "| Rifiuto | $X_r$ non dominate (Fronte di Pareto) | $X_r$ dominate | "
        "$X_r$ min $(F_{\\text{ins}}+F_{\\text{costi}})$ Greedy | "
        "$X_r$ min $(F_{\\text{ins}}+F_{\\text{costi}})$ CW | "
        "Riduzione km CW vs Greedy (range) |"
    )
    lines.append("| :--- | :--- | :--- | :---: | :---: | :---: |")

    for r in waste_types:
        sub_g = sorted([x for x in rows if x["rifiuto"] == r and x["algoritmo"] == "greedy"], key=lambda d: d["X_r"])
        sub_cw = sorted([x for x in rows if x["rifiuto"] == r and x["algoritmo"] == "clarke_wright"], key=lambda d: d["X_r"])

        nd_g = [x["X_r"] for x in sub_g if x["is_pareto_algo"]]
        nd_cw = [x["X_r"] for x in sub_cw if x["is_pareto_algo"]]
        dom_x = [x["X_r"] for x in sub_cw if not x["is_pareto_algo"]]

        best_sum_g = min(sub_g, key=lambda d: d["somma_grezza"])
        best_sum_cw = min(sub_cw, key=lambda d: d["somma_grezza"])

        km_deltas = [
            (cw_row["km_giro"] - g_row["km_giro"]) / g_row["km_giro"] * 100.0
            for g_row, cw_row in zip(sub_g, sub_cw)
        ]

        nd_str = ", ".join(f"{v:.1f}" for v in nd_cw)
        if nd_g != nd_cw:
            nd_str += f" (G: {', '.join(f'{v:.1f}' for v in nd_g)})"
        dom_str = ", ".join(f"{v:.1f}" for v in dom_x) if dom_x else "nessuna"

        lines.append(
            f"| `{r}` | {nd_str} | {dom_str} | **{best_sum_g['X_r']:.1f}** | "
            f"**{best_sum_cw['X_r']:.1f}** | {min(km_deltas):.1f}% .. {max(km_deltas):.1f}% |"
        )

    lines.append("")
    lines.append("## 3. Dettaglio numerico per tipologia di rifiuto")
    lines.append("")

    for r in waste_types:
        lines.append(f"### {r.capitalize()}")
        lines.append("")
        lines.append(
            "| $X_r$ | Pareto | $F_{\\text{insoddis}}$ | "
            "Costi G (€) | Costi CW (€) | "
            "$V_r$ G / CW | $V_r X_r$ G / CW | "
            "km/giro G / CW | km/sett G / CW | "
            "Sat.F % G / CW | Sat.T % G / CW |"
        )
        lines.append("| :---: | :---: | ---: | ---: | ---: | :---: | :---: | :---: | :---: | :---: | :---: |")

        sub_g = {x["X_r"]: x for x in rows if x["rifiuto"] == r and x["algoritmo"] == "greedy"}
        sub_cw = {x["X_r"]: x for x in rows if x["rifiuto"] == r and x["algoritmo"] == "clarke_wright"}

        for x_val in X_VALUES:
            g = sub_g[x_val]
            cw = sub_cw[x_val]
            p_flag = "Sì" if cw["is_pareto_algo"] else "No (dom.)"
            lines.append(
                f"| {x_val:.1f} | {p_flag} | {cw['F_insoddis']:,.1f} | "
                f"{g['F_costi']:,.1f} | {cw['F_costi']:,.1f} | "
                f"{g['camion_giro']} / {cw['camion_giro']} | "
                f"{g['camion_sett']:.1f} / {cw['camion_sett']:.1f} | "
                f"{g['km_giro']:.1f} / {cw['km_giro']:.1f} | "
                f"{g['km_sett']:.1f} / {cw['km_sett']:.1f} | "
                f"{g['sat_fisica']:.1f} / {cw['sat_fisica']:.1f} | "
                f"{g['sat_tempo']:.1f} / {cw['sat_tempo']:.1f} |"
            )
        lines.append("")

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    t_start = time.perf_counter()

    graphml_abs = SRC_DIR / GRAPHML_PATH
    utenti_abs = SRC_DIR / UTENTI_JSON

    print("[1/3] Caricamento istanza reale Fabriano OSM (N=3932, seed=42)...")
    data = generate_real_data(
        graphml_path=str(graphml_abs),
        utenti_json_path=str(utenti_abs),
        user_scenario=None,
        seed=42,
    )
    waste_types = data["waste_types"]
    n_workers = calcola_worker_ottimali(data["n_users"])
    print(f"      Utenti: {data['n_users']} | Rifiuti: {waste_types} | Griglia: {X_VALUES} | Workers: {n_workers}")

    print("[2/3] Esecuzione Greedy e Clarke-Wright (senza gamma, senza k_scala)...")
    tasks = [
        (data, r, x_val, algo)
        for r in waste_types
        for x_val in X_VALUES
        for algo in ("greedy", "clarke_wright")
    ]

    rows: list[dict] = []
    with ProcessPoolExecutor(max_workers=n_workers) as executor:
        futures = [executor.submit(_eval_worker, t) for t in tasks]
        done = 0
        for fut in as_completed(futures):
            rows.append(fut.result())
            done += 1
            if done % 20 == 0 or done == len(tasks):
                print(f"      Completate {done}/{len(tasks)} valutazioni...")

    # Ordinamento deterministico
    r_order = {r: idx for idx, r in enumerate(waste_types)}
    a_order = {"greedy": 0, "clarke_wright": 1}
    rows.sort(key=lambda d: (r_order[d["rifiuto"]], a_order[d["algoritmo"]], d["X_r"]))

    _marca_pareto(rows, waste_types)

    print("[3/3] Salvataggio CSV e report Markdown...")
    with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    total_elapsed = time.perf_counter() - t_start
    _scrivi_report_markdown(data, rows, total_elapsed)

    print(f"Completato in {total_elapsed:.2f} s.")
    print(f"  CSV   : {CSV_PATH}")
    print(f"  Report: {REPORT_PATH}")


if __name__ == "__main__":
    main()
