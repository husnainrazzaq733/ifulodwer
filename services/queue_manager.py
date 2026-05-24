import asyncio
from utils.logger import logger

class QueueManager:
    def __init__(self):
        self.queue = asyncio.Queue()
        self.is_running = False

    async def add_task(self, task_func, *args, **kwargs):
        await self.queue.put((task_func, args, kwargs))
        logger.info(f"Task added to queue. Current queue size: {self.queue.qsize()}")

    async def worker(self):
        """Worker that processes tasks sequentially."""
        while True:
            task_func, args, kwargs = await self.queue.get()
            try:
                logger.info(f"Processing task from queue...")
                await task_func(*args, **kwargs)
            except Exception as e:
                logger.error(f"Error executing queued task: {e}")
            finally:
                self.queue.task_done()
                logger.info(f"Task completed. Remaining in queue: {self.queue.qsize()}")

    def start_worker(self):
        if not self.is_running:
            asyncio.create_task(self.worker())
            self.is_running = True
            logger.info("Background queue worker started.")

queue_manager = QueueManager()
