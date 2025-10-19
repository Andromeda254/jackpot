from scipy.optimize import minimize
from sklearn.metrics import log_loss

def optimize_ensemble_weights(models, X_val, y_val):
    """
    Find optimal weights for ensemble using validation set
    """
    # Get predictions from all models
    xgb_pred = models['xgboost'].predict(xgb.DMatrix(X_val))
    lgb_pred = models['lightgbm'].predict(X_val)
    rf_pred = models['random_forest'].predict_proba(X_val)
    lr_model, lr_scaler = models['logistic']
    lr_pred = lr_model.predict_proba(lr_scaler.transform(X_val))
    
    all_preds = [xgb_pred, lgb_pred, rf_pred, lr_pred]
    
    def objective(weights):
        """Minimize log loss"""
        weights = weights / weights.sum()  # Normalize
        ensemble_pred = np.average(all_preds, axis=0, weights=weights)
        return log_loss(y_val, ensemble_pred)
    
    # Initial guess: equal weights
    initial_weights = np.array([0.25, 0.25, 0.25, 0.25])
    
    # Constraints: weights must sum to 1 and be non-negative
    constraints = ({'type': 'eq', 'fun': lambda w: w.sum() - 1})
    bounds = [(0, 1) for _ in range(4)]
    
    result = minimize(
        objective,
        initial_weights,
        method='SLSQP',
        bounds=bounds,
        constraints=constraints
    )
    
    optimal_weights = result.x
    
    print("Optimal weights:")
    print(f"XGBoost: {optimal_weights[0]:.3f}")
    print(f"LightGBM: {optimal_weights[1]:.3f}")
    print(f"Random Forest: {optimal_weights[2]:.3f}")
    print(f"Logistic: {optimal_weights[3]:.3f}")
    
    return optimal_weights