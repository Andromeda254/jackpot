from sklearn.metrics import accuracy_score, log_loss, classification_report

def evaluate_models(models, X_test, y_test):
    """
    Compare individual model performance
    """
    results = {}
    
    for name, model in models.items():
        if name == 'xgboost':
            pred_proba = model.predict(xgb.DMatrix(X_test))
            pred = np.argmax(pred_proba, axis=1)
        elif name == 'lightgbm':
            pred_proba = model.predict(X_test)
            pred = np.argmax(pred_proba, axis=1)
        elif name == 'random_forest':
            pred_proba = model.predict_proba(X_test)
            pred = model.predict(X_test)
        else:  # logistic
            model_obj, scaler = model
            X_scaled = scaler.transform(X_test)
            pred_proba = model_obj.predict_proba(X_scaled)
            pred = model_obj.predict(X_scaled)
        
        results[name] = {
            'accuracy': accuracy_score(y_test, pred),
            'log_loss': log_loss(y_test, pred_proba)
        }
    
    return pd.DataFrame(results).T

def feature_importance_analysis(models):
    """
    Analyze which features are most important
    """
    # XGBoost feature importance
    xgb_importance = models['xgboost'].get_score(importance_type='gain')
    
    # LightGBM feature importance
    lgb_importance = models['lightgbm'].feature_importance(importance_type='gain')
    
    # Random Forest feature importance
    rf_importance = models['random_forest'].feature_importances_
    
    # Combine and rank
    # ... visualization code
    
    return importance_df