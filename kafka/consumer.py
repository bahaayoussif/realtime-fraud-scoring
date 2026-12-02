"""Score transactions from the `transactions` topic and publish flags to `fraud-alerts`.

    pip install aiokafka
    cd backend && python ../kafka/consumer.py

Reuses the same model file as the API. Untested here (needs a running broker).
"""
import asyncio
import json
import sys
from pathlib import Path

import joblib
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.model import Scorer  # noqa: E402

MODEL_PATH = Path(__file__).resolve().parents[1] / "backend" / "models" / "fraud.joblib"


async def main(bootstrap: str = "localhost:9092") -> None:
    scorer = Scorer(joblib.load(MODEL_PATH))
    consumer = AIOKafkaConsumer("transactions", bootstrap_servers=bootstrap, group_id="fraud-scorer")
    producer = AIOKafkaProducer(bootstrap_servers=bootstrap)
    await consumer.start()
    await producer.start()
    try:
        async for message in consumer:
            tx = json.loads(message.value)
            result = scorer.score(tx)
            if result["flagged"]:
                await producer.send_and_wait("fraud-alerts", json.dumps({**result, "amount": tx.get("Amount")}).encode())
                print(f"ALERT p={result['probability']:.3f} amount={tx.get('Amount')}")
    finally:
        await consumer.stop()
        await producer.stop()


if __name__ == "__main__":
    asyncio.run(main())
