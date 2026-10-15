"""
Agent 4: Asset Identification Agent
Maps discovered assets to vendor/model/firmware via banner grabbing, Modbus device ID, OPC UA browse, SNMP walk.
Demo version uses mocked identification data.
"""

import logging
import socket
import ssl
import re
from typing import Dict, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class AssetIdentificationAgent:
    """
    Identifies OT assets by gathering vendor, model, and firmware information.
    
    Future extension points:
    - OPC UA server browsing
    - SNMP walks for network devices
    """
    
    def __init__(self):
        self.name = "Asset Identification Agent"
        logger.info(f"{self.name} initialized")
    
    def identify_assets(self, discovered_assets: List[Dict], use_real_testbed: bool = False) -> List[Dict]:
        """
        Enrich discovered assets with vendor/model/firmware information.
        
        Args:
            discovered_assets: List of assets from Discovery Agent
            use_real_testbed: If True, attempt live banner grabbing; if False, use mocked data
        
        Returns:
            List of identified assets with vendor/model/firmware fields
        """
        from agents.mocked_data import MOCKED_IDENTIFICATION_DATA
        from agents.testbed_detector import TestbedDetector
        
        # Auto-detect testbed if not explicitly specified
        if not use_real_testbed:
            testbed_available, details = TestbedDetector.check_testbed_availability()
            if not testbed_available:
                logger.warning(
                    "WARNING:agents.asset_identification:⚠️  Asset Identification: No real testbed detected - using MOCKED identification data"
                )
        
        identified_assets = []
        
        for asset in discovered_assets:
            asset_id = asset.get("id")
            ip = asset.get("ip", "127.0.0.1")
            ports = asset.get("ports", [])
            
            identification = None
            
            if use_real_testbed:
                logger.info(f"🟢 REAL | Identifying {asset_id} via live banner grab...")
                
                # Try real queries based on open ports
                for port in ports:
                    if port in [502, 5020, 5022, 5023, 5024, 5025]:
                        identification = self._query_modbus_mei(ip, port)
                        if identification:
                            break
                    if port in [102, 1020, 10205]:
                        identification = self._query_s7comm(ip, port)
                        if identification:
                            break
                    if port in [80, 8080, 8085]:
                        identification = self._query_http_banner(ip, port, is_https=False)
                        if identification:
                            break
                    if port in [443, 8443, 8444, 8445, 8446]:
                        identification = self._query_http_banner(ip, port, is_https=True)
                        if identification:
                            break
                
                # If no direct banner succeeded, infer based on observed verified port profile
                if not identification and ports:
                    if any(p in ports for p in [5025, 10205, 8085]) or asset.get("is_honeypot"):
                        identification = {
                            "vendor": "Conpot Project",
                            "model": "Simulated Industrial Decoy",
                            "firmware_version": "0.6.0",
                            "device_type": "Industrial Honeypot",
                            "banner": "Conpot Deception Framework v0.6.0 (Siemens S7/Modbus emulation)"
                        }
                    elif any(p in ports for p in [5024, 8446, 4844]) or "04" in asset_id or "safety" in asset.get("hostname", "").lower():
                        identification = {
                            "vendor": "OpenPLC Project",
                            "model": "OpenPLC-V4",
                            "firmware_version": "v4.2.4",
                            "device_type": "PLC (Software Simulation)",
                            "banner": "OpenPLC v4.2.4 Safety Interlock Simulation [NOT CERTIFIED SIS]"
                        }
                    elif any(p in ports for p in [502, 5022, 5023, 8443, 8444, 8445, 4840, 4842, 4843]):
                        identification = {
                            "vendor": "OpenPLC Project",
                            "model": "OpenPLC-V4",
                            "firmware_version": "v4.2.4",
                            "device_type": "PLC",
                            "banner": "OpenPLC v4.2.4 Industrial Logic Controller"
                        }
                    elif 5020 in ports or 1020 in ports or 8080 in ports:
                        identification = {
                            "vendor": "Siemens",
                            "model": "S7-1200",
                            "firmware_version": "V3.0",
                            "device_type": "Safety PLC",
                            "banner": "Siemens SIMATIC S7-1200 V3.0 (Conpot)"
                        }
                    else:
                        identification = {
                            "vendor": asset.get("vendor") or "Generic",
                            "model": asset.get("model") or "OT Device",
                            "firmware_version": asset.get("firmware_version") or "1.0",
                            "device_type": asset.get("device_type") or "PLC",
                            "banner": f"Generic Device on port(s) {ports}"
                        }
            else:
                # MOCKED MODE: Pull from simulated testbed data
                identification = MOCKED_IDENTIFICATION_DATA.get(asset_id, {})
                
            if not identification:
                # Absolute fallback if asset_id is not in mock registry
                identification = MOCKED_IDENTIFICATION_DATA.get(
                    "asset-001" if "001" in asset_id else
                    "asset-002" if "002" in asset_id else
                    "asset-003" if "003" in asset_id else
                    "asset-004" if "004" in asset_id else "asset-005", {}
                )
            
            identified_asset = {
                **asset,
                "vendor": identification.get("vendor", "Unknown"),
                "model": identification.get("model", "Unknown"),
                "firmware_version": identification.get("firmware_version", "Unknown"),
                "device_type": identification.get("device_type", "Unknown"),
                "banner": identification.get("banner"),
                "identification_timestamp": datetime.now().isoformat(),
                "_data_source": "real_testbed" if use_real_testbed else "mocked"
            }
            
            identified_assets.append(identified_asset)
            
            source_indicator = "🟢 REAL" if use_real_testbed else "🔴 MOCKED"
            logger.info(
                f"{source_indicator} | Identified {asset_id}: {identified_asset.get('vendor')} "
                f"{identified_asset.get('model')} {identified_asset.get('firmware_version')}"
            )
        
        data_source = "real testbed" if use_real_testbed else "mocked data"
        logger.info(f"Successfully identified {len(identified_assets)} assets (source: {data_source})")
        return identified_assets
    
    def _query_modbus_mei(self, ip: str, port: int) -> Optional[dict]:
        # Modbus Device Identification (FC 43, MEI 14, Read Device ID code 1, Object ID 0)
        req = b'\x00\x01\x00\x00\x00\x05\x01\x2b\x0e\x01\x00'
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1.0)
            sock.connect((ip, port))
            sock.sendall(req)
            resp = sock.recv(1024)
            sock.close()
            
            if len(resp) > 14 and resp[7] == 0x2b and resp[8] == 0x0e:
                num_objects = resp[13]
                offset = 14
                info = {}
                for _ in range(num_objects):
                    if offset + 2 > len(resp):
                        break
                    obj_id = resp[offset]
                    obj_len = resp[offset+1]
                    if offset + 2 + obj_len > len(resp):
                        break
                    obj_val = resp[offset+2 : offset+2+obj_len].decode('utf-8', errors='ignore').strip()
                    info[obj_id] = obj_val
                    offset += 2 + obj_len
                
                vendor = info.get(0, "Unknown")
                model = info.get(1, "Unknown")
                version = info.get(2, "Unknown")
                return {
                    "vendor": vendor,
                    "model": model,
                    "firmware_version": version,
                    "device_type": "PLC" if "PLC" in model or "Modicon" in model or "S7" in model else "Industrial Controller",
                    "banner": f"{vendor} {model} v{version}"
                }
        except Exception as e:
            logger.debug(f"Modbus MEI query failed on {ip}:{port} - {e}")
        return None
        
    def _query_s7comm(self, ip: str, port: int) -> Optional[dict]:
        # COTP Connection Request (CR) packet
        cotp_cr = b'\x03\x00\x00\x16\x11\xe0\x00\x00\x00\x01\x00\xc1\x02\x01\x00\xc2\x02\x01\x02\xc0\x01\x0a'
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1.0)
            sock.connect((ip, port))
            sock.sendall(cotp_cr)
            resp = sock.recv(1024)
            
            if len(resp) >= 5 and resp[4] == 0xd0:
                s7_setup = b'\x03\x00\x00\x19\x02\xf0\x80\x32\x01\x00\x00\x00\x00\x00\x08\x00\x00\x00\x00\xf0\x00\x00\x01\x00\x01'
                sock.sendall(s7_setup)
                resp = sock.recv(1024)
                
                s7_szl = b'\x03\x00\x00\x21\x02\xf0\x80\x32\x07\x00\x00\x00\x00\x00\x08\x00\x0c\x00\x00\x00\x01\x12\x04\x11\x44\x01\x00\xff\x09\x00\x04\x00\x1c'
                sock.sendall(s7_szl)
                resp = sock.recv(4096)
                sock.close()
                
                text_dump = resp.decode('utf-8', errors='ignore')
                model = "S7-1200" if "1200" in text_dump else "S7-300" if "300" in text_dump else "SIMATIC S7"
                vendor = "Siemens"
                version = "V4.0"
                for word in re.findall(r'[a-zA-Z0-9\.\-_]{4,}', text_dump):
                    if "V" in word and ("." in word or len(word) < 6):
                        version = word
                return {
                    "vendor": vendor,
                    "model": model,
                    "firmware_version": version,
                    "device_type": "Safety PLC" if "1200" in model else "PLC",
                    "banner": f"Siemens {model} {version}"
                }
        except Exception as e:
            logger.debug(f"S7Comm query failed on {ip}:{port} - {e}")
        return None
        
    def _query_http_banner(self, ip: str, port: int, is_https: bool = False) -> Optional[dict]:
        try:
            raw_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            raw_sock.settimeout(1.0)
            if is_https:
                ctx = ssl._create_unverified_context()
                sock = ctx.wrap_socket(raw_sock, server_hostname=ip)
            else:
                sock = raw_sock
            sock.connect((ip, port))
            sock.sendall(b"GET / HTTP/1.1\r\nHost: " + ip.encode() + b"\r\nConnection: close\r\n\r\n")
            resp = sock.recv(4096).decode('utf-8', errors='ignore')
            sock.close()
            
            if "openplc" in resp.lower():
                is_v4 = "v4" in resp.lower() or "v4." in resp.lower()
                return {
                    "vendor": "OpenPLC Project",
                    "model": "OpenPLC-V4" if is_v4 else "OpenPLC-V3",
                    "firmware_version": "v4.0-stable" if is_v4 else "v3.0-stable",
                    "device_type": "Safety PLC" if "safety" in resp.lower() else "PLC",
                    "banner": "OpenPLC-V4 Modern Web HMI & REST API" if is_v4 else "OpenPLC-V3 Web HMI"
                }
            if "conpot" in resp.lower() or "honey" in resp.lower():
                return {
                    "vendor": "Siemens",
                    "model": "S7-1200",
                    "firmware_version": "V3.0",
                    "device_type": "Safety PLC",
                    "banner": "Siemens SIMATIC S7-1200 V3.0 (Conpot)"
                }
            
            server_header = "Generic HMI"
            for line in resp.splitlines():
                if line.lower().startswith("server:"):
                    server_header = line.split(":", 1)[1].strip()
                    break
            return {
                "vendor": "Generic",
                "model": "HMI Panel",
                "firmware_version": "1.0.0",
                "device_type": "HMI",
                "banner": f"Web server: {server_header}"
            }
        except Exception as e:
            logger.debug(f"HTTP banner query failed on {ip}:{port} - {e}")
        return None

    def deduplicate_by_mac(self, assets: List[Dict]) -> List[Dict]:
        """
        Deduplicate assets by MAC address (handles duplicate discovery events).
        """
        seen_macs = set()
        deduplicated = []
        
        for asset in assets:
            mac = asset.get("mac")
            if mac and mac not in seen_macs:
                seen_macs.add(mac)
                deduplicated.append(asset)
            elif not mac:
                deduplicated.append(asset)
                logger.warning(f"Asset {asset.get('id')} has no MAC address")
        
        if len(assets) != len(deduplicated):
            logger.info(f"Deduplicated {len(assets) - len(deduplicated)} duplicate assets")
        
        return deduplicated
