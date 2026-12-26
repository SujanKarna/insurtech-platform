from src.aub_rag.generation.ollama_provider import (
    OllamaLLMProvider,
)

from config.settings import get_setting


def main() -> None:

    provider = OllamaLLMProvider(
        base_url=get_setting("llm", "base_url"),
        model_name=get_setting("llm", "model_name"),
        temperature=get_setting("llm", "temperature"),
        num_predict=get_setting("llm", "num_predict"),
        keep_alive=get_setting("llm", "keep_alive"),
        timeout_seconds=get_setting(
            "llm",
            "request_timeout_seconds",
        ),
    )

    system_prompt = """
    Du bist ein hilfreicher Assistent für deutsche Versicherungsbedingungen.
    Antworte verständlich und präzise auf Deutsch.
    """

    user_prompt = """
    Was bedeutet eine private Unfallversicherung?
    Antworte in maximal drei Sätzen.
    """

    print("\n========== LLM GENERATION TEST ==========")
    print(f"Model: {get_setting('llm', 'model_name')}")
    print("Generating response...\n")

    answer = provider.generate(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
    )

    print("========== GENERATED ANSWER ==========")
    print(answer)

    print("\nLLM generation completed successfully.")


if __name__ == "__main__":
    main()