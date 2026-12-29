# Helpers

These are a set of functions to cut down more lines of code

## exists? and drawn?

* exits
    Checks if a widget exists or not
    ```python
    exists(widget: str | Renderable) -> bool
    ```

* drawn

    Checks if a widget exists (`exists`) and if it is currently in the uid list (its drawn)
    ```python
    drawn(widget: str | Renderable) -> bool
    ```

## running and Model Chaining

* Model Chaining

    * function

        Creates a Model Chain where if one Model failed the other can run

        ```python
        build_chain_from_file(path: str = ".API.txt", system_prompt: str = "") -> ChatBot
        ```

    * '.API.text' keys

        Expected Keys are

        ```python
        # Google
        "gemini_key": os.environ.get("GEMINI_API_KEY", ""),
        "gemini_model": "gemini-2.5-flash",

        # Ollama        
        "ollama_host": "http://localhost:11434",
        "ollama_model": "llama3.2-vision",

        # Open Router
        "openrouter_key": os.environ.get("OPENROUTER_API_KEY", ""),
        "openrouter_model": "deepseek/deepseek-chat:free",
        ```

* Running

    Literally meant to cut down the `app().run()`

    ```python
    run(SPG_app: type[Any]) -> None
    ```

    Also you could run anything that has a `.run` attribute