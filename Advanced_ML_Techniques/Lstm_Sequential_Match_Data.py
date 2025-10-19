import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
import numpy as np

class LSTMSoccerPredictor:
    """
    LSTM for capturing temporal patterns in team form
    """
    
    def __init__(self, sequence_length=10, n_features=15):
        """
        Args:
            sequence_length: How many past matches to look at
            n_features: Features per match (goals, xG, shots, etc.)
        """
        self.sequence_length = sequence_length
        self.n_features = n_features
        self.model = None
    
    def create_sequences(self, matches_df, team):
        """
        Create sequences of recent matches for LSTM
        
        For each match, we create a sequence of the team's previous N matches
        """
        team_matches = matches_df[
            (matches_df['home_team'] == team) | 
            (matches_df['away_team'] == team)
        ].sort_values('date')
        
        sequences = []
        targets = []
        
        for i in range(len(team_matches) - self.sequence_length):
            # Get sequence of past matches
            sequence = team_matches.iloc[i:i+self.sequence_length]
            
            # Next match (target)
            next_match = team_matches.iloc[i+self.sequence_length]
            
            # Extract features for each match in sequence
            sequence_features = []
            for _, match in sequence.iterrows():
                features = self.extract_match_features(match, team)
                sequence_features.append(features)
            
            sequences.append(sequence_features)
            
            # Target: result of next match
            if next_match['home_team'] == team:
                target = 1 if next_match['result'] == 'H' else (0 if next_match['result'] == 'D' else -1)
            else:
                target = 1 if next_match['result'] == 'A' else (0 if next_match['result'] == 'D' else -1)
            
            targets.append(target)
        
        return np.array(sequences), np.array(targets)
    
    def extract_match_features(self, match, team):
        """
        Extract features from a single match for LSTM input
        """
        is_home = match['home_team'] == team
        
        if is_home:
            features = [
                match['home_score'],
                match['away_score'],
                match['home_score'] - match['away_score'],  # Goal difference
                1,  # Home indicator
                match.get('home_xG', 0),
                match.get('home_xGA', 0),
                match.get('home_shots', 0),
                match.get('home_possession', 50),
                match.get('home_corners', 0),
                1 if match['result'] == 'H' else 0,  # Win
                1 if match['result'] == 'D' else 0,  # Draw
                1 if match['result'] == 'A' else 0,  # Loss
                self.calculate_points(match, team, is_home),
                match.get('home_cards', 0),
                1 if match['home_score'] == 0 else 0,  # Failed to score
            ]
        else:
            features = [
                match['away_score'],
                match['home_score'],
                match['away_score'] - match['home_score'],
                0,  # Away indicator
                match.get('away_xG', 0),
                match.get('away_xGA', 0),
                match.get('away_shots', 0),
                match.get('away_possession', 50),
                match.get('away_corners', 0),
                1 if match['result'] == 'A' else 0,  # Win
                1 if match['result'] == 'D' else 0,  # Draw
                1 if match['result'] == 'H' else 0,  # Loss
                self.calculate_points(match, team, is_home),
                match.get('away_cards', 0),
                1 if match['away_score'] == 0 else 0,
            ]
        
        return features
    
    def calculate_points(self, match, team, is_home):
        """Calculate points earned in match"""
        if is_home:
            if match['result'] == 'H': return 3
            elif match['result'] == 'D': return 1
            else: return 0
        else:
            if match['result'] == 'A': return 3
            elif match['result'] == 'D': return 1
            else: return 0
    
    def build_model(self):
        """
        Build LSTM architecture
        """
        model = keras.Sequential([
            # Input layer
            layers.Input(shape=(self.sequence_length, self.n_features)),
            
            # First LSTM layer (returns sequences for stacking)
            layers.LSTM(
                128, 
                return_sequences=True,
                dropout=0.2,
                recurrent_dropout=0.2,
                name='lstm1'
            ),
            
            # Second LSTM layer (returns sequences)
            layers.LSTM(
                64,
                return_sequences=True,
                dropout=0.2,
                recurrent_dropout=0.2,
                name='lstm2'
            ),
            
            # Third LSTM layer (returns final state only)
            layers.LSTM(
                32,
                return_sequences=False,
                dropout=0.2,
                recurrent_dropout=0.2,
                name='lstm3'
            ),
            
            # Dense layers
            layers.Dense(64, activation='relu', name='dense1'),
            layers.Dropout(0.3),
            layers.Dense(32, activation='relu', name='dense2'),
            layers.Dropout(0.2),
            
            # Output layer (3 classes: Win/Draw/Loss from team's perspective)
            layers.Dense(3, activation='softmax', name='output')
        ])
        
        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=0.001),
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy']
        )
        
        self.model = model
        return model
    
    def build_bidirectional_lstm(self):
        """
        Bidirectional LSTM - processes sequence forwards AND backwards
        Useful for understanding context from both past and "future" matches in training
        """
        model = keras.Sequential([
            layers.Input(shape=(self.sequence_length, self.n_features)),
            
            # Bidirectional LSTM layers
            layers.Bidirectional(
                layers.LSTM(128, return_sequences=True, dropout=0.2),
                name='bi_lstm1'
            ),
            layers.Bidirectional(
                layers.LSTM(64, return_sequences=False, dropout=0.2),
                name='bi_lstm2'
            ),
            
            layers.Dense(64, activation='relu'),
            layers.Dropout(0.3),
            layers.Dense(3, activation='softmax')
        ])
        
        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=0.001),
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy']
        )
        
        self.model = model
        return model
    
    def train(self, X_train, y_train, X_val, y_val, epochs=100):
        """
        Train the LSTM
        """
        # Remap targets to 0, 1, 2 for classification
        y_train_mapped = np.where(y_train == -1, 2, y_train)
        y_val_mapped = np.where(y_val == -1, 2, y_val)
        
        callbacks = [
            keras.callbacks.EarlyStopping(
                monitor='val_accuracy',
                patience=20,
                restore_best_weights=True
            ),
            keras.callbacks.ReduceLROnPlateau(
                monitor='val_loss',
                factor=0.5,
                patience=10
            )
        ]
        
        history = self.model.fit(
            X_train, y_train_mapped,
            validation_data=(X_val, y_val_mapped),
            epochs=epochs,
            batch_size=32,
            callbacks=callbacks,
            verbose=1
        )
        
        return history
    
    def predict_team_form(self, recent_matches, team):
        """
        Predict team's form trajectory
        """
        sequence = []
        for match in recent_matches:
            features = self.extract_match_features(match, team)
            sequence.append(features)
        
        # Pad if necessary
        while len(sequence) < self.sequence_length:
            sequence.insert(0, [0] * self.n_features)
        
        sequence = np.array([sequence])
        
        prediction = self.model.predict(sequence, verbose=0)
        
        return {
            'win_prob': prediction[0][0],
            'draw_prob': prediction[0][1],
            'loss_prob': prediction[0][2],
            'form_trend': 'improving' if prediction[0][0] > 0.5 else 'declining'
        }


class MatchPredictor_with_LSTM:
    """
    Combine LSTM form prediction with traditional features
    """
    
    def __init__(self, lstm_model, traditional_model):
        self.lstm_model = lstm_model
        self.traditional_model = traditional_model
    
    def predict(self, home_team_sequence, away_team_sequence, traditional_features):
        """
        Hybrid prediction using both LSTM and traditional model
        """
        # Get LSTM predictions for both teams
        home_form = self.lstm_model.predict_team_form(home_team_sequence, 'home')
        away_form = self.lstm_model.predict_team_form(away_team_sequence, 'away')
        
        # Get traditional model prediction
        traditional_pred = self.traditional_model.predict_proba(traditional_features)
        
        # Combine predictions
        # Method 1: Weighted average
        lstm_pred = self.convert_team_probs_to_match(home_form, away_form)
        combined_pred = 0.6 * traditional_pred + 0.4 * lstm_pred
        
        return combined_pred
    
    def convert_team_probs_to_match(self, home_form, away_form):
        """
        Convert individual team win/draw/loss probs to match outcome probs
        """
        # Simplified logic - you can make this more sophisticated
        home_win_prob = home_form['win_prob'] * (1 - away_form['win_prob'])
        away_win_prob = away_form['win_prob'] * (1 - home_form['win_prob'])
        draw_prob = 1 - home_win_prob - away_win_prob
        
        return np.array([[home_win_prob, draw_prob, away_win_prob]])