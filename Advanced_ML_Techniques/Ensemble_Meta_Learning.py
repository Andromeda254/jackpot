class MetaLearner:
    """
    Learns to combine predictions from multiple models optimally
    """
    
    def __init__(self, base_models):
        """
        Args:
            base_models: Dict of {'model_name': model}
        """
        self.base_models = base_models
        self.meta_model = None
    
    def generate_meta_features(self, X, y_true=None):
        """
        Generate meta-features from base model predictions
        
        Meta-features include:
        - Each model's prediction
        - Agreement between models
        - Confidence levels
        - Match characteristics
        """
        meta_features = []
        
        for match_idx in range(len(X)):
            match_features = X[match_idx]
            
            # Get predictions from all base models
            predictions = {}
            for name, model in self.base_models.items():
                pred = model.predict_proba(match_features.reshape(1, -1))[0]
                predictions[name] = pred
            
            # Meta-features for this match
            meta_feat = []
            
            # 1. All base model predictions
            for name in sorted(self.base_models.keys()):
                meta_feat.extend(predictions[name])
            
            # 2. Model agreement metrics
            pred_matrix = np.array([predictions[name] for name in sorted(self.base_models.keys())])
            
            # Standard deviation across models (disagreement)
            meta_feat.append(pred_matrix.std(axis=0).mean())
            
            # Entropy (uncertainty)
            avg_pred = pred_matrix.mean(axis=0)
            entropy = -np.sum(avg_pred * np.log(avg_pred + 1e-10))
            meta_feat.append(entropy)
            
            # Maximum agreement (all models agree)
            max_agreement = np.max([
                np.sum([p[i] for p in predictions.values()]) 
                for i in range(3)
            ]) / len(self.base_models)
            meta_feat.append(max_agreement)
            
            # 3. Match characteristics that affect model reliability
            meta_feat.append(match_features['is_derby'])  # Derbies are unpredictable
            meta_feat.append(match_features['odds_entropy'])  # Market uncertainty
            meta_feat.append(match_features['position_difference'])  # Strength gap
            
            meta_features.append(meta_feat)
        
        return np.array(meta_features)
    
    def train_meta_model(self, X_train, y_train, X_val, y_val):
        """
        Train meta-model to learn optimal combination
        """
        # Generate meta-features
        X_meta_train = self.generate_meta_features(X_train, y_train)
        X_meta_val = self.generate_meta_features(X_val, y_val)
        
        # Train meta-model (can be any model)
        from sklearn.linear_model import LogisticRegression
        
        self.meta_model = LogisticRegression(
            multi_class='multinomial',
            max_iter=1000,
            C=0.1  # Regularization
        )
        
        self.meta_model.fit(X_meta_train, y_train)
        
        # Evaluate
        meta_accuracy = self.meta_model.score(X_meta_val, y_val)
        
        # Compare to base models
        print("Meta-Model Performance:")
        print(f"  Meta-Model Accuracy: {meta_accuracy:.3f}")
        
        for name, model in self.base_models.items():
            base_accuracy = model.score(X_val, y_val)
            print(f"  {name} Accuracy: {base_accuracy:.3f}")
    
    def predict(self, X):
        """
        Meta-learned prediction
        """
        X_meta = self.generate_meta_features(X)
        return self.meta_model.predict_proba(X_meta)
    
    def explain_prediction(self, match_features):
        """
        Explain which models influenced the final prediction
        """
        # Get individual predictions
        individual_preds = {}
        for name, model in self.base_models.items():
            pred = model.predict_proba(match_features.reshape(1, -1))[0]
            individual_preds[name] = pred
        
        # Get meta prediction
        X_meta = self.generate_meta_features([match_features])
        meta_pred = self.meta_model.predict_proba(X_meta)[0]
        
        # Explain
        print("Individual Model Predictions:")
        for name, pred in individual_preds.items():
            print(f"  {name}: Home={pred[0]:.2%}, Draw={pred[1]:.2%}, Away={pred[2]:.2%}")
        
        print(f"\nMeta-Model (Combined): Home={meta_pred[0]:.2%}, Draw={meta_pred[1]:.2%}, Away={meta_pred[2]:.2%}")
        
        # Model weights (if using linear meta-model)
        if hasattr(self.meta_model, 'coef_'):
            print("\nModel Influence:")
            # This shows which model the meta-learner trusts most
            # (simplified - actual calculation more complex)


# === Usage Example ===
base_models = {
    'xgboost': xgb_model,
    'lstm': lstm_model,
    'gnn': gnn_model,
    'neural_net': nn_model,
    'bayesian': bayesian_model
}

meta = MetaLearner(base_models)
meta.train_meta_model(X_train, y_train, X_val, y_val)

# Make prediction
prediction = meta.predict(new_match_features)
meta.explain_prediction(new_match_features)