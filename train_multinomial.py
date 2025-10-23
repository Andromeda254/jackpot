import os
import glob
import pandas as pd
import numpy as np
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import log_loss, accuracy_score
from sklearn.calibration import CalibratedClassifierCV

HIST_DIR = os.path.join("Feature_Engineering", "outputs")
PRED_PATH = os.path.join("Matches_to_Predict", "soccer_matches.csv")
OUT_PATH = os.path.join("Feature_Engineering", "outputs", "predictions_multinomial.csv")

REQ_TARGET_COLS = {"Date", "HomeTeam", "AwayTeam"}


def parse_date(series: pd.Series) -> pd.Series:
    # Many inputs formatted like 15/08/2025
    return pd.to_datetime(series, dayfirst=True, errors="coerce")


def add_temporal_features(df: pd.DataFrame) -> pd.DataFrame:
    # Derive pre-match time features from Date/Time (no leakage)
    if "Date" in df.columns:
        d = parse_date(df["Date"]) if df["Date"].dtype == object else pd.to_datetime(df["Date"], errors="coerce")
        df["Month"] = d.dt.month.astype("Int64")
        df["Weekday"] = d.dt.weekday.astype("Int64")
    else:
        df["Month"] = pd.Series(pd.NA, index=df.index, dtype="Int64")
        df["Weekday"] = pd.Series(pd.NA, index=df.index, dtype="Int64")
    if "Time" in df.columns:
        # Expect formats like 19:30
        try:
            hh = df["Time"].astype(str).str.split(":").str[0].astype(float)
            df["KickoffHour"] = hh.astype("Int64")
        except Exception:
            df["KickoffHour"] = pd.Series(pd.NA, index=df.index, dtype="Int64")
    else:
        df["KickoffHour"] = pd.Series(pd.NA, index=df.index, dtype="Int64")
    return df


def add_extra_odds_features(df: pd.DataFrame, prefix: str) -> pd.DataFrame:
    pH = df.get(f"{prefix}_p_H")
    pD = df.get(f"{prefix}_p_D")
    pA = df.get(f"{prefix}_p_A")
    if pH is None or pD is None or pA is None:
        return df
    probs = pd.concat([pH, pD, pA], axis=1)
    probs.columns = ["H", "D", "A"]
    s = probs.sum(axis=1)
    probs_norm = probs.div(s.replace(0, np.nan), axis=0)
    # Entropy
    ent = -(probs_norm.clip(1e-12, 1.0) * np.log(probs_norm.clip(1e-12, 1.0))).sum(axis=1)
    df[f"{prefix}_entropy"] = ent
    # Max/min and spread
    df[f"{prefix}_max_p"] = probs_norm.max(axis=1)
    df[f"{prefix}_min_p"] = probs_norm.min(axis=1)
    df[f"{prefix}_p_spread"] = df[f"{prefix}_max_p"] - df[f"{prefix}_min_p"]
    # Pairwise differences
    df[f"{prefix}_pH_minus_pA"] = probs_norm["H"] - probs_norm["A"]
    df[f"{prefix}_pH_minus_pD"] = probs_norm["H"] - probs_norm["D"]
    df[f"{prefix}_pA_minus_pD"] = probs_norm["A"] - probs_norm["D"]
    # Favorite and margin
    fav_prob = probs_norm.max(axis=1)
    runner_prob = probs_norm.apply(lambda r: np.partition(r.values, -2)[-2] if np.isfinite(r.values).all() else np.nan, axis=1)
    df[f"{prefix}_fav_prob"] = fav_prob
    df[f"{prefix}_runner_prob"] = runner_prob
    df[f"{prefix}_prob_margin"] = fav_prob - runner_prob
    return df


def select_odds_columns(df: pd.DataFrame):
    # Prefer averaged odds if present, else Bet365
    if {"AvgH", "AvgD", "AvgA"}.issubset(df.columns):
        return df["AvgH"], df["AvgD"], df["AvgA"], "avg"
    if {"B365H", "B365D", "B365A"}.issubset(df.columns):
        return df["B365H"], df["B365D"], df["B365A"], "b365"
    # Fallback: try general odds columns used by other pipelines
    for trio in [("odds_home", "odds_draw", "odds_away"), ("Home_Win_Odds", "Draw_Odds", "Away_Win_Odds")]:
        if set(trio).issubset(df.columns):
            return df[trio[0]], df[trio[1]], df[trio[2]], "generic"
    raise ValueError("No suitable odds columns found in training dataframe.")


def add_odds_features_from_series(df: pd.DataFrame, oh: pd.Series, od: pd.Series, oa: pd.Series, prefix: str):
    odds = pd.concat({"H": oh, "D": od, "A": oa}, axis=1)
    probs = 1.0 / odds.replace({0: np.nan})
    s = probs.sum(axis=1)
    for c in ["H", "D", "A"]:
        p = probs[c] / s
        df[f"{prefix}_p_{c}"] = p
        # clip to prevent inf in logits
        p_clip = p.clip(1e-6, 1 - 1e-6)
        df[f"{prefix}_logit_{c}"] = np.log(p_clip / (1 - p_clip))
    df[f"{prefix}_overround"] = s - 1.0
    return df


def load_historical_table() -> pd.DataFrame:
    files = sorted(glob.glob(os.path.join(HIST_DIR, "*.csv")))
    # Restrict to user-specified league files only
    whitelist_basenames = {
        "D1 (1).csv",
        "E0 (1).csv",
        "F1.csv",
        "I1.csv",
        "SP1.csv",
    }
    files = [p for p in files if os.path.basename(p) in whitelist_basenames]
    if not files:
        raise RuntimeError(
            "No historical CSVs found matching whitelist {" + ", ".join(sorted(whitelist_basenames)) + "} in Feature_Engineering/outputs/."
        )
    frames = []
    for path in files:
        try:
            tmp = pd.read_csv(path)
        except Exception:
            continue
        cols = set(tmp.columns)
        # Must have base keys
        base_ok = REQ_TARGET_COLS.issubset(cols)
        # Target: FTR or goals
        has_ftr = "FTR" in cols
        has_goals = {"FTHG", "FTAG"}.issubset(cols)
        if base_ok and (has_ftr or has_goals):
            # Normalize column names to a common schema
            df = tmp.copy()
            df["Date"] = parse_date(df["Date"]) if np.issubdtype(df["Date"].dtype, np.object_) or df["Date"].dtype == object else pd.to_datetime(df["Date"], errors="coerce")
            # League/Div
            if "Div" in df.columns:
                df["League"] = df["Div"]
            elif "league" in df.columns:
                df["League"] = df["league"]
            else:
                df["League"] = ""
            # Target
            if has_ftr:
                df["Result"] = df["FTR"].astype(str).str.upper().map({"H": "H", "D": "D", "A": "A"})
            else:
                df["Result"] = np.where(df["FTHG"] > df["FTAG"], "H", np.where(df["FTHG"] < df["FTAG"], "A", "D"))
            # Odds features
            try:
                oh, od, oa, pref = select_odds_columns(df)
                df = add_odds_features_from_series(df, oh, od, oa, prefix=pref)
                df = add_extra_odds_features(df, pref)
                # Also keep raw odds under standard names
                df["Home_Win_Odds"] = oh
                df["Draw_Odds"] = od
                df["Away_Win_Odds"] = oa
            except ValueError:
                # Skip if no usable odds columns
                continue
            # Add temporal features
            df = add_temporal_features(df)
            frames.append(df[[
                "Date", "League", "HomeTeam", "AwayTeam", "Result",
                "Home_Win_Odds", "Draw_Odds", "Away_Win_Odds",
                "Month", "Weekday", "KickoffHour",
                # engineered (prefix-agnostic union)
                *[c for c in df.columns if c.endswith(tuple([
                    "_p_H", "_p_D", "_p_A", "_logit_H", "_logit_D", "_logit_A", "_overround",
                    "_entropy", "_max_p", "_min_p", "_p_spread", "_pH_minus_pA", "_pH_minus_pD", "_pA_minus_pD",
                    "_fav_prob", "_runner_prob", "_prob_margin"
                ]))]
            ]].dropna(subset=["Date", "HomeTeam", "AwayTeam", "Result"]))
    if not frames:
        raise RuntimeError("No suitable historical CSVs found with keys and target in Feature_Engineering/outputs/.")
    hist = pd.concat(frames, ignore_index=True)
    hist = hist.sort_values("Date").reset_index(drop=True)
    # De-duplicate if multiple rows per match_id exist
    hist = hist.drop_duplicates(subset=["Date", "HomeTeam", "AwayTeam", "League"], keep="last")
    return hist


def build_pipeline(num_cols: list[str], cat_cols: list[str], solver: str = "lbfgs") -> Pipeline:
    pre = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=10), cat_cols),
            ("num", StandardScaler(with_mean=False), num_cols),
        ],
        remainder="drop",
        sparse_threshold=0.3,
    )
    clf = LogisticRegression(
        multi_class="multinomial",
        class_weight="balanced",
        solver=solver,
        max_iter=2000,
        C=1.0,
        n_jobs=None,
    )
    return Pipeline(steps=[("pre", pre), ("clf", clf)])


def evaluate_time_split(pipe: Pipeline, X: pd.DataFrame, y: pd.Series, dates: pd.Series, n_splits: int = 5):
    # Split by temporal order using TimeSeriesSplit
    order = np.argsort(dates.values)
    X = X.iloc[order]
    y = y.iloc[order]
    tscv = TimeSeriesSplit(n_splits=n_splits)
    logs, accs = [], []
    for fold, (tr, te) in enumerate(tscv.split(X)):
        pipe.fit(X.iloc[tr], y.iloc[tr])
        proba = pipe.predict_proba(X.iloc[te])
        y_pred = pipe.classes_[proba.argmax(axis=1)]
        logs.append(log_loss(y.iloc[te], proba, labels=pipe.classes_))
        accs.append(accuracy_score(y.iloc[te], y_pred))
        print(f"Fold {fold+1}: logloss={logs[-1]:.4f} acc={accs[-1]:.4f}")
    print(f"CV mean logloss={np.mean(logs):.4f} +/- {np.std(logs):.4f}")
    print(f"CV mean acc   ={np.mean(accs):.4f} +/- {np.std(accs):.4f}")


def prepare_prediction_table() -> pd.DataFrame:
    pred = pd.read_csv(PRED_PATH)
    # Normalize columns to training schema
    rename_map = {
        "Home_Team": "HomeTeam",
        "Away_Team": "AwayTeam",
        "League": "League",
        "Home_Win_Odds": "Home_Win_Odds",
        "Draw_Odds": "Draw_Odds",
        "Away_Win_Odds": "Away_Win_Odds",
    }
    pred = pred.rename(columns=rename_map)
    # Parse date
    if "Date" in pred.columns:
        pred["Date"] = parse_date(pred["Date"]) if pred["Date"].dtype == object else pd.to_datetime(pred["Date"], errors="coerce")
    else:
        pred["Date"] = pd.NaT
    # Add temporal features
    pred = add_temporal_features(pred)
    # Add engineered odds-based features with prefixes that training may expect
    # Generic prediction prefix (not used by training, but kept for reference)
    pred = add_odds_features_from_series(
        pred,
        pred["Home_Win_Odds"], pred["Draw_Odds"], pred["Away_Win_Odds"],
        prefix="pred",
    )
    # Prefixes commonly produced during training selection
    for pref in ("avg", "b365", "generic"):
        try:
            pred = add_odds_features_from_series(
                pred,
                pred["Home_Win_Odds"], pred["Draw_Odds"], pred["Away_Win_Odds"],
                prefix=pref,
            )
            pred = add_extra_odds_features(pred, pref)
        except Exception:
            pass
    # Merge Odds API consensus if available; use to override avg_* probs
    try:
        api_path = os.path.join("Feature_Engineering", "outputs", "odds_api_features.csv")
        if os.path.exists(api_path):
            api_df = pd.read_csv(api_path)
            # take latest snapshot per match
            api_df["timestamp"] = pd.to_datetime(api_df["timestamp"], errors="coerce")
            api_latest = api_df.sort_values("timestamp").groupby(["league", "home_team", "away_team"], as_index=False).tail(1)
            # normalize names for merge
            pred_key = pred.copy()
            pred_key["_lk_league"] = pred_key["League"].astype(str).str.strip().str.lower()
            pred_key["_lk_home"] = pred_key["HomeTeam"].astype(str).str.strip().str.lower()
            pred_key["_lk_away"] = pred_key["AwayTeam"].astype(str).str.strip().str.lower()
            api_latest["_lk_league"] = api_latest["league"].astype(str).str.strip().str.lower()
            api_latest["_lk_home"] = api_latest["home_team"].astype(str).str.strip().str.lower()
            api_latest["_lk_away"] = api_latest["away_team"].astype(str).str.strip().str.lower()
            pred = pred_key.merge(api_latest, on=["_lk_league", "_lk_home", "_lk_away"], how="left", suffixes=("", "_api"))
            # If consensus probs exist, map onto avg_* and recompute extras
            for col_p, tgt in [("cons_pH_mean", "avg_p_H"), ("cons_pD_mean", "avg_p_D"), ("cons_pA_mean", "avg_p_A")]:
                if col_p in pred.columns:
                    pred[tgt] = pred[col_p].where(pred[col_p].notna(), pred.get(tgt))
            # Recompute dependent odds features for 'avg'
            if set(["avg_p_H", "avg_p_D", "avg_p_A"]).issubset(pred.columns):
                # Recreate logits and overround from updated avg_p_*
                s = pred["avg_p_H"].fillna(0) + pred["avg_p_D"].fillna(0) + pred["avg_p_A"].fillna(0)
                s = s.replace(0, np.nan)
                for c, pser in zip(["H", "D", "A"], [pred["avg_p_H"], pred["avg_p_D"], pred["avg_p_A"]]):
                    p_clip = pser.clip(1e-6, 1 - 1e-6)
                    pred[f"avg_logit_{c}"] = np.log(p_clip / (1 - p_clip))
                pred["avg_overround"] = s - 1.0
                pred = add_extra_odds_features(pred, "avg")
    except Exception:
        pass
    return pred


def main(solver: str = "lbfgs"):
    if solver not in ("lbfgs", "saga"):
        raise ValueError("solver must be one of: lbfgs, saga")

    print("Loading historical data...")
    hist = load_historical_table()

    # Define feature columns: odds + engineered
    engineered_cols = [
        c for c in hist.columns if c.endswith(tuple([
            "_p_H", "_p_D", "_p_A", "_logit_H", "_logit_D", "_logit_A", "_overround",
            "_entropy", "_max_p", "_min_p", "_p_spread", "_pH_minus_pA", "_pH_minus_pD", "_pA_minus_pD",
            "_fav_prob", "_runner_prob", "_prob_margin"
        ]))
    ]
    # Numeric features: odds and engineered
    num_cols = ["Home_Win_Odds", "Draw_Odds", "Away_Win_Odds", *engineered_cols]
    # Categorical features: team, league, temporal buckets
    cat_cols = ["HomeTeam", "AwayTeam", "League", "Month", "Weekday", "KickoffHour"]

    # Train/validate
    X = hist[cat_cols + num_cols].copy()
    y = hist["Result"].copy()
    dates = hist["Date"].copy()

    print("Evaluating with time-based CV...")
    pipe = build_pipeline(num_cols=num_cols, cat_cols=cat_cols, solver=solver)
    # Optional probability calibration
    calibrate = os.getenv("CALIBRATE", "false").lower() in ("1", "true", "yes")
    cal_method = os.getenv("CAL_METHOD", "sigmoid").lower()  # 'sigmoid' or 'isotonic'
    if calibrate:
        # Wrap the entire preprocessing+model pipeline for calibration using time-aware CV
        pipe = CalibratedClassifierCV(estimator=pipe, method=cal_method, cv=TimeSeriesSplit(n_splits=3))
    evaluate_time_split(pipe, X, y, dates)

    # Fit on full history
    print("Fitting on full history...")
    pipe.fit(X, y)

    # Predict upcoming matches
    print("Preparing prediction table...")
    pred_df = prepare_prediction_table()
    # Ensure all expected numeric columns exist (if some engineered names differ)
    for c in num_cols:
        if c not in pred_df.columns:
            pred_df[c] = np.nan
    Xp = pred_df[cat_cols + num_cols]

    proba = pipe.predict_proba(Xp)
    classes = list(pipe.classes_)
    # Ensure order H, D, A for output columns
    idx_H = classes.index("H") if "H" in classes else None
    idx_D = classes.index("D") if "D" in classes else None
    idx_A = classes.index("A") if "A" in classes else None

    out = pred_df[["Date", "Time" if "Time" in pred_df.columns else "Date", "League", "HomeTeam", "AwayTeam"]].copy()
    out = out.rename(columns={"HomeTeam": "Home_Team", "AwayTeam": "Away_Team"})
    if idx_H is not None:
        out["P_HomeWin"] = proba[:, idx_H]
    if idx_D is not None:
        out["P_Draw"] = proba[:, idx_D]
    if idx_A is not None:
        out["P_AwayWin"] = proba[:, idx_A]
    # Normalize in case some class missing (rare)
    probs = out[[c for c in ["P_HomeWin", "P_Draw", "P_AwayWin"] if c in out.columns]].values
    row_sum = probs.sum(axis=1, keepdims=True)
    with np.errstate(invalid='ignore'):
        probs_norm = np.divide(probs, row_sum, out=np.zeros_like(probs), where=row_sum>0)
    for i, c in enumerate(["P_HomeWin", "P_Draw", "P_AwayWin"]):
        if c in out.columns:
            out[c] = probs_norm[:, i]

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    out.to_csv(OUT_PATH, index=False)
    print(f"Saved predictions to {OUT_PATH}")


if __name__ == "__main__":
    # Choose solver via env var SOLVER if set, else default to lbfgs
    solver = os.getenv("SOLVER", "lbfgs").lower()
    main(solver)
