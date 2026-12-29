"""
Generazione grafici pronti per la stampa A4 (300 DPI) per l'istanza singola pura
di Fabriano OSM (N=3932, senza gamma e senza k_scala, X_r in [0.5, ..., 6.0]).

Legge:
  src/risultati_fabriano_istanza_singola/fabriano_osm_istanza_singola.csv

Genera in src/risultati_fabriano_istanza_singola/grafici/:
  1. fig1_fronti_pareto.png            (1 pagina A4 landscape)
  2. fig2_saturazioni.png              (1 pagina A4 landscape)
  3. fig3a_km_camion_per_giro.png      (1 pagina A4 landscape)
  4. fig3b_km_camion_settimanali.png   (1 pagina A4 landscape)
  +  grafici_istanza_singola_stampa.pdf (fascicolo 4 pagine A4 pronto stampa)
"""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, MaxNLocator
import numpy as np

TESTING_DIR = Path(__file__).resolve().parent
SRC_DIR = TESTING_DIR.parent
DATA_DIR = SRC_DIR / "risultati_fabriano_istanza_singola"
CSV_PATH = DATA_DIR / "fabriano_osm_istanza_singola.csv"
GRAFICI_DIR = DATA_DIR / "grafici"

# Palette vincolante da GEMINI.md
COLOR_GREEDY = "#2171b5"
COLOR_CW = "#d95f0e"
COLOR_GRID = "#d9d9d9"
COLOR_TEXT = "#1f2937"

WASTE_ORDER = ["organico", "carta", "plastica", "vetro", "indifferenziata"]
WASTE_LABELS = {
    "organico": "Organico",
    "carta": "Carta",
    "plastica": "Plastica",
    "vetro": "Vetro",
    "indifferenziata": "Indifferenziata",
}

# Dimensione pagina A4 landscape in pollici (297 x 210 mm)
A4_LANDSCAPE = (11.69, 8.27)


def _setup_style() -> None:
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
        "mathtext.default": "regular",
        "axes.edgecolor": "#4b5563",
        "axes.linewidth": 0.9,
        "axes.labelcolor": COLOR_TEXT,
        "xtick.color": COLOR_TEXT,
        "ytick.color": COLOR_TEXT,
        "text.color": COLOR_TEXT,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
    })


def _load_data() -> list[dict]:
    rows: list[dict] = []
    with CSV_PATH.open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({
                "rifiuto": r["rifiuto"],
                "X_r": float(r["X_r"]),
                "algoritmo": r["algoritmo"],
                "camion_giro": int(r["camion_giro"]),
                "camion_sett": float(r["camion_sett"]),
                "n_utenti_serviti": int(r["n_utenti_serviti"]),
                "km_giro": float(r["km_giro"]),
                "km_sett": float(r["km_sett"]),
                "ore_giro": float(r["ore_giro"]),
                "ore_sett": float(r["ore_sett"]),
                "F_insoddis": float(r["F_insoddis"]),
                "F_costo_fisso": float(r["F_costo_fisso"]),
                "F_viaggio": float(r["F_viaggio"]),
                "F_lavoro": float(r["F_lavoro"]),
                "F_costi": float(r["F_costi"]),
                "somma_grezza": float(r["somma_grezza"]),
                "sat_fisica": float(r["sat_fisica"]),
                "sat_tempo": float(r["sat_tempo"]),
                "is_pareto_algo": r["is_pareto_algo"].strip().lower() == "true",
                "algo_time_sec": float(r["algo_time_sec"]),
            })
    return rows


def _fmt_k(val: float, _pos: int) -> str:
    if abs(val) >= 1000:
        if abs(val % 1000) < 1e-6:
            return f"{int(val / 1000)}k"
        return f"{val / 1000:.1f}k"
    return f"{int(round(val))}"


def _clean_axes(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, linestyle="--", linewidth=0.6, color=COLOR_GRID, alpha=0.8)
    ax.set_axisbelow(True)


# ─────────────────────────────────────────────────────────────────────────────
# FIGURA 1 — Fronti di Pareto per tipologia di rifiuto
# ─────────────────────────────────────────────────────────────────────────────

# Posizionamento calibrato (lato: 'cw' o 'g', dx_pts, dy_pts, ha, va, freccia)
# per garantire zero sovrapposizioni su tutte le 24 etichette non dominate.
PARETO_LABEL_POS: dict[str, dict[float, tuple[str, float, float, str, str, bool]]] = {
    "organico": {
        0.5: ("g", 8, 0, "left", "center", False),
        1.0: ("cw", -8, 0, "right", "center", False),
        1.5: ("cw", -8, 0, "right", "center", False),
        2.0: ("cw", -8, 0, "right", "center", False),
        2.5: ("cw", -8, 0, "right", "center", False),
        3.0: ("cw", -12, -10, "right", "top", True),
        3.5: ("cw", -6, -22, "right", "top", True),
        4.0: ("g", 8, -14, "left", "top", True),
    },
    "carta": {
        0.5: ("g", 8, 0, "left", "center", False),
        1.0: ("cw", -8, 0, "right", "center", False),
        1.5: ("cw", -8, -14, "right", "top", True),
    },
    "plastica": {
        0.5: ("g", 8, 0, "left", "center", False),
        1.0: ("cw", -8, 0, "right", "center", False),
        1.5: ("cw", -8, 0, "right", "center", False),
        2.0: ("cw", -8, 0, "right", "center", False),
        2.5: ("cw", -6, -15, "right", "top", True),
    },
    "vetro": {
        0.5: ("cw", -8, 16, "right", "bottom", True),
        1.0: ("g", 10, -14, "left", "top", True),
    },
    "indifferenziata": {
        0.5: ("g", 8, 0, "left", "center", False),
        1.0: ("cw", -8, 0, "right", "center", False),
        1.5: ("cw", -8, 0, "right", "center", False),
        2.0: ("cw", -8, 2, "right", "center", False),
        2.5: ("cw", -10, -12, "right", "top", True),
        3.0: ("cw", -2, -18, "center", "top", True),
    },
}


def build_fig1_pareto(rows: list[dict]) -> plt.Figure:
    fig, axes = plt.subplots(2, 3, figsize=A4_LANDSCAPE)
    fig.subplots_adjust(
        left=0.068, right=0.968, top=0.875, bottom=0.085, wspace=0.25, hspace=0.34
    )

    fig.suptitle(
        r"Fronti di Pareto per Tipologia di Rifiuto — Fabriano OSM ($N = 3932$, senza $\gamma$ e senza $k_{\mathrm{scala}}$)",
        fontsize=13.2,
        fontweight="bold",
        y=0.960,
    )
    fig.text(
        0.5,
        0.918,
        r"Valori grezzi non pesati su griglia $X_r \in [0.5, 6.0]$  |  Marker pieni: soluzioni non dominate (etichettate con $X_r$)  |  Marker vuoti: soluzioni dominate",
        ha="center",
        fontsize=9.1,
        color="#4b5563",
    )

    caption_lines: list[str] = []

    for idx, r in enumerate(WASTE_ORDER):
        ax = axes[idx // 3, idx % 3]
        _clean_axes(ax)

        sub_g = sorted(
            [x for x in rows if x["rifiuto"] == r and x["algoritmo"] == "greedy"],
            key=lambda d: d["X_r"],
        )
        sub_cw = sorted(
            [x for x in rows if x["rifiuto"] == r and x["algoritmo"] == "clarke_wright"],
            key=lambda d: d["X_r"],
        )

        # Minimo somma grezza F_insoddis + F_costi (solo per didascalia, NON segnato nel grafico!)
        best_g = min(sub_g, key=lambda d: d["somma_grezza"])
        best_cw = min(sub_cw, key=lambda d: d["somma_grezza"])
        if abs(best_g["X_r"] - best_cw["X_r"]) < 1e-9:
            caption_lines.append(f"• {WASTE_LABELS[r]}: $X_r = {best_cw['X_r']:.1f}$ (Greedy e CW)")
        else:
            caption_lines.append(
                f"• {WASTE_LABELS[r]}: $X_r = {best_g['X_r']:.1f}$ (Greedy), ${best_cw['X_r']:.1f}$ (CW)"
            )

        all_c = [d["F_costi"] for d in sub_g + sub_cw]
        all_i = [d["F_insoddis"] for d in sub_g + sub_cw]
        c_min, c_max = min(all_c), max(all_c)
        i_min, i_max = min(all_i), max(all_i)
        c_span = max(c_max - c_min, 1.0)
        i_span = max(i_max - i_min, 1.0)

        # Margini generosi (specie in basso per etichette sotto il ginocchio del fronte)
        y_lo = -0.10 * i_span if i_min < 0.15 * i_span else max(0.0, i_min - 0.18 * i_span)
        ax.set_xlim(c_min - 0.18 * c_span, c_max + 0.14 * c_span)
        ax.set_ylim(y_lo, i_max + 0.10 * i_span)

        g_by_x = {d["X_r"]: d for d in sub_g}
        cw_by_x = {d["X_r"]: d for d in sub_cw}
        nd_xs = sorted({d["X_r"] for d in sub_g + sub_cw if d["is_pareto_algo"]})

        # Collegamento orizzontale sottile tra CW e Greedy alla stessa frequenza non dominata
        for x_val in nd_xs:
            dg = g_by_x[x_val]
            dcw = cw_by_x[x_val]
            ax.plot(
                [dcw["F_costi"], dg["F_costi"]],
                [dcw["F_insoddis"], dg["F_insoddis"]],
                color="#9ca3af",
                linestyle=":",
                linewidth=0.85,
                zorder=1,
            )

        # Curve e punti Greedy vs Clarke-Wright
        for subset, color, marker in [
            (sub_g, COLOR_GREEDY, "o"),
            (sub_cw, COLOR_CW, "s"),
        ]:
            nd_pts = [d for d in subset if d["is_pareto_algo"]]
            dom_pts = [d for d in subset if not d["is_pareto_algo"]]

            if nd_pts:
                ax.plot(
                    [d["F_costi"] for d in nd_pts],
                    [d["F_insoddis"] for d in nd_pts],
                    color=color,
                    linewidth=2.0,
                    linestyle="-",
                    zorder=3,
                )
                ax.scatter(
                    [d["F_costi"] for d in nd_pts],
                    [d["F_insoddis"] for d in nd_pts],
                    color=color,
                    marker=marker,
                    s=36,
                    edgecolors="white",
                    linewidths=0.6,
                    zorder=4,
                )

            if dom_pts:
                bridge = ([nd_pts[-1]] if nd_pts else []) + dom_pts
                ax.plot(
                    [d["F_costi"] for d in bridge],
                    [d["F_insoddis"] for d in bridge],
                    color=color,
                    linewidth=1.25,
                    linestyle="--",
                    alpha=0.72,
                    zorder=2,
                )
                ax.scatter(
                    [d["F_costi"] for d in dom_pts],
                    [d["F_insoddis"] for d in dom_pts],
                    facecolors="white",
                    edgecolors=color,
                    marker=marker,
                    s=32,
                    linewidths=1.2,
                    alpha=0.85,
                    zorder=3,
                )

        # Etichette X_r per ogni soluzione non dominata
        pos_map = PARETO_LABEL_POS.get(r, {})
        for x_val in nd_xs:
            dg = g_by_x[x_val]
            dcw = cw_by_x[x_val]
            y_val = dcw["F_insoddis"]

            side, dx, dy, ha, va, use_arrow = pos_map.get(
                x_val, ("cw", -8, 0, "right", "center", False)
            )
            anchor_x = dcw["F_costi"] if side == "cw" else dg["F_costi"]
            arrow = (
                dict(arrowstyle="-", color="#6b7280", lw=0.7, shrinkA=1, shrinkB=3)
                if use_arrow
                else None
            )
            ax.annotate(
                f"{x_val:.1f}",
                xy=(anchor_x, y_val),
                xytext=(dx, dy),
                textcoords="offset points",
                ha=ha,
                va=va,
                fontsize=7.9,
                fontweight="bold",
                color="#111827",
                arrowprops=arrow,
                bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none", alpha=0.88),
                zorder=6,
            )

        n_nd = len(nd_xs)
        n_dom = 12 - n_nd
        ax.set_title(
            f"{WASTE_LABELS[r]}  ({n_nd} non dom., {n_dom} dom.)",
            fontsize=10.4,
            fontweight="bold",
            pad=7,
        )
        ax.set_xlabel(r"Costi logistici settimanali $F_{\mathrm{costi}}$ (€)", fontsize=8.8)
        ax.set_ylabel(r"Insoddisfazione utenti $F_{\mathrm{insoddis}}$", fontsize=8.8)
        ax.xaxis.set_major_formatter(FuncFormatter(_fmt_k))
        ax.yaxis.set_major_formatter(FuncFormatter(_fmt_k))
        # Evita tick negativi se y_lo < 0
        yticks = [t for t in ax.get_yticks() if t >= -1e-9]
        ax.set_yticks(yticks)
        ax.tick_params(labelsize=8.2)

    # 6° pannello: Legenda + Didascalia ben contenuta entro i margini
    ax_info = axes[1, 2]
    ax_info.axis("off")

    legend_handles = [
        Line2D([0], [0], color=COLOR_GREEDY, lw=2.0, marker="o", ms=6.2, label="Greedy — Non dominate (Fronte Pareto)"),
        Line2D([0], [0], color=COLOR_GREEDY, lw=1.25, ls="--", marker="o", mfc="white", ms=5.8, label="Greedy — Dominate"),
        Line2D([0], [0], color=COLOR_CW, lw=2.0, marker="s", ms=6.2, label="Clarke-Wright — Non dominate (Fronte)"),
        Line2D([0], [0], color=COLOR_CW, lw=1.25, ls="--", marker="s", mfc="white", ms=5.8, label="Clarke-Wright — Dominate"),
        Line2D([0], [0], color="#9ca3af", lw=0.9, ls=":", label=r"Stesso valore di frequenza $X_r$"),
    ]
    ax_info.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.0, 1.03),
        frameon=True,
        facecolor="#f9fafb",
        edgecolor="#d1d5db",
        fontsize=8.0,
        title="Legenda",
        title_fontsize=9.0,
    )

    caption_text = (
        "Didascalia — Minimo somma grezza\n"
        r"$(F_{\mathrm{insoddis}} + F_{\mathrm{costi}})$:" + "\n"
        + "\n".join(caption_lines)
        + "\n\nOltre la frequenza di minimo disservizio,\n"
        "costi e insoddisfazione crescono insieme\n"
        "(soluzioni strettamente dominate)."
    )
    ax_info.text(
        0.01,
        0.48,
        caption_text,
        transform=ax_info.transAxes,
        va="top",
        ha="left",
        fontsize=7.9,
        linespacing=1.32,
        bbox=dict(boxstyle="round,pad=0.50", facecolor="#f9fafb", edgecolor="#d1d5db"),
    )

    return fig


# ─────────────────────────────────────────────────────────────────────────────
# FIGURA 2 — Saturazione fisica e temporale dei camion
# ─────────────────────────────────────────────────────────────────────────────

def build_fig2_saturazioni(rows: list[dict]) -> plt.Figure:
    fig, axes = plt.subplots(2, 3, figsize=A4_LANDSCAPE)
    fig.subplots_adjust(
        left=0.062, right=0.968, top=0.875, bottom=0.085, wspace=0.22, hspace=0.34
    )

    fig.suptitle(
        r"Saturazione Fisica e Temporale dei Camion — Fabriano OSM ($N = 3932$)",
        fontsize=13.4,
        fontweight="bold",
        y=0.960,
    )
    fig.text(
        0.5,
        0.918,
        r"Percentuale media di utilizzo della capacità di carico $C_r$ (linea continua) e del turno $L = 8\ \mathrm{h}$ (linea tratteggiata) al variare di $X_r$",
        ha="center",
        fontsize=9.1,
        color="#4b5563",
    )

    xticks = [0.5, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0]

    for idx, r in enumerate(WASTE_ORDER):
        ax = axes[idx // 3, idx % 3]
        _clean_axes(ax)

        sub_g = sorted(
            [x for x in rows if x["rifiuto"] == r and x["algoritmo"] == "greedy"],
            key=lambda d: d["X_r"],
        )
        sub_cw = sorted(
            [x for x in rows if x["rifiuto"] == r and x["algoritmo"] == "clarke_wright"],
            key=lambda d: d["X_r"],
        )
        xs = [d["X_r"] for d in sub_g]

        ax.axhline(100.0, color="#6b7280", linestyle=":", linewidth=1.0, zorder=1)

        # Saturazione fisica (continua, marker pieni)
        ax.plot(
            xs, [d["sat_fisica"] for d in sub_g],
            color=COLOR_GREEDY, lw=2.0, ls="-", marker="o", ms=5.0,
            markeredgecolor="white", markeredgewidth=0.5, zorder=4,
        )
        ax.plot(
            xs, [d["sat_fisica"] for d in sub_cw],
            color=COLOR_CW, lw=2.0, ls="-", marker="s", ms=4.8,
            markeredgecolor="white", markeredgewidth=0.5, zorder=5,
        )

        # Saturazione temporale (tratteggiata, marker vuoti)
        ax.plot(
            xs, [d["sat_tempo"] for d in sub_g],
            color=COLOR_GREEDY, lw=1.7, ls="--", marker="o", ms=4.8,
            markerfacecolor="white", markeredgewidth=1.2, zorder=3,
        )
        ax.plot(
            xs, [d["sat_tempo"] for d in sub_cw],
            color=COLOR_CW, lw=1.7, ls="--", marker="s", ms=4.6,
            markerfacecolor="white", markeredgewidth=1.2, zorder=3,
        )

        mean_f = np.mean([d["sat_fisica"] for d in sub_cw])
        mean_t = np.mean([d["sat_tempo"] for d in sub_cw])
        vincolo = "vincolo: capacità" if mean_f >= mean_t else "vincolo: tempo (8 h)"

        ax.set_title(f"{WASTE_LABELS[r]}  ({vincolo})", fontsize=10.3, fontweight="bold", pad=7)
        ax.set_xlabel(r"Frequenza $X_r$ (ritiri/sett.)", fontsize=8.8)
        ax.set_ylabel("Saturazione media (%)", fontsize=8.8)
        ax.set_ylim(0, 108)
        ax.set_xlim(0.25, 6.25)
        ax.set_xticks(xticks)
        ax.set_xticklabels([f"{t:g}" for t in xticks])
        ax.set_yticks([0, 20, 40, 60, 80, 100])
        ax.tick_params(labelsize=8.3)

    ax_info = axes[1, 2]
    ax_info.axis("off")

    legend_handles = [
        Line2D([0], [0], color=COLOR_GREEDY, lw=2.0, ls="-", marker="o", ms=6, label="Greedy — Saturazione fisica (%)"),
        Line2D([0], [0], color=COLOR_CW, lw=2.0, ls="-", marker="s", ms=6, label="Clarke-Wright — Saturazione fisica (%)"),
        Line2D([0], [0], color=COLOR_GREEDY, lw=1.7, ls="--", marker="o", mfc="white", ms=6, label="Greedy — Saturazione temporale (%)"),
        Line2D([0], [0], color=COLOR_CW, lw=1.7, ls="--", marker="s", mfc="white", ms=6, label="Clarke-Wright — Saturazione temporale (%)"),
        Line2D([0], [0], color="#6b7280", lw=1.0, ls=":", label=r"Limite massimo (100%: $C_r$ o turno 8 h)"),
    ]
    ax_info.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.0, 1.03),
        frameon=True,
        facecolor="#f9fafb",
        edgecolor="#d1d5db",
        fontsize=8.0,
        title="Legenda",
        title_fontsize=9.0,
    )

    note_text = (
        "Chiave di lettura:\n"
        "• Organico, Carta, Plastica, Indifferenziata:\n"
        "  camion saturi in peso/capacità (90%–100%),\n"
        "  con ampio margine sul turno di 8 ore.\n"
        "• Vetro (caso opposto):\n"
        "  camion saturi sul tempo di turno (90%–94%),\n"
        r"  mentre il carico fisico cala al crescere di $X_r$."
    )
    ax_info.text(
        0.01,
        0.46,
        note_text,
        transform=ax_info.transAxes,
        va="top",
        ha="left",
        fontsize=8.0,
        linespacing=1.34,
        bbox=dict(boxstyle="round,pad=0.50", facecolor="#f9fafb", edgecolor="#d1d5db"),
    )

    return fig


# ─────────────────────────────────────────────────────────────────────────────
# FIGURA 3A e 3B — Km percorsi e camion attivati (Per Giro / Settimanali)
# Layout 2 righe x 5 colonne (Riga 1 = km, Riga 2 = camion) -> ZERO doppi assi!
# ─────────────────────────────────────────────────────────────────────────────

def _build_fig3_km_camion(
    rows: list[dict],
    *,
    km_key: str,
    truck_key: str,
    suptitle: str,
    subtitle: str,
    km_ylabel: str,
    truck_ylabel: str,
    footer_note: str,
    integer_trucks: bool,
) -> plt.Figure:
    fig, axes = plt.subplots(2, 5, figsize=A4_LANDSCAPE, sharex="col")
    # Spazio generoso in alto per legenda (senza toccare "Plastica") e in basso per footer su 2 righe
    fig.subplots_adjust(
        left=0.068, right=0.982, top=0.785, bottom=0.145, wspace=0.16, hspace=0.20
    )

    fig.suptitle(suptitle, fontsize=13.2, fontweight="bold", y=0.962)
    fig.text(0.5, 0.922, subtitle, ha="center", fontsize=9.1, color="#4b5563")

    legend_handles = [
        Line2D([0], [0], color=COLOR_GREEDY, lw=2.1, marker="o", ms=6.2, label="Greedy"),
        Line2D([0], [0], color=COLOR_CW, lw=2.1, marker="s", ms=6.0, label="Clarke-Wright"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.896),
        ncol=2,
        frameon=True,
        facecolor="#f9fafb",
        edgecolor="#d1d5db",
        fontsize=9.1,
    )

    max_km = max(d[km_key] for d in rows)
    max_tr = max(d[truck_key] for d in rows)
    km_ylim = (0, max_km * 1.12)
    tr_ylim = (0, max_tr * 1.14)

    xticks = [1, 2, 3, 4, 5, 6]

    for col, r in enumerate(WASTE_ORDER):
        ax_km = axes[0, col]
        ax_tr = axes[1, col]
        _clean_axes(ax_km)
        _clean_axes(ax_tr)

        sub_g = sorted(
            [x for x in rows if x["rifiuto"] == r and x["algoritmo"] == "greedy"],
            key=lambda d: d["X_r"],
        )
        sub_cw = sorted(
            [x for x in rows if x["rifiuto"] == r and x["algoritmo"] == "clarke_wright"],
            key=lambda d: d["X_r"],
        )
        xs = [d["X_r"] for d in sub_g]

        # Riga 1: Km
        km_g = [d[km_key] for d in sub_g]
        km_cw = [d[km_key] for d in sub_cw]
        ax_km.plot(
            xs, km_g, color=COLOR_GREEDY, lw=2.0, marker="o", ms=4.5,
            markeredgecolor="white", markeredgewidth=0.4, zorder=3,
        )
        ax_km.plot(
            xs, km_cw, color=COLOR_CW, lw=2.0, marker="s", ms=4.3,
            markeredgecolor="white", markeredgewidth=0.4, zorder=4,
        )
        ax_km.fill_between(xs, km_cw, km_g, color=COLOR_CW, alpha=0.09, zorder=2)

        avg_save = np.mean([(c - g) / g * 100.0 for g, c in zip(km_g, km_cw)])
        ax_km.set_title(
            f"{WASTE_LABELS[r]}\n(CW {avg_save:.1f}% km medi)",
            fontsize=9.5,
            fontweight="bold",
            pad=7,
        )
        ax_km.set_ylim(*km_ylim)
        ax_km.set_xlim(0.25, 6.25)
        ax_km.tick_params(labelsize=8.1)
        if col == 0:
            ax_km.set_ylabel(km_ylabel, fontsize=9.0, fontweight="bold")
        else:
            ax_km.set_yticklabels([])

        # Riga 2: Camion
        tr_g = [d[truck_key] for d in sub_g]
        tr_cw = [d[truck_key] for d in sub_cw]
        ax_tr.plot(
            xs, tr_g, color=COLOR_GREEDY, lw=2.0, marker="o", ms=4.6,
            markeredgecolor="white", markeredgewidth=0.4, zorder=3,
        )
        ax_tr.plot(
            xs, tr_cw, color=COLOR_CW, lw=1.9, ls="--", marker="s", ms=4.3,
            markerfacecolor="white", markeredgewidth=1.2, zorder=4,
        )
        ax_tr.set_ylim(*tr_ylim)
        ax_tr.set_xlim(0.25, 6.25)
        ax_tr.set_xticks(xticks)
        ax_tr.set_xticklabels([str(t) for t in xticks])
        ax_tr.set_xlabel(r"$X_r$ (ritiri/sett.)", fontsize=8.5)
        ax_tr.tick_params(labelsize=8.1)
        if integer_trucks:
            ax_tr.yaxis.set_major_locator(MaxNLocator(nbins=6, integer=True))
        if col == 0:
            ax_tr.set_ylabel(truck_ylabel, fontsize=9.0, fontweight="bold")
        else:
            ax_tr.set_yticklabels([])

    fig.text(
        0.5,
        0.042,
        footer_note,
        ha="center",
        va="center",
        fontsize=8.3,
        linespacing=1.35,
        color="#374151",
        bbox=dict(boxstyle="round,pad=0.42", facecolor="#f9fafb", edgecolor="#e5e7eb"),
    )

    return fig


def main() -> None:
    _setup_style()
    GRAFICI_DIR.mkdir(parents=True, exist_ok=True)
    rows = _load_data()

    fig1 = build_fig1_pareto(rows)
    fig2 = build_fig2_saturazioni(rows)
    fig3a = _build_fig3_km_camion(
        rows,
        km_key="km_giro",
        truck_key="camion_giro",
        suptitle=r"Chilometri Percorsi e Camion Attivati per Singolo Giro — Fabriano OSM ($N = 3932$)",
        subtitle=r"Riga superiore: chilometri complessivi di un singolo turno di raccolta  |  Riga inferiore: numero di veicoli $V_r$ impiegati per giro",
        km_ylabel="Km per singolo giro (km)",
        truck_ylabel=r"Camion per giro $V_r$",
        footer_note=(
            r"Nota: con la legge di carico sub-lineare $Q_{ru}(X_r)$, all'aumentare di $X_r$ il carico per singolo ritiro cala leggermente,"
            "\n"
            r"riducendo $V_r$ sui rifiuti vincolati dalla capacità; sul Vetro (vincolato dal turno 8 h) $V_r$ resta costante (9 Greedy vs 8 CW)."
        ),
        integer_trucks=True,
    )
    fig3b = _build_fig3_km_camion(
        rows,
        km_key="km_sett",
        truck_key="camion_sett",
        suptitle=r"Chilometri Percorsi e Attivazioni Camion Settimanali — Fabriano OSM ($N = 3932$)",
        subtitle=r"Riga superiore: chilometri settimanali ($\mathrm{km}_{\mathrm{giro}} \times X_r$)  |  Riga inferiore: attivazioni veicolo settimanali ($V_r \times X_r$)",
        km_ylabel="Km settimanali (km/sett.)",
        truck_ylabel=r"Attivazioni settimanali ($V_r \cdot X_r$)",
        footer_note=(
            r"Nota: su base settimanale sia la percorrenza sia le attivazioni crescono con la frequenza $X_r$; Clarke-Wright abbatte i km settimanali"
            "\n"
            r"del 35%–40% medio su tutti i rifiuti mantenendo un numero di attivazioni comparabile a Greedy (e inferiore sul Vetro)."
        ),
        integer_trucks=False,
    )

    outputs = [
        (fig1, GRAFICI_DIR / "fig1_fronti_pareto.png"),
        (fig2, GRAFICI_DIR / "fig2_saturazioni.png"),
        (fig3a, GRAFICI_DIR / "fig3a_km_camion_per_giro.png"),
        (fig3b, GRAFICI_DIR / "fig3b_km_camion_settimanali.png"),
    ]

    pdf_path = GRAFICI_DIR / "grafici_istanza_singola_stampa.pdf"
    with PdfPages(pdf_path) as pdf:
        for fig, out_path in outputs:
            fig.savefig(out_path, dpi=300)
            pdf.savefig(fig, dpi=300)
            plt.close(fig)
            print(f"Salvato: {out_path}")

    print(f"Fascicolo stampa PDF (4 pagine A4): {pdf_path}")


if __name__ == "__main__":
    main()
