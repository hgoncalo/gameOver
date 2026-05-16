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

def run_ensemble_backtest():
    raw_df = fetch_raw_data()
    if raw_df.empty: return

    ewm_options = [5, 10, 30, 100, 150]   
    h2h_options = [0, 3]   
    rb_options = [3,5,10]        
    
    features = ['hometeam_AG', 'awayteam_AG', 'hometeam_AGC', 'awayteam_AGC', 'hometeam_RB', 'awayteam_RB', 'DB']
    targets = ['was_over15', 'was_over25'] 
    
    resultados_globais = {target: [] for target in targets}
    best_scores = {target: 0 for target in targets}
    best_params = {target: {} for target in targets}

    for target in targets:
        calc_target = target.replace('was_', '') # over15 ou over25
        
        for ewm in ewm_options:
            for h2h in h2h_options:
                for rb in rb_options:
                    
                    # O dataset tem de ser gerado por cada target
                    ml_data = generate_ml_dataset(raw_df.copy(), target=calc_target, ewm_span=ewm, h2h_window=h2h, rb_window=rb)
                    if ml_data.empty or 'label' not in ml_data.columns: 
                        continue
                        
                    X = ml_data[features]
                    y = ml_data['label'] # Usar o 'label'
                    
                    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, shuffle=False)
                    
                    scaler = StandardScaler()
                    X_train_scaled = scaler.fit_transform(X_train)
                    X_test_scaled = scaler.transform(X_test)
                    
                    lr = LogisticRegression(class_weight='balanced', max_iter=500)
                    lr.fit(X_train_scaled, y_train)
                    pred_lr = lr.predict(X_test_scaled)
                    
                    rf = RandomForestClassifier(n_estimators=100, max_depth=5, class_weight='balanced', random_state=42, n_jobs=-1)
                    rf.fit(X_train_scaled, y_train)
                    pred_rf = rf.predict(X_test_scaled)
                    
                    ratio = float(sum(y_train == 0)) / sum(y_train == 1)
                    xgb = XGBClassifier(n_estimators=100, max_depth=4, scale_pos_weight=ratio, random_state=42, n_jobs=-1, eval_metric='logloss')
                    xgb.fit(X_train_scaled, y_train)
                    pred_xgb = xgb.predict(X_test_scaled)
                    
                    ensemble_pred = (pred_lr == 1) & (pred_rf == 1) & (pred_xgb == 1)
                    ensemble_pred = ensemble_pred.astype(int)
                    
                    win_rate = precision_score(y_test, ensemble_pred, pos_label=1, zero_division=0)
                    apostas_rec = sum(ensemble_pred == 1)
                    apostas_ganhas = sum((ensemble_pred == 1) & (y_test == 1))
                    
                    resultados_globais[target].append({
                        'EWM': ewm, 'H2H': h2h, 'RB': rb,
                        'Win Rate %': win_rate,
                        'Correct Bets': f"{apostas_ganhas} / {apostas_rec}"
                    })
                    
                    if win_rate > best_scores[target] and apostas_rec > 30: 
                        best_scores[target] = win_rate
                        best_params[target] = {'EWM': ewm, 'H2H': h2h, 'RB': rb}

    print("\n--- Test Finished ---")
    for target in targets:
        print(f"\n======== {target.upper()} (Ensemble) ========")
        df_res = pd.DataFrame(resultados_globais[target]).sort_values(by='Win Rate %', ascending=False)
        df_res['Win Rate %'] = (df_res['Win Rate %'] * 100).round(2).astype(str) + '%'
        print(df_res.head(3).to_string(index=False))
        print(f"\n=> Best Global Setting: {best_params[target]}")

if __name__ == "__main__":
    run_ensemble_backtest()