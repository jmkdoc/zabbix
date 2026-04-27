"""
Anomaly Detection Module
========================
AI-powered anomaly detection for Zabbix metrics
"""

import numpy as np
import pandas as pd
import logging
from typing import Dict, List, Tuple, Any
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler


class AnomalyDetector:
    """Detect anomalies in monitoring data using various algorithms."""
    
    def __init__(self, config: Dict):
        """Initialize anomaly detector."""
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Get configuration
        ai_config = config['ai']['anomaly_detection']
        self.method = ai_config.get('method', 'isolation_forest')
        self.threshold = ai_config.get('threshold', 0.05)
        self.window_size = ai_config.get('window_size', 100)
        
        self.scaler = StandardScaler()
    
    def detect(self, df: pd.DataFrame) -> Dict[str, Dict]:
        """Detect anomalies in the data."""
        if df.empty:
            return {}
        
        self.logger.info(f"Running anomaly detection using {self.method}...")
        
        results = {}
        
        # Get unique metrics/items
        if 'item_key' in df.columns:
            items = df['item_key'].unique()
        else:
            items = [None]
        
        for item in items:
            if item is None:
                key = 'overall'
            else:
                key = str(item)
            
            # Filter data for this item
            item_data = df if item is None else df[df['item_key'] == item]
            
            if 'value' not in item_data.columns:
                continue
            
            values = item_data['value'].dropna()
            
            if len(values) < 10:
                self.logger.warning(f"Insufficient data for {key}")
                continue
            
            # Run detection based on method
            if self.method == 'isolation_forest':
                anomalies, scores = self._isolation_forest(values)
            elif self.method == 'zscore':
                anomalies, scores = self._zscore(values)
            elif self.method == 'mad':
                anomalies, scores = self._mad(values)
            else:
                self.logger.warning(f"Unknown method: {self.method}")
                continue
            
            results[key] = {
                'anomalies': anomalies.tolist(),
                'scores': scores.tolist(),
                'anomaly_count': int(sum(anomalies)),
                'anomaly_percentage': float(sum(anomalies) / len(anomalies) * 100)
            }
            
            self.logger.info(f"{key}: {sum(anomalies)} anomalies detected")
        
        return results
    
    def _isolation_forest(self, values: pd.Series) -> Tuple[np.ndarray, np.ndarray]:
        """Detect anomalies using Isolation Forest."""
        # Reshape for sklearn
        X = values.values.reshape(-1, 1)
        
        # Scale the data
        X_scaled = self.scaler.fit_transform(X)
        
        # Train Isolation Forest
        contamination = min(self.threshold, 0.5)
        iso_forest = IsolationForest(
            n_estimators=100,
            contamination=contamination,
            random_state=42
        )
        
        # Fit and predict
        predictions = iso_forest.fit_predict(X_scaled)
        scores = iso_forest.decision_function(X_scaled)
        
        # Convert to binary (1 = anomaly, 0 = normal)
        anomalies = (predictions == -1).astype(int)
        
        return anomalies, scores
    
    def _zscore(self, values: pd.Series, threshold: float = None) -> Tuple[np.ndarray, np.ndarray]:
        """Detect anomalies using Z-score method."""
        if threshold is None:
            threshold = 3.0
        
        mean = values.mean()
        std = values.std()
        
        if std == 0:
            return np.zeros(len(values)), np.zeros(len(values))
        
        z_scores = np.abs((values - mean) / std)
        
        # Anomalies are where z-score exceeds threshold
        anomalies = (z_scores > threshold).astype(int)
        
        return anomalies, z_scores.values
    
    def _mad(self, values: pd.Series, threshold: float = 3.5) -> Tuple[np.ndarray, np.ndarray]:
        """Detect anomalies using Median Absolute Deviation (MAD)."""
        median = values.median()
        
        # Calculate MAD
        mad = np.median(np.abs(values - median))
        
        if mad == 0:
            return np.zeros(len(values)), np.zeros(len(values))
        
        # Calculate modified z-score
        modified_z_scores = 0.6745 * (values - median) / mad
        
        # Anomalies are where modified z-score exceeds threshold
        anomalies = (np.abs(modified_z_scores) > threshold).astype(int)
        
        return anomalies, np.abs(modified_z_scores).values
    
    def detect_sequence_anomalies(self, values: pd.Series) -> List[int]:
        """Detect sequential anomalies in time series."""
        if len(values) < self.window_size:
            return []
        
        anomalies = []
        
        # Rolling window approach
        for i in range(self.window_size, len(values)):
            window = values.iloc[i-self.window_size:i]
            
            mean = window.mean()
            std = window.std()
            
            if std > 0:
                z_score = abs(values.iloc[i] - mean) / std
                
                if z_score > self.threshold * 100:  # Scale threshold
                    anomalies.append(i)
        
        return anomalies
    
    def detect_change_point(self, values: pd.Series) -> List[int]:
        """Detect change points in the time series."""
        if len(values) < 20:
            return []
        
        # Simple CUSUM-like approach
        mean = values.mean()
        cumulative = np.cumsum(values - mean)
        
        # Find significant changes
        std = values.std()
        threshold = 2 * std
        
        changes = []
        for i in range(1, len(cumulative)):
            if abs(cumulative[i] - cumulative[i-1]) > threshold:
                changes.append(i)
        
        return changes
    
    def get_anomaly_context(self, df: pd.DataFrame, anomaly_indices: List[int], 
                           context_size: int = 5) -> Dict:
        """Get context around detected anomalies."""
        context = {}
        
        for idx in anomaly_indices:
            start = max(0, idx - context_size)
            end = min(len(df), idx + context_size + 1)
            
            context[idx] = {
                'before': df.iloc[start:idx].to_dict('records') if idx > start else [],
                'at': df.iloc[idx].to_dict() if idx < len(df) else None,
                'after': df.iloc[idx+1:end].to_dict('records') if idx < len(df) - 1 else []
            }
        
        return context
    
    def visualize_anomalies(self, df: pd.DataFrame, anomalies: Dict, 
                          item_key: str = None):
        """Visualize anomalies (requires matplotlib)."""
        try:
            import matplotlib.pyplot as plt
            
            if item_key and 'item_key' in df.columns:
                data = df[df['item_key'] == item_key]
            else:
                data = df
            
            if 'value' not in data.columns or 'timestamp' not in data.columns:
                return
            
            plt.figure(figsize=(14, 6))
            
            # Plot values
            plt.plot(data['timestamp'], data['value'], 'b-', label='Value', alpha=0.7)
            
            # Highlight anomalies
            anomaly_key = item_key if item_key else 'overall'
            if anomaly_key in anomalies:
                anomaly_indices = anomalies[anomaly_key].get('anomalies', [])
                anomaly_times = data.iloc[anomaly_indices]['timestamp']
                anomaly_values = data.iloc[anomaly_indices]['value']
                
                plt.scatter(anomaly_times, anomaly_values, c='red', s=50, 
                           label='Anomalies', zorder=5)
            
            plt.xlabel('Time')
            plt.ylabel('Value')
            plt.title(f'Anomaly Detection - {item_key or "Overall"}')
            plt.legend()
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            
            # Save figure
            from pathlib import Path
            export_path = self.config['data'].get('export_path', './data/exports')
            Path(export_path).mkdir(parents=True, exist_ok=True)
            
            filename = f"anomaly_{item_key or 'overall'}.png"
            plt.savefig(Path(export_path) / filename)
            plt.close()
            
            self.logger.info(f"Saved anomaly visualization to {filename}")
            
        except ImportError:
            self.logger.warning("matplotlib not available for visualization")
        except Exception as e:
            self.logger.error(f"Visualization failed: {e}")
