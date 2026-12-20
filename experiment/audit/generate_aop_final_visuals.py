"""Create English-only final figures and bottleneck tables without changing source files.

Reads project CSVs and existing reviewed figures. New figures are written to
experiment/figures/*_final.png; new tables are written beside the audit products.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import shutil
import os
import sys

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import networkx as nx
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
EXPERIMENT = ROOT / "experiment"
AUDIT = EXPERIMENT / "audit"
FIGURES = Path(os.environ.get("PROJECT_FIGURES_DIR", ROOT / "experiment" / "figures"))
FIGURES.mkdir(parents=True, exist_ok=True)

AOP_IDS = [12, 13, 17, 48]
DRUGS = ["DIAZEPAM", "PHENCYCLIDINE", "Haloperidol", "Fluoxetine", "Ketamine"]
DRUG_LABELS = {
    "DIAZEPAM": "Diazepam",
    "PHENCYCLIDINE": "Phencyclidine (PCP)",
    "Haloperidol": "Haloperidol",
    "Fluoxetine": "Fluoxetine",
    "Ketamine": "Ketamine",
}
ALL_TIERS = {"High", "Moderate", "Low"}


def as_event_id(row: pd.Series) -> str:
    raw = str(row.get("event_id", "")).strip()
    if raw and raw.lower() != "nan":
        try:
            return str(int(float(raw)))
        except ValueError:
            pass
    return f"NAME:{row['event_name']}"


def event_node(events: pd.DataFrame, aop_id: int, event_name: str) -> str:
    match = events[(events.aop_id.astype(int) == aop_id) & (events.event_name == event_name)]
    if not match.empty:
        return as_event_id(match.iloc[0])
    return f"NAME:{event_name}"


def enumerate_paths(edges: pd.DataFrame, starts: list[str], targets: set[str]) -> list[list[int]]:
    adjacency: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for idx, row in edges.iterrows():
        adjacency[row["source_node"]].append((row["target_node"], idx))
    paths: list[list[int]] = []

    def visit(node: str, seen: set[str], path: list[int]) -> None:
        if node in targets:
            paths.append(path)
            return
        for next_node, edge_idx in adjacency.get(node, []):
            if next_node not in seen:
                visit(next_node, seen | {next_node}, path + [edge_idx])

    for start in starts:
        visit(start, {start}, [])
    return paths


def calculate_aop_results(events: pd.DataFrame, kers: pd.DataFrame):
    path_results = {}
    bottleneck_rows = []
    for aop_id in AOP_IDS:
        eg = events[events.aop_id.astype(int) == aop_id].copy()
        kg = kers[kers.aop_id.astype(int) == aop_id].copy().reset_index(drop=True)
        kg["source_node"] = kg.upstream_event_name.map(lambda n: event_node(events, aop_id, n))
        kg["target_node"] = kg.downstream_event_name.map(lambda n: event_node(events, aop_id, n))
        starts = [as_event_id(r) for _, r in eg[eg.event_type.str.upper() == "MIE"].iterrows()]
        targets = {
            as_event_id(r)
            for _, r in eg[eg.event_type.str.upper() == "AO"].iterrows()
            if as_event_id(r) == "341" or r.event_name == "Impairment, Learning and memory"
        }
        all_paths = enumerate_paths(kg, starts, targets)
        high_paths = enumerate_paths(kg[kg.weight_of_evidence == "High"], starts, targets)
        first_breakpoints = []
        for path in all_paths:
            first_breakpoints.append(
                next(
                    (str(kg.loc[idx, "relationship_number"]) for idx in path
                     if kg.loc[idx, "weight_of_evidence"] != "High"),
                    "none",
                )
            )
        path_results[aop_id] = {
            "edges": kg,
            "starts": starts,
            "targets": targets,
            "all_paths": all_paths,
            "high_paths": high_paths,
            "first_breakpoint": first_breakpoints[0] if first_breakpoints else "none",
            "first_breakpoints": first_breakpoints,
        }

        # A bottleneck KER is non-High and appears on every all-tier MIE-to-AO 341 path.
        if all_paths:
            common_edge_indices = set(all_paths[0])
            for path in all_paths[1:]:
                common_edge_indices.intersection_update(path)
        else:
            common_edge_indices = set()
        first_break_ids = set()
        for path in all_paths:
            for idx in path:
                if kg.loc[idx, "weight_of_evidence"] != "High":
                    first_break_ids.add(str(kg.loc[idx, "relationship_number"]))
                    break
        for idx in sorted(common_edge_indices, key=lambda i: int(kg.loc[i, "relationship_number"])):
            row = kg.loc[idx]
            if row.weight_of_evidence == "High":
                continue
            bottleneck_rows.append(
                {
                    "AOP_ID": aop_id,
                    "KER_ID": str(row.relationship_number),
                    "Upstream_event": row.upstream_event_name,
                    "Downstream_event": row.downstream_event_name,
                    "Evidence_tier": row.weight_of_evidence,
                    "First_breakpoint_in_all_tier_paths": str(row.relationship_number) in first_break_ids,
                }
            )

    return path_results, pd.DataFrame(bottleneck_rows)


def save_sensitivity_figure(path_results: dict[int, dict]) -> None:
    fig, ax = plt.subplots(figsize=(11.8, 7.2))
    matrix = [[len(path_results[a]["all_paths"]), len(path_results[a]["high_paths"])] for a in AOP_IDS]
    image = ax.imshow(matrix, cmap="YlGnBu", vmin=0, vmax=max(3, max(max(r) for r in matrix)), aspect="auto")
    ax.set_xticks([0, 1], ["All-tier", "High-only"], fontsize=11)
    ax.set_yticks(range(len(AOP_IDS)), [f"AOP {a}" for a in AOP_IDS], fontsize=11)
    ax.set_title("AOP 341 Reachability by Evidence Tier", fontsize=16, weight="bold", pad=15)
    ax.set_xlabel("KER evidence included", fontsize=11)
    ax.set_ylabel("Adverse outcome pathway", fontsize=11)
    for i, aop_id in enumerate(AOP_IDS):
        for j, value in enumerate(matrix[i]):
            ax.text(j, i, f"{value} path{'s' if value != 1 else ''}", ha="center", va="center",
                    color="white" if value >= 2 else "black", fontsize=11, weight="bold")
        first_break = path_results[aop_id]["first_breakpoint"]
        ax.text(1, i + 0.31, f"First breakpoint: KER {first_break}", ha="center", va="center",
                fontsize=8.8, color="#7f1d1d")
    cbar = fig.colorbar(image, ax=ax, fraction=0.04, pad=0.04)
    cbar.set_label("Number of directed MIE-to-AO 341 paths", rotation=90)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(FIGURES / "fig_aop_sensitivity_final.png", dpi=240, bbox_inches="tight")
    plt.close(fig)


def short_label(name: str, max_len: int = 28) -> str:
    return name if len(name) <= max_len else name[: max_len - 1] + "…"


def compact_event_label(name: str, event_id: str) -> str:
    labels = {
        "Binding of antagonist, NMDA receptors": "MIE\nNMDAR antagonist",
        "Inhibition, NMDARs": "NMDAR\ninhibition",
        "Decreased, Calcium influx": "Ca2+ influx\ndecreased",
        "Reduced levels of BDNF": "BDNF\ndecreased",
        "Increase, Cell injury/death": "Cell injury/death\nincreased",
        "Neuroinflammation": "Neuro-\ninflammation",
        "N/A, Neurodegeneration": "Neuro-\ndegeneration",
        "Impairment, Learning and memory": "AO 341\nLearning/memory",
        "Aberrant, Dendritic morphology": "Dendritic\nmorphology altered",
        "Reduced, Presynaptic release of glutamate": "Presynaptic glutamate\nrelease reduced",
        "Decrease of synaptogenesis": "Synaptogenesis\ndecreased",
        "Decrease of neuronal network function": "Network function\ndecreased",
        "Binding, Thiol/seleno-proteins involved in protection against oxidative stress": "MIE\nThiol-protein binding",
        "Decreased protection against oxidative stress": "Oxidative protection\ndecreased",
        "Increase, Oxidative Stress": "Oxidative stress\nincreased",
        "Glutamate dyshomeostasis": "Glutamate\ndyshomeostasis",
        "Tissue resident cell activation": "Resident-cell\nactivation",
        "Increased Pro-inflammatory mediators": "Pro-inflammatory\nmediators increased",
        "Binding of agonist, Ionotropic glutamate receptors": "MIE\nGlutamate agonism",
        "Overactivation, NMDARs": "NMDAR\noveractivation",
        "Increased, Intracellular Calcium overload": "Intracellular Ca2+\noverload",
        "Increase, Mitochondrial dysfunction": "Mitochondrial\ndysfunction increased",
        "Decreased, Neuronal network function in adult brain": "Adult network\nfunction decreased",
    }
    return labels.get(name, f"{event_id}\n{short_label(name, 22)}" if event_id.isdigit() else short_label(name, 22))


def save_aop_database_figure(events: pd.DataFrame, kers: pd.DataFrame, claims: pd.DataFrame) -> None:
    fig = plt.figure(figsize=(19, 20))
    grid = fig.add_gridspec(5, 1, height_ratios=[1.0, 1.25, 1.25, 1.25, 1.0], hspace=0.6)
    axes = [fig.add_subplot(grid[i, 0]) for i in range(4)]
    for ax, aop_id in zip(axes, AOP_IDS):
        ax.axis("off")
        eg = events[events.aop_id.astype(int) == aop_id].copy()
        kg = kers[kers.aop_id.astype(int) == aop_id].copy()
        graph = nx.DiGraph()
        names = {}
        for _, row in eg.iterrows():
            node = as_event_id(row)
            graph.add_node(node)
            names[node] = compact_event_label(row.event_name, node)
        for _, row in kg.iterrows():
            u = event_node(events, aop_id, row.upstream_event_name)
            v = event_node(events, aop_id, row.downstream_event_name)
            graph.add_edge(u, v)
            names.setdefault(u, f"{u}\n{short_label(row.upstream_event_name, 26)}")
            names.setdefault(v, f"{v}\n{short_label(row.downstream_event_name, 26)}")
        starts = [as_event_id(r) for _, r in eg[eg.event_type.str.upper() == "MIE"].iterrows()]
        # Use event distance from the MIE as a stable left-to-right layout.
        undirected = graph.to_undirected()
        root = next((node for node in starts if node in graph), next(iter(graph.nodes), None))
        distances = nx.single_source_shortest_path_length(undirected, root) if root is not None else {}
        max_distance = max(distances.values(), default=0)
        layers: dict[int, list[str]] = defaultdict(list)
        for node in graph.nodes:
            layers[distances.get(node, max_distance + 1)].append(node)
        pos = {}
        for layer, nodes in layers.items():
            nodes = sorted(nodes, key=lambda n: names.get(n, n))
            x = 0.035 + 0.93 * layer / max(1, max(layers))
            for j, node in enumerate(nodes):
                y = 0.5 if len(nodes) == 1 else 0.2 + 0.6 * (j / (len(nodes) - 1))
                pos[node] = (x, y)
        nx.draw_networkx_edges(
            graph, pos, ax=ax, edge_color="#526579", width=1.2,
            arrows=True, arrowsize=13, arrowstyle="-|>", connectionstyle="arc3,rad=0.08",
            min_source_margin=7, min_target_margin=9,
        )
        node_colors = []
        for node in graph.nodes:
            event_row = eg[eg.apply(lambda r: as_event_id(r) == node, axis=1)]
            event_type = event_row.iloc[0].event_type if not event_row.empty else "KE"
            node_colors.append("#b9d7f2" if event_type == "MIE" else "#f6d98a" if event_type == "AO" else "#e6edf4")
        nx.draw_networkx_nodes(graph, pos, ax=ax, node_size=2300, node_color=node_colors,
                               edgecolors="#334155", linewidths=0.8)
        compact_names = {}
        for node in graph.nodes:
            row_match = eg[eg.apply(lambda r: as_event_id(r) == node, axis=1)]
            event_name = row_match.iloc[0].event_name if not row_match.empty else node.replace("NAME:", "")
            compact_names[node] = compact_event_label(event_name, node)
        nx.draw_networkx_labels(graph, pos, labels=compact_names, ax=ax, font_size=6.3)
        ax.set_xlim(-0.04, 1.04)
        ax.set_ylim(-0.12, 1.12)
        ax.set_title(f"AOP {aop_id}", fontsize=12, weight="bold", pad=7)

    # Show representative ChEMBL drug-gene associations as dashed, arrowless links.
    # Selection is by most frequent mapped gene in the retained ChEMBL claims per drug.
    ax = fig.add_subplot(grid[4, 0])
    ax.axis("off")
    chem = claims[(claims.source_database == "ChEMBL") & (claims.target_gene_symbol.astype(str).str.strip() != "")]
    x_centers = [0.1 + i * 0.2 for i in range(5)]
    for x, drug in zip(x_centers, DRUGS):
        subset = chem[chem.compound_name == drug]
        top_genes = subset.target_gene_symbol.value_counts().head(2).index.tolist()
        ax.text(x, 0.88, DRUG_LABELS[drug], ha="center", va="center", fontsize=9, weight="bold",
                transform=ax.transAxes)
        if not top_genes:
            ax.text(x, 0.46, "No mapped ChEMBL gene", ha="center", va="center", fontsize=7,
                    transform=ax.transAxes)
        for j, gene in enumerate(top_genes):
            gx = x + (j - (len(top_genes) - 1) / 2) * 0.07
            ax.plot([x, gx], [0.73, 0.49], transform=ax.transAxes, color="#9b4f96",
                    linestyle="--", linewidth=1.2)
            ax.scatter([gx], [0.46], transform=ax.transAxes, s=55, color="#ead6e8",
                       edgecolors="#7b3f78", zorder=3)
            ax.text(gx, 0.32, gene, ha="center", va="center", fontsize=8,
                    transform=ax.transAxes)
    ax.set_title("Representative ChEMBL Drug–Gene Mappings", fontsize=12, weight="bold", pad=6)

    legend_items = [
        Line2D([0], [0], color="#526579", lw=1.8, linestyle="-", marker=">",
               label="AOP event relationship (KER)"),
        Line2D([0], [0], color="#9b4f96", lw=1.8, linestyle="--",
               label="DB-based drug–gene association"),
    ]
    fig.legend(handles=legend_items, loc="lower center", bbox_to_anchor=(0.5, 0.005),
               ncol=1, frameon=False, fontsize=10, handlelength=2.8)
    fig.suptitle("AOP Event Networks and Database-Based Drug–Gene Mappings",
                 fontsize=17, weight="bold", y=0.99)
    fig.savefig(FIGURES / "fig_aop_db_network_final.png", dpi=240, bbox_inches="tight")
    plt.close(fig)


def write_bottleneck_tables(bottlenecks: pd.DataFrame) -> None:
    csv_path = AUDIT / "bottleneck_kers_en.csv"
    bottlenecks.to_csv(csv_path, index=False, encoding="utf-8")
    md_path = ROOT / "report" / "aop_bottleneck_kers_final.md"
    lines = [
        "# AOP Bottleneck KERs for High-Only Reachability",
        "",
        "A bottleneck KER is a non-High relationship present on every all-tier MIE-to-AO 341 path for that AOP.",
        "",
        "| AOP | KER | Upstream event | Downstream event | Evidence tier | First breakpoint |",
        "|---:|---:|---|---|---|---|",
    ]
    for row in bottlenecks.itertuples(index=False):
        lines.append(
            f"| {row.AOP_ID} | {row.KER_ID} | {row.Upstream_event} | {row.Downstream_event} | "
            f"{row.Evidence_tier} | {'Yes' if row.First_breakpoint_in_all_tier_paths else 'No'} |"
        )
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def copy_english_reviewed_figures() -> None:
    copies = {
        "fig_stage1_screening_revised.png": "fig_stage1_screening_final.png",
        "fig_database_evidence_revised.png": "fig_database_evidence_final.png",
        "fig_pair_evidence_revised.png": "fig_pair_evidence_final.png",
        "fig_clinpgx_revised.png": "fig_clinpgx_final.png",
        "fig_psychiatric_trials_revised.png": "fig_psychiatric_trials_final.png",
    }
    for source, target in copies.items():
        src = FIGURES / source
        if not src.exists():
            raise FileNotFoundError(f"Reviewed source figure not found: {src}")
        shutil.copy2(src, FIGURES / target)


def main() -> None:
    events = pd.read_csv(DATA / "aop_events.csv", dtype=str).fillna("")
    kers = pd.read_csv(DATA / "aop_kers.csv", dtype=str).fillna("")
    claims = pd.read_csv(EXPERIMENT / "evidence_claims.csv", dtype=str).fillna("")
    paths, bottlenecks = calculate_aop_results(events, kers)
    figures_only = "--figures-only" in sys.argv
    if not figures_only:
        copy_english_reviewed_figures()
    save_aop_database_figure(events, kers, claims)
    save_sensitivity_figure(paths)
    if not figures_only:
        write_bottleneck_tables(bottlenecks)
    print("Created English-only final figures and bottleneck tables.")
    for aop_id in AOP_IDS:
        result = paths[aop_id]
        print(f"AOP {aop_id}: all-tier={len(result['all_paths'])}; High-only={len(result['high_paths'])}")
    print(bottlenecks.to_string(index=False))


if __name__ == "__main__":
    main()
