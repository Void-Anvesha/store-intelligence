import asyncio
import os
from pipeline.detector import run_detector
from pipeline.tracker import run_tracker
from pipeline.event_generator import run_event_generator
from pipeline.anomaly_detector import run_anomaly_detector

CAMERAS = os.environ.get('PIPELINE_CAMERAS', 'cam1,cam2,cam3,cam4,cam5').split(',')


async def main():
    tasks = [
        asyncio.create_task(run_detector()),
        asyncio.create_task(run_tracker()),
        asyncio.create_task(run_event_generator()),
        asyncio.create_task(run_anomaly_detector()),
    ]
    await asyncio.gather(*tasks)


if __name__ == '__main__':
    asyncio.run(main())
