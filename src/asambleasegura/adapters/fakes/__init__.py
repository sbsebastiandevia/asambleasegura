"""Implementaciones temporales mientras se fusionan dominio y LLM/RAG reales."""

from .llm import FakeLLM
from .store import InMemoryStore
from .use_cases import build_fake_use_cases

__all__ = ["FakeLLM", "InMemoryStore", "build_fake_use_cases"]
