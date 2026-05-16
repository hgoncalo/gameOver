from past_algorithm import formula
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_score
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import joblib
import json
import os

def find_best_config(rf_probs, xgb_probs, lr_probs, y_test, target):
    best_win_rate = 0
    best_config = {}
    threshold = 0.6 if target == 'was_over15' else 0.555 # Fixed Threshold based on graph analysis
    
    for w_rf in np.linspace(0.2, 0.6, 5):
        for w_xgb in np.linspace(0.2, 0.6, 5):
            w_lr = 1.0 - w_rf - w_xgb
            if w_lr < 0: continue
            combined = (rf_probs * w_rf) + (xgb_probs * w_xgb) + (lr_probs * w_lr)
            preds = (combined >= threshold).astype(int)
            
            if sum(preds) < 50: continue
            wr = precision_score(y_test, preds, zero_division=0)
            if wr > best_win_rate:
                best_win_rate = wr
                best_config = {
                    'weights': [w_rf, w_xgb, w_lr],
                    'threshold': threshold,
                    'win_rate': wr,
                    'bets': sum(preds)
                }
    return best_config

def plot_threshold_analysis(combined_proba, y_test, target, threshold):
    analysis_df = pd.DataFrame(
    {
        'prob': combined_proba,
        'real': y_test.values
    })

    plt.hist(analysis_df[analysis_df['real'] == 1]['prob'], bins=20, alpha=0.5, label='Green')
    plt.hist(analysis_df[analysis_df['real'] == 0]['prob'], bins=20, alpha=0.5, label='Red')
    plt.axvline(threshold, color='r', linestyle='dashed', linewidth=1)
    plt.title(f"Confidence Distribution - {target}")
    plt.legend()
    plt.show()
    return


def train_model():
    features = ['hometeam_AG', 'awayteam_AG', 'hometeam_AGC', 'awayteam_AGC', 'hometeam_RB', 'awayteam_RB', 'DB']
    targets = ['was_over15', 'was_over25']

    for target in targets:
        data = formula('over15', 100, 0, 3) if target == 'was_over15' else formula('over25', 10, 0, 10)
        x = data[features]
        y = data['label']
        x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.2, shuffle=False)
        
        scaler = StandardScaler()
        x_train_scaled = scaler.fit_transform(x_train)
        x_test_scaled = scaler.transform(x_test)

        if target == 'was_over15':
            # RF (500 / 3) | XGB (7 / 0.5) | LR (0.1)
            rf_model = RandomForestClassifier(n_estimators=500, max_depth=3, class_weight='balanced', random_state=42, n_jobs=-1)
            xgb_model = XGBClassifier(max_depth=7, learning_rate=0.5, random_state=42, n_jobs=-1)
            lr_model = LogisticRegression(C=0.1, max_iter=500, class_weight='balanced', random_state=42)
        else: 
            # RF (300 / 3) | XGB (4 / 0.5) | LR (0.1)
            rf_model = RandomForestClassifier(n_estimators=300, max_depth=3, class_weight='balanced', random_state=42, n_jobs=-1)
            xgb_model = XGBClassifier(max_depth=4, learning_rate=0.5, random_state=42, n_jobs=-1)
            lr_model = LogisticRegression(C=0.1, max_iter=500, class_weight='balanced', random_state=42)
        
        rf_model.fit(x_train_scaled, y_train)
        xgb_model.fit(x_train_scaled, y_train)
        lr_model.fit(x_train_scaled, y_train)

        # Get the confidence scores instead of binary predictions
        rf_probs = rf_model.predict_proba(x_test_scaled)[:, 1]
        xgb_probs = xgb_model.predict_proba(x_test_scaled)[:, 1]
        lr_probs = lr_model.predict_proba(x_test_scaled)[:, 1]
        config = find_best_config(rf_probs, xgb_probs, lr_probs, y_test, target)
        
        if config:
            w_rf, w_xgb, w_lr = config['weights']
            threshold = config['threshold'] 
            combined_proba = (rf_probs * w_rf) + (xgb_probs * w_xgb) + (lr_probs * w_lr)
            final_predictions = (combined_proba >= threshold).astype(int)
        else:
            continue

        win_rate = precision_score(y_test, final_predictions, zero_division=0)
        cm = confusion_matrix(y_test, final_predictions)
        won_bets = cm[1][1]
        lost_bets = cm[0][1]
        total_bets = won_bets + lost_bets

        print(f"\n --- {target.upper()} ---")
        print(f"Total Games Analised: {len(y_test)}")
        print(f"Total Bets Made: {total_bets}")
        print(f"Total Bets WON (GREEN): {won_bets}")
        print(f"Total Bets LOST (RED): {lost_bets}")
        print(f"\nWIN RATE: {win_rate:.2%}")

        if target == 'was_over15' and win_rate > 0:
            odd_minima = 100 / (win_rate * 100)
            print(f"Minimum Odd: {odd_minima:.2f}")
        elif target == 'was_over25' and win_rate > 0:
            odd_minima = 100 / (win_rate * 100)
            print(f"Minimum Odd: {odd_minima:.2f}")
        print("-" * 50)
        plot_threshold_analysis(combined_proba, y_test, target, threshold)

        model_path = f"models/{target}"
        if not os.path.exists(model_path):
            os.makedirs(model_path)

        joblib.dump(rf_model, f"{model_path}/rf_model.joblib")
        joblib.dump(xgb_model, f"{model_path}/xgb_model.joblib")
        joblib.dump(lr_model, f"{model_path}/lr_model.joblib")
        joblib.dump(scaler, f"{model_path}/scaler.joblib")

        config_data = {
            'w_rf': w_rf,
            'w_xgb': w_xgb,
            'w_lr': w_lr,
            'threshold': threshold
        }
        with open(f"{model_path}/config.json", 'w') as f:
            json.dump(config_data, f)
    return


if __name__ == "__main__":
    train_model()