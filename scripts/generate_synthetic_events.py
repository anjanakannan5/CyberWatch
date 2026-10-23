"""
CyberWatch Synthetic Event Generator Script

Generates realistic synthetic network flow records for testing and demonstrations.
All generated events are explicitly tagged with `is_synthetic = True` to distinguish
them from genuine captured dataset records.
"""

import argparse
import sys
from pathlib import Path

# Add src to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from cyberwatch.ingestion.producer import KafkaEventProducer


def main():
    parser = argparse.ArgumentParser(description="Produce synthetic network events")
    parser.add_argument("--count", type=int, default=500, help="Number of synthetic events to generate")
    parser.add_argument("--rate", type=int, default=50, help="Production rate in events/second")
    parser.add_argument("--bootstrap-servers", default="localhost:9092", help="Kafka broker address")
    parser.add_argument("--topic", default="cyberwatch-network-events", help="Target Kafka topic")
    args = parser.parse_args()

    print("\n" + "=" * 65)
    print("CYBERWATCH — SYNTHETIC EVENT GENERATION")
    print("NOTE: All events produced are marked with 'is_synthetic = True'")
    print("=" * 65)

    producer = KafkaEventProducer(
        bootstrap_servers=args.bootstrap_servers,
        topic=args.topic,
        rate_per_second=args.rate,
        max_events=args.count,
    )
    producer.connect()
    stats = producer.produce_synthetic(count=args.count)
    print(f"\nSynthetic generation finished: {stats.events_sent} events produced at {stats.rate_per_second:.1f} events/s.")


if __name__ == "__main__":
    main()
