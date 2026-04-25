import logging
import time  # Essential for timestamps
import os
from logging.handlers import RotatingFileHandler
from rich.console import Console

console = Console()


class GlobalState:
    """US-009 & US-003: Tracks session-wide metrics and costs"""

    def __init__(self):
        self.start_time = time.time()
        self.total_tokens = 0
        self.total_cost = 0.0
        self.agent_logs = []

    def add_usage(self, tokens):
        self.total_tokens += tokens
        # Cost estimate for Llama-3.3-70b ($0.60 per 1M tokens)
        self.total_cost += (tokens / 1_000_000) * 0.60

    def log_step(self, agent, duration):
        self.agent_logs.append({
            "agent": agent,
            "duration": f"{duration:.2f}s"
        })


def get_logger(name):
    """US-009: Detailed background logging"""
    os.makedirs("logs", exist_ok=True)
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.DEBUG)
        handler = RotatingFileHandler(
            "logs/pipeline.log", maxBytes=5*1024*1024, backupCount=3)
        formatter = logging.Formatter(
            '%(asctime)s | %(name)-10s | %(levelname)-5s | %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger
