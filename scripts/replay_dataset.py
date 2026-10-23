"""
CyberWatch Dataset Replay Script

Replays records from CIC-IDS2017 CSV files and publishes them to Kafka.
"""

import argparse
import sys
from pathlib import Path

# Add src to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from cyberwatch.ingestion.producer import KafkaEventProducer


def main():
    parser = argparse.ArgumentParser(description="Replay CIC-IDS2017 dataset to Kafka")
    parser.add_argument("--dataset-dir", default="./data/CIC-IDS2017", help="Path to CIC-IDS2017 CSV directory")
    parser.add_argument("--rate", type=int, default=50, help="Replay rate in events/second")
    parser.add_argument("--max-events", type=int, default=1000, help="Maximum events to publish")
    parser.add_argument("--bootstrap-servers", default="localhost:9092", help="Kafka broker address")
    parser.add_argument("--topic", default="cyberwatch-network-events", help="Target Kafka topic")
    args = parser.parse_args()

    producer = KafkaEventProducer(
        bootstrap_servers=args.bootstrap_servers,
        topic=args.topic,
        rate_per_second=args.rate,
        max_events=args.max_events,
    )
    producer.connect()
    print(f"Replaying dataset from {args.dataset_dir} at {args.rate} events/s (max: {args.max_events})...")
    stats = producer.replay_dataset(csv_dir=args.dataset_dir, max_events=args.max_events)
    print(f"\nReplay completed: {stats.events_sent} events sent in {stats.duration_seconds:.2f}s ({stats.rate_per_second:.1f} events/s).")


if __name__ == "__main__":
    main()
