import torch
import torch.nn as nn
import torch.nn.functional as F

class BayesianLinear(nn.Module):
    """
    Bayesian linear layer with weight uncertainty
    """
    
    def __init__(self, in_features, out_features):
        super(BayesianLinear, self).__init__()
        
        # Weight mean and log variance
        self.weight_mu = nn.Parameter(torch.Tensor(out_features, in_features).normal_(0, 0.1))
        self.weight_log_sigma = nn.Parameter(torch.Tensor(out_features, in_features).normal_(-5, 0.1))
        
        # Bias mean and log variance
        self.bias_mu = nn.Parameter(torch.Tensor(out_features).normal_(0, 0.1))
        self.bias_log_sigma = nn.Parameter(torch.Tensor(out_features).normal_(-5, 0.1))
    
    def forward(self, x):
        """
        Sample weights from distribution and forward pass
        """
        # Sample weights
        weight_epsilon = torch.randn_like(self.weight_mu)
        weight = self.weight_mu + torch.exp(self.weight_log_sigma) * weight_epsilon
        
        # Sample bias
        bias_epsilon = torch.randn_like(self.bias_mu)
        bias = self.bias_mu + torch.exp(self.bias_log_sigma) * bias_epsilon
        
        return F.linear(x, weight, bias)


class BayesianNN(nn.Module):
    """
    Bayesian Neural Network for match prediction with uncertainty
    """
    
    def __init__(self, n_features):
        super(BayesianNN, self).__init__()
        
        self.fc1 = BayesianLinear(n_features, 128)
        self.fc2 = BayesianLinear(128, 64)
        self.fc3 = BayesianLinear(64, 3)
    
    def forward(self, x):
        x = F.relu(self.fc1(x))
        x = F.relu(self.fc2(x))
        x = self.fc3(x)
        return F.softmax(x, dim=-1)
    
    def predict_with_uncertainty(self, x, n_samples=100):
        """
        Monte Carlo sampling to estimate prediction uncertainty
        
        Args:
            x: Input features
            n_samples: Number of forward passes to estimate uncertainty
        
        Returns:
            mean_prediction: Average prediction across samples
            uncertainty: Standard deviation of predictions
        """
        self.train()  # Keep dropout active for sampling
        
        predictions = []
        for _ in range(n_samples):
            with torch.no_grad():
                pred = self.forward(x)
                predictions.append(pred.numpy())
        
        predictions = np.array(predictions)
        
        mean_prediction = predictions.mean(axis=0)
        uncertainty = predictions.std(axis=0)
        
        return mean_prediction, uncertainty


# === Usage ===
def predict_with_confidence(model, match_features):
    """
    Get prediction with confidence intervals
    """
    mean_pred, uncertainty = model.predict_with_uncertainty(
        torch.FloatTensor(match_features),
        n_samples=100
    )
    
    print(f"Prediction: Home={mean_pred[0]:.2%}, Draw={mean_pred[1]:.2%}, Away={mean_pred[2]:.2%}")
    print(f"Uncertainty: Home=±{uncertainty[0]:.2%}, Draw=±{uncertainty[1]:.2%}, Away=±{uncertainty[2]:.2%}")
    
    # High uncertainty = unreliable prediction
    if uncertainty.max() > 0.15:
        print("⚠️ HIGH UNCERTAINTY - Consider covering multiple outcomes")
    else:
        print("✅ LOW UNCERTAINTY - Model is confident")