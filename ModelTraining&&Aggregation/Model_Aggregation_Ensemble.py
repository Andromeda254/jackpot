class EnsemblePredictor:
    def __init__(self, models):
        self.models = models
        self.weights = None
    
    def simple_average(self, X):
        """
        Simple averaging of predictions
        """
        predictions = []
        
        # XGBoost
        dtest = xgb.DMatrix(X)
        predictions.append(self.models['xgboost'].predict(dtest))
        
        # LightGBM
        predictions.append(self.models['lightgbm'].predict(X))
        
        # Random Forest
        predictions.append(self.models['random_forest'].predict_proba(X))
        
        # Logistic Regression
        model, scaler = self.models['logistic']
        X_scaled = scaler.transform(X)
        predictions.append(model.predict_proba(X_scaled))
        
        # Average
        avg_predictions = np.mean(predictions, axis=0)
        return avg_predictions
    
    def weighted_average(self, X, weights=None):
        """
        Weighted averaging based on validation performance
        """
        if weights is None:
            # Default weights (tune these based on validation)
            weights = {
                'xgboost': 0.35,
                'lightgbm': 0.35,
                'random_forest': 0.20,
                'logistic': 0.10
            }
        
        predictions = []
        model_weights = []
        
        # XGBoost
        dtest = xgb.DMatrix(X)
        predictions.append(self.models['xgboost'].predict(dtest))
        model_weights.append(weights['xgboost'])
        
        # LightGBM
        predictions.append(self.models['lightgbm'].predict(X))
        model_weights.append(weights['lightgbm'])
        
        # Random Forest
        predictions.append(self.models['random_forest'].predict_proba(X))
        model_weights.append(weights['random_forest'])
        
        # Logistic
        model, scaler = self.models['logistic']
        X_scaled = scaler.transform(X)
        predictions.append(model.predict_proba(X_scaled))
        model_weights.append(weights['logistic'])
        
        # Weighted average
        weighted_preds = np.average(predictions, axis=0, weights=model_weights)
        return weighted_preds
    
    def stacking_ensemble(self, X_train, y_train, X_val, y_val, X_test):
        """
        Stacking: Use meta-model to combine predictions
        """
        # Get base model predictions on validation set
        val_predictions = []
        
        # XGBoost
        dval = xgb.DMatrix(X_val)
        val_predictions.append(self.models['xgboost'].predict(dval))
        
        # LightGBM
        val_predictions.append(self.models['lightgbm'].predict(X_val))
        
        # Random Forest
        val_predictions.append(self.models['random_forest'].predict_proba(X_val))
        
        # Logistic
        model, scaler = self.models['logistic']
        X_val_scaled = scaler.transform(X_val)
        val_predictions.append(model.predict_proba(X_val_scaled))
        
        # Stack predictions horizontally
        X_meta_train = np.hstack(val_predictions)
        
        # Train meta-model (simple logistic regression)
        meta_model = LogisticRegression(
            multi_class='multinomial',
            solver='lbfgs',
            max_iter=1000
        )
        meta_model.fit(X_meta_train, y_val)
        
        # Get test predictions
        test_predictions = []
        
        dtest = xgb.DMatrix(X_test)
        test_predictions.append(self.models['xgboost'].predict(dtest))
        test_predictions.append(self.models['lightgbm'].predict(X_test))
        test_predictions.append(self.models['random_forest'].predict_proba(X_test))
        X_test_scaled = scaler.transform(X_test)
        test_predictions.append(model.predict_proba(X_test_scaled))
        
        X_meta_test = np.hstack(test_predictions)
        
        # Meta-model predictions
        final_predictions = meta_model.predict_proba(X_meta_test)
        return final_predictions
    
    def dynamic_weighting(self, X, match_features):
        """
        Adjust weights based on match characteristics
        For example: favor models that handle uncertainty better for derby matches
        """
        base_weights = {
            'xgboost': 0.35,
            'lightgbm': 0.35,
            'random_forest': 0.20,
            'logistic': 0.10
        }
        
        # If it's a derby (high uncertainty)
        if match_features.get('is_derby', 0) == 1:
            # Give more weight to Random Forest (more robust to noise)
            base_weights['random_forest'] = 0.30
            base_weights['xgboost'] = 0.30
            base_weights['lightgbm'] = 0.30
            base_weights['logistic'] = 0.10
        
        # If betting odds show high confidence (low entropy)
        if match_features.get('odds_entropy', 1.0) < 1.2:
            # Trust gradient boosting models more
            base_weights['xgboost'] = 0.40
            base_weights['lightgbm'] = 0.40
            base_weights['random_forest'] = 0.15
            base_weights['logistic'] = 0.05
        
        return self.weighted_average(X, base_weights)