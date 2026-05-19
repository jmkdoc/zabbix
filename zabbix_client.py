"""
Zabbix API Client Module
========================
Handles all communication with Zabbix API - Supports ALL data types:
- Numeric (float/unsigned): CPU, memory, disk, network, performance counters
- Text/String: Configuration data, status messages
- Log: System logs, application logs, audit logs
- SNMP traps: Network device traps
- Database: MySQL, PostgreSQL, Oracle, ODBC monitoring
- Custom: User-defined items and scripts
"""

import requests
import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum


class ZabbixValueType(Enum):
    """Zabbix value types."""
    NUMERIC_FLOAT = 0
    NUMERIC_UNSIGNED = 1
    TEXT = 2
    LOG = 3
    STRING = 4
    TEXT_63 = 5  # Longer text (trends)


class ZabbixClient:
    """Client for interacting with Zabbix API."""
    
    # Zabbix value type mappings
    VALUE_TYPES = {
        0: "numeric_float",
        1: "numeric_unsigned", 
        2: "text",
        3: "log",
        4: "string"
    }
    
    def __init__(self, url: str, username: str, password: str):
        """Initialize Zabbix API client."""
        self.url = url
        self.username = username
        self.password = password
        self.auth_token = None
        self.session = requests.Session()
        self.logger = logging.getLogger(__name__)
        
    def connect(self) -> bool:
        """Authenticate with Zabbix API."""
        try:
            # Get API version first
            response = self.session.post(
                f"{self.url}/api_version.php",
                json={"jsonrpc": "2.0", "method": "apiinfo.version", "params": {}, "id": 1},
                timeout=30
            )
            
            # Login
            response = self.session.post(
                f"{self.url}/api_jsonrpc.php",
                json={
                    "jsonrpc": "2.0",
                    "method": "user.login",
                    "params": {
                        "user": self.username,
                        "password": self.password
                    },
                    "id": 1
                },
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                if 'result' in result:
                    self.auth_token = result['result']
                    self.logger.info("Successfully connected to Zabbix API")
                    return True
                else:
                    self.logger.error(f"Login failed: {result.get('error', 'Unknown error')}")
                    return False
            return False
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Connection error: {e}")
            return False
    
    def disconnect(self):
        """Logout from Zabbix API."""
        if self.auth_token:
            try:
                self.session.post(
                    f"{self.url}/api_jsonrpc.php",
                    json={
                        "jsonrpc": "2.0",
                        "method": "user.logout",
                        "params": {},
                        "auth": self.auth_token,
                        "id": 1
                    }
                )
                self.logger.info("Disconnected from Zabbix API")
            except:
                pass
            finally:
                self.auth_token = None
    
    def _call_api(self, method: str, params: Dict = None) -> Any:
        """Make API call to Zabbix."""
        if not self.auth_token:
            self.logger.error("Not authenticated")
            return None
            
        payload = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params or {},
            "auth": self.auth_token,
            "id": 1
        }
        
        try:
            response = self.session.post(
                f"{self.url}/api_jsonrpc.php",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                if 'result' in result:
                    return result['result']
                else:
                    self.logger.error(f"API error: {result.get('error', 'Unknown')}")
            return None
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"API call failed: {e}")
            return None
    
    # ==================== HOSTS & GROUPS ====================
    
    def get_hosts(self, group_ids: List[int] = None) -> List[Dict]:
        """Get all hosts from Zabbix."""
        params = {
            "output": ["hostid", "name", "status", "host", "description"]
        }
        
        if group_ids:
            params["groupids"] = group_ids
            
        return self._call_api("host.get", params) or []
    
    def get_host_groups(self) -> List[Dict]:
        """Get all host groups."""
        return self._call_api("hostgroup.get", {"output": "extend"}) or []

    def get_host_group_ids_by_names(self, names: List[str]) -> List[int]:
        """Get host group IDs by host group names."""
        if not names:
            return []
        groups = self._call_api("hostgroup.get", {
            "output": ["groupid", "name"],
            "filter": {"name": names}
        }) or []
        return [int(group["groupid"]) for group in groups if "groupid" in group]

    def get_host_ids_by_names(self, names: List[str]) -> List[int]:
        """Get host IDs by Zabbix host names."""
        if not names:
            return []
        hosts = self._call_api("host.get", {
            "output": ["hostid", "name", "host"],
            "filter": {"host": names}
        }) or []
        return [int(host["hostid"]) for host in hosts if "hostid" in host]
    
    def get_host_interfaces(self, host_id: int) -> List[Dict]:
        """Get interfaces for a host."""
        return self._call_api("hostinterface.get", {
            "hostids": [host_id],
            "output": "extend"
        }) or []
    
    # ==================== ITEMS - ALL TYPES ====================
    
    def get_items(self, host_ids: List[int] = None, value_type: int = None) -> List[Dict]:
        """Get all items for specified hosts.
        
        Args:
            host_ids: List of host IDs
            value_type: Filter by value type (0=numeric float, 1=numeric unsigned, 2=text, 3=log, 4=string)
        """
        params = {
            "output": ["itemid", "name", "key_", "hostid", "value_type", "units", "delay", "history", "trends"]
        }
        
        if host_ids:
            params["hostids"] = host_ids
            
        if value_type is not None:
            params["filter"] = {"value_type": value_type}
            
        return self._call_api("item.get", params) or []
    
    def get_items_by_key(self, key: str, value_type: int = None) -> List[Dict]:
        """Get items by item key."""
        params = {
            "output": ["itemid", "name", "key_", "hostid", "value_type", "units"],
            "filter": {"key_": key}
        }
        
        if value_type is not None:
            params["filter"]["value_type"] = value_type
            
        return self._call_api("item.get", params) or []
    
    def get_items_by_type(self, host_ids: List[int] = None) -> Dict[str, List[Dict]]:
        """Get items grouped by value type.
        
        Returns:
            Dictionary with keys: numeric_float, numeric_unsigned, text, log, string
        """
        result = {
            "numeric_float": [],
            "numeric_unsigned": [],
            "text": [],
            "log": [],
            "string": []
        }
        
        items = self.get_items(host_ids)
        
        for item in items:
            vt = item.get('value_type', 2)
            type_name = self.VALUE_TYPES.get(vt, "text")
            result[type_name].append(item)
        
        return result
    
    # ==================== CPU / PERFORMANCE METRICS ====================
    
    def get_cpu_metrics(self, host_ids: List[int] = None) -> List[Dict]:
        """Get CPU-related items (load, usage, context switches)."""
        cpu_keys = [
            "system.cpu.load", "system.cpu.num", "system.cpu.util",
            "proc.cpu.util", "system.cpu.switches"
        ]
        
        items = self.get_items(host_ids)
        return [item for item in items if any(key in item.get('key_', '') for key in cpu_keys)]
    
    def get_memory_metrics(self, host_ids: List[int] = None) -> List[Dict]:
        """Get memory-related items (RAM, swap, cache)."""
        memory_keys = [
            "vm.memory.size", "system.memory", "proc.mem", "vm.vmalloc"
        ]
        
        items = self.get_items(host_ids)
        return [item for item in items if any(key in item.get('key_', '') for key in memory_keys)]
    
    def get_disk_metrics(self, host_ids: List[int] = None) -> List[Dict]:
        """Get disk-related items (space, I/O,inode)."""
        disk_keys = [
            "vfs.fs.size", "vfs.fs.inode", "vfs.fs.discovery",
            "vfs.dev.read", "vfs.dev.write", "vfs.dev.discovery"
        ]
        
        items = self.get_items(host_ids)
        return [item for item in items if any(key in item.get('key_', '') for key in disk_keys)]
    
    def get_network_metrics(self, host_ids: List[int] = None) -> List[Dict]:
        """Get network-related items (interfaces, traffic, connections)."""
        network_keys = [
            "net.if.in", "net.if.out", "net.if.total", "net.if.discovery",
            "net.tcp.listen", "net.udp.listen", "net.tcp.conn", "net.tcp.socket"
        ]
        
        items = self.get_items(host_ids)
        return [item for item in items if any(key in item.get('key_', '') for key in network_keys)]
    
    # ==================== DATABASE METRICS ====================
    
    def get_database_metrics(self, host_ids: List[int] = None) -> List[Dict]:
        """Get database monitoring items (MySQL, PostgreSQL, Oracle, ODBC)."""
        db_keys = [
            # MySQL
            "mysql", "mysqld",
            # PostgreSQL  
            "pgsql", "postgres",
            # Oracle
            "oracle", "ora",
            # ODBC
            "db.odbc", "db.select"
        ]
        
        items = self.get_items(host_ids)
        return [item for item in items if any(key in item.get('key_', '').lower() for key in db_keys)]
    
    def get_mysql_metrics(self, host_id: int = None) -> List[Dict]:
        """Get MySQL-specific metrics."""
        host_ids = [host_id] if host_id else None
        items = self.get_items(host_ids)
        return [item for item in items if 'mysql' in item.get('key_', '').lower()]
    
    def get_postgresql_metrics(self, host_id: int = None) -> List[Dict]:
        """Get PostgreSQL-specific metrics."""
        host_ids = [host_id] if host_id else None
        items = self.get_items(host_ids)
        return [item for item in items if 'pgsql' in item.get('key_', '').lower() or 'postgres' in item.get('key_', '').lower()]
    
    def get_oracle_metrics(self, host_id: int = None) -> List[Dict]:
        """Get Oracle-specific metrics."""
        host_ids = [host_id] if host_id else None
        items = self.get_items(host_ids)
        return [item for item in items if 'oracle' in item.get('key_', '').lower() or 'ora' in item.get('key_', '').lower()]
    
    # ==================== LOGS ====================
    
    def get_log_items(self, host_ids: List[int] = None) -> List[Dict]:
        """Get log file monitoring items."""
        return self.get_items(host_ids, value_type=3)  # value_type 3 = LOG
    
    def get_text_items(self, host_ids: List[int] = None) -> List[Dict]:
        """Get text/string items."""
        text_items = self.get_items(host_ids, value_type=2)  # TEXT
        string_items = self.get_items(host_ids, value_type=4)  # STRING
        return text_items + string_items
    
    def get_log_history(self, item_ids: List[int], period: str = "7d") -> List[Dict]:
        """Get log history data.
        
        Returns log entries with timestamp, severity, source, and message.
        """
        period_seconds = self._parse_period(period)
        import time
        time_from = int(time.time()) - period_seconds
        
        history_data = []
        
        for item_id in item_ids:
            # Get LOG type history (value_type 3)
            result = self._call_api("history.get", {
                "history": 3,  # LOG
                "itemids": [item_id],
                "time_from": time_from,
                "output": "extend"
            })
            
            if result:
                for item in result:
                    item['itemid'] = item_id
                    item['clock'] = int(item.get('clock', 0))
                    # Parse log-specific fields
                    item['log_timestamp'] = item.get('timestamp', '')
                    item['log_source'] = item.get('source', '')
                    item['log_severity'] = item.get('severity', 0)
                    item['log_eventid'] = item.get('logeventid', 0)
                    history_data.append(item)
        
        return history_data
    
    def get_text_history(self, item_ids: List[int], period: str = "7d") -> List[Dict]:
        """Get text/string history data."""
        period_seconds = self._parse_period(period)
        import time
        time_from = int(time.time()) - period_seconds
        
        history_data = []
        
        for item_id in item_ids:
            # TEXT (value_type 2)
            result = self._call_api("history.get", {
                "history": 2,  # TEXT
                "itemids": [item_id],
                "time_from": time_from,
                "output": "extend"
            })
            
            if result:
                for item in result:
                    item['itemid'] = item_id
                    item['clock'] = int(item.get('clock', 0))
                    history_data.append(item)
        
        return history_data
    
    # ==================== SNMP ====================
    
    def get_snmp_items(self, host_ids: List[int] = None) -> List[Dict]:
        """Get SNMP monitoring items."""
        items = self.get_items(host_ids)
        # SNMP items typically have specific OID patterns
        return [item for item in items if 'snmp' in item.get('key_', '').lower()]
    
    def get_snmp_traps(self, period: str = "24h") -> List[Dict]:
        """Get SNMP trap data.
        
        Note: SNMP traps are stored as log items with special configuration.
        """
        period_seconds = self._parse_period(period)
        import time
        time_from = int(time.time()) - period_seconds
        
        # Get SNMP trap items (snmptrap[] key)
        trap_items = self._call_api("item.get", {
            "output": ["itemid", "name", "key_", "hostid"],
            "filter": {"key_": "snmptrap[*]"}
        }) or []
        
        trap_data = []
        for item in trap_items:
            result = self._call_api("history.get", {
                "history": 3,  # LOG
                "itemids": [item['itemid']],
                "time_from": time_from,
                "output": "extend"
            })
            
            if result:
                for entry in result:
                    entry['item'] = item
                    trap_data.append(entry)
        
        return trap_data
    
    # ==================== EVENTS ====================
    
    def get_events(self, host_ids: List[int] = None, period: str = "24h") -> List[Dict]:
        """Get events from Zabbix."""
        period_seconds = self._parse_period(period)
        import time
        time_from = int(time.time()) - period_seconds
        
        params = {
            "time_from": time_from,
            "output": "extend",
            "selectHosts": ["name"]
        }
        
        if host_ids:
            params["hostids"] = host_ids
            
        return self._call_api("event.get", params) or []
    
    def get_trigger_events(self, trigger_ids: List[int] = None, period: str = "24h") -> List[Dict]:
        """Get events for specific triggers."""
        period_seconds = self._parse_period(period)
        import time
        time_from = int(time.time()) - period_seconds
        
        params = {
            "time_from": time_from,
            "output": "extend",
            "selectHosts": ["name"],
            "source": 0  # Trigger events
        }
        
        if trigger_ids:
            params["objectids"] = trigger_ids
            
        return self._call_api("event.get", params) or []
    
    # ==================== TRIGGERS ====================
    
    def get_triggers(self, host_ids: List[int] = None) -> List[Dict]:
        """Get triggers."""
        params = {
            "output": ["triggerid", "description", "status", "priority", "lastchange", "recovery_time"]
        }
        
        if host_ids:
            params["hostids"] = host_ids
            
        return self._call_api("trigger.get", params) or []
    
    def get_triggers_by_severity(self, host_ids: List[int] = None, min_priority: int = 3) -> List[Dict]:
        """Get triggers by minimum severity (0=Not classified, 1=Info, 2=Warning, 3=Average, 4=High, 5=Disaster)."""
        params = {
            "output": ["triggerid", "description", "status", "priority", "lastchange"],
            "filter": {"status": 0, "priority": [min_priority, 4, 5]}
        }
        
        if host_ids:
            params["hostids"] = host_ids
            
        return self._call_api("trigger.get", params) or []
    
    # ==================== PROBLEMS ====================
    
    def get_problems(self, host_ids: List[int] = None, severity: int = None) -> List[Dict]:
        """Get current problems."""
        params = {
            "output": "extend",
            "selectHosts": ["name"],
            "selectTags": "extend"
        }
        
        if host_ids:
            params["hostids"] = host_ids
            
        if severity is not None:
            params["severities"] = [severity]
            
        return self._call_api("problem.get", params) or []
    
    def get_problems_by_tag(self, tag: str, value: str = None) -> List[Dict]:
        """Get problems filtered by tag."""
        params = {
            "output": "extend",
            "selectHosts": ["name"],
            "tags": [{"tag": tag, "value": value or ""}]
        }
        
        return self._call_api("problem.get", params) or []
    
    # ==================== HISTORY - ALL TYPES ====================
    
    def get_history(self, item_ids: List[int], period: str = "7d", 
                   value_type: int = None) -> List[Dict]:
        """Get historical data for items.
        
        Args:
            item_ids: List of item IDs
            period: Time period (e.g., "7d", "24h", "1h")
            value_type: Specific value type (0=numeric, 2=text, 3=log)
        """
        period_seconds = self._parse_period(period)
        import time
        time_from = int(time.time()) - period_seconds
        
        history_data = []
        
        # Get item info to determine value types
        items_info = {}
        for item_id in item_ids:
            result = self._call_api("item.get", {
                "itemids": [item_id],
                "output": ["itemid", "value_type", "key_"]
            })
            if result:
                items_info[item_id] = result[0]
        
        # Group by value type
        for vt in [0, 1, 2, 3, 4]:
            if value_type is not None and vt != value_type:
                continue
                
            item_ids_for_type = [
                item_id for item_id, info in items_info.items() 
                if info.get('value_type') == vt
            ]
            
            if not item_ids_for_type:
                continue
            
            result = self._call_api("history.get", {
                "history": vt,
                "itemids": item_ids_for_type,
                "time_from": time_from,
                "output": "extend"
            })
            
            if result:
                for item in result:
                    item['value_type_name'] = self.VALUE_TYPES.get(vt, "unknown")
                    history_data.append(item)
        
        return history_data
    
    def get_all_history_by_type(self, host_ids: List[int] = None, period: str = "7d") -> Dict[str, List[Dict]]:
        """Get all history data grouped by value type.
        
        Returns:
            Dictionary with keys: numeric_float, numeric_unsigned, text, log, string
        """
        result = {
            "numeric_float": [],
            "numeric_unsigned": [],
            "text": [],
            "log": [],
            "string": []
        }
        
        items = self.get_items(host_ids)
        
        # Group items by value type
        items_by_type = {0: [], 1: [], 2: [], 3: [], 4: []}
        for item in items:
            vt = item.get('value_type', 2)
            if vt in items_by_type:
                items_by_type[vt].append(item['itemid'])
        
        # Fetch history for each type
        for vt, item_ids in items_by_type.items():
            if not item_ids:
                continue
                
            history = self.get_history(item_ids, period, value_type=vt)
            type_name = self.VALUE_TYPES.get(vt, "unknown")
            result[type_name] = history
        
        return result
    
    def get_trend_data(self, item_id: int, period: str = "7d") -> List[Dict]:
        """Get trend data (aggregated hourly/daily)."""
        period_seconds = self._parse_period(period)
        
        import time
        time_from = int(time.time()) - period_seconds
        
        return self._call_api("trend.get", {
            "itemids": [item_id],
            "time_from": time_from,
            "output": "extend"
        }) or []
    
    # ==================== TEMPLATES ====================
    
    def get_templates(self, host_ids: List[int] = None) -> List[Dict]:
        """Get templates."""
        params = {"output": ["templateid", "name"]}
        
        if host_ids:
            params["hostids"] = host_ids
            
        return self._call_api("template.get", params) or []
    
    def get_template_items(self, template_ids: List[int]) -> List[Dict]:
        """Get items from templates."""
        return self._call_api("item.get", {
            "hostids": template_ids,
            "output": ["itemid", "name", "key_", "value_type"]
        }) or []
    
    # ==================== DISCOVERY ====================
    
    def get_discovery_rules(self, host_ids: List[int] = None) -> List[Dict]:
        """Get discovery rules (LLD)."""
        params = {"output": ["itemid", "name", "key_", "hostid"]}
        
        if host_ids:
            params["hostids"] = host_ids
            
        return self._call_api("discoveryrule.get", params) or []
    
    def get_discovery_data(self, item_ids: List[int] = None, period: str = "24h") -> List[Dict]:
        """Get discovery data (LLD history)."""
        period_seconds = self._parse_period(period)
        
        import time
        time_from = int(time.time()) - period_seconds
        
        params = {
            "time_from": time_from,
            "output": "extend"
        }
        
        if item_ids:
            params["itemids"] = item_ids
            
        return self._call_api("drule.get", params) or []
    
    # ==================== MAINTENANCE ====================
    
    def get_maintenances(self) -> List[Dict]:
        """Get maintenance periods."""
        return self._call_api("maintenance.get", {
            "output": "extend",
            "selectHosts": ["name"],
            "selectGroups": ["name"]
        }) or []
    
    # ==================== HTTP AGENT ====================
    
    def get_http_items(self, host_ids: List[int] = None) -> List[Dict]:
        """Get HTTP agent items (web monitoring)."""
        items = self.get_items(host_ids)
        return [item for item in items if item.get('type') == 19]  # Type 19 = HTTP agent
    
    def get_web_scenarios(self, host_ids: List[int] = None) -> List[Dict]:
        """Get web monitoring scenarios."""
        params = {"output": ["httptestid", "name", "hostid", "steps"]}
        
        if host_ids:
            params["hostids"] = host_ids
            
        return self._call_api("httptest.get", params) or []
    
    # ==================== CUSTOM ITEMS ====================
    
    def get_external_items(self, host_ids: List[int] = None) -> List[Dict]:
        """Get external check items (script, ssh, telnet, etc)."""
        items = self.get_items(host_ids)
        # External check types: 0=Zabbix agent, 1=SNMPv1, 2=SNMPv2c, 3=SNMPv3,
        # 9=Calculated, 10=SSH, 11=Telnet, 12=Script, 13=DB monitor, 14=IPMI, 15=SNMP trap
        external_types = [10, 11, 12, 13]
        return [item for item in items if item.get('type') in external_types]
    
    def get_calculated_items(self, host_ids: List[int] = None) -> List[Dict]:
        """Get calculated items."""
        items = self.get_items(host_ids)
        return [item for item in items if item.get('type') == 9]  # Type 9 = Calculated
    
    def get_ipmi_items(self, host_ids: List[int] = None) -> List[Dict]:
        """Get IPMI monitoring items."""
        items = self.get_items(host_ids)
        return [item for item in items if item.get('type') == 14]  # Type 14 = IPMI
    
    def get_jmx_items(self, host_ids: List[int] = None) -> List[Dict]:
        """Get JMX monitoring items."""
        items = self.get_items(host_ids)
        return [item for item in items if item.get('type') == 16]  # Type 16 = JMX
    
    def get_agent_items(self, host_ids: List[int] = None) -> List[Dict]:
        """Get Zabbix agent items (passive)."""
        items = self.get_items(host_ids)
        return [item for item in items if item.get('type') == 0]  # Type 0 = Zabbix agent
    
    def get_agent_active_items(self, host_ids: List[int] = None) -> List[Dict]:
        """Get Zabbix agent items (active)."""
        items = self.get_items(host_ids)
        return [item for item in items if item.get('type') == 7]  # Type 7 = Zabbix agent (active)
    
    # ==================== UTILITY METHODS ====================
    
    def _parse_period(self, period: str) -> int:
        """Parse period string to seconds."""
        period = period.lower().strip()
        
        units = {
            's': 1,
            'm': 60,
            'h': 3600,
            'd': 86400,
            'w': 604800
        }
        
        for unit, multiplier in units.items():
            if period.endswith(unit):
                try:
                    value = int(period[:-1])
                    return value * multiplier
                except ValueError:
                    pass
        
        # Default to 7 days
        return 7 * 86400
    
    def get_inventory(self, host_ids: List[int] = None) -> List[Dict]:
        """Get host inventory data."""
        params = {
            "output": "extend",
            "selectItems": ["name", "key_"]
        }
        
        if host_ids:
            params["hostids"] = host_ids
            
        return self._call_api("host.get", params) or []
    
    def get_autoregistration(self, period: str = "24h") -> List[Dict]:
        """Get autoregistration events."""
        period_seconds = self._parse_period(period)
        
        import time
        time_from = int(time.time()) - period_seconds
        
        return self._call_api("event.get", {
            "time_from": time_from,
            "source": 2,  # Autoregistration
            "output": "extend"
        }) or []
    
    # ==================== COMPREHENSIVE DATA FETCH ====================
    
    def get_all_data(self, host_ids: List[int] = None, period: str = "7d") -> Dict[str, Any]:
        """Get comprehensive data from Zabbix.
        
        Returns all data types: metrics, logs, events, problems, etc.
        """
        self.logger.info("Fetching comprehensive data from Zabbix...")
        
        all_data = {
            "hosts": self.get_hosts(host_ids),
            "host_groups": self.get_host_groups(),
            "items_by_type": self.get_items_by_type(host_ids),
            "cpu_metrics": self.get_cpu_metrics(host_ids),
            "memory_metrics": self.get_memory_metrics(host_ids),
            "disk_metrics": self.get_disk_metrics(host_ids),
            "network_metrics": self.get_network_metrics(host_ids),
            "database_metrics": self.get_database_metrics(host_ids),
            "log_items": self.get_log_items(host_ids),
            "text_items": self.get_text_items(host_ids),
            "snmp_items": self.get_snmp_items(host_ids),
            "http_items": self.get_http_items(host_ids),
            "triggers": self.get_triggers(host_ids),
            "problems": self.get_problems(host_ids),
            "events": self.get_events(host_ids, period),
            "discovery_rules": self.get_discovery_rules(host_ids),
            "history": self.get_all_history_by_type(host_ids, period)
        }
        
        return all_data
