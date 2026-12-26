from abc import ABC, abstractmethod


class LLMProvider(ABC):
    """Abstract interface for large language model providers."""

    @abstractmethod
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        """Generate a response from system and user prompts."""
        raise NotImplementedError