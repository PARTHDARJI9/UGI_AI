import asyncio
from typing import Callable, Dict, List, Any
from logs.logger import logger

class EventBus:
    def __init__(self):
        self.subscribers: Dict[str, List[Callable]] = {}
        
    def subscribe(self, event_type: str, callback: Callable):
        if event_type not in self.subscribers:
            self.subscribers[event_type] = []
        if callback not in self.subscribers[event_type]:
            self.subscribers[event_type].append(callback)
            logger.debug(f"[EventBus] Subscribed {callback.__name__} to '{event_type}'")
            
    def unsubscribe(self, event_type: str, callback: Callable):
        if event_type in self.subscribers and callback in self.subscribers[event_type]:
            self.subscribers[event_type].remove(callback)
            logger.debug(f"[EventBus] Unsubscribed {callback.__name__} from '{event_type}'")
            
    async def publish(self, event_type: str, data: Any = None):
        """Asynchronously notify all subscribers of an event."""
        logger.info(f"[EventBus] Publishing Event: '{event_type}' with data: {data}")
        if event_type in self.subscribers:
            callbacks = self.subscribers[event_type]
            # Create async tasks for all callbacks
            tasks = []
            for cb in callbacks:
                if asyncio.iscoroutinefunction(cb):
                    tasks.append(asyncio.create_task(cb(data)))
                else:
                    # Run synchronous callbacks in a separate thread to avoid blocking the event loop
                    tasks.append(asyncio.to_thread(cb, data))
            
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)

event_bus = EventBus()
