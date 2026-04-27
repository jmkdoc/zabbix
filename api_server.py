"""
Grafana API Server
==================
Flask-based REST API that serves AI analysis results to Grafana.
Implements the SimpleJSON datasource protocol for Grafana integration.

Run: python api_server.py
"""

import os
import json
import logging
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List

from flask import Flask, jsonify, request
from flask_cors import CORS
import yaml


app = Flask(__name__)
CORS(app)

logger = logging.getLogger(__name__)


def load_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """Load configuration from YAML file."""
    try:
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    except Exception as e:
        logger.error(f"Failed to load config: {e}")
        return {}


def get_export_path(config: Dict) -> Path:
    """Get the export path from config."""
    export_path = config.get('data', {}).get('export_path', './data/exports')
    return Path(export_path)


def load_json_file(filename: str, config: Dict) -> Optional[Dict]:
    """Load a JSON file from the export directory."""
    export_path = get_export_path(config)
    filepath = export_path / filename
    
    if not filepath.exists():
        return None
    
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load {filename}: {e}")
        return None


# =============================================================================
# SIMPLEJSON PROTOCOL ENDPOINTS
# =============================================================================

@app.route('/', methods=['GET'])
def health():
    """SimpleJSON health check."""
    return "OK", 200


@app.route('/search', methods=['POST'])
def search():
    """Return available metrics for SimpleJSON."""
    metrics = [
        "summary",
        "anomalies",
        "anomalies.counts",
        "correlations.strong",
        "correlations.pairwise",
        "statistics",
        "logs.severity",
        "logs.errors",
        "logs.bursts",
        "database.types",
        "database.performance",
        "events.problems",
        "events.triggers",
        "metrics.cpu",
        "metrics.memory",
        "metrics.disk",
        "metrics.network"
    ]
    return jsonify(metrics)


@app.route('/query', methods=['POST'])
def query():
    """Handle SimpleJSON queries."""
    req = request.get_json()
    targets = req.get('targets', [])
    
    if not targets:
        return jsonify([])
    
    config = load_config()
    results = []
    
    for target in targets:
        metric = target.get('target', '')
        
        if metric == 'summary':
            data = _get_summary_table(config)
            results.append({"columns": data['columns'], "rows": data['rows'], "type": "table"})
        
        elif metric == 'anomalies':
            data = _get_anomalies_table(config)
            results.append({"columns": data['columns'], "rows": data['rows'], "type": "table"})
        
        elif metric == 'anomalies.counts':
            data = _get_anomaly_counts(config)
            results.append({"columns": data['columns'], "rows": data['rows'], "type": "table"})
        
        elif metric == 'correlations.strong':
            data = _get_strong_correlations(config)
            results.append({"columns": data['columns'], "rows": data['rows'], "type": "table"})
        
        elif metric == 'correlations.pairwise':
            data = _get_pairwise_correlations(config)
            results.append({"columns": data['columns'], "rows": data['rows'], "type": "table"})
        
        elif metric == 'statistics':
            data = _get_statistics_table(config)
            results.append({"columns": data['columns'], "rows": data['rows'], "type": "table"})
        
        elif metric == 'logs.severity':
            data = _get_log_severity(config)
            results.append({"columns": data['columns'], "rows": data['rows'], "type": "table"})
        
        elif metric == 'logs.errors':
            data = _get_log_errors(config)
            results.append({"columns": data['columns'], "rows": data['rows'], "type": "table"})
        
        elif metric == 'logs.bursts':
            data = _get_log_bursts(config)
            results.append({"columns": data['columns'], "rows": data['rows'], "type": "table"})
        
        elif metric == 'database.types':
            data = _get_database_types(config)
            results.append({"columns": data['columns'], "rows": data['rows'], "type": "table"})
        
        elif metric == 'database.performance':
            data = _get_database_performance(config)
            results.append({"columns": data['columns'], "rows": data['rows'], "type": "table"})
        
        elif metric == 'events.problems':
            data = _get_problems(config)
            results.append({"columns": data['columns'], "rows": data['rows'], "type": "table"})
        
        elif metric == 'events.triggers':
            data = _get_trigger_stats(config)
            results.append({"columns": data['columns'], "rows": data['rows'], "type": "table"})
        
        elif metric == 'metrics.cpu':
            data = _get_metric_summary(config, 'cpu_metrics')
            results.append({"columns": data['columns'], "rows": data['rows'], "type": "table"})
        
        elif metric == 'metrics.memory':
            data = _get_metric_summary(config, 'memory_metrics')
            results.append({"columns": data['columns'], "rows": data['rows'], "type": "table"})
        
        elif metric == 'metrics.disk':
            data = _get_metric_summary(config, 'disk_metrics')
            results.append({"columns": data['columns'], "rows": data['rows'], "type": "table"})
        
        elif metric == 'metrics.network':
            data = _get_metric_summary(config, 'network_metrics')
            results.append({"columns": data['columns'], "rows": data['rows'], "type": "table"})
    
    return jsonify(results)


@app.route('/annotations', methods=['POST'])
def annotations():
    """Return annotations for SimpleJSON."""
    return jsonify([])


# =============================================================================
# DATA HELPERS
# =============================================================================

def _get_summary_table(config):
    data = load_json_file('summary.json', config) or {}
    numeric_stats = data.get('numeric_stats', {})
    
    columns = [
        {"text": "Metric", "type": "string"},
        {"text": "Timestamp", "type": "string"},
        {"text": "Mean", "type": "number"},
        {"text": "Median", "type": "number"},
        {"text": "Std", "type": "number"},
        {"text": "Min", "type": "number"},
        {"text": "Max", "type": "number"},
        {"text": "Percentile 95", "type": "number"},
        {"text": "Trend", "type": "string"}
    ]
    
    rows = []
    for metric, stats in numeric_stats.items():
        rows.append([
            metric,
            data.get('timestamp', ''),
            stats.get('mean', 0),
            stats.get('median', 0),
            stats.get('std', 0),
            stats.get('min', 0),
            stats.get('max', 0),
            stats.get('percentile_95', 0),
            stats.get('trend', '')
        ])
    
    return {"columns": columns, "rows": rows}


def _get_anomalies_table(config):
    data = load_json_file('complete_analysis.json', config) or {}
    anomalies = data.get('numeric', {}).get('anomalies', {})
    
    columns = [
        {"text": "Metric", "type": "string"},
        {"text": "Anomaly Count", "type": "number"},
        {"text": "Anomaly %", "type": "number"}
    ]
    
    rows = []
    for metric, result in anomalies.items():
        rows.append([
            metric,
            result.get('anomaly_count', 0),
            round(result.get('anomaly_percentage', 0), 2)
        ])
    
    return {"columns": columns, "rows": rows}


def _get_anomaly_counts(config):
    data = load_json_file('complete_analysis.json', config) or {}
    anomalies = data.get('numeric', {}).get('anomalies', {})
    
    columns = [
        {"text": "Metric", "type": "string"},
        {"text": "Count", "type": "number"},
        {"text": "Percentage", "type": "number"}
    ]
    
    rows = []
    for metric, res in anomalies.items():
        rows.append([
            metric,
            res.get('anomaly_count', 0),
            round(res.get('anomaly_percentage', 0), 2)
        ])
    
    return {"columns": columns, "rows": rows}


def _get_strong_correlations(config):
    data = load_json_file('complete_analysis.json', config) or {}
    correlations = data.get('numeric', {}).get('correlations', {})
    strong = correlations.get('strong_correlations', [])
    
    columns = [
        {"text": "Pair", "type": "string"},
        {"text": "Correlation", "type": "number"},
        {"text": "P-Value", "type": "number"},
        {"text": "Strength", "type": "string"}
    ]
    
    rows = []
    for item in strong:
        rows.append([
            item.get('pair', ''),
            round(item.get('correlation', 0), 4),
            round(item.get('p_value', 0), 4),
            item.get('strength', '')
        ])
    
    return {"columns": columns, "rows": rows}


def _get_pairwise_correlations(config):
    data = load_json_file('complete_analysis.json', config) or {}
    correlations = data.get('numeric', {}).get('correlations', {})
    pairwise = correlations.get('pairwise', {})
    
    columns = [
        {"text": "Metric 1", "type": "string"},
        {"text": "Metric 2", "type": "string"},
        {"text": "Correlation", "type": "number"},
        {"text": "Abs Correlation", "type": "number"},
        {"text": "P-Value", "type": "number"},
        {"text": "Method", "type": "string"}
    ]
    
    rows = []
    for pair, info in pairwise.items():
        parts = pair.split(' <-> ')
        if len(parts) == 2:
            rows.append([
                parts[0],
                parts[1],
                round(info.get('correlation', 0), 4),
                round(info.get('abs_correlation', 0), 4),
                round(info.get('p_value', 0), 4),
                info.get('method', '')
            ])
    
    return {"columns": columns, "rows": rows}


def _get_statistics_table(config):
    data = load_json_file('complete_analysis.json', config) or {}
    stats = data.get('numeric', {}).get('statistics', {})
    
    columns = [
        {"text": "Metric", "type": "string"},
        {"text": "Mean", "type": "number"},
        {"text": "Median", "type": "number"},
        {"text": "Std", "type": "number"},
        {"text": "Min", "type": "number"},
        {"text": "Max", "type": "number"},
        {"text": "Percentile 95", "type": "number"},
        {"text": "Trend", "type": "string"}
    ]
    
    rows = []
    for metric, metrics in stats.items():
        rows.append([
            metric,
            metrics.get('mean', 0),
            metrics.get('median', 0),
            metrics.get('std', 0),
            metrics.get('min', 0),
            metrics.get('max', 0),
            metrics.get('percentile_95', 0),
            metrics.get('trend', '')
        ])
    
    return {"columns": columns, "rows": rows}


def _get_log_severity(config):
    data = load_json_file('complete_analysis.json', config) or {}
    log_analysis = data.get('logs', {}).get('log_analysis', {})
    severity = log_analysis.get('severity_distribution', {})
    by_name = severity.get('by_name', {})
    
    columns = [
        {"text": "Severity", "type": "string"},
        {"text": "Count", "type": "number"}
    ]
    
    rows = [[name, count] for name, count in by_name.items()]
    return {"columns": columns, "rows": rows}


def _get_log_errors(config):
    data = load_json_file('complete_analysis.json', config) or {}
    log_analysis = data.get('logs', {}).get('log_analysis', {})
    errors = log_analysis.get('error_analysis', {})
    
    columns = [
        {"text": "Pattern", "type": "string"},
        {"text": "Count", "type": "number"}
    ]
    
    rows = [[pattern, count] for pattern, count in errors.get('error_pattern_counts', {}).items()]
    return {"columns": columns, "rows": rows}


def _get_log_bursts(config):
    data = load_json_file('complete_analysis.json', config) or {}
    log_anomalies = data.get('logs', {}).get('log_anomalies', {})
    bursts = log_anomalies.get('burst_detection', [])
    
    columns = [
        {"text": "Timestamp", "type": "string"},
        {"text": "Count", "type": "number"},
        {"text": "Threshold", "type": "number"}
    ]
    
    rows = []
    for burst in bursts:
        rows.append([
            burst.get('timestamp', ''),
            burst.get('count', 0),
            round(burst.get('threshold', 0), 2)
        ])
    
    return {"columns": columns, "rows": rows}


def _get_database_types(config):
    data = load_json_file('complete_analysis.json', config) or {}
    db = data.get('database', {})
    db_types = db.get('database_types', {})
    
    columns = [
        {"text": "Type", "type": "string"},
        {"text": "Count", "type": "number"}
    ]
    
    rows = [[db_type, count] for db_type, count in db_types.items()]
    return {"columns": columns, "rows": rows}


def _get_database_performance(config):
    data = load_json_file('complete_analysis.json', config) or {}
    db_analysis = data.get('database', {}).get('database_analysis', {})
    indicators = db_analysis.get('performance_indicators', {})
    
    columns = [
        {"text": "Category", "type": "string"},
        {"text": "Count", "type": "number"}
    ]
    
    rows = [[category, len(items)] for category, items in indicators.items()]
    return {"columns": columns, "rows": rows}


def _get_problems(config):
    data = load_json_file('complete_analysis.json', config) or {}
    events = data.get('events', {})
    severity_counts = events.get('problems_by_severity', {})
    
    severity_names = {
        "0": "Not classified",
        "1": "Information",
        "2": "Warning",
        "3": "Average",
        "4": "High",
        "5": "Disaster"
    }
    
    columns = [
        {"text": "Severity", "type": "string"},
        {"text": "Severity Code", "type": "number"},
        {"text": "Count", "type": "number"}
    ]
    
    rows = []
    for sev, count in severity_counts.items():
        rows.append([
            severity_names.get(str(sev), str(sev)),
            int(sev),
            count
        ])
    
    return {"columns": columns, "rows": rows}


def _get_trigger_stats(config):
    data = load_json_file('complete_analysis.json', config) or {}
    events = data.get('events', {})
    trigger_stats = events.get('trigger_stats', {})
    
    columns = [
        {"text": "Status", "type": "string"},
        {"text": "Count", "type": "number"}
    ]
    
    rows = [
        ["Enabled", trigger_stats.get('enabled', 0)],
        ["Disabled", trigger_stats.get('disabled', 0)]
    ]
    
    return {"columns": columns, "rows": rows}


def _get_metric_summary(config, metric_key):
    data = load_json_file('complete_analysis.json', config) or {}
    metric = data.get('numeric', {}).get(metric_key, {})
    
    columns = [
        {"text": "Category", "type": "string"},
        {"text": "Count", "type": "number"}
    ]
    
    rows = [[metric_key.replace('_metrics', '').upper(), metric.get('count', 0)]]
    return {"columns": columns, "rows": rows}


# =============================================================================
# LEGACY REST ENDPOINTS (for direct API usage)
# =============================================================================

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({"status": "ok", "timestamp": datetime.now().isoformat()})


@app.route('/api/summary', methods=['GET'])
def get_summary():
    config = load_config()
    data = load_json_file('summary.json', config)
    if data is None:
        return jsonify({"error": "Summary not found. Run analysis first."}), 404
    return jsonify(data)


@app.route('/api/anomalies', methods=['GET'])
def get_anomalies():
    config = load_config()
    data = load_json_file('complete_analysis.json', config)
    if data is None:
        return jsonify({"error": "Analysis not found. Run analysis first."}), 404
    return jsonify(data.get('numeric', {}).get('anomalies', {}))


@app.route('/api/correlations', methods=['GET'])
def get_correlations():
    config = load_config()
    data = load_json_file('complete_analysis.json', config)
    if data is None:
        return jsonify({"error": "Analysis not found. Run analysis first."}), 404
    return jsonify(data.get('numeric', {}).get('correlations', {}))


@app.route('/api/statistics', methods=['GET'])
def get_statistics():
    config = load_config()
    data = load_json_file('complete_analysis.json', config)
    if data is None:
        return jsonify({"error": "Analysis not found. Run analysis first."}), 404
    return jsonify(data.get('numeric', {}).get('statistics', {}))


@app.route('/api/logs', methods=['GET'])
def get_logs():
    config = load_config()
    data = load_json_file('complete_analysis.json', config)
    if data is None:
        return jsonify({"error": "Analysis not found. Run analysis first."}), 404
    return jsonify(data.get('logs', {}))


@app.route('/api/database', methods=['GET'])
def get_database():
    config = load_config()
    data = load_json_file('complete_analysis.json', config)
    if data is None:
        return jsonify({"error": "Analysis not found. Run analysis first."}), 404
    return jsonify(data.get('database', {}))


@app.route('/api/events', methods=['GET'])
def get_events():
    config = load_config()
    data = load_json_file('complete_analysis.json', config)
    if data is None:
        return jsonify({"error": "Analysis not found. Run analysis first."}), 404
    return jsonify(data.get('events', {}))


# =============================================================================
# MAIN
# =============================================================================

def run_server(config_path: str = "config.yaml"):
    """Run the Flask API server."""
    config = load_config(config_path)
    
    # Setup logging
    log_config = config.get('logging', {})
    level = getattr(logging, log_config.get('level', 'INFO'))
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    # Get server config
    server_config = config.get('grafana', {}).get('api_server', {})
    host = server_config.get('host', '0.0.0.0')
    port = server_config.get('port', 5000)
    
    logger.info(f"Starting Grafana API Server on {host}:{port}")
    logger.info(f"Serving data from: {get_export_path(config)}")
    
    app.run(host=host, port=port, debug=False)


if __name__ == "__main__":
    run_server()

