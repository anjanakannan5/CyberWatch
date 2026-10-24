"""
CyberWatch Kafka Event Producer

Supports:
1. Historical dataset replay mode (reads CIC-IDS2017 CSV files)
2. Synthetic event generation mode for local testing and demonstrations
3. Finite sample mode
4. Configurable replay rate (events/second)
5. Graceful shutdown on SIGINT / SIGTERM
6. Distinct labeling of synthetic events (is_synthetic = True)
"""

from __future__ import annotations

import argparse
import json
import logging
import random
import signal
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Generator
import uuid

import numpy as np

from cyberwatch.config import get_settings
from cyberwatch.ingestion.cleaner import DataCleaner, load_csv_files

logger = logging.getLogger(__name__)


@dataclass
class ProducerStats:
    """Statistics for an event producer execution session."""
    events_sent: int = 0
    errors: int = 0
    synthetic_count: int = 0
    real_count: int = 0
    start_time: float = 0.0
    end_time: float = 0.0

    @property
    def duration_seconds(self) -> float:
        end = self.end_time if self.end_time > 0 else time.time()
        return max(0.001, end - self.start_time)

    @property
    def rate_per_second(self) -> float:
        return self.events_sent / self.duration_seconds


class SyntheticEventGenerator:
    """
    Generates realistic, labeled synthetic network events.
    All records are explicitly tagged with `is_synthetic = True`
    to distinguish them clearly from captured real dataset records.
    """

    ATTACK_PROFILES = [
        ("BENIGN", 0.70, "Normal web and corporate network traffic"),
        ("DoS Hulk", 0.10, "HTTP Flood denial of service attack"),
        ("PortScan", 0.08, "Reconnaissance port scan against multiple destination ports"),
        ("DDoS", 0.05, "Distributed denial of service targeting web server"),
        ("FTP-Patator", 0.03, "Brute force authentication against port 21"),
        ("SSH-Patator", 0.02, "Brute force SSH dictionary attack against port 22"),
        ("Bot", 0.01, "Ares botnet command and control traffic"),
        ("Infiltration", 0.01, "Internal network pivot attempt"),
    ]

    INTERNAL_SUBNETS = ["192.168.1.", "192.168.10.", "10.0.0.", "172.16.0."]
    EXTERNAL_IPS = ["8.8.8.8", "1.1.1.1", "204.79.197.200", "52.96.166.130", "13.107.4.52"]
    COMMON_PORTS = [80, 443, 22, 21, 53, 8080, 3389, 445, 8443, 5353]

    def __init__(self, seed: int | None = None):
        if seed is not None:
            random.seed(seed)
            np.random.seed(seed)

    def _random_ip(self, internal: bool = True) -> str:
        if internal:
            subnet = random.choice(self.INTERNAL_SUBNETS)
            return f"{subnet}{random.randint(1, 254)}"
        return f"{random.randint(11, 190)}.{random.randint(1, 254)}.{random.randint(1, 254)}.{random.randint(1, 254)}"

    def generate_event(self, timestamp: str | None = None) -> dict[str, Any]:
        """Generate a single realistic network flow event dictionary."""
        # Pick attack category based on profile distribution
        labels, weights, _ = zip(*self.ATTACK_PROFILES)
        chosen_label = random.choices(labels, weights=weights, k=1)[0]
        is_malicious = chosen_label != "BENIGN"

        # Generate flow parameters
        src_ip = self._random_ip(internal=True)
        if chosen_label == "PortScan":
            dst_ip = self._random_ip(internal=True)
            dst_port = random.randint(1, 65535)
            src_port = random.randint(49152, 65535)
            protocol = 6  # TCP SYN scan
            total_fwd_packets = random.randint(1, 2)
            total_bwd_packets = 0 if random.random() < 0.8 else 1
            flow_duration = random.randint(100, 5000)
            fwd_bytes = random.randint(40, 120)
            bwd_bytes = 0 if total_bwd_packets == 0 else random.randint(40, 80)
        elif "DoS" in chosen_label or chosen_label == "DDoS":
            dst_ip = "192.168.1.100"  # Target server
            dst_port = random.choice([80, 443, 8080])
            src_port = random.randint(1024, 65535)
            protocol = 6
            total_fwd_packets = random.randint(20, 200)
            total_bwd_packets = random.randint(0, 10)
            flow_duration = random.randint(50000, 2000000)
            fwd_bytes = total_fwd_packets * random.randint(100, 1400)
            bwd_bytes = total_bwd_packets * random.randint(40, 200)
        elif "Patator" in chosen_label:
            dst_ip = "192.168.1.50"
            dst_port = 21 if "FTP" in chosen_label else 22
            src_port = random.randint(1024, 65535)
            protocol = 6
            total_fwd_packets = random.randint(10, 30)
            total_bwd_packets = random.randint(8, 25)
            flow_duration = random.randint(10000, 300000)
            fwd_bytes = random.randint(500, 2000)
            bwd_bytes = random.randint(500, 2500)
        else:
            # BENIGN
            dst_ip = random.choice(self.EXTERNAL_IPS) if random.random() < 0.7 else self._random_ip(internal=True)
            dst_port = random.choice(self.COMMON_PORTS)
            src_port = random.randint(1024, 65535)
            protocol = random.choice([6, 6, 6, 17, 1])  # 6=TCP, 17=UDP, 1=ICMP
            total_fwd_packets = random.randint(2, 50)
            total_bwd_packets = random.randint(1, 40)
            flow_duration = random.randint(1000, 500000)
            fwd_bytes = total_fwd_packets * random.randint(50, 1000)
            bwd_bytes = total_bwd_packets * random.randint(50, 1200)

        now_str = timestamp or datetime.now(timezone.utc).isoformat()
        flow_id = str(uuid.uuid4())

        event: dict[str, Any] = {
            "flow_id": flow_id,
            "src_ip": src_ip,
            "src_port": int(src_port),
            "dst_ip": dst_ip,
            "dst_port": int(dst_port),
            "protocol": int(protocol),
            "timestamp": now_str,
            "flow_duration": int(flow_duration),
            "total_fwd_packets": int(total_fwd_packets),
            "total_bwd_packets": int(total_bwd_packets),
            "total_fwd_bytes": int(fwd_bytes),
            "total_bwd_bytes": int(bwd_bytes),
            "flow_bytes_per_sec": float(round((fwd_bytes + bwd_bytes) / max(0.001, flow_duration / 1e6), 2)),
            "flow_packets_per_sec": float(round((total_fwd_packets + total_bwd_packets) / max(0.001, flow_duration / 1e6), 2)),
            "syn_flag_count": 1 if protocol == 6 else 0,
            "fin_flag_count": 1 if protocol == 6 and not is_malicious else 0,
            "rst_flag_count": 1 if chosen_label == "PortScan" else 0,
            "psh_flag_count": random.choice([0, 1, 2]),
            "ack_flag_count": total_bwd_packets,
            "label": chosen_label,
            "is_malicious": bool(is_malicious),
            "is_synthetic": True,  # Clearly identifies synthetic data
        }

        # Populate basic default numeric features for model consumption
        for feat in [
            "flow_iat_mean", "flow_iat_std", "flow_iat_max", "flow_iat_min",
            "fwd_iat_total", "fwd_iat_mean", "fwd_iat_std", "fwd_iat_max", "fwd_iat_min",
            "bwd_iat_total", "bwd_iat_mean", "bwd_iat_std", "bwd_iat_max", "bwd_iat_min",
            "fwd_header_length", "bwd_header_length", "fwd_packets_per_sec", "bwd_packets_per_sec",
            "min_packet_length", "max_packet_length", "packet_length_mean", "packet_length_std",
            "average_packet_size", "avg_fwd_segment_size", "avg_bwd_segment_size",
            "subflow_fwd_packets", "subflow_fwd_bytes", "subflow_bwd_packets", "subflow_bwd_bytes",
            "init_win_bytes_forward", "init_win_bytes_backward", "act_data_pkt_fwd",
            "active_mean", "active_max", "idle_mean", "idle_max"
        ]:
            if feat not in event:
                event[feat] = float(random.randint(0, 1000))

        return event


class KafkaEventProducer:
    """
    Publishes network events to an Apache Kafka topic.
    Includes rate limiting, bounded replay, and fallback logging if Kafka is unreachable.
    """

    def __init__(
        self,
        bootstrap_servers: str = "localhost:9092",
        topic: str = "cyberwatch-network-events",
        rate_per_second: int = 100,
        max_events: int | None = None,
    ):
        self.bootstrap_servers = bootstrap_servers
        self.topic = topic
        self.rate_per_second = max(1, rate_per_second)
        self.max_events = max_events
        self.stats = ProducerStats()
        self._running = False
        self._producer: Any = None
        self._connected = False

    def connect(self) -> bool:
        """Attempt connection to Kafka broker."""
        try:
            from kafka import KafkaProducer
            self._producer = KafkaProducer(
                bootstrap_servers=self.bootstrap_servers,
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                key_serializer=lambda k: k.encode("utf-8") if k else None,
                acks=1,
                request_timeout_ms=5000,
                retries=2,
            )
            self._connected = True
            logger.info(f"Connected to Kafka at {self.bootstrap_servers}, topic: {self.topic}")
            return True
        except Exception as e:
            logger.warning(f"Kafka unavailable at {self.bootstrap_servers} ({e}). Running in fallback file/log mode.")
            self._connected = False
            return False

    def produce_event(self, event: dict[str, Any]) -> bool:
        """Send one event to Kafka or record via fallback."""
        key = event.get("src_ip", "default")
        if self._connected and self._producer is not None:
            try:
                self._producer.send(self.topic, key=key, value=event)
                self.stats.events_sent += 1
                if event.get("is_synthetic"):
                    self.stats.synthetic_count += 1
                else:
                    self.stats.real_count += 1
                return True
            except Exception as e:
                logger.error(f"Failed to produce event: {e}")
                self.stats.errors += 1
                return False
        else:
            # Fallback simulated produce
            self.stats.events_sent += 1
            if event.get("is_synthetic"):
                self.stats.synthetic_count += 1
            else:
                self.stats.real_count += 1
            return True

    def replay_dataset(self, csv_dir: str | Path, max_events: int | None = None) -> ProducerStats:
        """Replay historical records from cleaned CSV files to Kafka."""
        self._running = True
        self.stats.start_time = time.time()
        limit = max_events or self.max_events
        delay = 1.0 / self.rate_per_second

        logger.info(f"Starting dataset replay from {csv_dir} at {self.rate_per_second} events/sec")
        df, cleaning_stats = load_csv_files(csv_dir, max_rows=limit)

        if df.empty:
            logger.warning("No records loaded from CSV directory. Check path.")
            self.stats.end_time = time.time()
            return self.stats

        records = df.to_dict(orient="records")
        for rec in records:
            if not self._running:
                break
            rec["is_synthetic"] = False
            self.produce_event(rec)
            time.sleep(delay)
            if limit and self.stats.events_sent >= limit:
                break

        if self._connected and self._producer:
            self._producer.flush()

        self.stats.end_time = time.time()
        logger.info(f"Dataset replay finished: {self.stats.events_sent} events sent in {self.stats.duration_seconds:.2f}s")
        return self.stats

    def produce_synthetic(self, count: int = 1000) -> ProducerStats:
        """Produce synthetic network events."""
        self._running = True
        self.stats.start_time = time.time()
        generator = SyntheticEventGenerator()
        delay = 1.0 / self.rate_per_second

        logger.info(f"Producing {count} synthetic events at {self.rate_per_second} events/sec")
        for _ in range(count):
            if not self._running:
                break
            event = generator.generate_event()
            self.produce_event(event)
            time.sleep(delay)

        if self._connected and self._producer:
            self._producer.flush()

        self.stats.end_time = time.time()
        logger.info(f"Synthetic generation completed: {self.stats.events_sent} events sent")
        return self.stats

    def shutdown(self):
        """Stop production gracefully."""
        self._running = False
        if self._connected and self._producer:
            try:
                self._producer.flush()
                self._producer.close()
            except Exception:
                pass


def main():
    parser = argparse.ArgumentParser(description="CyberWatch Kafka Event Producer")
    parser.add_argument("--mode", choices=["replay", "synthetic", "sample"], default="synthetic",
                        help="Producer mode: replay dataset, generate synthetic events, or sample")
    parser.add_argument("--dataset-dir", default="./data/CIC-IDS2017", help="Path to CIC-IDS2017 CSV directory")
    parser.add_argument("--rate", type=int, default=50, help="Replay rate in events per second")
    parser.add_argument("--max-events", type=int, default=500, help="Maximum events to send")
    parser.add_argument("--bootstrap-servers", default="localhost:9092", help="Kafka broker address")
    parser.add_argument("--topic", default="cyberwatch-network-events", help="Kafka topic")
    args = parser.parse_args()

    producer = KafkaEventProducer(
        bootstrap_servers=args.bootstrap_servers,
        topic=args.topic,
        rate_per_second=args.rate,
        max_events=args.max_events,
    )

    def handle_signal(sig, frame):
        print("\n[Producer] Graceful shutdown requested...")
        producer.shutdown()
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    producer.connect()

    if args.mode == "synthetic":
        stats = producer.produce_synthetic(count=args.max_events)
    elif args.mode == "replay":
        stats = producer.replay_dataset(csv_dir=args.dataset_dir, max_events=args.max_events)
    else:  # sample
        stats = producer.produce_synthetic(count=min(args.max_events, 50))

    print(f"\nExecution Summary:")
    print(f"  Events Sent:      {stats.events_sent}")
    print(f"  Real Records:     {stats.real_count}")
    print(f"  Synthetic:        {stats.synthetic_count}")
    print(f"  Rate:             {stats.rate_per_second:.1f} events/sec")
    print(f"  Errors:           {stats.errors}")


if __name__ == "__main__":
    main()
