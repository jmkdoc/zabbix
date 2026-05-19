"""
Data Processor Module
====================
Handles data processing, cleaning, and statistical analysis
"""

import pandas as pd
import numpy as np
import logging
from typing import Dict, List, Any
from datetime import datetime


class DataProcessor:
    """Process and analyze monitoring data from Zabbix."""
    
    def __init__(self, config: Dict):
        """Initialize data processor."""
        self.config = config
        self.logger = logging.getLogger(__name__)
    
    def create_dataframe(self, data: List[Dict]) -> pd.DataFrame:
        """Create DataFrame from raw data."""
        if not data:
            return pd.DataFrame()
        
        # Convert to DataFrame
        df = pd.DataFrame(data)
        
        # Convert timestamp - handle both 'clock' (Unix timestamp) and 'timestamp' (datetime) formats
        if 'clock' in df.columns:
            df['timestamp'] = pd.to_datetime(df['clock'], unit='s')
        elif 'timestamp' in df.columns:
            # Ensure timestamp column is datetime type (safe to call multiple times)
            try:
                df['timestamp'] = pd.to_datetime(df['timestamp'])
            except (TypeError, ValueError) as e:
                self.logger.warning(f"Could not convert timestamp column to datetime: {e}")
                # Try inferring the format
                try:
                    df['timestamp'] = pd.to_datetime(df['timestamp'], infer_datetime_format=True)
                except Exception:
                    self.logger.error("Failed to parse timestamp column")
        
        # Sort by timestamp if it exists
        if 'timestamp' in df.columns:
            df = df.sort_values('timestamp').reset_index(drop=True)
        
        # Convert value to numeric
        if 'value' in df.columns:
            df['value'] = pd.to_numeric(df['value'], errors='coerce')
        
        self.logger.info(f"Created DataFrame with {len(df)} records")
        return df
    
    def process(self, df: pd.DataFrame) -> pd.DataFrame:
        """Process and clean the data."""
        if df.empty:
            return df
        
        self.logger.info("Processing data...")
        
        # Convert object columns that contain unhashable types (like DatetimeIndex)
        df = self._convert_unhashable_columns(df)
        
        # Remove duplicates
        df = df.drop_duplicates()
        
        # Handle missing values
        df = self._handle_missing_values(df)
        
        # Remove outliers (optional)
        df = self._remove_outliers(df)
        
        # Resample to regular intervals
        df = self._resample_data(df)
        
        self.logger.info(f"Processed data: {len(df)} records")
        return df
    
    def _convert_unhashable_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Convert columns with unhashable types to hashable types."""
        for col in df.columns:
            try:
                # Check if column contains unhashable types (like DatetimeIndex)
                if df[col].dtype == 'object':
                    # Test first few non-null values
                    for val in df[col]:
                        if val is not None:
                            hash(val)
                            break  # If hashable, column is fine
            except TypeError:
                # Column contains unhashable types, convert to string
                self.logger.warning(f"Column '{col}' contains unhashable types, converting to string")
                df[col] = df[col].astype(str)
        
        return df
    
    def _handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle missing values in the data."""
        if 'value' not in df.columns:
            return df
        
        # Forward fill then backward fill (using modern pandas API)
        df['value'] = df['value'].ffill().bfill()
        
        # If still NaN, fill with median
        if df['value'].isna().any():
            df['value'] = df['value'].fillna(df['value'].median())
        
        return df
    
    def _remove_outliers(self, df: pd.DataFrame, z_threshold: float = 3.0) -> pd.DataFrame:
        """Remove statistical outliers using Z-score."""
        if 'value' not in df.columns or df.empty:
            return df
        
        # Calculate Z-scores
        mean = df['value'].mean()
        std = df['value'].std()
        
        if std > 0:
            z_scores = np.abs((df['value'] - mean) / std)
            mask = z_scores < z_threshold
            self.logger.info(f"Removed {len(df) - mask.sum()} outliers")
            df = df[mask].copy()
        
        return df
    
    def _resample_data(self, df: pd.DataFrame, freq: str = '5min') -> pd.DataFrame:
        """Resample data to regular time intervals."""
        if 'timestamp' not in df.columns or df.empty:
            return df
        
        try:
            # Make a copy to avoid modifying original
            df = df.copy()
            
            # Ensure timestamp is datetime
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Set timestamp as index
            df = df.set_index('timestamp')
            
            # Check if index is valid for resampling
            if not isinstance(df.index, pd.DatetimeIndex):
                self.logger.warning("Timestamp index is not DatetimeIndex, skipping resampling")
                df = df.reset_index()
                return df
            
            # Resample numeric columns
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) == 0:
                df = df.reset_index()
                return df
            
            df = df[numeric_cols].resample(freq).mean()
            
            # Reset index
            df = df.reset_index()
            
            self.logger.info(f"Resampled data to {freq} intervals, resulting in {len(df)} records")
        except Exception as e:
            self.logger.warning(f"Resampling failed ({type(e).__name__}: {e}), continuing without resampling")
            if 'timestamp' in df.columns:
                df = df.reset_index(drop=True) if isinstance(df.index, pd.DatetimeIndex) else df
        
        return df
    
    def analyze(self, df: pd.DataFrame) -> Dict[str, Dict]:
        """Generate statistical analysis of the data."""
        if df.empty:
            return {}
        
        self.logger.info("Generating statistical analysis...")
        
        analysis_config = self.config['ai']['analysis']
        metrics = analysis_config.get('metrics', ['mean', 'std', 'min', 'max'])
        
        results = {}
        
        # Analyze by item/metric
        if 'item_key' in df.columns:
            groups = df.groupby('item_key')
        else:
            groups = [(None, df)]
        
        for name, group in groups:
            if name is None:
                key = 'overall'
            else:
                key = str(name)
            
            results[key] = {}
            
            if 'value' in group.columns:
                values = group['value'].dropna()
                
                for metric in metrics:
                    try:
                        if metric == 'mean':
                            results[key]['mean'] = float(values.mean())
                        elif metric == 'median':
                            results[key]['median'] = float(values.median())
                        elif metric == 'std':
                            results[key]['std'] = float(values.std())
                        elif metric == 'min':
                            results[key]['min'] = float(values.min())
                        elif metric == 'max':
                            results[key]['max'] = float(values.max())
                        elif metric == 'percentile_95':
                            results[key]['percentile_95'] = float(values.quantile(0.95))
                        elif metric == 'percentile_99':
                            results[key]['percentile_99'] = float(values.quantile(0.99))
                        elif metric == 'trend':
                            results[key]['trend'] = self._calculate_trend(values)
                    except Exception as e:
                        self.logger.warning(f"Error calculating {metric}: {e}")
        
        return results
    
    def _calculate_trend(self, values: pd.Series) -> str:
        """Calculate trend direction using linear regression."""
        if len(values) < 2:
            return "insufficient_data"
        
        try:
            x = np.arange(len(values))
            slope, _ = np.polyfit(x, values, 1)
            
            # Determine trend direction
            if abs(slope) < 0.01:
                return "stable"
            elif slope > 0:
                return "increasing"
            else:
                return "decreasing"
        except:
            return "unknown"
    
    def get_time_series(self, df: pd.DataFrame, item_key: str = None) -> pd.Series:
        """Extract time series for a specific item."""
        if df.empty:
            return pd.Series()
        
        if item_key and 'item_key' in df.columns:
            df = df[df['item_key'] == item_key]
        
        if 'timestamp' in df.columns and 'value' in df.columns:
            return df.set_index('timestamp')['value']
        
        return pd.Series()
    
    def aggregate_by_period(self, df: pd.DataFrame, period: str = '1H') -> pd.DataFrame:
        """Aggregate data by time period."""
        if 'timestamp' not in df.columns or df.empty:
            return df
        
        try:
            df = df.copy()
            
            # Ensure timestamp is datetime
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.set_index('timestamp')
            
            # Check if index is valid for resampling
            if not isinstance(df.index, pd.DatetimeIndex):
                self.logger.warning("Timestamp index is not DatetimeIndex, cannot aggregate")
                return df.reset_index()
            
            # Aggregate numeric columns
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) == 0:
                return df.reset_index()
            
            aggregated = df[numeric_cols].resample(period).agg(['mean', 'max', 'min'])
            return aggregated.reset_index()
        except Exception as e:
            self.logger.warning(f"Aggregation failed ({type(e).__name__}: {e}), returning original data")
            return df
    
    def calculate_rolling_stats(self, df: pd.DataFrame, window: int = 10) -> pd.DataFrame:
        """Calculate rolling statistics."""
        if 'value' not in df.columns or df.empty:
            return df
        
        df = df.copy()
        
        df['rolling_mean'] = df['value'].rolling(window=window).mean()
        df['rolling_std'] = df['value'].rolling(window=window).std()
        df['rolling_min'] = df['value'].rolling(window=window).min()
        df['rolling_max'] = df['value'].rolling(window=window).max()
        
        return df
    
    def detect_stationarity(self, df: pd.DataFrame, column: str = 'value') -> Dict:
        """Test for stationarity using Augmented Dickey-Fuller test."""
        if column not in df.columns or len(df) < 20:
            return {'stationary': None, 'p_value': None}
        
        try:
            from statsmodels.tsa.stattools import adfuller
            
            result = adfuller(df[column].dropna())
            
            return {
                'stationary': result[1] < 0.05,
                'p_value': result[1],
                'critical_values': result[4]
            }
        except ImportError:
            self.logger.warning("statsmodels not available for stationarity test")
            return {'stationary': None, 'p_value': None}
        except Exception as e:
            self.logger.error(f"Stationarity test failed: {e}")
            return {'stationary': None, 'p_value': None}
    
    def export_to_csv(self, df: pd.DataFrame, filename: str):
        """Export DataFrame to CSV."""
        export_path = self.config['data'].get('export_path', './data/exports')
        from pathlib import Path
        Path(export_path).mkdir(parents=True, exist_ok=True)
        
        filepath = Path(export_path) / filename
        df.to_csv(filepath, index=False)
        self.logger.info(f"Exported data to {filepath}")
    
    def export_to_json(self, data: Any, filename: str):
        """Export data to JSON."""
        import json
        from pathlib import Path
        
        export_path = self.config['data'].get('export_path', './data/exports')
        Path(export_path).mkdir(parents=True, exist_ok=True)
        
        filepath = Path(export_path) / filename
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        
        self.logger.info(f"Exported data to {filepath}")
