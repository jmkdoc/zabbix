"""
Log Analyzer Module
==================
AI-powered analysis for Zabbix log data (system logs, application logs, SNMP traps)
"""

import pandas as pd
import numpy as np
import logging
import re
from typing import Dict, List, Any
from collections import Counter, defaultdict
from datetime import datetime


class LogAnalyzer:
    """Analyze log data from Zabbix."""
    
    # Log severity levels
    SEVERITY_LEVELS = {
        0: "Not classified",
        1: "Information",
        2: "Warning",
        3: "Average",
        4: "High",
        5: "Disaster"
    }
    
    # Common error patterns
    ERROR_PATTERNS = [
        r'error',
        r'failed',
        r'failure',
        r'exception',
        r'critical',
        r'fatal',
        r'timeout',
        r'refused',
        r'denied',
        r'unavailable'
    ]
    
    def __init__(self, config: Dict):
        """Initialize log analyzer."""
        self.config = config
        self.logger = logging.getLogger(__name__)
    
    def analyze_logs(self, log_data: List[Dict]) -> Dict:
        """Perform comprehensive log analysis."""
        if not log_data:
            return {}
        
        self.logger.info(f"Analyzing {len(log_data)} log entries...")
        
        # Convert to DataFrame
        df = self._create_dataframe(log_data)
        
        results = {
            'total_entries': len(df),
            'time_range': self._get_time_range(df),
            'severity_distribution': self._analyze_severity(df),
            'source_distribution': self._analyze_sources(df),
            'error_analysis': self._analyze_errors(df),
            'pattern_detection': self._detect_patterns(df),
            'frequency_analysis': self._analyze_frequency(df),
            'anomaly_timeline': self._get_anomaly_timeline(df)
        }
        
        return results
    
    def _create_dataframe(self, log_data: List[Dict]) -> pd.DataFrame:
        """Create DataFrame from log data."""
        if not log_data:
            return pd.DataFrame()
        
        df = pd.DataFrame(log_data)
        
        # Convert timestamp
        if 'clock' in df.columns:
            df['timestamp'] = pd.to_datetime(df['clock'], unit='s')
            df = df.sort_values('timestamp')
        
        # Extract severity level
        if 'severity' in df.columns:
            df['severity_name'] = df['severity'].map(
                lambda x: self.SEVERITY_LEVELS.get(x, "Unknown")
            )
        
        # Extract source
        if 'source' in df.columns:
            df['source_name'] = df['source']
        
        return df
    
    def _get_time_range(self, df: pd.DataFrame) -> Dict:
        """Get time range of logs."""
        if 'timestamp' not in df.columns or df.empty:
            return {}
        
        return {
            'start': df['timestamp'].min().isoformat(),
            'end': df['timestamp'].max().isoformat(),
            'duration_seconds': (df['timestamp'].max() - df['timestamp'].min()).total_seconds()
        }
    
    def _analyze_severity(self, df: pd.DataFrame) -> Dict:
        """Analyze log severity distribution."""
        if 'severity' not in df.columns:
            return {}
        
        severity_counts = df['severity'].value_counts().to_dict()
        
        return {
            'counts': {str(k): v for k, v in severity_counts.items()},
            'by_name': df['severity_name'].value_counts().to_dict() if 'severity_name' in df.columns else {},
            'critical_count': int((df['severity'] >= 4).sum()),
            'warning_count': int((df['severity'] == 2).sum())
        }
    
    def _analyze_sources(self, df: pd.DataFrame) -> Dict:
        """Analyze log sources."""
        if 'source' not in df.columns:
            return {}
        
        source_counts = df['source'].value_counts().to_dict()
        
        return {
            'counts': source_counts,
            'top_sources': dict(list(source_counts.items())[:10])
        }
    
    def _analyze_errors(self, df: pd.DataFrame) -> Dict:
        """Analyze error patterns in logs."""
        if 'value' not in df.columns:
            return {}
        
        # Combine all log messages
        all_logs = ' '.join(df['value'].astype(str).tolist())
        
        # Count error patterns
        error_counts = {}
        for pattern in self.ERROR_PATTERNS:
            matches = re.findall(pattern, all_logs, re.IGNORECASE)
            if matches:
                error_counts[pattern] = len(matches)
        
        # Find specific error messages
        error_logs = df[df['value'].astype(str).str.lower().str.contains('|'.join(self.ERROR_PATTERNS))]
        
        return {
            'error_pattern_counts': error_counts,
            'total_error_entries': len(error_logs),
            'error_rate': float(len(error_logs) / len(df) * 100) if len(df) > 0 else 0,
            'unique_errors': error_logs['value'].nunique() if 'value' in error_logs.columns else 0
        }
    
    def _detect_patterns(self, df: pd.DataFrame) -> Dict:
        """Detect common patterns in logs."""
        if 'value' not in df.columns:
            return {}
        
        # Extract common patterns (IP addresses, timestamps, etc.)
        patterns = {
            'ip_addresses': self._extract_ips(df),
            'file_paths': self._extract_paths(df),
            'error_codes': self._extract_error_codes(df),
            'usernames': self._extract_usernames(df)
        }
        
        return patterns
    
    def _extract_ips(self, df: pd.DataFrame) -> List[str]:
        """Extract IP addresses from logs."""
        ip_pattern = r'\b(?:\d{1,3}\.){3}\d{1,3}\b'
        
        all_logs = ' '.join(df['value'].astype(str).tolist())
        ips = re.findall(ip_pattern, all_logs)
        
        return list(set(ips))[:20]
    
    def _extract_paths(self, df: pd.DataFrame) -> List[str]:
        """Extract file paths from logs."""
        path_pattern = r'(?:/[\w.-]+)+'
        
        all_logs = ' '.join(df['value'].astype(str).tolist())
        paths = re.findall(path_pattern, all_logs)
        
        return list(set(paths))[:20]
    
    def _extract_error_codes(self, df: pd.DataFrame) -> Dict[str, int]:
        """Extract error codes from logs."""
        code_pattern = r'(?:error|code|errno)[:\s]+["\']?(\d+)["\']?'
        
        all_logs = ' '.join(df['value'].astype(str).tolist())
        codes = re.findall(code_pattern, all_logs, re.IGNORECASE)
        
        return dict(Counter(codes).most_common(10))
    
    def _extract_usernames(self, df: pd.DataFrame) -> List[str]:
        """Extract usernames from logs."""
        user_pattern = r'(?:user|username|uid)[:\s=]+["\']?(\w+)["\']?'
        
        all_logs = ' '.join(df['value'].astype(str).tolist())
        users = re.findall(user_pattern, all_logs, re.IGNORECASE)
        
        return list(set(users))[:20]
    
    def _analyze_frequency(self, df: pd.DataFrame) -> Dict:
        """Analyze log frequency over time."""
        if 'timestamp' not in df.columns:
            return {}
        
        # Group by hour
        df['hour'] = df['timestamp'].dt.floor('h')
        hourly_counts = df.groupby('hour').size()
        
        return {
            'hourly_average': float(hourly_counts.mean()),
            'hourly_max': int(hourly_counts.max()),
            'hourly_min': int(hourly_counts.min()),
            'busiest_hour': hourly_counts.idxmax().isoformat() if not hourly_counts.empty else None
        }
    
    def _get_anomaly_timeline(self, df: pd.DataFrame) -> List[Dict]:
        """Get timeline of anomaly events."""
        if 'timestamp' not in df.columns or 'severity' not in df.columns:
            return []
        
        # High severity events
        anomalies = df[df['severity'] >= 3]
        
        timeline = []
        for _, row in anomalies.iterrows():
            timeline.append({
                'timestamp': row['timestamp'].isoformat(),
                'severity': int(row['severity']),
                'message': str(row.get('value', ''))[:100]
            })
        
        return timeline
    
    def detect_log_anomalies(self, log_data: List[Dict]) -> Dict:
        """Detect anomalies in log data."""
        if not log_data:
            return {}
        
        df = self._create_dataframe(log_data)
        
        anomalies = {
            'burst_detection': self._detect_bursts(df),
            'rare_messages': self._detect_rare_messages(df),
            'severity_spikes': self._detect_severity_spikes(df),
            'new_patterns': self._detect_new_patterns(df)
        }
        
        return anomalies
    
    def _detect_bursts(self, df: pd.DataFrame, threshold: int = 10) -> List[Dict]:
        """Detect bursts of log entries."""
        if 'timestamp' not in df.columns:
            return []
        
        # Group by minute
        df['minute'] = df['timestamp'].dt.floor('min')
        minute_counts = df.groupby('minute').size()
        
        # Find bursts
        mean_count = minute_counts.mean()
        std_count = minute_counts.std()
        
        bursts = []
        for minute, count in minute_counts.items():
            if count > mean_count + 2 * std_count:
                bursts.append({
                    'timestamp': minute.isoformat(),
                    'count': int(count),
                    'threshold': float(mean_count + 2 * std_count)
                })
        
        return bursts[:20]
    
    def _detect_rare_messages(self, df: pd.DataFrame, min_occurrences: int = 2) -> List[Dict]:
        """Detect rare log messages."""
        if 'value' not in df.columns:
            return []
        
        value_counts = df['value'].value_counts()
        rare = value_counts[value_counts <= min_occurrences]
        
        return [
            {'message': str(msg), 'occurrences': int(count)}
            for msg, count in rare.items()
        ][:20]
    
    def _detect_severity_spikes(self, df: pd.DataFrame) -> List[Dict]:
        """Detect sudden increases in severity."""
        if 'timestamp' not in df.columns or 'severity' not in df.columns:
            return []
        
        # Group by hour
        df['hour'] = df['timestamp'].dt.floor('h')
        hourly_severity = df.groupby('hour')['severity'].mean()
        
        spikes = []
        mean_severity = hourly_severity.mean()
        
        for hour, severity in hourly_severity.items():
            if severity > mean_severity + 1:
                spikes.append({
                    'timestamp': hour.isoformat(),
                    'avg_severity': float(severity),
                    'baseline': float(mean_severity)
                })
        
        return spikes[:10]
    
    def _detect_new_patterns(self, df: pd.DataFrame) -> Dict:
        """Detect new patterns in recent logs."""
        if 'timestamp' not in df.columns or 'value' not in df.columns:
            return {}
        
        # Split into recent and historical
        recent_threshold = df['timestamp'].quantile(0.75)
        
        recent_logs = df[df['timestamp'] >= recent_threshold]
        historical_logs = df[df['timestamp'] < recent_threshold]
        
        # Extract patterns (simplified - just words)
        recent_patterns = set(' '.join(recent_logs['value'].astype(str)).split())
        historical_patterns = set(' '.join(historical_logs['value'].astype(str)).split())
        
        new_patterns = recent_patterns - historical_patterns
        
        return {
            'new_patterns_count': len(new_patterns),
            'sample_new_patterns': list(new_patterns)[:20]
        }
    
    def analyze_snmp_traps(self, trap_data: List[Dict]) -> Dict:
        """Analyze SNMP trap data."""
        if not trap_data:
            return {}
        
        results = {
            'total_traps': len(trap_data),
            'trap_types': Counter(),
            'by_severity': {},
            'timeline': []
        }
        
        for trap in trap_data:
            # Extract trap OID or message
            message = str(trap.get('value', ''))
            results['trap_types'][message[:50]] += 1
            
            # Timeline
            if 'clock' in trap:
                results['timeline'].append({
                    'timestamp': trap['clock'],
                    'message': message[:100]
                })
        
        results['trap_types'] = dict(results['trap_types'].most_common(20))
        
        return results
    
    def correlate_with_events(self, log_data: List[Dict], events: List[Dict]) -> Dict:
        """Correlate log entries with events."""
        if not log_data or not events:
            return {}
        
        log_df = self._create_dataframe(log_data)
        event_times = [e.get('clock', 0) for e in events]
        
        # Find logs around event times
        correlated = []
        
        for event_time in event_times:
            # Get logs within 5 minutes of event
            nearby_logs = log_df[
                (log_df['clock'] >= event_time - 300) &
                (log_df['clock'] <= event_time + 300)
            ]
            
            if not nearby_logs.empty:
                correlated.append({
                    'event_time': event_time,
                    'log_count': len(nearby_logs),
                    'sample_logs': nearby_logs['value'].head(3).tolist()
                })
        
        return {
            'correlated_events': len(correlated),
            'details': correlated[:20]
        }
