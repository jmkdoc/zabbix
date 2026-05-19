# Zabbix AI Tool

AI-powered analysis tool for Zabbix monitoring data with comprehensive support for ALL data types.

## Features

### Data Analysis
- Statistical metrics: mean, median, std, min, max, percentiles (95th, 99th)
- Trend analysis (increasing, decreasing, stable)
- Data cleaning: missing value handling, outlier removal

### Anomaly Detection (3 Methods)
- **Isolation Forest** - Machine learning based
- **Z-Score** - Statistical method  
- **MAD (Median Absolute Deviation)** - Robust statistical method

### Correlation Analysis
- Pairwise correlations (Pearson, Spearman, Kendall)
- Cross-correlation with lag analysis
- Leading indicator detection

## Supported Zabbix Data Types

### 1. Numeric Metrics
- **CPU**: system.cpu.load, system.cpu.util, proc.cpu.util
- **Memory**: vm.memory.size, system.memory, proc.mem
- **Disk**: vfs.fs.size, vfs.fs.inode, vfs.dev.read/write
- **Network**: net.if.in/out, net.tcp.listen, net.udp.listen

### 2. Log Data
- System logs (log[])
- Application logs
- Audit logs
- Log severity analysis

### 3. Text/String Data
- Configuration files
- Status messages
- vfs.file.contents

### 4. Database Monitoring
- **MySQL**: mysql.status.*, mysql.*
- **PostgreSQL**: pgsql.*, postgres.*
- **Oracle**: oracle.*, ora.*
- **ODBC**: db.odbc.*, db.select

### 5. SNMP Data
- SNMP items
- SNMP traps (snmptrap[*])

### 6. Custom Items$
- External checks (SSH, Telnet, Script)
- Calculated items
- HTTP agent items
- IPMI items
- JMX items

### 7. Events & Problems
- Trigger events
- Problems by severity
- Trigger statistics

## Requirements

- Python 3.8+
- See `requirements.txt` for Python dependencies

## Installation

```
pip install -r requirements.txt
```

## Configuration

Edit `config.yaml` to configure:

- **Zabbix Connection**: URL, username, password
- **Host Selection**: `hosts` and/or `host_groups` to restrict monitoring to local hosts or host groups
- **AI Settings**: Anomaly detection method, correlation thresholds
- **Data Settings**: History period, update interval, export paths

## Usage

### Basic Usage
```
python main.py
```

### Continuous Mode
```
python main.py --continuous
```

### Specific Data Type
```
python main.py --data-type logs
python main.py --data-type database
python main.py --data-type numeric
```

## Output

The tool generates the following outputs in `data/exports/`:

- `complete_analysis.json` - Full analysis results
- `summary.json` - Summary of findings
- `anomalies.json` - Detected anomalies
- `correlations.json` - Correlation analysis results
- `statistics.json` - Statistical metrics

## Project Structure

```
zabbix-ai-tool/
├── main.py                 # Main entry point
├── config.yaml            # Configuration file
├── requirements.txt       # Python dependencies
├── zabbix_client.py       # Zabbix API client (ALL data types)
├── data_processor.py     # Data processing & statistics
├── anomaly_detector.py   # Anomaly detection algorithms
├── correlation_analyzer.py # Correlation analysis
├── log_analyzer.py       # Log analysis (logs, traps)
├── db_analyzer.py        # Database analysis (MySQL, PostgreSQL, Oracle)
└── README.md            # Documentation
```

## Testing

The tool includes comprehensive mock data generation for testing when Zabbix is unavailable.

## License

MIT License
