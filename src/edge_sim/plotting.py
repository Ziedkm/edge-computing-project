"""Generate comparison figures from saved edge-simulation summary results."""

from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd

POLICIES_STYLES =  {
    "RR": {
        "color": "#0072B2", 
        "linestyle": "-",
        "marker": "o",
        "label": "RR"
    },
    "JSQ": {
        "color": "#E69F00",
        "linestyle": "--",
        "marker": "s",
        "label": "JSQ"
    },
    "P2C": {
        "color": "#009E73", 
        "linestyle": "-.",
        "marker": "^",
        "label": "P2C"
    },
}

def plot_metrics_vs_arrival_rate(df,mean_col,sd_col,ylabel,title,output_stem):
    if df.empty:
        raise ValueError("Input DataFrame is empty.")
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    ticks = sorted(df["arrival_rate"].unique())
    for policy, style in POLICIES_STYLES.items():
        policy_df = df[df["policy"] == policy].sort_values("arrival_rate")
        if policy_df.empty: continue
        ax.errorbar(
            policy_df["arrival_rate"],
            policy_df[mean_col],
            yerr=policy_df[sd_col],
            color=style["color"],
            linestyle=style["linestyle"],
            marker=style["marker"],
            label=f"{style['label']} (±1 SD)",
            capsize=3,
        )
    ax.set_xticks(ticks)
    ax.set_xlabel("Arrival rate (tasks/s)")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(True, linestyle=":", alpha=0.5)
    ax.legend()
    out_path = Path(output_stem)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    png_path = out_path.with_suffix(".png")
    pdf_path = out_path.with_suffix(".pdf")
    fig.tight_layout()
    fig.savefig(png_path, dpi=300)
    fig.savefig(pdf_path)
    plt.close(fig)
    return [png_path, pdf_path]

def generate_comparison_figures(summary_csv_path,output_dir = "report/figures"):
    df = pd.read_csv(summary_csv_path)
    required_columns = ["arrival_rate", "policy", "mean_response_s", "sd_response_s", "mean_p95_response_s", "sd_p95_response_s","mean_violation_percent", "sd_violation_percent"]
    if not all(col in df.columns for col in required_columns):
        raise ValueError(f"Input CSV must contain the following columns: {required_columns}")
    output_dir = Path(output_dir)
    generated_paths = []
    generated_paths.extend(
        plot_metrics_vs_arrival_rate(
            df,
            "mean_response_s",
            "sd_response_s",
            "Mean Response Time (s)",
            "Mean Response Time vs Arrival Rate",
            output_dir / "mean_response_vs_arrival_rate"
        )
    )
    generated_paths.extend(
        plot_metrics_vs_arrival_rate(
            df,
            "mean_p95_response_s",
            "sd_p95_response_s",
            "Mean P95 Response Time (s)",
            "Mean P95 Response Time vs Arrival Rate",
            output_dir / "mean_p95_response_vs_arrival_rate"
        )
    )
    generated_paths.extend(
        plot_metrics_vs_arrival_rate(
            df,
            "mean_violation_percent",
            "sd_violation_percent",
            "Deadline violation percentage (%)",
            "Deadline Violation Percentage vs. Arrival Rate",
            output_dir / "deadline_violations_vs_arrival_rate"
        )
    )
    return generated_paths
