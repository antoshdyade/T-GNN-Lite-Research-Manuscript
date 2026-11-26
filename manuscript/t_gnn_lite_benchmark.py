import time
import warnings
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.ensemble import (
    RandomForestClassifier,
    IsolationForest,
    HistGradientBoostingClassifier,
)
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
)

warnings.filterwarnings("ignore")


# ==============================================================================
# 1. SYNTHETIC BLOCKCHAIN TRANSACTION GRAPH GENERATOR (Elliptic/Ethereum-like)
# ==============================================================================
def generate_blockchain_graph(
    n_tx: int = 10000,
    n_timesteps: int = 20,
    illicit_ratio: float = 0.04,
    n_features: int = 24,
    seed: int = 42,
):
    rng = np.random.default_rng(seed)
    tx_per_step = n_tx // n_timesteps
    timesteps = np.repeat(np.arange(1, n_timesteps + 1), tx_per_step)

    # Assign ~4% illicit labels with temporal campaign waves
    y = np.zeros(n_tx, dtype=int)
    for t in range(1, n_timesteps + 1):
        idx_t = np.where(timesteps == t)[0]
        p_t = illicit_ratio * (1.0 + 0.15 * np.sin(t * 0.55))
        n_illicit_t = max(1, int(round(len(idx_t) * p_t)))
        chosen = rng.choice(idx_t, size=n_illicit_t, replace=False)
        y[chosen] = 1

    illicit_nodes_by_t = {
        t: np.where((timesteps == t) & (y == 1))[0] for t in range(1, n_timesteps + 1)
    }
    licit_nodes_by_t = {
        t: np.where((timesteps == t) & (y == 0))[0] for t in range(1, n_timesteps + 1)
    }
    all_nodes_by_t = {t: np.where(timesteps == t)[0] for t in range(1, n_timesteps + 1)}

    rows, cols, dts = [], [], []

    # Matched degree distribution across licit and illicit nodes (no degree leak)
    for t in range(1, n_timesteps + 1):
        curr_nodes = all_nodes_by_t[t]
        for v in curr_nodes:
            is_illicit = y[v] == 1
            k_recent = int(rng.integers(1, 3))  # 1-2 recent predecessors (dt in 0..1)
            k_old = int(rng.integers(3, 6)) if t > 5 else 0  # 3-5 historical edges (dt >= 4)

            if not is_illicit:
                recent_pool = np.concatenate(
                    [licit_nodes_by_t[s] for s in range(max(1, t - 1), t + 1)]
                )
                recent_pool = recent_pool[recent_pool != v]
                preds_rec = rng.choice(
                    recent_pool, size=min(k_recent, len(recent_pool)), replace=False
                )
                for u in preds_rec:
                    rows.append(v)
                    cols.append(u)
                    dts.append(t - timesteps[u])

                if k_old > 0:
                    old_pool = np.concatenate(
                        [all_nodes_by_t[s] for s in range(1, t - 3)]
                    )
                    preds_old = rng.choice(
                        old_pool, size=min(k_old, len(old_pool)), replace=False
                    )
                    for u in preds_old:
                        rows.append(v)
                        cols.append(u)
                        dts.append(t - timesteps[u])
            else:
                # Recent peel-chain / co-conspirator flow (dt in 0..1)
                recent_ill = np.concatenate(
                    [illicit_nodes_by_t[s] for s in range(max(1, t - 1), t + 1)]
                )
                recent_ill = recent_ill[recent_ill != v]
                if len(recent_ill) > 0:
                    preds_rec = rng.choice(
                        recent_ill, size=min(k_recent, len(recent_ill)), replace=False
                    )
                    for u in preds_rec:
                        rows.append(v)
                        cols.append(u)
                        dts.append(t - timesteps[u])

                # Aged-UTXO / dormant-wallet camouflage (dt >= 4) from licit pool
                if k_old > 0:
                    old_pool = np.concatenate(
                        [licit_nodes_by_t[s] for s in range(1, t - 3)]
                    )
                    preds_old = rng.choice(
                        old_pool, size=min(k_old, len(old_pool)), replace=False
                    )
                    for u in preds_old:
                        rows.append(v)
                        cols.append(u)
                        dts.append(t - timesteps[u])

    rows = np.array(rows, dtype=np.int32)
    cols = np.array(cols, dtype=np.int32)
    dts = np.array(dts, dtype=np.float64)

    A_unweighted = sparse.csr_matrix(
        (np.ones(len(rows), dtype=np.float64), (rows, cols)), shape=(n_tx, n_tx)
    )
    in_deg = np.asarray(A_unweighted.sum(axis=1)).ravel()
    out_deg = np.asarray(A_unweighted.sum(axis=0)).ravel()

    # Realistic transactional features with temporal concept drift
    X = rng.normal(0.0, 1.0, size=(n_tx, n_features))
    t_norm = (timesteps - 1) / (n_timesteps - 1)

    # Global covariate drift (changing fee market & transaction volumes)
    X[:, 0] += 0.95 * t_norm + 0.25 * np.sin(2.5 * np.pi * t_norm)
    X[:, 1] -= 0.70 * t_norm
    X[:, 2] = np.log1p(in_deg) + rng.normal(0, 0.20, n_tx)
    X[:, 3] = np.log1p(out_deg) + rng.normal(0, 0.20, n_tx)

    illicit_mask = y == 1
    # Individual illicit signal that attenuates under adversarial drift (t >= 15)
    drift_camouflage = np.where(timesteps >= 15, 0.48, 1.0)
    X[illicit_mask, 4] += 1.25 * drift_camouflage[illicit_mask]
    X[illicit_mask, 5] -= 1.20 * drift_camouflage[illicit_mask]
    X[illicit_mask, 6] += 1.00 * drift_camouflage[illicit_mask]

    # Upstream topological/flow signal: 45% of illicit nodes are camouflaged endpoints
    camouflaged = illicit_mask & (rng.random(n_tx) < 0.45)
    signaler = illicit_mask & (~camouflaged)
    X[signaler, 7] += 1.85
    X[signaler, 8] -= 1.75
    X[signaler, 9] += 1.60
    X[camouflaged, 4:7] *= 0.30

    # Zero-day novel typology in test era (t >= 16):
    # Shifts onto features 10..13 with elevated structural variance/norm
    zeroday = illicit_mask & (timesteps >= 16)
    X[zeroday, 10] += 2.35
    X[zeroday, 11] -= 2.20
    X[zeroday, 12] += 2.05
    X[zeroday, 4:10] *= 0.60

    # Correlated background features
    X[:, 14] = 0.5 * X[:, 0] - 0.3 * X[:, 1] + rng.normal(0, 0.85, n_tx)
    X[:, 15] = 0.4 * X[:, 2] + 0.4 * X[:, 3] + rng.normal(0, 0.80, n_tx)

    feature_names = [f"tx_feat_{i}" for i in range(n_features)]
    df = pd.DataFrame(X, columns=feature_names)
    df["timestep"] = timesteps
    df["label"] = y

    return df, X, y, timesteps, rows, cols, dts


# ==============================================================================
# 2. PROPOSED MODEL: T-GNN-Lite
# ==============================================================================
class TGNNLite:
    """
    Temporal Graph-Feature Propagation with Cost-Sensitive Gradient Boosting
    and Subspace Structural Isolation Scoring (T-GNN-Lite).
    """

    def __init__(
        self,
        decay_lambda: float = 0.90,
        use_decay: bool = True,
        use_diffusion: bool = True,
        use_isolation: bool = True,
        use_cost_sensitive: bool = True,
        iso_alpha: float = 0.12,
        random_state: int = 42,
    ):
        self.decay_lambda = decay_lambda
        self.use_decay = use_decay
        self.use_diffusion = use_diffusion
        self.use_isolation = use_isolation
        self.use_cost_sensitive = use_cost_sensitive
        self.iso_alpha = iso_alpha
        self.random_state = random_state

        self.scaler = StandardScaler()
        self.iso_scaler = StandardScaler()
        self.iso_forest = IsolationForest(
            n_estimators=40,
            contamination=0.04,
            max_samples=256,
            random_state=random_state,
            n_jobs=1,
        )
        self.gbdt = HistGradientBoostingClassifier(
            max_iter=180,
            learning_rate=0.05,
            max_leaf_nodes=23,
            min_samples_leaf=20,
            l2_regularization=1.5,
            random_state=random_state,
        )
        self.threshold_ = 0.5

    def _build_causal_transition(
        self, n_nodes: int, rows: np.ndarray, cols: np.ndarray, dts: np.ndarray
    ):
        if self.use_decay:
            weights = np.exp(-self.decay_lambda * dts)
        else:
            weights = np.ones_like(dts, dtype=np.float64)

        W = sparse.csr_matrix((weights, (rows, cols)), shape=(n_nodes, n_nodes))
        row_sums = np.asarray(W.sum(axis=1)).ravel()
        inv_deg = np.where(row_sums > 1e-12, 1.0 / np.maximum(row_sums, 1e-12), 0.0)
        P = sparse.diags(inv_deg) @ W
        return P, row_sums

    def extract_graph_features(
        self, X: np.ndarray, rows: np.ndarray, cols: np.ndarray, dts: np.ndarray
    ):
        n_nodes = X.shape[0]
        if not self.use_diffusion:
            ego_l2 = np.linalg.norm(X, axis=1)
            ego_linf = np.max(np.abs(X), axis=1)
            ego_std = np.std(X, axis=1)
            subspace = np.column_stack([ego_l2, ego_linf, ego_std])
            return X.copy(), subspace

        P, decay_deg = self._build_causal_transition(n_nodes, rows, cols, dts)
        # 1-hop and 2-hop causal temporal-decay feature diffusion
        H1 = P @ X
        H2 = P @ H1
        # Local heterophily / structural discrepancy
        delta_H1 = X - H1

        reach_2hop = P @ decay_deg
        disc_norm_1 = np.linalg.norm(delta_H1, axis=1)
        disc_norm_2 = np.linalg.norm(H1 - H2, axis=1)
        ego_norm = np.linalg.norm(X, axis=1)
        h1_norm = np.linalg.norm(H1, axis=1)
        h2_norm = np.linalg.norm(H2, axis=1)
        disc_linf = np.max(np.abs(delta_H1), axis=1)

        topo_stats = np.column_stack(
            [
                np.log1p(decay_deg),
                np.log1p(reach_2hop),
                disc_norm_1,
                disc_norm_2,
                h1_norm,
                h2_norm,
            ]
        )
        Z = np.hstack([X, H1, H2, delta_H1, topo_stats])
        Z_iso_sub = np.column_stack(
            [
                np.log1p(decay_deg),
                np.log1p(reach_2hop),
                disc_norm_1,
                disc_norm_2,
                ego_norm,
                h1_norm,
                h2_norm,
                disc_linf,
            ]
        )
        return Z, Z_iso_sub

    def _compute_iso_score(self, Z_iso_scaled: np.ndarray) -> np.ndarray:
        raw = -self.iso_forest.decision_function(Z_iso_scaled)
        return 1.0 / (1.0 + np.exp(-5.0 * raw))

    def fit(
        self,
        Z_train: np.ndarray,
        Z_iso_train: np.ndarray,
        y_train: np.ndarray,
        timesteps_train: np.ndarray,
    ):
        Z_scaled = self.scaler.fit_transform(Z_train)
        if self.use_isolation:
            Z_iso_sc = self.iso_scaler.fit_transform(Z_iso_train)
            self.iso_forest.fit(Z_iso_sc)
        else:
            Z_iso_sc = None

        if self.use_cost_sensitive:
            n_pos = np.sum(y_train == 1)
            n_neg = np.sum(y_train == 0)
            # Tempered cost-sensitive weight (gamma = (N_neg / N_pos)^0.30)
            pos_weight = (n_neg / max(1, n_pos)) ** 0.30
            sample_weights = np.where(y_train == 1, pos_weight, 1.0)
        else:
            sample_weights = np.ones(len(y_train), dtype=np.float64)

        self.gbdt.fit(Z_scaled, y_train, sample_weight=sample_weights)

        # Calibrate decision threshold on temporal validation slice (t=12..14)
        # using recall-favoring F_1.25 to account for post-shift probability attenuation
        val_mask = timesteps_train >= (timesteps_train.max() - 2)
        if np.sum(y_train[val_mask] == 1) >= 5:
            z_iso_val = Z_iso_sc[val_mask] if Z_iso_sc is not None else None
            scores_val = self._score_scaled(Z_scaled[val_mask], z_iso_val)
            best_score, best_th = -1.0, 0.35
            beta2 = 1.25 ** 2
            for th in np.linspace(0.10, 0.80, 71):
                preds = (scores_val >= th).astype(int)
                p = precision_score(y_train[val_mask], preds, zero_division=0)
                r = recall_score(y_train[val_mask], preds, zero_division=0)
                f_beta = (1 + beta2) * p * r / max(1e-12, beta2 * p + r)
                if f_beta > best_score:
                    best_score = f_beta
                    best_th = th
            self.threshold_ = float(best_th)
        return self

    def _score_scaled(
        self, Z_scaled: np.ndarray, Z_iso_scaled: np.ndarray = None
    ) -> np.ndarray:
        p_sup = self.gbdt.predict_proba(Z_scaled)[:, 1]
        if self.use_isolation and Z_iso_scaled is not None:
            s_iso = self._compute_iso_score(Z_iso_scaled)
            return (1.0 - self.iso_alpha) * p_sup + self.iso_alpha * s_iso
        return p_sup

    def predict_proba_from_features(
        self, Z: np.ndarray, Z_iso: np.ndarray
    ) -> np.ndarray:
        Z_scaled = self.scaler.transform(Z)
        Z_iso_sc = self.iso_scaler.transform(Z_iso) if self.use_isolation else None
        return self._score_scaled(Z_scaled, Z_iso_sc)


# ==============================================================================
# 3. CALIBRATION & EVALUATION HARNESS
# ==============================================================================
def calibrate_threshold(y_val, scores_val):
    best_score, best_th = -1.0, 0.35
    beta2 = 1.25 ** 2
    for th in np.linspace(0.05, 0.80, 76):
        preds = (scores_val >= th).astype(int)
        p = precision_score(y_val, preds, zero_division=0)
        r = recall_score(y_val, preds, zero_division=0)
        f_beta = (1 + beta2) * p * r / max(1e-12, beta2 * p + r)
        if f_beta > best_score:
            best_score = f_beta
            best_th = th
    return float(best_th)


def compute_metrics(y_true, y_score, threshold=0.5):
    y_pred = (y_score >= threshold).astype(int)
    return {
        "Precision": precision_score(y_true, y_pred, zero_division=0),
        "Recall": recall_score(y_true, y_pred, zero_division=0),
        "F1": f1_score(y_true, y_pred, zero_division=0),
        "ROC-AUC": roc_auc_score(y_true, y_score),
        "PR-AUC": average_precision_score(y_true, y_score),
    }


def main():
    print("=" * 88)
    print("BENCHMARK: ANOMALOUS TRANSACTION DETECTION UNDER TEMPORAL DISTRIBUTION SHIFT")
    print("=" * 88)

    df, X, y, timesteps, rows, cols, dts = generate_blockchain_graph(
        n_tx=10000, n_timesteps=20, illicit_ratio=0.04, n_features=24, seed=42
    )

    train_mask = timesteps <= 14
    test_mask = timesteps >= 15
    val_slice_mask = timesteps[train_mask] >= 12

    print(
        f"Dataset Summary: N={len(y)} | Features={X.shape[1]} | Edges={len(rows)} | "
        f"Overall Illicit={y.mean()*100:.2f}%"
    )
    print(
        f"Temporal Split : Train (t=1..14): N={train_mask.sum()} ({y[train_mask].sum()} illicit, "
        f"{y[train_mask].mean()*100:.2f}%) | "
        f"Test (t=15..20): N={test_mask.sum()} ({y[test_mask].sum()} illicit, "
        f"{y[test_mask].mean()*100:.2f}%)"
    )
    print("-" * 88)

    X_train, y_train = X[train_mask], y[train_mask]
    X_test, y_test = X[test_mask], y[test_mask]
    n_test = len(y_test)

    scaler_tab = StandardScaler()
    X_train_sc = scaler_tab.fit_transform(X_train)
    X_test_sc = scaler_tab.transform(X_test)

    results = []

    # Baseline 1: Random Forest (RF)
    rf = RandomForestClassifier(
        n_estimators=200,
        max_depth=16,
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=1,
    )
    rf.fit(X_train, y_train)
    th_rf = calibrate_threshold(
        y_train[val_slice_mask], rf.predict_proba(X_train[val_slice_mask])[:, 1]
    )
    latencies = []
    for _ in range(5):
        t0 = time.perf_counter()
        rf_scores = rf.predict_proba(X_test)[:, 1]
        latencies.append((time.perf_counter() - t0) * 1000.0 / (n_test / 1000.0))
    m_rf = compute_metrics(y_test, rf_scores, threshold=th_rf)
    m_rf["Latency (ms/1k)"] = np.median(latencies)
    m_rf["Model"] = "Random Forest (RF)"
    results.append(m_rf)

    # Baseline 2: Isolation Forest (Unsupervised)
    iso = IsolationForest(
        n_estimators=150, contamination=0.04, max_samples=512, random_state=42, n_jobs=1
    )
    iso.fit(X_train_sc)
    val_iso = 1.0 / (1.0 + np.exp(-5.0 * (-iso.decision_function(X_train_sc[val_slice_mask]))))
    th_iso = calibrate_threshold(y_train[val_slice_mask], val_iso)
    latencies = []
    for _ in range(5):
        t0 = time.perf_counter()
        raw_iso = -iso.decision_function(X_test_sc)
        iso_scores = 1.0 / (1.0 + np.exp(-5.0 * raw_iso))
        latencies.append((time.perf_counter() - t0) * 1000.0 / (n_test / 1000.0))
    m_iso = compute_metrics(y_test, iso_scores, threshold=th_iso)
    m_iso["Latency (ms/1k)"] = np.median(latencies)
    m_iso["Model"] = "Isolation Forest (Unsup.)"
    results.append(m_iso)

    # Baseline 3: Neural MLP / Autoencoder-style Bottleneck Classifier
    mlp = MLPClassifier(
        hidden_layer_sizes=(64, 32, 64),
        activation="relu",
        alpha=1e-3,
        max_iter=150,
        early_stopping=True,
        random_state=42,
    )
    mlp.fit(X_train_sc, y_train)
    th_mlp = calibrate_threshold(
        y_train[val_slice_mask], mlp.predict_proba(X_train_sc[val_slice_mask])[:, 1]
    )
    latencies = []
    for _ in range(5):
        t0 = time.perf_counter()
        mlp_scores = mlp.predict_proba(X_test_sc)[:, 1]
        latencies.append((time.perf_counter() - t0) * 1000.0 / (n_test / 1000.0))
    m_mlp = compute_metrics(y_test, mlp_scores, threshold=th_mlp)
    m_mlp["Latency (ms/1k)"] = np.median(latencies)
    m_mlp["Model"] = "Neural MLP (AE-Bottleneck)"
    results.append(m_mlp)

    # Baseline 4: Standard Gradient Boosted Trees (HistGradientBoosting)
    hgb = HistGradientBoostingClassifier(
        max_iter=180, learning_rate=0.05, max_leaf_nodes=23, random_state=42
    )
    hgb.fit(X_train, y_train)
    th_hgb = calibrate_threshold(
        y_train[val_slice_mask], hgb.predict_proba(X_train[val_slice_mask])[:, 1]
    )
    latencies = []
    for _ in range(5):
        t0 = time.perf_counter()
        hgb_scores = hgb.predict_proba(X_test)[:, 1]
        latencies.append((time.perf_counter() - t0) * 1000.0 / (n_test / 1000.0))
    m_hgb = compute_metrics(y_test, hgb_scores, threshold=th_hgb)
    m_hgb["Latency (ms/1k)"] = np.median(latencies)
    m_hgb["Model"] = "HistGradientBoosting (Std)"
    results.append(m_hgb)

    # Proposed Model: T-GNN-Lite
    tgnn = TGNNLite(
        decay_lambda=0.90,
        use_decay=True,
        use_diffusion=True,
        use_isolation=True,
        use_cost_sensitive=True,
        iso_alpha=0.12,
        random_state=42,
    )
    train_edge_mask = (timesteps[rows] <= 14) & (timesteps[cols] <= 14)
    Z_train_full, Z_iso_train_full = tgnn.extract_graph_features(
        X, rows[train_edge_mask], cols[train_edge_mask], dts[train_edge_mask]
    )
    tgnn.fit(
        Z_train_full[train_mask],
        Z_iso_train_full[train_mask],
        y_train,
        timesteps[train_mask],
    )

    latencies = []
    for _ in range(5):
        t0 = time.perf_counter()
        Z_all, Z_iso_all = tgnn.extract_graph_features(X, rows, cols, dts)
        tgnn_scores = tgnn.predict_proba_from_features(
            Z_all[test_mask], Z_iso_all[test_mask]
        )
        latencies.append((time.perf_counter() - t0) * 1000.0 / (n_test / 1000.0))

    m_tgnn = compute_metrics(y_test, tgnn_scores, threshold=tgnn.threshold_)
    m_tgnn["Latency (ms/1k)"] = np.median(latencies)
    m_tgnn["Model"] = "T-GNN-Lite (Proposed)"
    results.append(m_tgnn)

    df_res = pd.DataFrame(results)[
        ["Model", "Precision", "Recall", "F1", "ROC-AUC", "PR-AUC", "Latency (ms/1k)"]
    ]
    print("\n[TABLE 1] MAIN BENCHMARK COMPARISON (Test Set: t = 15..20)")
    print(df_res.to_string(index=False, float_format=lambda v: f"{v:.4f}"))

    # 4. ABLATION STUDY
    ablation_configs = [
        (
            "T-GNN-Lite (Full Model)",
            dict(use_decay=True, use_diffusion=True, use_isolation=True, use_cost_sensitive=True),
        ),
        (
            "w/o Temporal Decay (lambda=0)",
            dict(use_decay=False, use_diffusion=True, use_isolation=True, use_cost_sensitive=True),
        ),
        (
            "w/o 2-Hop Graph Diffusion",
            dict(use_decay=True, use_diffusion=False, use_isolation=True, use_cost_sensitive=True),
        ),
        (
            "w/o Isolation Scoring (alpha=0)",
            dict(use_decay=True, use_diffusion=True, use_isolation=False, use_cost_sensitive=True),
        ),
        (
            "w/o Cost-Sensitive Loss",
            dict(use_decay=True, use_diffusion=True, use_isolation=True, use_cost_sensitive=False),
        ),
    ]

    ablation_rows = []
    for name, cfg in ablation_configs:
        mdl = TGNNLite(decay_lambda=0.90, iso_alpha=0.12, random_state=42, **cfg)
        Z_tr, Z_iso_tr = mdl.extract_graph_features(
            X, rows[train_edge_mask], cols[train_edge_mask], dts[train_edge_mask]
        )
        mdl.fit(Z_tr[train_mask], Z_iso_tr[train_mask], y_train, timesteps[train_mask])

        lats = []
        for _ in range(5):
            t0 = time.perf_counter()
            Z_te_full, Z_iso_te_full = mdl.extract_graph_features(X, rows, cols, dts)
            sc = mdl.predict_proba_from_features(
                Z_te_full[test_mask], Z_iso_te_full[test_mask]
            )
            lats.append((time.perf_counter() - t0) * 1000.0 / (n_test / 1000.0))

        met = compute_metrics(y_test, sc, threshold=mdl.threshold_)
        met["Latency (ms/1k)"] = np.median(lats)
        met["Variant"] = name
        ablation_rows.append(met)

    df_abl = pd.DataFrame(ablation_rows)[
        ["Variant", "Precision", "Recall", "F1", "ROC-AUC", "PR-AUC", "Latency (ms/1k)"]
    ]
    print("\n[TABLE 2] ABLATION STUDY (Test Set: t = 15..20)")
    print(df_abl.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    print("=" * 88)


if __name__ == "__main__":
    main()
