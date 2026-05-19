"""
Zabbix AI Tool - Main Entry Point
==================================
AI-powered analysis tool for Zabbix monitoring data.
Features: Data Analysis, Anomaly Detection, Correlation Analysis
Supports ALL Zabbix data types: CPU, Memory, Disk, Network, Database, Logs, SNMP, Custom
"""

import yaml
import logging
import sys
from pathlib import Path
from datetime import datetime
import json
import pandas as pd

from zabbix_client import ZabbixClient
from data_processor import DataProcessor
from anomaly_detector import AnomalyDetector
from correlation_analyzer import CorrelationAnalyzer
from log_analyzer import LogAnalyzer
from db_analyzer import DatabaseAnalyzer


class ZabbixAITool:
    """Main AI Tool class for Zabbix integration."""
    
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize the AI tool with configuration."""
        self.config = self._load_config(config_path)
        self._setup_logging()
        self.logger = logging.getLogger(__name__)
        
        # Initialize components
        self.zabbix_client = ZabbixClient(
            url=self.config['zabbix']['url'],
            username=self.config['zabbix']['username'],
            password=self.config['zabbix']['password']
        )
        
        self.data_processor = DataProcessor(self.config)
        self.anomaly_detector = AnomalyDetector(self.config)
        self.correlation_analyzer = CorrelationAnalyzer(self.config)
        self.log_analyzer = LogAnalyzer(self.config)
        self.db_analyzer = DatabaseAnalyzer(self.config)
        
        self.logger.info("Zabbix AI Tool initialized successfully")
    
    def _load_config(self, config_path: str) -> dict:
        """Load configuration from YAML file."""
        try:
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            print(f"Configuration file not found: {config_path}")
            sys.exit(1)
        except yaml.YAMLError as e:
            print(f"Error parsing configuration: {e}")
            sys.exit(1)
    
    def _setup_logging(self):
        """Setup logging configuration."""
        log_config = self.config.get('logging', {})
        level = getattr(logging, log_config.get('level', 'INFO'))
        
        # Create logs directory if it doesn't exist
        log_file = log_config.get('file', './logs/zabbix_ai.log')
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)
        
        logging.basicConfig(
            level=level,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
    
    def _resolve_host_ids(self) -> list:
        """Resolve host IDs from configured host names and host groups."""
        zabbix_config = self.config.get('zabbix', {})
        host_names = zabbix_config.get('hosts', []) or []
        group_names = zabbix_config.get('host_groups', []) or []

        host_ids = set()

        if host_names:
            self.logger.info(f"Resolving configured hosts: {host_names}")
            host_ids.update(self.zabbix_client.get_host_ids_by_names(host_names))

        if group_names:
            self.logger.info(f"Resolving hosts from groups: {group_names}")
            group_ids = self.zabbix_client.get_host_group_ids_by_names(group_names)
            if group_ids:
                hosts = self.zabbix_client.get_hosts(group_ids)
                host_ids.update(int(host['hostid']) for host in hosts if 'hostid' in host)

        return list(host_ids)

    def run_analysis(self):
        """Run complete AI analysis on Zabbix data."""
        self.logger.info("Starting Zabbix AI Analysis...")
        
        try:
            # Connect to Zabbix
            self.logger.info("Connecting to Zabbix...")
            connected = self.zabbix_client.connect()
            
            if connected:
                self.logger.info("Resolving hosts to monitor...")
                host_ids = self._resolve_host_ids()
                if host_ids:
                    self.logger.info(f"Monitoring configured hosts by ID: {host_ids}")
                else:
                    self.logger.info("No specific hosts configured; monitoring all hosts.")

                self.logger.info("Fetching comprehensive data from Zabbix...")
                all_data = self.zabbix_client.get_all_data(
                    host_ids=host_ids if host_ids else None,
                    period=self.config['data']['history_period']
                )
                self.zabbix_client.disconnect()
            else:
                self.logger.warning("Could not connect to Zabbix, using mock data")
                all_data = self._generate_mock_data()
            
            # Process and analyze each data type
            results = {}
            
            # 1. NUMERIC DATA (CPU, Memory, Disk, Network, Custom Metrics)
            self.logger.info("=" * 50)
            self.logger.info("Processing NUMERIC METRICS...")
            self.logger.info("=" * 50)
            numeric_results = self._analyze_numeric_data(all_data)
            results['numeric'] = numeric_results
            
            # 2. LOG DATA
            self.logger.info("=" * 50)
            self.logger.info("Processing LOG DATA...")
            self.logger.info("=" * 50)
            log_results = self._analyze_log_data(all_data)
            results['logs'] = log_results
            
            # 3. TEXT DATA
            self.logger.info("=" * 50)
            self.logger.info("Processing TEXT DATA...")
            self.logger.info("=" * 50)
            text_results = self._analyze_text_data(all_data)
            results['text'] = text_results
            
            # 4. DATABASE DATA
            self.logger.info("=" * 50)
            self.logger.info("Processing DATABASE METRICS...")
            self.logger.info("=" * 50)
            db_results = self._analyze_database_data(all_data)
            results['database'] = db_results
            
            # 5. EVENTS & PROBLEMS
            self.logger.info("=" * 50)
            self.logger.info("Processing EVENTS & PROBLEMS...")
            self.logger.info("=" * 50)
            event_results = self._analyze_events(all_data)
            results['events'] = event_results
            
            # Save all results
            self._save_results(results)
            
            # Print summary
            self._print_summary(results)
            
            self.logger.info("Analysis complete!")
            
        except Exception as e:
            self.logger.error(f"Error during analysis: {e}", exc_info=True)
    
    def _analyze_numeric_data(self, all_data: dict) -> dict:
        """Analyze numeric metrics (CPU, memory, disk, network, custom)."""
        results = {}
        
        # Get numeric data
        numeric_history = all_data.get('history', {}).get('numeric_float', [])
        
        if numeric_history:
            df = self.data_processor.create_dataframe(numeric_history)
            if not df.empty:
                df = self.data_processor.process(df)
                
                # Statistical analysis
                stats = self.data_processor.analyze(df)
                results['statistics'] = stats
                
                # Anomaly detection
                if self.config['ai']['anomaly_detection']['enabled']:
                    anomalies = self.anomaly_detector.detect(df)
                    results['anomalies'] = anomalies
                
                # Correlation analysis
                if self.config['ai']['correlation']['enabled']:
                    correlations = self.correlation_analyzer.analyze(df)
                    results['correlations'] = correlations
        
        # Category-specific metrics
        results['cpu_metrics'] = self._analyze_category(all_data.get('cpu_metrics', []), 'CPU')
        results['memory_metrics'] = self._analyze_category(all_data.get('memory_metrics', []), 'Memory')
        results['disk_metrics'] = self._analyze_category(all_data.get('disk_metrics', []), 'Disk')
        results['network_metrics'] = self._analyze_category(all_data.get('network_metrics', []), 'Network')
        
        return results
    
    def _analyze_category(self, items: list, category: str) -> dict:
        """Analyze a specific category of metrics."""
        if not items:
            return {'count': 0}
        
        return {
            'count': len(items),
            'items': [
                {
                    'name': item.get('name'),
                    'key': item.get('key_'),
                    'value_type': item.get('value_type')
                }
                for item in items[:10]  # Top 10
            ]
        }
    
    def _analyze_log_data(self, all_data: dict) -> dict:
        """Analyze log data from Zabbix."""
        results = {}
        
        # Get log history
        log_history = all_data.get('history', {}).get('log', [])
        log_items = all_data.get('log_items', [])
        
        results['log_items_count'] = len(log_items)
        
        if log_history:
            # Analyze logs
            log_analysis = self.log_analyzer.analyze_logs(log_history)
            results['log_analysis'] = log_analysis
            
            # Detect log anomalies
            log_anomalies = self.log_analyzer.detect_log_anomalies(log_history)
            results['log_anomalies'] = log_anomalies
        
        return results
    
    def _analyze_text_data(self, all_data: dict) -> dict:
        """Analyze text/string data."""
        results = {}
        
        # Get text history
        text_history = all_data.get('history', {}).get('text', [])
        string_history = all_data.get('history', {}).get('string', [])
        
        text_items = all_data.get('text_items', [])
        results['text_items_count'] = len(text_items)
        
        if text_history:
            results['sample_text'] = text_history[:5]
        
        if string_history:
            results['sample_string'] = string_history[:5]
        
        return results
    
    def _analyze_database_data(self, all_data: dict) -> dict:
        """Analyze database."""
        results = {}
        
        db_metrics = all_data.get('database_metrics', [])
        results['database_items_count'] = len(db_metrics)
        
        if db_metrics:
            # Identify database types
            db_types = {}
            for item in db_metrics:
                key = item.get('key_', '').lower()
                if 'mysql' in key:
                    db_types['mysql'] = db_types.get('mysql', 0) + 1
                elif 'pgsql' in key or 'postgres' in key:
                    db_types['postgresql'] = db_types.get('postgresql', 0) + 1
                elif 'oracle' in key or 'ora' in key:
                    db_types['oracle'] = db_types.get('oracle', 0) + 1
                elif 'odbc' in key or 'db.' in key:
                    db_types['odbc'] = db_types.get('odbc', 0) + 1
            
            results['database_types'] = db_types
            
            # Analyze database metrics
            db_analysis = self.db_analyzer.analyze(db_metrics)
            results['database_analysis'] = db_analysis
        
        return results
    
    def _analyze_events(self, all_data: dict) -> dict:
        """Analyze events and problems."""
        results = {}
        
        events = all_data.get('events', [])
        problems = all_data.get('problems', [])
        triggers = all_data.get('triggers', [])
        
        results['event_count'] = len(events)
        results['problem_count'] = len(problems)
        results['trigger_count'] = len(triggers)
        
        # Analyze by severity
        if problems:
            severity_counts = {}
            for problem in problems:
                severity = problem.get('severity', 0)
                severity_counts[severity] = severity_counts.get(severity, 0) + 1
            results['problems_by_severity'] = severity_counts
        
        # Trigger analysis
        if triggers:
            trigger_stats = {
                'enabled': sum(1 for t in triggers if t.get('status') == '0'),
                'disabled': sum(1 for t in triggers if t.get('status') != '0')
            }
            results['trigger_stats'] = trigger_stats
        
        return results
    
    def _generate_mock_data(self):
        """Generate comprehensive mock data for testing."""
        self.logger.warning("Using comprehensive mock data for testing")
        
        import numpy as np
        from datetime import datetime, timedelta
        
        # Generate time series - convert to list to get individual datetime values
        timestamps = pd.date_range(end=datetime.now(), periods=500, freq='5min').tolist()
        
        np.random.seed(42)
        
        # Create individual records for numeric data (expand arrays into separate records)
        cpu_values = np.random.randn(500) * 10 + 50
        memory_values = np.random.randn(500) * 100 + 8000
        net_in_values = np.random.randn(500) * 1000 + 5000
        
        # Build list of individual records for numeric data
        numeric_records = []
        for i, ts in enumerate(timestamps):
            numeric_records.extend([
                {
                    'timestamp': ts,
                    'clock': int(ts.timestamp()),
                    'itemid': 1,
                    'item_key': 'system.cpu.load',
                    'value': float(cpu_values[i]),
                    'value_type': 0
                },
                {
                    'timestamp': ts,
                    'clock': int(ts.timestamp()),
                    'itemid': 2,
                    'item_key': 'vm.memory.size',
                    'value': float(memory_values[i]),
                    'value_type': 0
                },
                {
                    'timestamp': ts,
                    'clock': int(ts.timestamp()),
                    'itemid': 4,
                    'item_key': 'net.if.in',
                    'value': float(net_in_values[i]),
                    'value_type': 0
                }
            ])
        
        # Log data - individual records
        log_data = []
        log_messages = [
            "INFO: Application started successfully",
            "WARNING: Memory usage high",
            "ERROR: Connection timeout",
            "CRITICAL: Service unavailable",
            "DEBUG: Processing request"
        ]
        
        for i, ts in enumerate(timestamps[:50]):
            log_data.append({
                'clock': int(ts.timestamp()),
                'timestamp': ts,
                'itemid': 10,
                'item_key': 'log[/var/log/syslog]',
                'value': log_messages[i % len(log_messages)],
                'severity': i % 5,
                'source': 'syslog',
                'value_type': 3
            })
        
        # Database metrics
        db_data = [
            {'item_key': 'mysql.status.Questions', 'value': np.random.randint(1000, 10000)},
            {'item_key': 'mysql.status.Slow_queries', 'value': np.random.randint(0, 100)},
            {'item_key': 'pgsql.stat.database.numbackends', 'value': np.random.randint(1, 50)},
            {'item_key': 'oracle.tablespace.size', 'value': np.random.randint(1000, 100000)}
        ]
        
        return {
            'hosts': [{'hostid': 1, 'name': 'Test Server', 'host': 'test.local'}],
            'host_groups': [{'groupid': 1, 'name': 'Linux Servers'}],
            'cpu_metrics': [{'itemid': 1, 'name': 'CPU Load', 'key_': 'system.cpu.load', 'value_type': 0}],
            'memory_metrics': [{'itemid': 2, 'name': 'Memory Size', 'key_': 'vm.memory.size', 'value_type': 0}],
            'disk_metrics': [{'itemid': 3, 'name': 'Disk Space', 'key_': 'vfs.fs.size', 'value_type': 0}],
            'network_metrics': [{'itemid': 4, 'name': 'Network In', 'key_': 'net.if.in', 'value_type': 0}],
            'database_metrics': db_data,
            'log_items': [{'itemid': 10, 'name': 'System Log', 'key_': 'log[/var/log/syslog]', 'value_type': 3}],
            'text_items': [{'itemid': 11, 'name': 'Config Text', 'key_': 'vfs.file.contents', 'value_type': 2}],
            'snmp_items': [{'itemid': 12, 'name': 'SNMP Interface', 'key_': 'snmp.get', 'value_type': 0}],
            'http_items': [{'itemid': 13, 'name': 'Web Check', 'key_': 'web.test', 'value_type': 0}],
            'triggers': [
                {'triggerid': 1, 'description': 'CPU high', 'status': '0', 'priority': 3},
                {'triggerid': 2, 'description': 'Disk full', 'status': '0', 'priority': 4}
            ],
            'problems': [
                {'eventid': 1, 'name': 'CPU high', 'severity': 3},
                {'eventid': 2, 'name': 'Memory low', 'severity': 3}
            ],
            'events': [{'eventid': 1, 'name': 'Problem', 'severity': 3}],
            'history': {
                'numeric_float': numeric_records,
                'log': log_data
            }
        }
    
    def _save_results(self, results: dict):
        """Save analysis results to files."""
        try:
            output_path = Path(self.config['data']['export_path'])
            # Create directory with proper permissions
            output_path.mkdir(parents=True, exist_ok=True, mode=0o755)
            
            # Save full results
            complete_file = output_path / 'complete_analysis.json'
            with open(complete_file, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            self.logger.info(f"Saved complete analysis to {complete_file}")
            
            # Save summary
            summary_file = output_path / 'summary.json'
            with open(summary_file, 'w') as f:
                summary = {
                    'timestamp': datetime.now().isoformat(),
                    'data_types_processed': list(results.keys()),
                    'numeric_stats': results.get('numeric', {}).get('statistics', {}),
                    'anomaly_count': sum(
                        len(r.get('anomalies', {}).get(k, {}).get('anomalies', []))
                        for k, r in [('overall', results.get('numeric', {}))]
                    ),
                    'log_anomalies': results.get('logs', {}).get('log_anomalies', {}),
                    'database_items': results.get('database', {}).get('database_items_count', 0),
                    'problems': results.get('events', {}).get('problem_count', 0)
                }
                json.dump(summary, f, indent=2, default=str)
            self.logger.info(f"Saved summary to {summary_file}")
            
            self.logger.info(f"Results saved to {output_path}")
        except PermissionError as e:
            self.logger.error(f"Permission denied when saving results: {e}")
            self.logger.warning("Attempting to save to current directory instead")
            try:
                with open('complete_analysis.json', 'w') as f:
                    json.dump(results, f, indent=2, default=str)
                with open('summary.json', 'w') as f:
                    summary = {
                        'timestamp': datetime.now().isoformat(),
                        'data_types_processed': list(results.keys()),
                        'numeric_stats': results.get('numeric', {}).get('statistics', {}),
                        'anomaly_count': sum(
                            len(r.get('anomalies', {}).get(k, {}).get('anomalies', []))
                            for k, r in [('overall', results.get('numeric', {}))]
                        ),
                        'log_anomalies': results.get('logs', {}).get('log_anomalies', {}),
                        'database_items': results.get('database', {}).get('database_items_count', 0),
                        'problems': results.get('events', {}).get('problem_count', 0)
                    }
                    json.dump(summary, f, indent=2, default=str)
                self.logger.info("Results saved to current directory")
            except Exception as fallback_error:
                self.logger.error(f"Failed to save results: {fallback_error}")
        except Exception as e:
            self.logger.error(f"Error saving results: {e}")
    
    def _print_summary(self, results: dict):
        """Print analysis summary."""
        self.logger.info("=" * 60)
        self.logger.info("ANALYSIS SUMMARY")
        self.logger.info("=" * 60)
        
        # Numeric metrics
        numeric = results.get('numeric', {})
        self.logger.info(f"\n[NUMERIC METRICS]")
        self.logger.info(f"  CPU Metrics: {numeric.get('cpu_metrics', {}).get('count', 0)}")
        self.logger.info(f"  Memory Metrics: {numeric.get('memory_metrics', {}).get('count', 0)}")
        self.logger.info(f"  Disk Metrics: {numeric.get('disk_metrics', {}).get('count', 0)}")
        self.logger.info(f"  Network Metrics: {numeric.get('network_metrics', {}).get('count', 0)}")
        
        # Anomalies
        anomalies = numeric.get('anomalies', {})
        total_anomalies = sum(a.get('anomaly_count', 0) for a in anomalies.values())
        self.logger.info(f"\n[ANOMALIES DETECTED]")
        self.logger.info(f"  Total Anomalies: {total_anomalies}")
        
        # Logs
        logs = results.get('logs', {})
        self.logger.info(f"\n[LOG DATA]")
        self.logger.info(f"  Log Items: {logs.get('log_items_count', 0)}")
        self.logger.info(f"  Log Anomalies: {len(logs.get('log_anomalies', {}))}")
        
        # Database
        db = results.get('database', {})
        self.logger.info(f"\n[DATABASE METRICS]")
        self.logger.info(f"  Database Items: {db.get('database_items_count', 0)}")
        
        # Events
        events = results.get('events', {})
        self.logger.info(f"\n[EVENTS & PROBLEMS]")
        self.logger.info(f"  Events: {events.get('event_count', 0)}")
        self.logger.info(f"  Problems: {events.get('problem_count', 0)}")
        self.logger.info(f"  Triggers: {events.get('trigger_count', 0)}")
        
        self.logger.info("=" * 60)


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Zabbix AI Tool - AI-powered analysis for ALL Zabbix data types'
    )
    parser.add_argument(
        '-c', '--config',
        default='config.yaml',
        help='Path to configuration file'
    )
    parser.add_argument(
        '--continuous',
        action='store_true',
        help='Run continuously with specified interval'
    )
    parser.add_argument(
        '--data-type',
        choices=['all', 'numeric', 'logs', 'text', 'database', 'events'],
        default='all',
        help='Specific data type to analyze'
    )
    
    args = parser.parse_args()
    
    # Create and run the tool
    tool = ZabbixAITool(config_path=args.config)
    
    if args.continuous:
        import time
        interval = tool.config['data']['update_interval']
        while True:
            tool.run_analysis()
            time.sleep(interval)
    else:
        tool.run_analysis()


if __name__ == "__main__":
    main()
