import pandas as pd
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.metrics import precision_score
from past_algorithm import fetch_raw_data, generate_ml_dataset

def tune_models():
    raw_df = fetch_raw_data()
    if raw_df.empty: return

    market_configs = {
        'was_over15': {'ewm': 100, 'h2h': 0, 'rb': 3},
        'was_over25': {'ewm': 10,  'h2h': 0, 'rb': 10}
    }

    features = ['hometeam_AG', 'awayteam_AG', 'hometeam_AGC', 'awayteam_AGC', 'hometeam_RB', 'awayteam_RB', 'DB']
    
    rf_depths = [2, 3, 10]
    rf_estimators = [300, 500, 750]
    xgb_depths = [4,7,10]
    xgb_lrs = [0.2, 0.3, 0.5]
    lr_c_values = [0.1]

    for target, config in market_configs.items():
        # Removemos o "was_" porque o past_algorithm espera "over15" ou "over25"
        calc_target = target.replace('was_', '')
        
        # 1. FIX: Passar o argumento `target=calc_target`
        ml_data = generate_ml_dataset(raw_df.copy(), target=calc_target, ewm_span=config['ewm'], h2h_window=config['h2h'], rb_window=config['rb'])
        
        # 2. FIX: Procurar pela coluna 'label' (que é o que o past_algorithm devolve)
        if ml_data.empty or 'label' not in ml_data.columns: 
            continue

        X = ml_data[features]
        y = ml_data['label'] # 3. FIX: A variável y vem da coluna 'label'
        
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, shuffle=False)
        
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        ratio = float(sum(y_train == 0)) / sum(y_train == 1)
        
        best_win_rate = 0
        best_params = {}
        resultados = []

        for rf_d in rf_depths:
            for rf_e in rf_estimators:
                for xgb_d in xgb_depths:
                    for xgb_lr in xgb_lrs:
                        for lr_c in lr_c_values:
                            
                            lr = LogisticRegression(C=lr_c, class_weight='balanced', max_iter=500)
                            lr.fit(X_train_scaled, y_train)
                            pred_lr = lr.predict(X_test_scaled)
                            
                            rf = RandomForestClassifier(n_estimators=rf_e, max_depth=rf_d, class_weight='balanced', random_state=42, n_jobs=-1)
                            rf.fit(X_train_scaled, y_train)
                            pred_rf = rf.predict(X_test_scaled)
                            
                            xgb = XGBClassifier(n_estimators=100, max_depth=xgb_d, learning_rate=xgb_lr, scale_pos_weight=ratio, random_state=42, n_jobs=-1, eval_metric='logloss')
                            xgb.fit(X_train_scaled, y_train)
                            pred_xgb = xgb.predict(X_test_scaled)
                            
                            ensemble_pred = (pred_lr == 1) & (pred_rf == 1) & (pred_xgb == 1)
                            ensemble_pred = ensemble_pred.astype(int)
                            
                            win_rate = precision_score(y_test, ensemble_pred, pos_label=1, zero_division=0)
                            apostas_rec = sum(ensemble_pred == 1)
                            apostas_ganhas = sum((ensemble_pred == 1) & (y_test == 1))
                            
                            resultados.append({
                                'RF (Arvores/Prof)': f"{rf_e} / {rf_d}",
                                'XGB (Prof/LR)': f"{xgb_d} / {xgb_lr}",
                                'LR (C)': lr_c,
                                'Win Rate %': win_rate,
                                'Correct Bets': f"{apostas_ganhas} / {apostas_rec}"
                            })
                            
                            if win_rate > best_win_rate and apostas_rec > 20: 
                                best_win_rate = win_rate
                                best_params = {
                                    'Random Forest': {'n_estimators': rf_e, 'max_depth': rf_d},
                                    'XGBoost': {'max_depth': xgb_d, 'learning_rate': xgb_lr},
                                    'Logistic Reg': {'C': lr_c}
                                }

        print(f"\n======== {target.upper()} ========")
        df_res = pd.DataFrame(resultados).sort_values(by='Win Rate %', ascending=False)
        df_res['Win Rate %'] = (df_res['Win Rate %'] * 100).round(2).astype(str) + '%'
        print(df_res.head(5).to_string(index=False))
        print(f"\n=> Best Neural Configuration:\n{best_params}\n")

if __name__ == "__main__":
    tune_models()