import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

def save_chart(fig, folder, filename):
    fig.tight_layout()
    fig.savefig(folder / filename, dpi=125)
    plt.close(fig)

def generate(folder, kind, metrics):
    (folder / f"{kind}_metrics.json").write_text(json.dumps(metrics, indent=2, allow_nan=False), encoding="utf-8")
    fig, ax = plt.subplots(figsize=(9, 4))
    features = pd.Series(metrics["feature_importance"]).sort_values()
    ax.barh(features.index, features.values, color="#047857")
    ax.set(xlabel="Random forest impurity importance", title=f"{kind.title()} feature importance")
    save_chart(fig, folder, "feature_importance.png")
    if kind == "regression":
        for key, title in [("actual_vs_predicted", "Holdout actual vs. one-step prediction"),
                           ("forecast", "Recursive 30-day sales forecast")]:
            frame = pd.DataFrame(metrics[key])
            fig, ax = plt.subplots(figsize=(9, 4))
            dates = pd.to_datetime(frame.date)
            for column, color in [("actual", "#064E3B"), ("predicted", "#10B981")]:
                if column in frame:
                    ax.plot(dates, frame[column], label=column.title(), color=color)
            ax.set(ylabel="Revenue (VND)", title=title)
            ax.ticklabel_format(axis="y", style="plain")
            ax.legend()
            fig.autofmt_xdate()
            save_chart(fig, folder, "sales_forecast.png" if key == "forecast" else f"{key}.png")
    else:
        evaluated = metrics["test"]
        fig, ax = plt.subplots(figsize=(7, 5))
        sns.heatmap(evaluated["confusion_matrix"], annot=True, fmt="d", cmap="Greens", ax=ax,
                    xticklabels=evaluated["labels"], yticklabels=evaluated["labels"])
        ax.set(xlabel="Predicted class", ylabel="Actual class", title="Chronological test confusion matrix")
        save_chart(fig, folder, "confusion_matrix.png")
        pd.DataFrame(evaluated["report"]).transpose().to_csv(folder / "classification_report.csv",
                                                            index_label="label")
