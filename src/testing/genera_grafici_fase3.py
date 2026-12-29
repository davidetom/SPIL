"""
FASE 3.2 - Generazione Grafici Campagna Sperimentale su Grafo Fisso di Fabriano (N = 3932)
==========================================================================================
Genera le figure a 300 DPI per il Capitolo 3 della tesina, in pieno rispetto delle
direttive dell'Incontro 7:
  - Nessun grafico di Gap % su F_total;
  - Nessun confronto a X_r fisso;
  - Piano bi-criterio NON pesato (F_costi, F_insoddis) per singola istanza e 6 scenari;
  - Confronto frequenze ottime X_r*, attivazioni flotta V_r* X_r*, km settimanali;
  - Regime di saturazione fisica vs temporale al variare della tipologia d'utenza;
  - Scomposizione dei costi operativi (F_fisso, F_viaggio, F_lavoro) e termini pesati;
  - Analisi spaziale (reale_osm vs centro_pesante vs periferia_pesante a parità di mix).

Salva le figure sia in:
  - src/risultati_fabriano/grafici/
  - latex/immagini/
"""
from __future__ import annotations

import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


TESTING_DIR = Path(__file__).resolve().parent
SRC_DIR = TESTING_DIR.parent
PROJECT_ROOT = SRC_DIR.parent
RESULTS_DIR = SRC_DIR / "risultati_fabriano"
OUT_GRAFICI_DIR = RESULTS_DIR / "grafici"
LATEX_IMG_DIR = PROJECT_ROOT / "latex" / "immagini"

# Stile grafico coerente con il progetto
COLOR_GREEDY = "#2171b5"
COLOR_CW = "#d95f0e"
COLOR_FISSO = "#41ab5d"
COLOR_VIAGGIO = "#ef3b2c"
COLOR_LAVORO = "#fec44f"

ALGO_NORM = {
    "greedy": "Greedy",
    "Greedy": "Greedy",
    "clarke_wright": "Clarke-Wright",
    "Clarke-Wright": "Clarke-Wright",
}

SCENARIO_ORDER = [
    "reale_osm",
    "omogeneo_leggero",
    "bimodale_70_30",
    "condomini_pesante",
    "centro_pesante",
    "periferia_pesante",
]

SCENARIO_LABELS = {
    "reale_osm": "Reale OSM\n(Riferimento)",
    "omogeneo_leggero": "Omogeneo\nLeggero",
    "bimodale_70_30": "Bimodale\n(70% S / 30% PG)",
    "condomini_pesante": "Condomini\nPesante",
    "centro_pesante": "Centro\nPesante",
    "periferia_pesante": "Periferia\nPesante",
}

SCENARIO_TITLES = {
    "reale_osm": "1. Reale OSM (1 seed det.)",
    "omogeneo_leggero": "2. Omogeneo Leggero (70% Single, 30% Fam.)",
    "bimodale_70_30": "3. Bimodale Puro (70% Single, 30% Pal. Grande)",
    "condomini_pesante": "4. Condomini Pesante (50% Pal. Picc., 40% Grande)",
    "centro_pesante": "5. Centro Pesante (Mix Reale, Cond. < 1.2 km)",
    "periferia_pesante": "6. Periferia Pesante (Mix Reale, Cond. > 1.2 km)",
}

WASTE_ORDER = ["organico", "plastica", "carta", "vetro", "indifferenziata"]
GAMMA_LIST = [0.1, 0.5, 0.9]
GAMMA_LABELS = {
    0.1: r"$\gamma=0.1$ (Pro-Azienda)",
    0.5: r"$\gamma=0.5$ (Bilanciata)",
    0.9: r"$\gamma=0.9$ (Pro-Cittadino)",
}
X_VALUES = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0]


def _mean(vals: list[float]) -> float:
    return sum(vals) / len(vals) if vals else 0.0


def _std(vals: list[float]) -> float:
    if not vals:
        return 0.0
    m = _mean(vals)
    return math.sqrt(sum((x - m) ** 2 for x in vals) / len(vals))


def save_figure(fig: plt.Figure, filename: str) -> None:
    """Salva la figura a 300 DPI sia in src/risultati_fabriano/grafici/ sia in latex/immagini/."""
    OUT_GRAFICI_DIR.mkdir(parents=True, exist_ok=True)
    out1 = OUT_GRAFICI_DIR / filename
    fig.savefig(out1, dpi=300, bbox_inches="tight")
    try:
        LATEX_IMG_DIR.mkdir(parents=True, exist_ok=True)
        out2 = LATEX_IMG_DIR / filename
        fig.savefig(out2, dpi=300, bbox_inches="tight")
    except Exception as exc:
        print(f"  [WARN] Impossibile salvare in {LATEX_IMG_DIR}: {exc}")
    print(f"  [OK] Salvato: {filename}")


def load_raw_grid_csvs() -> list[dict]:
    """Carica tutti i 51 CSV grezzi FAB_N3932_*.csv."""
    rows = []
    for p in sorted(RESULTS_DIR.glob("FAB_N3932_*.csv")):
        with open(p, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for r in reader:
                fc = float(r["F_costo_fisso"]) + float(r["F_viaggio"]) + float(r["F_lavoro"])
                rows.append({
                    "seed": int(r["seed"]),
                    "scenario": r["scenario"],
                    "modo": r["modo"],
                    "rifiuto": r["rifiuto"],
                    "X_r": float(r["X_r"]),
                    "algoritmo": ALGO_NORM.get(r["algoritmo"], r["algoritmo"]),
                    "n_vehicles": int(r["n_vehicles"]),
                    "F_insoddis": float(r["F_insoddis"]),
                    "F_costo_fisso": float(r["F_costo_fisso"]),
                    "F_viaggio": float(r["F_viaggio"]),
                    "F_lavoro": float(r["F_lavoro"]),
                    "F_costi": fc,
                    "sat_fisica": float(r["sat_fisica"]),
                    "sat_tempo": float(r["sat_tempo"]),
                    "k_scala": float(r["k_scala"]),
                })
    return rows


def load_opt_per_seed() -> list[dict]:
    """Carica riepilogo_ottimi_per_seed.csv."""
    path = RESULTS_DIR / "riepilogo_ottimi_per_seed.csv"
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append({
                "scenario": r["scenario"],
                "seed": int(r["seed"]),
                "gamma": float(r["gamma"]),
                "politica": r["politica"],
                "rifiuto": r["rifiuto"],
                "algoritmo": ALGO_NORM.get(r["algoritmo"], r["algoritmo"]),
                "X_r_star": float(r["X_r_star"]),
                "V_r_star": int(r["V_r_star"]),
                "V_X_star": float(r["V_X_star"]),
                "km_sett": float(r["km_sett"]),
                "ore_sett": float(r["ore_sett"]),
                "sat_fisica": float(r["sat_fisica"]),
                "sat_tempo": float(r["sat_tempo"]),
                "F_costo_fisso": float(r["F_costo_fisso"]),
                "F_viaggio": float(r["F_viaggio"]),
                "F_lavoro": float(r["F_lavoro"]),
                "F_costi": float(r["F_costi"]),
                "F_insoddis": float(r["F_insoddis"]),
                "k_scala": float(r["k_scala"]),
                "term_ins_pesato": float(r["term_ins_pesato"]),
                "term_cost_pesato": float(r["term_cost_pesato"]),
                "F_total": float(r["F_total"]),
            })
    return rows


def load_agg_scenari(opt_rows: list[dict]) -> list[dict]:
    """Carica riepilogo_aggregato_scenari.csv e integra km_sett_std calcolato dai seed."""
    path = RESULTS_DIR / "riepilogo_aggregato_scenari.csv"
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            row_parsed = {}
            for k, v in r.items():
                if k in ("scenario", "modo", "politica", "algoritmo"):
                    row_parsed[k] = ALGO_NORM.get(v, v) if k == "algoritmo" else v
                elif k == "n_seeds":
                    row_parsed[k] = int(v)
                else:
                    row_parsed[k] = float(v)

            # Calcola deviazione standard sui km settimanali totali tra i seed
            scen = row_parsed["scenario"]
            gamma = row_parsed["gamma"]
            algo = row_parsed["algoritmo"]
            sub_opt = [
                x for x in opt_rows
                if x["scenario"] == scen and x["algoritmo"] == algo and abs(x["gamma"] - gamma) < 1e-9
            ]
            seeds = sorted({x["seed"] for x in sub_opt})
            km_by_seed = [
                sum(x["km_sett"] for x in sub_opt if x["seed"] == s)
                for s in seeds
            ]
            row_parsed["km_sett_std"] = _std(km_by_seed)
            rows.append(row_parsed)
    return rows


def compute_city_pareto_curve(scen_raw: list[dict], algo: str) -> tuple[list[float], list[float]]:
    """
    Costruisce la vera frontiera di Pareto multi-rifiuto a livello città al variare
    di gamma in (0, 1): per ogni gamma e per ciascun seed, ogni frazione r sceglie
    la propria frequenza ottima X_r*(gamma) indipendentemente dalle altre frazioni.
    Restituisce i vertici distinti (F_costi_mean, F_insoddis_mean) lungo la frontiera,
    includendo esplicitamente gamma in {0.1, 0.5, 0.9} così che gli ottimi giacciano
    esattamente sulla curva.
    """
    sub_algo = [r for r in scen_raw if r["algoritmo"] == algo]
    seeds = sorted({r["seed"] for r in sub_algo})
    wastes = sorted({r["rifiuto"] for r in sub_algo})

    by_sw: dict[tuple[int, str], list[dict]] = {}
    for r in sub_algo:
        by_sw.setdefault((r["seed"], r["rifiuto"]), []).append(r)

    gamma_grid = sorted({i / 500.0 for i in range(1, 500)} | {0.1, 0.5, 0.9})
    xs_curve: list[float] = []
    ys_curve: list[float] = []
    seen_pts: set[tuple[float, float]] = set()

    for g in gamma_grid:
        fc_seeds, fi_seeds = [], []
        for s in seeds:
            c_tot, i_tot = 0.0, 0.0
            for w in wastes:
                cands = by_sw[(s, w)]
                best = min(
                    cands,
                    key=lambda x: g * x["k_scala"] * x["F_insoddis"] + (1.0 - g) * x["F_costi"],
                )
                c_tot += best["F_costi"]
                i_tot += best["F_insoddis"]
            fc_seeds.append(c_tot)
            fi_seeds.append(i_tot)
        fc_m = _mean(fc_seeds)
        fi_m = _mean(fi_seeds)
        pt_key = (round(fc_m, 2), round(fi_m, 2))
        if pt_key not in seen_pts:
            seen_pts.add(pt_key)
            xs_curve.append(fc_m)
            ys_curve.append(fi_m)

    return xs_curve, ys_curve


def plot_1_pareto_singola_istanza(raw_rows: list[dict], opt_rows: list[dict]) -> None:
    """
    Grafici 1A e 1B: Piano Bi-Criterio Non Pesato (F_costi, F_insoddis) per lo scenario
    di riferimento Reale OSM (seed=42), sia aggregato sui 5 rifiuti sia per singolo rifiuto.
    """
    reale_grid = [r for r in raw_rows if r["scenario"] == "reale_osm" and r["seed"] == 42]
    reale_opt = [r for r in opt_rows if r["scenario"] == "reale_osm" and r["seed"] == 42]
    gamma_markers = {
        0.1: ("o", r"$\gamma=0.1$ (Pro-Azienda)"),
        0.5: ("s", r"$\gamma=0.5$ (Bilanciata)"),
        0.9: ("D", r"$\gamma=0.9$ (Pro-Cittadino)"),
    }

    # --- 1A: Aggregato totale città (vera frontiera multi-rifiuto X*(gamma)) ---
    fig, ax = plt.subplots(figsize=(8.4, 5.6))
    for algo, color in [("Greedy", COLOR_GREEDY), ("Clarke-Wright", COLOR_CW)]:
        xs_c, ys_c = compute_city_pareto_curve(reale_grid, algo)
        ax.plot(xs_c, ys_c, "--o", color=color, alpha=0.55, markersize=3.8, lw=1.5,
                label=f"{algo} (frontiera $\\mathbf{{X}}^*(\\gamma)$)")

        for gamma, (mk, glabel) in gamma_markers.items():
            sub_g = [r for r in reale_opt if r["algoritmo"] == algo and abs(r["gamma"] - gamma) < 1e-9]
            fc = sum(r["F_costi"] for r in sub_g)
            fi = sum(r["F_insoddis"] for r in sub_g)
            xm = _mean([r["X_r_star"] for r in sub_g])
            ax.scatter(
                fc, fi, color=color, marker=mk, s=105, edgecolors="black", linewidths=0.85, zorder=5,
                label=f"{algo} — {glabel} ($\\bar{{X}}^*={xm:.1f}$)"
            )

    ax.set_title("Piano Bi-Criterio Non Pesato — Fabriano Reale OSM ($N=3932$, Totale 5 Rifiuti)", fontsize=12, fontweight="bold")
    ax.set_xlabel(r"Costo operativo settimanale grezzo $F_{\mathrm{costi}}$ (€/sett.)", fontsize=11)
    ax.set_ylabel(r"Insoddisfazione settimanale grezza $F_{\mathrm{insoddis}}$", fontsize=11)
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(fontsize=8.3, ncol=2, loc="upper right", frameon=True)
    fig.tight_layout()
    save_figure(fig, "pareto_singola_istanza_totale.png")
    try:
        (TESTING_DIR / "output_fase2").mkdir(parents=True, exist_ok=True)
        fig.savefig(TESTING_DIR / "output_fase2" / "pareto_singola_istanza_totale.png", dpi=300, bbox_inches="tight")
    except Exception:
        pass
    plt.close(fig)

    # --- 1B: Dettaglio 2x3 per singolo rifiuto ---
    fig, axes = plt.subplots(2, 3, figsize=(14.2, 8.6))
    axes_flat = axes.flatten()

    for idx, w in enumerate(WASTE_ORDER):
        ax = axes_flat[idx]
        for algo, color in [("Greedy", COLOR_GREEDY), ("Clarke-Wright", COLOR_CW)]:
            sub_grid = sorted(
                [r for r in reale_grid if r["rifiuto"] == w and r["algoritmo"] == algo],
                key=lambda x: x["X_r"]
            )
            ax.plot(
                [r["F_costi"] for r in sub_grid],
                [r["F_insoddis"] for r in sub_grid],
                "-o", color=color, alpha=0.55, markersize=3.8, lw=1.3,
            )
            for gamma, (mk, _) in gamma_markers.items():
                ropt = next(
                    r for r in reale_opt
                    if r["rifiuto"] == w and r["algoritmo"] == algo and abs(r["gamma"] - gamma) < 1e-9
                )
                ax.scatter(
                    ropt["F_costi"], ropt["F_insoddis"],
                    color=color, marker=mk, s=80, edgecolors="black", linewidths=0.75, zorder=5
                )
                if abs(gamma - 0.5) < 1e-9:
                    dy = 7 if algo == "Greedy" else -13
                    ax.annotate(
                        f"$X^*={ropt['X_r_star']:.1f}$",
                        (ropt["F_costi"], ropt["F_insoddis"]),
                        textcoords="offset points", xytext=(5, dy),
                        fontsize=8, color=color, fontweight="bold"
                    )
        ax.set_title(f"Rifiuto: {w.capitalize()}", fontsize=11, fontweight="bold")
        ax.set_xlabel(r"$F_{\mathrm{costi}}$ (€/sett.)", fontsize=9.5)
        ax.set_ylabel(r"$F_{\mathrm{insoddis}}$", fontsize=9.5)
        ax.grid(True, linestyle=":", alpha=0.6)

    ax_leg = axes_flat[5]
    ax_leg.axis("off")
    handles = [
        plt.Line2D([0], [0], color=COLOR_GREEDY, lw=2.2, label="Greedy Constructive"),
        plt.Line2D([0], [0], color=COLOR_CW, lw=2.2, label="Clarke-Wright Parallel Savings"),
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor="gray", markeredgecolor="k", markersize=8.5, label=r"Ottimo $\gamma=0.1$ (Pro-Azienda)"),
        plt.Line2D([0], [0], marker="s", color="w", markerfacecolor="gray", markeredgecolor="k", markersize=8.5, label=r"Ottimo $\gamma=0.5$ (Bilanciata)"),
        plt.Line2D([0], [0], marker="D", color="w", markerfacecolor="gray", markeredgecolor="k", markersize=8.5, label=r"Ottimo $\gamma=0.9$ (Pro-Cittadino)"),
    ]
    ax_leg.legend(handles=handles, loc="center", fontsize=10, frameon=True, title="Legenda Piano Bi-Criterio")
    fig.suptitle("Frontiere Bi-Criterio Non Pesate per Frazione Merceologica — Fabriano Reale OSM ($N=3932$)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    save_figure(fig, "pareto_singola_istanza_per_rifiuto.png")
    plt.close(fig)


def plot_2_pareto_6_scenari(raw_rows: list[dict], agg_rows: list[dict]) -> None:
    """
    Grafico 2: Griglia 2x3 con le frontiere di Pareto non pesate (F_costi, F_insoddis)
    a livello città per tutti i 6 scenari di Fabriano, mediando sui 10 seed lungo
    la vera frontiera multi-rifiuto X*(gamma).
    """
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 9.2))
    axes_flat = axes.flatten()
    gamma_markers = {0.1: "o", 0.5: "s", 0.9: "D"}

    for idx, scen in enumerate(SCENARIO_ORDER):
        ax = axes_flat[idx]
        scen_raw = [r for r in raw_rows if r["scenario"] == scen]

        for algo, color in [("Greedy", COLOR_GREEDY), ("Clarke-Wright", COLOR_CW)]:
            curve_fc, curve_fi = compute_city_pareto_curve(scen_raw, algo)
            ax.plot(curve_fc, curve_fi, "--o", color=color, alpha=0.55, markersize=3.5, lw=1.4)

            for gamma, mk in gamma_markers.items():
                row_agg = next(
                    r for r in agg_rows
                    if r["scenario"] == scen and r["algoritmo"] == algo and abs(r["gamma"] - gamma) < 1e-9
                )
                ax.scatter(
                    row_agg["F_costi_mean"], row_agg["F_insoddis_mean"],
                    color=color, marker=mk, s=85, edgecolors="black", linewidths=0.8, zorder=5
                )
                if abs(gamma - 0.5) < 1e-9:
                    dy = 7 if algo == "Greedy" else -15
                    ax.annotate(
                        f"$\\bar{{X}}^*={row_agg['X_star_mean']:.2f}$\n({row_agg['F_costi_mean']:.0f} €)",
                        (row_agg["F_costi_mean"], row_agg["F_insoddis_mean"]),
                        textcoords="offset points", xytext=(6, dy),
                        fontsize=7.5, color=color, fontweight="bold"
                    )

        ax.set_title(SCENARIO_TITLES[scen], fontsize=10.5, fontweight="bold")
        ax.set_xlabel(r"$F_{\mathrm{costi}}$ medio settimanale (€)", fontsize=9.5)
        ax.set_ylabel(r"$F_{\mathrm{insoddis}}$ medio grezzo", fontsize=9.5)
        ax.grid(True, linestyle=":", alpha=0.6)

    handles = [
        plt.Line2D([0], [0], color=COLOR_GREEDY, lw=2, linestyle="--", marker="o", markersize=4, label=r"Greedy (frontiera $\mathbf{X}^*(\gamma)$)"),
        plt.Line2D([0], [0], color=COLOR_CW, lw=2, linestyle="--", marker="o", markersize=4, label=r"Clarke-Wright (frontiera $\mathbf{X}^*(\gamma)$)"),
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor="gray", markeredgecolor="k", markersize=8, label=r"Ottimo $\gamma=0.1$ (Pro-Azienda)"),
        plt.Line2D([0], [0], marker="s", color="w", markerfacecolor="gray", markeredgecolor="k", markersize=8, label=r"Ottimo $\gamma=0.5$ (Bilanciata)"),
        plt.Line2D([0], [0], marker="D", color="w", markerfacecolor="gray", markeredgecolor="k", markersize=8, label=r"Ottimo $\gamma=0.9$ (Pro-Cittadino)"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=5, fontsize=9.5, frameon=True, bbox_to_anchor=(0.5, 0.005))
    fig.suptitle("Piano Bi-Criterio Non Pesato $(F_{\\mathrm{costi}}, F_{\\mathrm{insoddis}})$ sui 6 Scenari di Fabriano ($N=3932$)", fontsize=13.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0.05, 1, 0.96])
    save_figure(fig, "pareto_6_scenari_fabriano.png")
    plt.close(fig)


def plot_3_frequenze_ottime(agg_rows: list[dict], opt_rows: list[dict]) -> None:
    """
    Grafico 3: Confronto delle frequenze ottime X_r*
      - Pannello Sinistro: Frequenza media X_r* nei 6 scenari al variare di gamma (0.1, 0.5, 0.9) per Clarke-Wright e Greedy.
      - Pannello Destro: Dettaglio X_r* per singola frazione di rifiuto a gamma = 0.5 nei 4 scenari tipologici.
    """
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 5.6))

    x_pos = np.arange(len(SCENARIO_ORDER))
    width = 0.13
    offsets = [
        (0.1, "Greedy", -2.5 * width, "#9ecae1", "//"),
        (0.1, "Clarke-Wright", -1.5 * width, "#fdd0a2", "//"),
        (0.5, "Greedy", -0.5 * width, COLOR_GREEDY, ""),
        (0.5, "Clarke-Wright", 0.5 * width, COLOR_CW, ""),
        (0.9, "Greedy", 1.5 * width, "#084594", ".."),
        (0.9, "Clarke-Wright", 2.5 * width, "#8c2d04", ".."),
    ]

    for gamma, algo, off, col, hatch in offsets:
        vals = []
        for scen in SCENARIO_ORDER:
            r = next(row for row in agg_rows if row["scenario"] == scen and row["algoritmo"] == algo and abs(row["gamma"] - gamma) < 1e-9)
            vals.append(r["X_star_mean"])
        lbl = f"{algo} ($\\gamma={gamma}$)"
        bars = ax1.bar(x_pos + off, vals, width=width, color=col, edgecolor="black", linewidth=0.6, hatch=hatch, label=lbl)
        if abs(gamma - 0.5) < 1e-9:
            for b in bars:
                h = b.get_height()
                ax1.annotate(
                    f"{h:.2f}",
                    (b.get_x() + b.get_width() / 2, h),
                    textcoords="offset points", xytext=(0, 3),
                    ha="center", fontsize=6.8, fontweight="bold", rotation=90
                )

    ax1.set_xticks(x_pos)
    ax1.set_xticklabels([SCENARIO_LABELS[s] for s in SCENARIO_ORDER], fontsize=9)
    ax1.set_ylabel(r"Frequenza ottima media $\bar{X}_r^*$ (prelievi/sett.)", fontsize=10.5)
    ax1.set_title("Frequenza Ottima Media $\\bar{X}_r^*$ per Scenario e Politica $\\gamma$", fontsize=11.5, fontweight="bold")
    ax1.set_ylim(0, 3.45)
    ax1.grid(True, axis="y", linestyle=":", alpha=0.6)
    ax1.legend(fontsize=8, ncol=2, loc="upper left", frameon=True)

    typo_scenarios = ["omogeneo_leggero", "reale_osm", "bimodale_70_30", "condomini_pesante"]
    typo_colors = ["#41ab5d", "#2171b5", "#feb24c", "#de2d26"]
    typo_names = ["Omogeneo Leggero", "Reale OSM", "Bimodale 70/30", "Condomini Pesante"]
    w_pos = np.arange(len(WASTE_ORDER))
    w_width = 0.19

    for idx_s, (scen, col, tname) in enumerate(zip(typo_scenarios, typo_colors, typo_names)):
        vals = []
        for w in WASTE_ORDER:
            sub = [
                r["X_r_star"] for r in opt_rows
                if r["scenario"] == scen and r["algoritmo"] == "Clarke-Wright"
                and abs(r["gamma"] - 0.5) < 1e-9 and r["rifiuto"] == w
            ]
            vals.append(_mean(sub))
        off = (idx_s - 1.5) * w_width
        bars = ax2.bar(w_pos + off, vals, width=w_width, color=col, edgecolor="black", linewidth=0.7, label=tname)
        for b in bars:
            h = b.get_height()
            ax2.annotate(
                f"{h:.1f}",
                (b.get_x() + b.get_width() / 2, h),
                textcoords="offset points", xytext=(0, 2),
                ha="center", fontsize=7.5, fontweight="bold"
            )

    ax2.set_xticks(w_pos)
    ax2.set_xticklabels([w.capitalize() for w in WASTE_ORDER], fontsize=9.5)
    ax2.set_ylabel(r"Frequenza ottima $X_r^*$ (prelievi/sett.) — CW a $\gamma=0.5$", fontsize=10.5)
    ax2.set_title("Dettaglio $X_r^*$ per Tipologia di Rifiuto ($\\gamma=0.5$, Clarke-Wright)", fontsize=11.5, fontweight="bold")
    ax2.set_ylim(0, 4.35)
    ax2.grid(True, axis="y", linestyle=":", alpha=0.6)
    ax2.legend(fontsize=8.8, loc="upper right", frameon=True)

    fig.suptitle("Analisi delle Frequenze Ottime di Raccolta $X_r^*$ — Campagna Fabriano ($N=3932$)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    save_figure(fig, "frequenze_ottime_scenari.png")
    plt.close(fig)


def plot_4_flotta_e_saturazioni(agg_rows: list[dict]) -> None:
    """
    Grafico 4:
      - Pannello Sinistro: Percorrenza settimanale (km/sett) e attivazioni flotta (sum V_r* X_r*) a gamma=0.5.
      - Pannello Destro: Saturazione fisica (%) vs Saturazione temporale (%) a gamma=0.5 per Greedy e CW.
    """
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.8, 5.8))
    x_pos = np.arange(len(SCENARIO_ORDER))
    width = 0.35

    g_rows = [next(r for r in agg_rows if r["scenario"] == s and r["algoritmo"] == "Greedy" and abs(r["gamma"] - 0.5) < 1e-9) for s in SCENARIO_ORDER]
    cw_rows = [next(r for r in agg_rows if r["scenario"] == s and r["algoritmo"] == "Clarke-Wright" and abs(r["gamma"] - 0.5) < 1e-9) for s in SCENARIO_ORDER]

    g_km = [r["km_sett_mean"] for r in g_rows]
    cw_km = [r["km_sett_mean"] for r in cw_rows]
    g_km_sd = [r["km_sett_std"] for r in g_rows]
    cw_km_sd = [r["km_sett_std"] for r in cw_rows]

    b1 = ax1.bar(x_pos - width / 2, g_km, width, yerr=g_km_sd, capsize=3, color=COLOR_GREEDY, edgecolor="black", lw=0.7, label="Greedy (km/sett.)")
    b2 = ax1.bar(x_pos + width / 2, cw_km, width, yerr=cw_km_sd, capsize=3, color=COLOR_CW, edgecolor="black", lw=0.7, label="Clarke-Wright (km/sett.)")

    for i, (bg, bc, r_cw) in enumerate(zip(b1, b2, cw_rows)):
        pct = r_cw["delta_km_cw_pct"]
        vx = r_cw["VX_star_sum_mean"]
        top_y = max(bg.get_height(), bc.get_height())
        ax1.annotate(
            f"{pct:.1f}% km\n($\\Sigma V^*X^*={vx:.0f}$)",
            (x_pos[i], top_y),
            textcoords="offset points", xytext=(0, 6),
            ha="center", fontsize=8, fontweight="bold", color="#8c2d04"
        )

    ax1.set_xticks(x_pos)
    ax1.set_xticklabels([SCENARIO_LABELS[s] for s in SCENARIO_ORDER], fontsize=9)
    ax1.set_ylabel("Distanza totale settimanale (km/sett.)", fontsize=10.5)
    ax1.set_title("Percorrenza Settimanale e Attivazioni Flotta $\\sum V_r^* X_r^*$ ($\\gamma=0.5$)", fontsize=11.5, fontweight="bold")
    ax1.set_ylim(0, 9200)
    ax1.grid(True, axis="y", linestyle=":", alpha=0.6)
    ax1.legend(fontsize=9, loc="upper left", frameon=True)

    w2 = 0.20
    g_sf = [r["sat_fisica_mean"] for r in g_rows]
    cw_sf = [r["sat_fisica_mean"] for r in cw_rows]
    g_st = [r["sat_tempo_mean"] for r in g_rows]
    cw_st = [r["sat_tempo_mean"] for r in cw_rows]

    ax2.bar(x_pos - 1.5 * w2, g_sf, w2, color=COLOR_GREEDY, edgecolor="black", lw=0.7, label="Sat. Fisica — Greedy")
    ax2.bar(x_pos - 0.5 * w2, cw_sf, w2, color=COLOR_CW, edgecolor="black", lw=0.7, label="Sat. Fisica — Clarke-Wright")
    ax2.bar(x_pos + 0.5 * w2, g_st, w2, color="#9ecae1", edgecolor="black", lw=0.7, hatch="//", label="Sat. Temporale — Greedy")
    ax2.bar(x_pos + 1.5 * w2, cw_st, w2, color="#fdd0a2", edgecolor="black", lw=0.7, hatch="//", label="Sat. Temporale — Clarke-Wright")

    ax2.axhline(100.0, color="red", linestyle="--", linewidth=1.0, alpha=0.7)
    ax2.set_xticks(x_pos)
    ax2.set_xticklabels([SCENARIO_LABELS[s] for s in SCENARIO_ORDER], fontsize=9)
    ax2.set_ylabel("Saturazione media dei veicoli (%)", fontsize=10.5)
    ax2.set_title("Regime di Saturazione Fisica ($C_r$) vs Temporale ($T_{\\mathrm{max}}$) a $\\gamma=0.5$", fontsize=11.5, fontweight="bold")
    ax2.set_ylim(0, 115)
    ax2.grid(True, axis="y", linestyle=":", alpha=0.6)
    ax2.legend(fontsize=8.5, ncol=2, loc="upper right", frameon=True)

    fig.suptitle("Efficienza Operativa del Routing, Dimensionamento Flotta e Saturazione Vincoli ($\\gamma=0.5$)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    save_figure(fig, "flotta_e_saturazioni_scenari.png")
    plt.close(fig)


def plot_5_scomposizione_costi(agg_rows: list[dict]) -> None:
    """
    Grafico 5:
      - Pannello Sinistro: Stacked bar chart delle 3 componenti di costo grezzo (F_fisso, F_viaggio, F_lavoro)
        per Greedy vs Clarke-Wright sui 6 scenari a gamma=0.5.
      - Pannello Destro: Confronto dei termini pesati della funzione obiettivo
        gamma * k_scala * F_insoddis vs (1 - gamma) * F_costi per i 6 scenari a gamma=0.5.
    """
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.0, 5.8))
    x_pos = np.arange(len(SCENARIO_ORDER))
    width = 0.35

    g_rows = [next(r for r in agg_rows if r["scenario"] == s and r["algoritmo"] == "Greedy" and abs(r["gamma"] - 0.5) < 1e-9) for s in SCENARIO_ORDER]
    cw_rows = [next(r for r in agg_rows if r["scenario"] == s and r["algoritmo"] == "Clarke-Wright" and abs(r["gamma"] - 0.5) < 1e-9) for s in SCENARIO_ORDER]

    for off, rows_a, algo_tag, alpha_v, hatch_v in [
        (-width / 2, g_rows, "Greedy", 0.72, "//"),
        (width / 2, cw_rows, "Clarke-Wright", 1.0, ""),
    ]:
        fisso = np.array([r["F_fisso_mean"] for r in rows_a])
        viaggio = np.array([r["F_viaggio_mean"] for r in rows_a])
        lavoro = np.array([r["F_lavoro_mean"] for r in rows_a])

        ax1.bar(x_pos + off, fisso, width, color=COLOR_FISSO, alpha=alpha_v, edgecolor="black", lw=0.6, hatch=hatch_v,
                label=f"$F_{{\\mathrm{{fisso}}}}$ ({algo_tag})")
        ax1.bar(x_pos + off, viaggio, width, bottom=fisso, color=COLOR_VIAGGIO, alpha=alpha_v, edgecolor="black", lw=0.6, hatch=hatch_v,
                label=f"$F_{{\\mathrm{{viaggio}}}}$ ({algo_tag})")
        ax1.bar(x_pos + off, lavoro, width, bottom=fisso + viaggio, color=COLOR_LAVORO, alpha=alpha_v, edgecolor="black", lw=0.6, hatch=hatch_v,
                label=f"$F_{{\\mathrm{{lavoro}}}}$ ({algo_tag})")

    for i, r_cw in enumerate(cw_rows):
        tot_cw = r_cw["F_costi_mean"]
        pct = r_cw["delta_costi_cw_pct"]
        ax1.annotate(
            f"{pct:.1f}%\n({tot_cw:.0f} €)",
            (x_pos[i] + width / 2, tot_cw),
            textcoords="offset points", xytext=(4, 4),
            ha="center", fontsize=7.5, fontweight="bold", color="#8c2d04"
        )

    ax1.set_xticks(x_pos)
    ax1.set_xticklabels([SCENARIO_LABELS[s] for s in SCENARIO_ORDER], fontsize=9)
    ax1.set_ylabel("Costo operativo settimanale grezzo $F_{\\mathrm{costi}}$ (€/sett.)", fontsize=10.5)
    ax1.set_title("Scomposizione di $F_{\\mathrm{costi}}$ ($F_{\\mathrm{fisso}} + F_{\\mathrm{viaggio}} + F_{\\mathrm{lavoro}}$) a $\\gamma=0.5$", fontsize=11.5, fontweight="bold")
    ax1.set_ylim(0, 65000)
    ax1.grid(True, axis="y", linestyle=":", alpha=0.6)
    ax1.legend(fontsize=7.8, ncol=2, loc="upper left", frameon=True)

    for off, rows_a, algo_tag, col_ins, col_cost in [
        (-width / 2, g_rows, "Greedy", "#6baed6", "#08519c"),
        (width / 2, cw_rows, "Clarke-Wright", "#fdae6b", "#a63603"),
    ]:
        t_ins = np.array([r["term_ins_pesato_mean"] for r in rows_a])
        t_cost = np.array([r["term_cost_pesato_mean"] for r in rows_a])
        ax2.bar(x_pos + off, t_cost, width, color=col_cost, edgecolor="black", lw=0.6,
                label=f"$(1-\\gamma) F_{{\\mathrm{{costi}}}}$ — {algo_tag}")
        ax2.bar(x_pos + off, t_ins, width, bottom=t_cost, color=col_ins, edgecolor="black", lw=0.6,
                label=f"$\\gamma k_{{\\mathrm{{scala}}}} F_{{\\mathrm{{insoddis}}}}$ — {algo_tag}")

    ax2.set_xticks(x_pos)
    ax2.set_xticklabels([SCENARIO_LABELS[s] for s in SCENARIO_ORDER], fontsize=9)
    ax2.set_ylabel("Valore funzione obiettivo pesata $F_{\\mathrm{total}}$", fontsize=10.5)
    ax2.set_title("Bilanciamento Termini Pesati $(1-\\gamma)F_{\\mathrm{costi}}$ e $\\gamma k_{\\mathrm{scala}} F_{\\mathrm{ins}}$ ($\\gamma=0.5$)", fontsize=11.5, fontweight="bold")
    ax2.set_ylim(0, 37500)
    ax2.grid(True, axis="y", linestyle=":", alpha=0.6)
    ax2.legend(fontsize=8.2, loc="upper left", frameon=True)

    fig.suptitle("Analisi Economica dei Costi Operativi e Trasparenza della Funzione Obiettivo Pesata", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    save_figure(fig, "scomposizione_costi_scenari.png")
    plt.close(fig)


def plot_6_confronto_spaziale(agg_rows: list[dict]) -> None:
    """
    Grafico 6: Confronto spaziale dedicato (Centro Pesante vs Reale OSM vs Periferia Pesante)
    a parità di mix tipologico complessivo (418 single, 2285 famiglia, 1049 palazzina_piccola, 180 palazzina_grande).
    """
    spatial_scens = ["centro_pesante", "reale_osm", "periferia_pesante"]
    spatial_names = ["Centro Pesante\n(Condomini < 1.2 km)", "Reale OSM\n(Distribuzione Reale)", "Periferia Pesante\n(Condomini > 1.2 km)"]
    x_pos = np.arange(len(spatial_scens))
    width = 0.13

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.4, 5.6))

    bar_configs = [
        (0.1, "Greedy", -2.5 * width, "#9ecae1", "//"),
        (0.1, "Clarke-Wright", -1.5 * width, "#fdd0a2", "//"),
        (0.5, "Greedy", -0.5 * width, COLOR_GREEDY, ""),
        (0.5, "Clarke-Wright", 0.5 * width, COLOR_CW, ""),
        (0.9, "Greedy", 1.5 * width, "#084594", ".."),
        (0.9, "Clarke-Wright", 2.5 * width, "#8c2d04", ".."),
    ]

    for gamma, algo, off, col, hatch in bar_configs:
        means, stds = [], []
        for s in spatial_scens:
            r = next(row for row in agg_rows if row["scenario"] == s and row["algoritmo"] == algo and abs(row["gamma"] - gamma) < 1e-9)
            means.append(r["km_sett_mean"])
            stds.append(r["km_sett_std"])
        bars = ax1.bar(
            x_pos + off, means, width, yerr=stds, capsize=2.5,
            color=col, edgecolor="black", lw=0.6, hatch=hatch,
            label=f"{algo} ($\\gamma={gamma}$)"
        )
        if abs(gamma - 0.5) < 1e-9:
            for b in bars:
                h = b.get_height()
                ax1.annotate(
                    f"{h:.0f}",
                    (b.get_x() + b.get_width() / 2, h),
                    textcoords="offset points", xytext=(0, 5),
                    ha="center", fontsize=7.5, fontweight="bold"
                )

    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(spatial_names, fontsize=9.5)
    ax1.set_ylabel("Distanza totale settimanale (km/sett.)", fontsize=10.5)
    ax1.set_title("Impatto della Concentrazione Spaziale sui Km Percorsi", fontsize=11.5, fontweight="bold")
    ax1.set_ylim(0, 3900)
    ax1.grid(True, axis="y", linestyle=":", alpha=0.6)
    ax1.legend(fontsize=8, ncol=2, loc="upper left", frameon=True)

    for gamma, algo, off, col, hatch in bar_configs:
        means, stds = [], []
        for s in spatial_scens:
            r = next(row for row in agg_rows if row["scenario"] == s and row["algoritmo"] == algo and abs(row["gamma"] - gamma) < 1e-9)
            means.append(r["F_costi_mean"])
            stds.append(r["F_costi_std"])
        bars = ax2.bar(
            x_pos + off, means, width, yerr=stds, capsize=2.5,
            color=col, edgecolor="black", lw=0.6, hatch=hatch,
            label=f"{algo} ($\\gamma={gamma}$)"
        )
        if abs(gamma - 0.5) < 1e-9 and algo == "Clarke-Wright":
            for i, b in enumerate(bars):
                r_cw = next(row for row in agg_rows if row["scenario"] == spatial_scens[i] and row["algoritmo"] == "Clarke-Wright" and abs(row["gamma"] - 0.5) < 1e-9)
                h = b.get_height()
                ax2.annotate(
                    f"{r_cw['delta_costi_cw_pct']:.1f}%",
                    (b.get_x() + b.get_width() / 2, h),
                    textcoords="offset points", xytext=(0, 7),
                    ha="center", fontsize=8, fontweight="bold", color="#8c2d04"
                )

    ax2.set_xticks(x_pos)
    ax2.set_xticklabels(spatial_names, fontsize=9.5)
    ax2.set_ylabel("Costo operativo settimanale grezzo $F_{\\mathrm{costi}}$ (€/sett.)", fontsize=10.5)
    ax2.set_title("Impatto Spaziale sui Costi Operativi Settimanali $F_{\\mathrm{costi}}$", fontsize=11.5, fontweight="bold")
    ax2.set_ylim(0, 23500)
    ax2.grid(True, axis="y", linestyle=":", alpha=0.6)
    ax2.legend(fontsize=8, ncol=2, loc="upper left", frameon=True)

    fig.suptitle("Analisi Spaziale a Parità di Mix Tipologico: Centro vs Reale OSM vs Periferia ($N=3932$)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    save_figure(fig, "confronto_spaziale_centro_periferia.png")
    plt.close(fig)


def main() -> None:
    print("[Fase 3.2] Caricamento CSV da src/risultati_fabriano/ ...")
    raw_rows = load_raw_grid_csvs()
    opt_rows = load_opt_per_seed()
    agg_rows = load_agg_scenari(opt_rows)
    print(f"  -> {len(raw_rows)} righe griglia, {len(opt_rows)} righe ottimi per seed, {len(agg_rows)} righe aggregate.")

    plot_1_pareto_singola_istanza(raw_rows, opt_rows)
    plot_2_pareto_6_scenari(raw_rows, agg_rows)
    plot_3_frequenze_ottime(agg_rows, opt_rows)
    plot_4_flotta_e_saturazioni(agg_rows)
    plot_5_scomposizione_costi(agg_rows)
    plot_6_confronto_spaziale(agg_rows)
    print(f"\n[Fase 3.2 COMPLETATA] Tutti i 7 grafici sono stati generati a 300 DPI in:\n  - {OUT_GRAFICI_DIR}\n  - {LATEX_IMG_DIR}")


if __name__ == "__main__":
    main()
