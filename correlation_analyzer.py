"""
Correlation Analyzer Module
===========================
Analyze correlations between different metrics in Zabbix data
"""

import numpy as np
import pandas as pd
import logging
from typing import Dict, List, Tuple, Any
from scipy import stats


class CorrelationAnalyzer:
    """Analyze correlations between different monitoring metrics."""
    
    def __init__(self, config: Dict):
        """Initialize correlation analyzer."""
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Get configuration
        corr_config = config['ai']['correlation']
        self.method = corr_config.get('method', 'pearson')
        self.min_correlation = corr_config.get('min_correlation', 0.7)
        self.lag_analysis = corr_config.get('lag_analysis', True)
    
    def analyze(self, df: pd.DataFrame) -> Dict[str, Dict]:
        """Analyze correlations between all metrics."""
        if df.empty:
            return {}
        
        self.logger.info("Running correlation analysis...")
        
        results = {}
        
        # Get unique item keys
        if 'item_key' not in df.columns:
            self.logger.warning("No item_key column found, cannot correlate")
            return results
        
        items = df['item_key'].unique()
        
        if len(items) < 2:
            self.logger.warning("Need at least 2 metrics for correlation")
            return results
        
        # Pivot data to have each metric as a column
        pivot_df = self._pivot_data(df)
        
        if pivot_df.empty or pivot_df.shape[1] < 2:
            return results
        
        # Calculate correlations between all pairs
        results['pairwise'] = self._calculate_pairwise_correlations(pivot_df)
        
        # Cross-correlation analysis
        if self.lag_analysis:
            results['cross_correlation'] = self._calculate_cross_correlations(pivot_df)
        
        # Find strong correlations
        results['strong_correlations'] = self._filter_strong_correlations(
            results['pairwise']
        )
        
        self.logger.info(f"Found {len(results['strong_correlations'])} strong correlations")
        
        return results
    
    def _pivot_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Pivot data to have metrics as columns."""
        if 'timestamp' not in df.columns or 'item_key' not in df.columns:
            return pd.DataFrame()
        
        try:
            pivot = df.pivot_table(
                index='timestamp',
                columns='item_key',
                values='value',
                aggfunc='mean'
            )
            
            # Forward fill missing values
            pivot = pivot.ffill().bfill()
            
            return pivot
            
        except Exception as e:
            self.logger.error(f"Pivot failed: {e}")
            return pd.DataFrame()
    
    def _calculate_pairwise_correlations(self, df: pd.DataFrame) -> Dict:
        """Calculate pairwise correlations between all metrics."""
        correlations = {}
        columns = df.columns
        
        for i in range(len(columns)):
            for j in range(i + 1, len(columns)):
                col1, col2 = columns[i], columns[j]
                pair = f"{col1} <-> {col2}"
                
                # Get valid (non-NaN) pairs
                valid_mask = df[[col1, col2]].notna().all(axis=1)
                x = df.loc[valid_mask, col1]
                y = df.loc[valid_mask, col2]
                
                if len(x) < 10:
                    continue
                
                # Calculate correlation based on method
                if self.method == 'pearson':
                    corr, p_value = stats.pearsonr(x, y)
                elif self.method == 'spearman':
                    corr, p_value = stats.spearmanr(x, y)
                elif self.method == 'kendall':
                    corr, p_value = stats.kendalltau(x, y)
                else:
                    corr, p_value = stats.pearsonr(x, y)
                
                correlations[pair] = {
                    'correlation': float(corr),
                    'p_value': float(p_value),
                    'method': self.method,
                    'sample_size': len(x),
                    'abs_correlation': float(abs(corr))
                }
        
        return correlations
    
    def _calculate_cross_correlations(self, df: pd.DataFrame) -> Dict:
        """Calculate cross-correlations with lag analysis."""
        cross_corr = {}
        columns = df.columns
        
        for i in range(len(columns)):
            for j in range(i + 1, len(columns)):
                col1, col2 = columns[i], columns[j]
                pair = f"{col1} <-> {col2}"
                
                try:
                    # Calculate cross-correlation
                    x = df[col1].values
                    y = df[col2].values
                    
                    # Normalize
                    x = (x - x.mean()) / x.std()
                    y = (y - y.mean()) / y.std()
                    
                    # Calculate cross-correlation with different lags
                    max_lag = min(20, len(x) // 4)
                    lags = range(-max_lag, max_lag + 1)
                    correlations = []
                    
                    for lag in lags:
                        if lag < 0:
                            corr = np.corrcoef(x[:lag], y[-lag:])[0, 1]
                        elif lag > 0:
                            corr = np.corrcoef(x[lag:], y[:-lag])[0, 1]
                        else:
                            corr = np.corrcoef(x, y)[0, 1]
                        
                        correlations.append({'lag': lag, 'correlation': float(corr)})
                    
                    # Find optimal lag
                    best = max(correlations, key=lambda x: abs(x['correlation']))
                    
                    cross_corr[pair] = {
                        'optimal_lag': best['lag'],
                        'max_correlation': best['correlation'],
                        'all_correlations': correlations
                    }
                    
                except Exception as e:
                    self.logger.warning(f"Cross-correlation failed for {pair}: {e}")
        
        return cross_corr
    
    def _filter_strong_correlations(self, correlations: Dict) -> List[Dict]:
        """Filter and return only strong correlations."""
        strong = []
        
        for pair, data in correlations.items():
            if data['abs_correlation'] >= self.min_correlation:
                strong.append({
                    'pair': pair,
                    'correlation': data['correlation'],
                    'p_value': data['p_value'],
                    'strength': self._get_strength_label(data['abs_correlation'])
                })
        
        # Sort by absolute correlation
        strong.sort(key=lambda x: abs(x['correlation']), reverse=True)
        
        return strong
    
    def _get_strength_label(self, corr: float) -> str:
        """Get correlation strength label."""
        abs_corr = abs(corr)
        
        if abs_corr >= 0.9:
            return "very_strong"
        elif abs_corr >= 0.7:
            return "strong"
        elif abs_corr >= 0.5:
            return "moderate"
        elif abs_corr >= 0.3:
            return "weak"
        else:
            return "very_weak"
    
    def analyze_metric_influence(self, df: pd.DataFrame, target_col: str) -> Dict:
        """Analyze which metrics influence a target metric."""
        if target_col not in df.columns:
            return {}
        
        influence = {}
        
        for col in df.columns:
            if col == target_col:
                continue
            
            valid_mask = df[[target_col, col]].notna().all(axis=1)
            x = df.loc[valid_mask, col]
            y = df.loc[valid_mask, target_col]
            
            if len(x) < 10:
                continue
            
            # Correlation
            corr, p_value = stats.pearsonr(x, y)
            
            # Simple linear regression
            slope, intercept, r_value, p_val, std_err = stats.linregress(x, y)
            
            influence[col] = {
                'correlation': float(corr),
                'p_value': float(p_value),
                'slope': float(slope),
                'intercept': float(intercept),
                'r_squared': float(r_value ** 2),
                'significant': p_value < 0.05
            }
        
        return influence
    
    def find_leading_indicators(self, df: pd.DataFrame, target_col: str,
                                max_lag: int = 20) -> Dict:
        """Find metrics that lead the target metric."""
        leading = {}
        
        if target_col not in df.columns:
            return leading
        
        for col in df.columns:
            if col == target_col:
                continue
            
            try:
                x = df[col].values
                y = df[target_col].values
                
                best_lag = 0
                best_corr = 0
                
                for lag in range(1, max_lag + 1):
                    # Shift x backward (x leads y)
                    x_lagged = x[:-lag]
                    y_aligned = y[lag:]
                    
                    if len(x_lagged) < 10:
                        continue
                    
                    corr = np.corrcoef(x_lagged, y_aligned)[0, 1]
                    
                    if abs(corr) > abs(best_corr):
                        best_corr = corr
                        best_lag = lag
                
                if best_lag > 0:
                    leading[col] = {
                        'optimal_lag': best_lag,
                        'correlation': float(best_corr),
                        'interpretation': f"{col} leads {target_col} by {best_lag} periods"
                    }
                    
            except Exception as e:
                self.logger.warning(f"Leading indicator analysis failed for {col}: {e}")
        
        return leading
    
    def visualize_correlations(self, correlation_results: Dict):
        """Create correlation heatmap visualization."""
        try:
            import matplotlib.pyplot as plt
            import seaborn as sns
            
            # Extract pairwise correlations
            if 'pairwise' not in correlation_results:
                return
            
            # Create correlation matrix
            pairs = correlation_results['pairwise']
            
            if not pairs:
                return
            
            # Extract unique metrics
            metrics = set()
            for pair in pairs.keys():
                parts = pair.split(' <-> ')
                metrics.update(parts)
            
            metrics = sorted(list(metrics))
            
            # Build matrix
            corr_matrix = pd.DataFrame(0.0, index=metrics, columns=metrics)
            
            for pair, data in pairs.items():
                parts = pair.split(' <-> ')
                m1, m2 = parts[0], parts[1]
                corr_matrix.loc[m1, m2] = data['correlation']
                corr_matrix.loc[m2, m1] = data['correlation']
            
            # Plot
            plt.figure(figsize=(10, 8))
            sns.heatmap(corr_matrix, annot=True, cmap='coolwarm', 
                       center=0, fmt='.2f', square=True)
            plt.title('Metric Correlations')
            plt.tight_layout()
            
            # Save
            from pathlib import Path
            export_path = self.config['data'].get('export_path', './data/exports')
            Path(export_path).mkdir(parents=True, exist_ok=True)
            plt.savefig(Path(export_path) / 'correlations_heatmap.png')
            plt.close()
            
            self.logger.info("Saved correlation heatmap")
            
        except ImportError:
            self.logger.warning("matplotlib/seaborn not available")
        except Exception as e:
            self.logger.error(f"Correlation visualization failed: {e}")
