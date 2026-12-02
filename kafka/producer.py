"""Publish transactions from a CSV to the `transactions` topic.

    pip install aiokafka
    python kafka/producer.py --csv backend/data/sample_transactions.csv --rate 50

Untested here (needs a running broker); see kafka/docker-compose.yml.
"""
import argparse
import asyncio
import json

import pandas as pd
from aiokafka import AIOKafkaProducer


async def main(csv: str, rate: float, bootstrap: str) -> None:
    producer = AIOKafkaProducer(bootstrap_servers=bootstrap)
    await producer.start()
    try:
        for record in pd.read_csv(csv).to_dict("records"):
            await producer.send_and_wait("transactions", json.dumps(record).encode())
            await asyncio.sleep(1 / rate)
    finally:
        await producer.stop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True)
    parser.add_argument("--rate", type=float, default=50)
    parser.add_argument("--bootstrap", default="localhost:9092")
    args = parser.parse_args()
    asyncio.run(main(args.csv, args.rate, args.bootstrap))
