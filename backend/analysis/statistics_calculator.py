import pandas as pd
from typing import Dict, Any, Optional, List
from sklearn.linear_model import LinearRegression
import numpy as np

def calculate_statistics(df: pd.DataFrame) -> Optional[List[Dict[str, Any]]]:
    """
    Berechnet umfassende Statistiken für jeden Kanal in einem Testlauf.
    Gibt eine Liste von Statistik-Objekten zurück, eines für jeden Kanal.
    """
    if df.empty or 'channel_index' not in df.columns:
        return None

    all_stats = []
    # Gruppiere die Daten nach dem Kanal-Index
    for channel_idx, group in df.groupby('channel_index'):
        channel_stats = {"channel_index": channel_idx}
        
        for col_name in ['measured_time_high_ms', 'measured_time_low_ms']:
            if col_name in group.columns and not group[col_name].dropna().empty:
                data = group[col_name].dropna()
                std_dev = round(data.std(), 2) if len(data) > 1 else 0.0
                stats = {
                    "min": round(data.min(), 2),
                    "max": round(data.max(), 2),
                    "mean": round(data.mean(), 2),
                    "std_dev": std_dev
                }

                if len(data) > 1:
                    X = np.arange(len(data)).reshape(-1, 1)
                    y = data.values
                    model = LinearRegression().fit(X, y)
                    slope = model.coef_[0]
                    stats["trend"] = "Ansteigend" if slope > 0.01 else "Abfallend" if slope < -0.01 else "Stabil"
                else:
                    stats["trend"] = "N/A"
                
                key_name = col_name.replace('_ms', '').replace('measured_time_', '')
                channel_stats[key_name] = stats
        
        if 'high' in channel_stats or 'low' in channel_stats:
            all_stats.append(channel_stats)
            
    return all_stats
