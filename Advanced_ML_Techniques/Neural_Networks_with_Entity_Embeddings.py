import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
import numpy as np
import pandas as pd

class EmbeddingNeuralNetwork:
    """
    Neural Network with learned team embeddings
    """
    
    def __init__(self, n_teams, n_leagues, embedding_dim=16):
        self.n_teams = n_teams
        self.n_leagues = n_leagues
        self.embedding_dim = embedding_dim
        self.model = None
        self.team_encoder = None
        self.league_encoder = None
    
    def build_model(self, n_numeric_features):
        """
        Build neural network with multiple embedding layers
        """
        
        # === Input Layers ===
        # Categorical inputs
        home_team_input = keras.Input(shape=(1,), name='home_team', dtype='int32')
        away_team_input = keras.Input(shape=(1,), name='away_team', dtype='int32')
        league_input = keras.Input(shape=(1,), name='league', dtype='int32')
        
        # Numeric features input
        numeric_input = keras.Input(shape=(n_numeric_features,), name='numeric_features')
        
        # === Embedding Layers ===
        # Team embeddings - learn representations of each team
        team_embedding = layers.Embedding(
            input_dim=self.n_teams,
            output_dim=self.embedding_dim,
            embeddings_initializer='glorot_uniform',
            embeddings_regularizer=keras.regularizers.l2(1e-5),
            name='team_embedding'
        )
        
        # Apply embedding to both home and away teams
        home_embedded = layers.Flatten()(team_embedding(home_team_input))
        away_embedded = layers.Flatten()(team_embedding(away_team_input))
        
        # League embedding - capture league characteristics
        league_embedding = layers.Embedding(
            input_dim=self.n_leagues,
            output_dim=8,  # Smaller dimension for leagues
            embeddings_initializer='glorot_uniform',
            name='league_embedding'
        )
        league_embedded = layers.Flatten()(league_embedding(league_input))
        
        # === Feature Interactions ===
        # Learn team interaction patterns (how teams match up)
        team_interaction = layers.Multiply(name='team_interaction')([
            home_embedded, away_embedded
        ])
        
        # Difference vector (capturing strength differential)
        team_difference = layers.Subtract(name='team_difference')([
            home_embedded, away_embedded
        ])
        
        # === Combine All Features ===
        combined = layers.Concatenate(name='combine_all')([
            home_embedded,           # Home team representation
            away_embedded,           # Away team representation
            team_interaction,        # How teams interact
            team_difference,         # Strength differential
            league_embedded,         # League context
            numeric_input           # Traditional features
        ])
        
        # === Deep Neural Network ===
        # First block
        x = layers.Dense(256, name='dense1')(combined)
        x = layers.BatchNormalization(name='bn1')(x)
        x = layers.Activation('relu', name='relu1')(x)
        x = layers.Dropout(0.3, name='dropout1')(x)
        
        # Second block
        x = layers.Dense(128, name='dense2')(x)
        x = layers.BatchNormalization(name='bn2')(x)
        x = layers.Activation('relu', name='relu2')(x)
        x = layers.Dropout(0.3, name='dropout2')(x)
        
        # Third block
        x = layers.Dense(64, name='dense3')(x)
        x = layers.BatchNormalization(name='bn3')(x)
        x = layers.Activation('relu', name='relu3')(x)
        x = layers.Dropout(0.2, name='dropout3')(x)
        
        # === Output Layers ===
        # Multi-task learning: Predict multiple targets
        
        # 1. Match result (Home/Draw/Away)
        result_output = layers.Dense(
            3, 
            activation='softmax', 
            name='result'
        )(x)
        
        # 2. Total goals (regression)
        goals_output = layers.Dense(
            1, 
            activation='relu', 
            name='total_goals'
        )(x)
        
        # 3. Goal difference (regression)
        goal_diff_output = layers.Dense(
            1, 
            activation='linear', 
            name='goal_difference'
        )(x)
        
        # === Build Model ===
        model = keras.Model(
            inputs=[home_team_input, away_team_input, league_input, numeric_input],
            outputs=[result_output, goals_output, goal_diff_output],
            name='soccer_prediction_network'
        )
        
        # === Compile with Multiple Losses ===
        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=0.001),
            loss={
                'result': 'categorical_crossentropy',
                'total_goals': 'mse',
                'goal_difference': 'mse'
            },
            loss_weights={
                'result': 1.0,        # Primary task
                'total_goals': 0.3,   # Auxiliary task
                'goal_difference': 0.3  # Auxiliary task
            },
            metrics={
                'result': ['accuracy'],
                'total_goals': ['mae'],
                'goal_difference': ['mae']
            }
        )
        
        self.model = model
        return model
    
    def prepare_data(self, matches_df):
        """
        Prepare data for neural network
        """
        from sklearn.preprocessing import LabelEncoder
        
        # Encode teams
        self.team_encoder = LabelEncoder()
        all_teams = pd.concat([matches_df['home_team'], matches_df['away_team']]).unique()
        self.team_encoder.fit(all_teams)
        
        # Encode leagues
        self.league_encoder = LabelEncoder()
        self.league_encoder.fit(matches_df['league'].unique())
        
        # Prepare inputs
        home_teams = self.team_encoder.transform(matches_df['home_team'])
        away_teams = self.team_encoder.transform(matches_df['away_team'])
        leagues = self.league_encoder.transform(matches_df['league'])
        
        # Numeric features (all your engineered features)
        numeric_features = matches_df[self.get_numeric_columns(matches_df)].values
        
        # Prepare targets
        result_mapping = {'H': 0, 'D': 1, 'A': 2}
        results = matches_df['result'].map(result_mapping)
        results_categorical = keras.utils.to_categorical(results, num_classes=3)
        
        total_goals = matches_df['home_score'] + matches_df['away_score']
        goal_difference = matches_df['home_score'] - matches_df['away_score']
        
        return {
            'inputs': {
                'home_team': home_teams,
                'away_team': away_teams,
                'league': leagues,
                'numeric_features': numeric_features
            },
            'outputs': {
                'result': results_categorical,
                'total_goals': total_goals.values,
                'goal_difference': goal_difference.values
            }
        }
    
    def train(self, train_data, val_data, epochs=100):
        """
        Train the neural network
        """
        # Callbacks
        callbacks = [
            # Early stopping
            keras.callbacks.EarlyStopping(
                monitor='val_result_accuracy',
                patience=15,
                restore_best_weights=True,
                mode='max'
            ),
            
            # Reduce learning rate on plateau
            keras.callbacks.ReduceLROnPlateau(
                monitor='val_loss',
                factor=0.5,
                patience=5,
                min_lr=1e-6,
                verbose=1
            ),
            
            # Model checkpointing
            keras.callbacks.ModelCheckpoint(
                'best_model.h5',
                monitor='val_result_accuracy',
                save_best_only=True,
                mode='max'
            )
        ]
        
        # Train
        history = self.model.fit(
            train_data['inputs'],
            train_data['outputs'],
            validation_data=(val_data['inputs'], val_data['outputs']),
            epochs=epochs,
            batch_size=64,
            callbacks=callbacks,
            verbose=1
        )
        
        return history
    
    def predict(self, home_team, away_team, league, numeric_features):
        """
        Make prediction for a single match
        """
        # Encode inputs
        home_encoded = self.team_encoder.transform([home_team])[0]
        away_encoded = self.team_encoder.transform([away_team])[0]
        league_encoded = self.league_encoder.transform([league])[0]
        
        # Prepare input
        inputs = {
            'home_team': np.array([home_encoded]),
            'away_team': np.array([away_encoded]),
            'league': np.array([league_encoded]),
            'numeric_features': numeric_features.reshape(1, -1)
        }
        
        # Predict
        result_probs, total_goals, goal_diff = self.model.predict(inputs, verbose=0)
        
        return {
            'result_probabilities': {
                'home': result_probs[0][0],
                'draw': result_probs[0][1],
                'away': result_probs[0][2]
            },
            'predicted_total_goals': total_goals[0][0],
            'predicted_goal_difference': goal_diff[0][0]
        }
    
    def visualize_embeddings(self):
        """
        Visualize learned team embeddings using t-SNE
        """
        from sklearn.manifold import TSNE
        import matplotlib.pyplot as plt
        
        # Extract embedding weights
        embedding_layer = self.model.get_layer('team_embedding')
        embeddings = embedding_layer.get_weights()[0]
        
        # Reduce to 2D using t-SNE
        tsne = TSNE(n_components=2, random_state=42)
        embeddings_2d = tsne.fit_transform(embeddings)
        
        # Plot
        plt.figure(figsize=(15, 10))
        plt.scatter(embeddings_2d[:, 0], embeddings_2d[:, 1], alpha=0.6)
        
        # Label some teams
        teams = self.team_encoder.classes_
        for i, team in enumerate(teams[:20]):  # Label first 20
            plt.annotate(team, (embeddings_2d[i, 0], embeddings_2d[i, 1]))
        
        plt.title('Team Embeddings Visualization')
        plt.xlabel('Dimension 1')
        plt.ylabel('Dimension 2')
        plt.show()
    
    def get_similar_teams(self, team_name, top_k=5):
        """
        Find teams with similar embeddings (similar playing style/strength)
        """
        from sklearn.metrics.pairwise import cosine_similarity
        
        # Get team embedding
        team_idx = self.team_encoder.transform([team_name])[0]
        embedding_layer = self.model.get_layer('team_embedding')
        embeddings = embedding_layer.get_weights()[0]
        
        team_embedding = embeddings[team_idx].reshape(1, -1)
        
        # Calculate similarity to all teams
        similarities = cosine_similarity(team_embedding, embeddings)[0]
        
        # Get top-k similar
        similar_indices = np.argsort(similarities)[::-1][1:top_k+1]  # Exclude self
        
        similar_teams = []
        for idx in similar_indices:
            similar_teams.append({
                'team': self.team_encoder.classes_[idx],
                'similarity': similarities[idx]
            })
        
        return similar_teams
    
    def get_numeric_columns(self, df):
        """Helper to get numeric feature columns"""
        exclude = ['home_team', 'away_team', 'league', 'result', 'home_score', 'away_score']
        return [col for col in df.columns if col not in exclude and df[col].dtype in ['float64', 'int64']]


# === Usage Example ===
def example_usage():
    # Load your data
    matches_df = pd.read_csv('matches.csv')
    
    # Initialize model
    n_teams = matches_df['home_team'].nunique() + matches_df['away_team'].nunique()
    n_leagues = matches_df['league'].nunique()
    
    model = EmbeddingNeuralNetwork(
        n_teams=n_teams,
        n_leagues=n_leagues,
        embedding_dim=16
    )
    
    # Prepare data
    data = model.prepare_data(matches_df)
    
    # Split train/val
    split_idx = int(len(matches_df) * 0.8)
    train_data = {
        'inputs': {k: v[:split_idx] for k, v in data['inputs'].items()},
        'outputs': {k: v[:split_idx] for k, v in data['outputs'].items()}
    }
    val_data = {
        'inputs': {k: v[split_idx:] for k, v in data['inputs'].items()},
        'outputs': {k: v[split_idx:] for k, v in data['outputs'].items()}
    }
    
    # Build and train
    model.build_model(n_numeric_features=train_data['inputs']['numeric_features'].shape[1])
    history = model.train(train_data, val_data, epochs=100)
    
    # Make prediction
    prediction = model.predict(
        home_team='Manchester United',
        away_team='Liverpool',
        league='Premier League',
        numeric_features=np.array([...])  # Your engineered features
    )
    
    print(prediction)