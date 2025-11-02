# app/modules/anomaly.py
import numpy as np
from sklearn.ensemble import IsolationForest
import joblib
import pandas as pd

class BehaviorModel:
    def __init__(self, contamination=0.02):
        self.model = IsolationForest(n_estimators=100, contamination=contamination, random_state=42)

    def featurize(self, events_df):
        """
        events_df: pandas DataFrame with columns:
            - timestamp (unix seconds)
            - event_type (e.g., 'sms','call','sim_change','factory_reset','app_install')
            - app_name (optional)
        Returns 2D numpy features for the device (single row)
        """
        if events_df.empty:
            # zero-vector
            return np.array([[0,0,0,0,0]])
        now = int(events_df['timestamp'].max())
        window_24 = now - (24*3600)
        window_30d = now - (30*24*3600)
        count_24 = int(events_df[events_df['timestamp'] >= window_24].shape[0])
        installs_24 = int(events_df[(events_df['timestamp'] >= window_24) & (events_df['event_type']=='app_install')].shape[0])
        sim_changes_30d = int(events_df[(events_df['timestamp'] >= window_30d) & (events_df['event_type']=='sim_change')].shape[0])
        resets_30d = int(events_df[(events_df['timestamp'] >= window_30d) & (events_df['event_type']=='factory_reset')].shape[0])
        unique_apps_24 = int(events_df[events_df['timestamp'] >= window_24]['app_name'].nunique()) if 'app_name' in events_df.columns else 0
        return np.array([[count_24, installs_24, sim_changes_30d, resets_30d, unique_apps_24]])

    def train(self, X):
        self.model.fit(X)

    def predict_anomaly(self, X):
        score = float(self.model.decision_function(X)[0])
        pred = int(self.model.predict(X)[0])  # -1 anomaly, 1 normal
        return {'score': score, 'anomaly': bool(pred == -1)}
