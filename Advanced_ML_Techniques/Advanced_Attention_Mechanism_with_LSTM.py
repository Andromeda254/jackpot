class AttentionLSTM:
    """
    LSTM with attention - focuses on most relevant past matches
    
    Intuition: Not all past matches are equally important.
    Recent matches matter more, but that big derby 5 matches ago might still be relevant.
    Attention learns which matches to focus on.
    """
    
    def build_model_with_attention(self, sequence_length, n_features):
        """
        LSTM with attention layer
        """
        # Input
        inputs = layers.Input(shape=(sequence_length, n_features))
        
        # LSTM layer that returns sequences
        lstm_out = layers.LSTM(
            128, 
            return_sequences=True,
            name='lstm'
        )(inputs)
        
        # === Attention Mechanism ===
        # Calculate attention scores for each time step
        attention_scores = layers.Dense(1, activation='tanh', name='attention_scores')(lstm_out)
        attention_weights = layers.Softmax(axis=1, name='attention_weights')(attention_scores)
        
        # Apply attention weights
        context_vector = layers.Multiply(name='context')([lstm_out, attention_weights])
        context_vector = layers.Lambda(lambda x: tf.reduce_sum(x, axis=1))(context_vector)
        
        # Dense layers
        x = layers.Dense(64, activation='relu')(context_vector)
        x = layers.Dropout(0.3)(x)
        outputs = layers.Dense(3, activation='softmax')(x)
        
        model = keras.Model(inputs=inputs, outputs=outputs)
        
        model.compile(
            optimizer='adam',
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy']
        )
        
        return model
    
    def visualize_attention(self, model, sequence, match_labels):
        """
        Visualize which past matches the model focuses on
        """
        import matplotlib.pyplot as plt
        
        # Get attention layer
        attention_model = keras.Model(
            inputs=model.input,
            outputs=model.get_layer('attention_weights').output
        )
        
        # Get attention weights for this sequence
        attention_weights = attention_model.predict(sequence.reshape(1, -1, sequence.shape[-1]))[0]
        
        # Plot
        plt.figure(figsize=(12, 6))
        plt.bar(range(len(attention_weights)), attention_weights.flatten())
        plt.xticks(range(len(match_labels)), match_labels, rotation=45, ha='right')
        plt.ylabel('Attention Weight')
        plt.title('Which Past Matches Does the Model Focus On?')
        plt.tight_layout()
        plt.show()