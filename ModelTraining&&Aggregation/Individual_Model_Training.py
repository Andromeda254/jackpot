import os
import glob
from datetime import datetime

import numpy as np
import pandas as pd
try:
    import xgboost as xgb
except Exception:
    xgb = None
import lightgbm as lgb
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import TimeSeriesSplit
from sklearn.preprocessing import StandardScaler
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import log_loss

class ModelTrainer:
    def __init__(self, X_train, y_train, X_val, y_val):
        self.X_train = X_train
        self.y_train = y_train
        self.X_val = X_val
        self.y_val = y_val
        self.models = {}
    
    def train_xgboost(self):
        """
        XGBoost - often the best performer
        """
        if xgb is None:
            raise ImportError("xgboost is not installed. Install it or use train_lightgbm().")
        params = {
            'objective': 'multi:softprob',
            'num_class': 3,
            'max_depth': 6,
            'learning_rate': 0.05,
            'subsample': 0.8,
            'colsample_bytree': 0.8,
            'min_child_weight': 3,
            'gamma': 0.1,
            'reg_alpha': 0.1,
            'reg_lambda': 1.0,
            'eval_metric': 'mlogloss',
            'seed': 42
        }
        
        dtrain = xgb.DMatrix(self.X_train, label=self.y_train)
        dval = xgb.DMatrix(self.X_val, label=self.y_val)
        
        model = xgb.train(
            params,
            dtrain,
            num_boost_round=500,
            evals=[(dval, 'validation')],
            early_stopping_rounds=50,
            verbose_eval=False
        )
        
        self.models['xgboost'] = model
        return model
    
    def train_lightgbm(self):
        """
        LightGBM - fast and efficient
        """
        params = {
            'objective': 'multiclass',
            'num_class': 3,
            'metric': 'multi_logloss',
            'boosting_type': 'gbdt',
            'num_leaves': 31,
            'learning_rate': 0.05,
            'feature_fraction': 0.8,
            'bagging_fraction': 0.8,
            'bagging_freq': 5,
            'min_child_samples': 20,
            'lambda_l1': 0.1,
            'lambda_l2': 1.0,
            'seed': 42
        }
        
        train_data = lgb.Dataset(self.X_train, label=self.y_train)
        val_data = lgb.Dataset(self.X_val, label=self.y_val, reference=train_data)
        
        model = lgb.train(
            params,
            train_data,
            num_boost_round=500,
            valid_sets=[val_data],
            callbacks=[lgb.early_stopping(50), lgb.log_evaluation(0)]
        )
        
        self.models['lightgbm'] = model
        return model
    
    def train_random_forest(self):
        """
        Random Forest - robust baseline
        """
        model = RandomForestClassifier(
            n_estimators=300,
            max_depth=15,
            min_samples_split=20,
            min_samples_leaf=10,
            max_features='sqrt',
            bootstrap=True,
            n_jobs=-1,
            random_state=42
        )
        
        model.fit(self.X_train, self.y_train)
        self.models['random_forest'] = model
        return model
    
    def train_logistic(self):
        """
        Logistic Regression - linear baseline
        """
        # Scale features for logistic regression
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(self.X_train)
        
        model = LogisticRegression(
            multi_class='multinomial',
            solver='lbfgs',
            max_iter=1000,
            C=1.0,
            random_state=42
        )
        
        model.fit(X_train_scaled, self.y_train)
        self.models['logistic'] = (model, scaler)
        return model
    
    def train_all_models(self):
        """
        Train all models
        """
        print("Training XGBoost...")
        self.train_xgboost()
        
        print("Training LightGBM...")
        self.train_lightgbm()
        
        print("Training Random Forest...")
        self.train_random_forest()
        
        print("Training Logistic Regression...")
        self.train_logistic()
        
        return self.models


# ------------------- New utilities: dataset loader, splits, calibration, baseline -------------------

KEY_COLS = ["league", "match_date", "home_team", "away_team"]


def _read_feature_csv(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    # Try to standardize common key names
    cols = {c.lower(): c for c in df.columns}
    # Ensure date parsed
    for cand in ["match_date", "date"]:
        if cand in df.columns:
            df[cand] = pd.to_datetime(df[cand], errors="coerce")
    # Normalize expected key columns casing
    rename_map = {}
    for k in KEY_COLS:
        if k not in df.columns:
            low = k
            # attempt find by case-insensitive
            for c in df.columns:
                if c.lower() == low:
                    rename_map[c] = k
    if rename_map:
        df = df.rename(columns=rename_map)
    return df


def load_feature_matrix(feature_dir: str, targets_csv: str, use_proxy_labels: bool = True) -> tuple[pd.DataFrame, pd.Series, pd.DataFrame]:
    """
    Merge all feature CSVs in feature_dir with a targets CSV on KEY_COLS.
    targets_csv must contain KEY_COLS + 'result' in {'H','D','A'}.
    Returns X, y, meta (meta includes KEY_COLS and match_date for splits).
    """
    base = pd.read_csv(targets_csv)
    # Standardize columns
    base = base.rename(columns={"Date": "match_date"}) if "Date" in base.columns else base
    if "match_date" in base.columns:
        base["match_date"] = pd.to_datetime(base["match_date"], errors="coerce")
    # If matches CSV like football_odds_table.csv
    if "Date/Time" in base.columns and "Match" in base.columns:
        current_year = datetime.now().year
        base["match_date"] = pd.to_datetime(base["Date/Time"].astype(str) + f"/{current_year}", format="%d/%m, %H:%M/%Y", errors="coerce")
        teams = base["Match"].astype(str).str.split(" vs ", n=1, expand=True)
        base["home_team"] = teams[0].str.strip()
        base["away_team"] = teams[1].str.strip()
        # If league not present, default unknown
        if "League" not in base.columns and "league" not in base.columns:
            base["league"] = "UNKNOWN"
        else:
            base["league"] = base.get("League", base.get("league"))

        # Create proxy result from odds columns if true labels are not present and allowed
        if use_proxy_labels and "result" not in base.columns and all(col in base.columns for col in ["1","X","2"]):
            # implied probabilities (unnormalized ok for argmax)
            with np.errstate(divide='ignore', invalid='ignore'):
                p1 = 1.0 / pd.to_numeric(base["1"], errors="coerce")
                px = 1.0 / pd.to_numeric(base["X"], errors="coerce")
                p2 = 1.0 / pd.to_numeric(base["2"], errors="coerce")
            probs = np.vstack([p1.values, px.values, p2.values]).T
            # handle rows with NaNs by filling with small eps
            probs = np.where(np.isnan(probs), 0.0, probs)
            cls = probs.argmax(axis=1)  # 0=H,1=D,2=A
            inv_map = {0:"H", 1:"D", 2:"A"}
            base["result"] = pd.Series(cls).map(inv_map)

    # Keep only keys and target if present
    keep_cols = [c for c in KEY_COLS if c in base.columns]
    if "result" in base.columns:
        keep_cols.append("result")
    base = base[keep_cols].dropna(subset=[c for c in keep_cols if c != "result"]).copy()

    # Merge all features
    merged = base.copy()
    for path in glob.glob(os.path.join(feature_dir, "*.csv")):
        try:
            fdf = _read_feature_csv(path)
            if all(k in fdf.columns for k in KEY_COLS):
                # avoid duplicate columns
                dupes = [c for c in fdf.columns if c in merged.columns and c not in KEY_COLS]
                fdf = fdf.drop(columns=dupes)
                merged = merged.merge(fdf, on=KEY_COLS, how="left")
        except Exception:
            continue

    # Build y
    if "result" in merged.columns:
        mapping = {"H": 0, "D": 1, "A": 2}
        y = merged["result"].map(mapping)
    else:
        y = pd.Series(index=merged.index, dtype=int)

    # Drop non-feature cols from X
    X = merged.drop(columns=[c for c in ["result"] if c in merged.columns])
    meta = X[KEY_COLS].copy()
    feat_cols = [c for c in X.columns if c not in KEY_COLS]
    X = X[feat_cols]
    # Basic imputation
    X = X.apply(pd.to_numeric, errors="ignore")
    for c in X.columns:
        if pd.api.types.is_numeric_dtype(X[c]):
            X[c] = X[c].fillna(X[c].median())
    return X, y, meta


def generate_time_series_splits(meta: pd.DataFrame, n_splits: int = 5) -> list[tuple[np.ndarray, np.ndarray]]:
    """
    Rolling-origin splits based on sorted match_date in meta.
    Returns list of (train_idx, val_idx).
    """
    dates = meta["match_date"].values.astype("datetime64[ns]")
    order = np.argsort(dates)
    n = len(order)
    splits = []
    # Create contiguous chunks
    fold_sizes = np.full(n_splits + 1, n // (n_splits + 1))
    fold_sizes[: n % (n_splits + 1)] += 1
    boundaries = np.cumsum(fold_sizes)
    # Rolling: train = up to boundary[i], val = boundary[i]:boundary[i+1]
    for i in range(n_splits):
        train_end = boundaries[i]
        val_end = boundaries[i + 1]
        tr = order[:train_end]
        va = order[train_end:val_end]
        if len(tr) > 0 and len(va) > 0:
            splits.append((tr, va))
    return splits


def calibrate_probs_isotonic(val_probs: np.ndarray, y_true: np.ndarray) -> np.ndarray:
    """
    Fit one-vs-rest isotonic regression per class on validation predictions.
    Returns calibrated probabilities (renormalized to sum=1).
    """
    K = val_probs.shape[1]
    calibrated = np.zeros_like(val_probs, dtype=float)
    for k in range(K):
        ir = IsotonicRegression(out_of_bounds="clip")
        y_bin = (y_true == k).astype(int)
        try:
            calibrated[:, k] = ir.fit_predict(val_probs[:, k], y_bin)
        except Exception:
            calibrated[:, k] = val_probs[:, k]
    # Renormalize
    s = calibrated.sum(axis=1, keepdims=True)
    s[s == 0] = 1.0
    return calibrated / s


def train_lightgbm_baseline_from_outputs(feature_dir: str,
                                         targets_csv: str,
                                         n_splits: int = 5,
                                         lgb_params: dict | None = None,
                                         use_proxy_labels: bool = True) -> dict:
    """
    End-to-end LightGBM baseline: load features, make rolling splits, train with early stopping,
    calibrate with isotonic per fold, and return OOF metrics and models.
    """
    X, y, meta = load_feature_matrix(feature_dir, targets_csv, use_proxy_labels=use_proxy_labels)
    # Filter rows with targets
    idx_has_y = y.notna()
    Xy = X[idx_has_y].reset_index(drop=True)
    yy = y[idx_has_y].astype(int).reset_index(drop=True)
    if len(yy) == 0:
        raise ValueError("No labels found in targets_csv. Provide a 'result' column or enable proxy labels.")
    metam = meta[idx_has_y].reset_index(drop=True)

    params = {
        'objective': 'multiclass',
        'num_class': 3,
        'metric': 'multi_logloss',
        'boosting_type': 'gbdt',
        'num_leaves': 31,
        'learning_rate': 0.05,
        'feature_fraction': 0.8,
        'bagging_fraction': 0.8,
        'bagging_freq': 5,
        'min_child_samples': 20,
        'lambda_l1': 0.1,
        'lambda_l2': 1.0,
        'seed': 42
    }
    if lgb_params:
        params.update(lgb_params)

    splits = generate_time_series_splits(metam, n_splits=n_splits)
    oof = np.zeros((len(Xy), 3), dtype=float)
    models = []
    fold_logs = []

    for i, (tr, va) in enumerate(splits):
        X_tr, X_va = Xy.iloc[tr], Xy.iloc[va]
        y_tr, y_va = yy.iloc[tr], yy.iloc[va]
        dtrain = lgb.Dataset(X_tr, label=y_tr)
        dval = lgb.Dataset(X_va, label=y_va, reference=dtrain)
        model = lgb.train(
            params,
            dtrain,
            num_boost_round=2000,
            valid_sets=[dval],
            callbacks=[lgb.early_stopping(100), lgb.log_evaluation(0)]
        )
        raw = model.predict(X_va, num_iteration=model.best_iteration)
        cal = calibrate_probs_isotonic(np.asarray(raw), y_va.values)
        oof[va] = cal
        ll = log_loss(y_va, cal, labels=[0,1,2])
        fold_logs.append({"fold": i, "val_logloss": ll, "n_va": len(va)})
        models.append(model)

    overall_ll = log_loss(yy, oof, labels=[0,1,2])
    return {
        "models": models,
        "oof_probs": oof,
        "oof_logloss": overall_ll,
        "fold_logs": fold_logs,
        "meta": metam,
        "features": Xy.columns.tolist(),
    }