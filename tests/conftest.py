"""
Pytest configuration and shared fixtures.

Marks:
  @pytest.mark.unit - Unit tests (no external services)
  @pytest.mark.integration - Integration tests (require Kafka/Spark/HBase)
  @pytest.mark.spark - Tests requiring SparkSession
"""
import pytest
import pandas as pd
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

def pytest_configure(config):
    config.addinivalue_line("markers", "unit: unit tests - no external services required")
    config.addinivalue_line("markers", "integration: integration tests - require Kafka/Spark/HBase")
    config.addinivalue_line("markers", "spark: tests requiring SparkSession")

@pytest.fixture(scope="session")
def sample_raw_df():
    """Sample CIC-IDS2017-like raw DataFrame for testing."""
    data = {
        ' Flow ID': ['1', '2', '3', '4', '5'],
        ' Source IP': ['192.168.1.1', '10.0.0.1', '172.16.0.1', '192.168.1.1', '192.168.1.1'],
        ' Source Port': [12345, 80, 443, 12345, 8080],
        ' Destination IP': ['8.8.8.8', '192.168.1.100', '10.0.0.5', '8.8.8.8', '1.2.3.4'],
        ' Destination Port': [80, 12345, 8080, 80, 443],
        ' Protocol': [6, 6, 17, 6, 6],
        ' Timestamp': ['7/7/2017 8:02:16', '7/7/2017 8:03:00', '7/7/2017 8:04:00', '7/7/2017 8:02:16', None],
        'Flow Duration': [100000, 200000, 50000, 100000, 300000],
        'Total Fwd Packets': [5, 10, 3, 5, 20],
        'Total Backward Packets': [4, 8, 2, 4, 15],
        'Total Length of Fwd Packets': [500, 1000, 150, 500, 2000],
        'Total Length of Bwd Packets': [400, 800, 100, 400, 1500],
        'Flow Bytes/s': [9000.0, 9000.0, 5000.0, 9000.0, 11666.7],
        'Flow Packets/s': [90.0, 90.0, 100.0, 90.0, 116.7],
        'Flow IAT Mean': [10000.0, 20000.0, 5000.0, 10000.0, 30000.0],
        'Flow IAT Std': [1000.0, 2000.0, 500.0, 1000.0, 3000.0],
        'Flow IAT Max': [15000.0, 25000.0, 7000.0, 15000.0, 40000.0],
        'Flow IAT Min': [5000.0, 10000.0, 2000.0, 5000.0, 20000.0],
        'Fwd IAT Total': [80000.0, 160000.0, 40000.0, 80000.0, 240000.0],
        'Fwd IAT Mean': [10000.0, 20000.0, 5000.0, 10000.0, 30000.0],
        'Fwd IAT Std': [1000.0, 2000.0, 500.0, 1000.0, 3000.0],
        'Fwd IAT Max': [15000.0, 25000.0, 7000.0, 15000.0, 40000.0],
        'Fwd IAT Min': [5000.0, 10000.0, 2000.0, 5000.0, 20000.0],
        'Bwd IAT Total': [60000.0, 120000.0, 30000.0, 60000.0, 180000.0],
        'Bwd IAT Mean': [10000.0, 20000.0, 5000.0, 10000.0, 30000.0],
        'Bwd IAT Std': [1000.0, 2000.0, 500.0, 1000.0, 3000.0],
        'Bwd IAT Max': [15000.0, 25000.0, 7000.0, 15000.0, 40000.0],
        'Bwd IAT Min': [5000.0, 10000.0, 2000.0, 5000.0, 20000.0],
        'Fwd PSH Flags': [0, 1, 0, 0, 1],
        'Bwd PSH Flags': [0, 0, 0, 0, 1],
        'Fwd URG Flags': [0, 0, 0, 0, 0],
        'Bwd URG Flags': [0, 0, 0, 0, 0],
        'Fwd Header Length': [20, 40, 20, 20, 40],
        'Bwd Header Length': [20, 40, 20, 20, 40],
        'Fwd Packets/s': [50.0, 90.0, 60.0, 50.0, 100.0],
        'Bwd Packets/s': [40.0, 72.0, 40.0, 40.0, 75.0],
        'Min Packet Length': [40, 60, 30, 40, 80],
        'Max Packet Length': [500, 1000, 150, 500, 2000],
        'Packet Length Mean': [100.0, 200.0, 50.0, 100.0, 300.0],
        'Packet Length Std': [50.0, 100.0, 25.0, 50.0, 150.0],
        'Packet Length Variance': [2500.0, 10000.0, 625.0, 2500.0, 22500.0],
        'FIN Flag Count': [1, 1, 0, 1, 1],
        'SYN Flag Count': [1, 1, 0, 1, 1],
        'RST Flag Count': [0, 0, 0, 0, 0],
        'PSH Flag Count': [1, 2, 0, 1, 3],
        'ACK Flag Count': [4, 8, 2, 4, 15],
        'URG Flag Count': [0, 0, 0, 0, 0],
        'CWE Flag Count': [0, 0, 0, 0, 0],
        'ECE Flag Count': [0, 0, 0, 0, 0],
        'Down/Up Ratio': [0.8, 0.8, 0.67, 0.8, 0.75],
        'Average Packet Size': [100.0, 200.0, 50.0, 100.0, 300.0],
        'Avg Fwd Segment Size': [100.0, 100.0, 50.0, 100.0, 100.0],
        'Avg Bwd Segment Size': [100.0, 100.0, 50.0, 100.0, 100.0],
        'Fwd Header Length.1': [20, 40, 20, 20, 40],
        'Fwd Avg Bytes/Bulk': [0.0, 0.0, 0.0, 0.0, 0.0],
        'Fwd Avg Packets/Bulk': [0.0, 0.0, 0.0, 0.0, 0.0],
        'Fwd Avg Bulk Rate': [0.0, 0.0, 0.0, 0.0, 0.0],
        'Bwd Avg Bytes/Bulk': [0.0, 0.0, 0.0, 0.0, 0.0],
        'Bwd Avg Packets/Bulk': [0.0, 0.0, 0.0, 0.0, 0.0],
        'Bwd Avg Bulk Rate': [0.0, 0.0, 0.0, 0.0, 0.0],
        'Subflow Fwd Packets': [5, 10, 3, 5, 20],
        'Subflow Fwd Bytes': [500, 1000, 150, 500, 2000],
        'Subflow Bwd Packets': [4, 8, 2, 4, 15],
        'Subflow Bwd Bytes': [400, 800, 100, 400, 1500],
        'Init_Win_bytes_forward': [65535, 65535, 8192, 65535, 65535],
        'Init_Win_bytes_backward': [65535, 65535, 8192, 65535, 65535],
        'act_data_pkt_fwd': [3, 8, 2, 3, 15],
        'min_seg_size_forward': [20, 20, 20, 20, 20],
        'Active Mean': [0.0, 0.0, 0.0, 0.0, 0.0],
        'Active Std': [0.0, 0.0, 0.0, 0.0, 0.0],
        'Active Max': [0.0, 0.0, 0.0, 0.0, 0.0],
        'Active Min': [0.0, 0.0, 0.0, 0.0, 0.0],
        'Idle Mean': [0.0, 0.0, 0.0, 0.0, 0.0],
        'Idle Std': [0.0, 0.0, 0.0, 0.0, 0.0],
        'Idle Max': [0.0, 0.0, 0.0, 0.0, 0.0],
        'Idle Min': [0.0, 0.0, 0.0, 0.0, 0.0],
        ' Label': ['BENIGN', 'DoS Hulk', 'PortScan', 'BENIGN', 'DDoS'],
    }
    return pd.DataFrame(data)

@pytest.fixture(scope="session")
def sample_clean_dict():
    return {
        'flow_id': 'test-001',
        'src_ip': '192.168.1.1',
        'src_port': 12345,
        'dst_ip': '8.8.8.8',
        'dst_port': 80,
        'protocol': 6,
        'timestamp': '2017-07-07T08:02:16',
        'flow_duration': 100000,
        'total_fwd_packets': 5,
        'total_bwd_packets': 4,
        'label': 'BENIGN',
        'is_malicious': False,
    }
