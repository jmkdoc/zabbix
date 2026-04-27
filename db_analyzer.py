"""
Database Analyzer Module
======================
AI-powered analysis for Zabbix database monitoring data
Supports: MySQL, PostgreSQL, Oracle, ODBC
"""

import pandas as pd
import numpy as np
import logging
import re
from typing import Dict, List, Any
from collections import defaultdict


class DatabaseAnalyzer:
    """Analyze database monitoring data from Zabbix."""
    
    # Database type patterns
    DB_PATTERNS = {
        'mysql': ['mysql', 'mysqld'],
        'postgresql': ['pgsql', 'postgres', 'pg_'],
        'oracle': ['oracle', 'ora_', 'ora'],
        'odbc': ['db.odbc', 'db.select'],
        'mssql': ['mssql', 'sqlserver']
    }
    
    def __init__(self, config: Dict):
        """Initialize database analyzer."""
        self.config = config
        self.logger = logging.getLogger(__name__)
    
    def analyze(self, db_items: List[Dict]) -> Dict:
        """Analyze database monitoring items."""
        if not db_items:
            return {}
        
        self.logger.info(f"Analyzing {len(db_items)} database items...")
        
        # Identify database types
        db_types = self._identify_database_types(db_items)
        
        results = {
            'database_types': db_types,
            'items_by_type': self._categorize_items(db_items),
            'metrics_summary': self._summarize_metrics(db_items),
            'performance_indicators': self._extract_performance_indicators(db_items)
        }
        
        return results
    
    def _identify_database_types(self, db_items: List[Dict]) -> Dict[str, int]:
        """Identify database types from items."""
        type_counts = defaultdict(int)
        
        for item in db_items:
            key = item.get('key_', '').lower()
            
            for db_type, patterns in self.DB_PATTERNS.items():
                if any(p in key for p in patterns):
                    type_counts[db_type] += 1
                    break
        
        return dict(type_counts)
    
    def _categorize_items(self, db_items: List[Dict]) -> Dict[str, List[Dict]]:
        """Categorize items by database type."""
        categorized = defaultdict(list)
        
        for item in db_items:
            key = item.get('key_', '').lower()
            
            for db_type, patterns in self.DB_PATTERNS.items():
                if any(p in key for p in patterns):
                    categorized[db_type].append({
                        'itemid': item.get('itemid'),
                        'name': item.get('name'),
                        'key': item.get('key_'),
                        'value_type': item.get('value_type')
                    })
                    break
            else:
                categorized['other'].append({
                    'itemid': item.get('itemid'),
                    'name': item.get('name'),
                    'key': item.get('key_')
                })
        
        return dict(categorized)
    
    def _summarize_metrics(self, db_items: List[Dict]) -> Dict:
        """Summarize database metrics by category."""
        categories = {
            'connections': [],
            'queries': [],
            'memory': [],
            'disk': [],
            'replication': [],
            'cache': [],
            'transactions': [],
            'locks': [],
            'other': []
        }
        
        connection_patterns = ['connect', 'connection', 'thread', 'process', 'session']
        query_patterns = ['query', 'select', 'insert', 'update', 'delete', 'transaction', 'slow']
        memory_patterns = ['memory', 'buffer', 'cache', 'pool']
        disk_patterns = ['disk', 'tablespace', 'datafile', 'io']
        replication_patterns = ['replica', 'slave', 'master', 'sync', 'lag']
        cache_patterns = ['hit', 'miss', 'buffer', 'pool']
        transaction_patterns = ['transaction', 'commit', 'rollback', 'begin']
        lock_patterns = ['lock', 'deadlock', 'wait']
        
        for item in db_items:
            key = item.get('key_', '').lower()
            item_info = {
                'name': item.get('name'),
                'key': key
            }
            
            if any(p in key for p in connection_patterns):
                categories['connections'].append(item_info)
            elif any(p in key for p in query_patterns):
                categories['queries'].append(item_info)
            elif any(p in key for p in memory_patterns):
                categories['memory'].append(item_info)
            elif any(p in key for p in disk_patterns):
                categories['disk'].append(item_info)
            elif any(p in key for p in replication_patterns):
                categories['replication'].append(item_info)
            elif any(p in key for p in cache_patterns):
                categories['cache'].append(item_info)
            elif any(p in key for p in transaction_patterns):
                categories['transactions'].append(item_info)
            elif any(p in key for p in lock_patterns):
                categories['locks'].append(item_info)
            else:
                categories['other'].append(item_info)
        
        return {k: len(v) for k, v in categories.items()}
    
    def _extract_performance_indicators(self, db_items: List[Dict]) -> Dict:
        """Extract key performance indicators."""
        indicators = {
            'connection_metrics': [],
            'query_metrics': [],
            'slow_query_metrics': [],
            'cache_metrics': [],
            'replication_metrics': []
        }
        
        for item in db_items:
            key = item.get('key_', '').lower()
            name = item.get('name', '').lower()
            
            # Connection metrics
            if any(p in key for p in ['connect', 'thread', 'process', 'session']):
                indicators['connection_metrics'].append({
                    'key': item.get('key_'),
                    'name': item.get('name')
                })
            
            # Query metrics
            if 'query' in key or 'qps' in key:
                indicators['query_metrics'].append({
                    'key': item.get('key_'),
                    'name': item.get('name')
                })
            
            # Slow queries
            if 'slow' in key or 'slow_query' in key:
                indicators['slow_query_metrics'].append({
                    'key': item.get('key_'),
                    'name': item.get('name')
                })
            
            # Cache metrics
            if 'cache' in key or 'hit' in key or 'buffer' in key:
                indicators['cache_metrics'].append({
                    'key': item.get('key_'),
                    'name': item.get('name')
                })
            
            # Replication
            if 'replica' in key or 'slave' in key or 'lag' in key:
                indicators['replication_metrics'].append({
                    'key': item.get('key_'),
                    'name': item.get('name')
                })
        
        return indicators
    
    def analyze_mysql_metrics(self, mysql_items: List[Dict]) -> Dict:
        """Analyze MySQL-specific metrics."""
        results = {
            'total_items': len(mysql_items),
            'status_variables': [],
            'innodb_metrics': [],
            'connection_metrics': [],
            'query_metrics': [],
            'replication_metrics': []
        }
        
        for item in mysql_items:
            key = item.get('key_', '').lower()
            name = item.get('name', '').lower()
            
            # Status variables
            if 'status' in key or 'mysql.status' in key:
                results['status_variables'].append({
                    'key': item.get('key_'),
                    'name': item.get('name')
                })
            
            # InnoDB metrics
            elif 'innodb' in key:
                results['innodb_metrics'].append({
                    'key': item.get('key_'),
                    'name': item.get('name')
                })
            
            # Connections
            elif any(p in key for p in ['thread', 'connection', 'process']):
                results['connection_metrics'].append({
                    'key': item.get('key_'),
                    'name': item.get('name')
                })
            
            # Queries
            elif any(p in key for p in ['query', 'command', 'statement']):
                results['query_metrics'].append({
                    'key': item.get('key_'),
                    'name': item.get('name')
                })
            
            # Replication
            elif any(p in key for p in ['replica', 'slave', 'master', 'binlog']):
                results['replication_metrics'].append({
                    'key': item.get('key_'),
                    'name': item.get('name')
                })
        
        return results
    
    def analyze_postgresql_metrics(self, pgsql_items: List[Dict]) -> Dict:
        """Analyze PostgreSQL-specific metrics."""
        results = {
            'total_items': len(pgsql_items),
            'database_metrics': [],
            'bgwriter_metrics': [],
            'replication_metrics': [],
            'connection_metrics': [],
            'table_metrics': []
        }
        
        for item in pgsql_items:
            key = item.get('key_', '').lower()
            
            # Database metrics
            if 'database' in key or 'datname' in key:
                results['database_metrics'].append({
                    'key': item.get('key_'),
                    'name': item.get('name')
                })
            
            # BGWriter
            elif 'bgwriter' in key or 'checkpoint' in key:
                results['bgwriter_metrics'].append({
                    'key': item.get('key_'),
                    'name': item.get('name')
                })
            
            # Replication
            elif any(p in key for p in ['replica', 'slot', 'wal', 'streaming']):
                results['replication_metrics'].append({
                    'key': item.get('key_'),
                    'name': item.get('name')
                })
            
            # Connections
            elif 'numbackends' in key or 'max_connections' in key:
                results['connection_metrics'].append({
                    'key': item.get('key_'),
                    'name': item.get('name')
                })
        
        return results
    
    def analyze_oracle_metrics(self, oracle_items: List[Dict]) -> Dict:
        """Analyze Oracle-specific metrics."""
        results = {
            'total_items': len(oracle_items),
            'tablespace_metrics': [],
            'session_metrics': [],
            'performance_metrics': [],
            'redo_metrics': [],
            'wait_event_metrics': []
        }
        
        for item in oracle_items:
            key = item.get('key_', '').lower()
            
            # Tablespace
            if 'tablespace' in key or 'ts_' in key:
                results['tablespace_metrics'].append({
                    'key': item.get('key_'),
                    'name': item.get('name')
                })
            
            # Sessions
            elif 'session' in key or 'sess' in key:
                results['session_metrics'].append({
                    'key': item.get('key_'),
                    'name': item.get('name')
                })
            
            # Performance
            elif any(p in key for p in ['performance', 'statistic', 'sysstat']):
                results['performance_metrics'].append({
                    'key': item.get('key_'),
                    'name': item.get('name')
                })
            
            # Redo
            elif 'redo' in key or 'archivelog' in key:
                results['redo_metrics'].append({
                    'key': item.get('key_'),
                    'name': item.get('name')
                })
        
        return results
    
    def correlate_with_events(self, db_metrics: List[Dict], events: List[Dict]) -> Dict:
        """Correlate database metrics with events."""
        if not db_metrics or not events:
            return {}
        
        # Find database-related events
        db_events = []
        event_keywords = ['database', 'db', 'mysql', 'postgres', 'oracle', 'sql', 'connection']
        
        for event in events:
            event_name = str(event.get('name', '')).lower()
            if any(kw in event_name for kw in event_keywords):
                db_events.append(event)
        
        return {
            'database_events_count': len(db_events),
            'total_events': len(events),
            'event_types': list(set([e.get('name', '') for e in db_events[:10]]))
        }
    
    def detect_database_anomalies(self, db_items: List[Dict], db_history: List[Dict]) -> Dict:
        """Detect anomalies in database metrics."""
        if not db_history:
            return {}
        
        # Convert to DataFrame
        df = pd.DataFrame(db_history)
        
        if 'value' not in df.columns or 'clock' not in df.columns:
            return {}
        
        anomalies = {
            'high_connections': [],
            'high_memory': [],
            'slow_queries': [],
            'replication_lag': []
        }
        
        # Detect high connections
        if 'connection' in str(db_items).lower():
            connection_items = [i for i in db_items if 'connection' in i.get('key_', '').lower()]
            for item in connection_items:
                item_history = [h for h in db_history if h.get('itemid') == item.get('itemid')]
                if item_history:
                    values = [h.get('value', 0) for h in item_history]
                    if values:
                        max_val = max(values)
                        if max_val > 100:  # Threshold
                            anomalies['high_connections'].append({
                                'item': item.get('key_'),
                                'max_value': max_val
                            })
        
        # Detect high memory usage
        if 'memory' in str(db_items).lower():
            memory_items = [i for i in db_items if 'memory' in i.get('key_', '').lower()]
            for item in memory_items:
                item_history = [h for h in db_history if h.get('itemid') == item.get('itemid')]
                if item_history:
                    values = [h.get('value', 0) for h in item_history]
                    if values:
                        max_val = max(values)
                        if max_val > 0.9:  # 90% threshold
                            anomalies['high_memory'].append({
                                'item': item.get('key_'),
                                'max_value': max_val
                            })
        
        # Detect slow queries
        slow_items = [i for i in db_items if 'slow' in i.get('key_', '').lower()]
        for item in slow_items:
            anomalies['slow_queries'].append({
                'item': item.get('key_'),
                'name': item.get('name')
            })
        
        # Detect replication lag
        lag_items = [i for i in db_items if 'lag' in i.get('key_', '').lower()]
        for item in lag_items:
            anomalies['replication_lag'].append({
                'item': item.get('key_'),
                'name': item.get('name')
            })
        
        return anomalies
