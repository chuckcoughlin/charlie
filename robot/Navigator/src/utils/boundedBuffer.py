# Copyright 2027. Charles Coughlin. All Rights Reserved.
#     MIT License.
# 
from collections import deque
import threading

class BoundedBuffer:
    def __init__(self, capacity: int):
        self.capacity = capacity
        self.buffer = deque()
        self.condition = threading.Condition()

    def put(self, item):
        with self.condition:
            # Wait while the buffer is full
            while len(self.buffer) >= self.capacity:
                self.condition.wait()
            
            self.buffer.append(item)
            # Wake up a waiting consumer
            self.condition.notify()

    def get(self):
        with self.condition:
            # Wait while the buffer is empty
            while len(self.buffer) == 0:
                self.condition.wait()
            
            item = self.buffer.popleft()
            # Wake up a waiting producer
            self.condition.notify()
            return item