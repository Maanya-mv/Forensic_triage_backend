# app/agents/base_agent.py
from abc import ABC, abstractmethod

class BaseAgent(ABC):
    def __init__(self, source_path):
        """
        source_path: path to a directory with extracted artifacts (or a mounted image dir).
        """
        self.source_path = source_path

    @abstractmethod
    def discover_artifacts(self):
        """Return list/dict of artifacts found (paths or in-memory objects)"""
        pass

    @abstractmethod
    def extract(self):
        """Perform extraction/normalization and return artifacts in a structured format."""
        pass
