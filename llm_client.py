import logging
from langchain_ollama import OllamaLLM
from requests.exceptions import ConnectionError, ReadTimeout

logger = logging.getLogger(__name__)

class OllamaClient:
    """
    Wrapper for local Ollama LLM using LangChain.
    """
    def __init__(self, model: str = "llama3.2:3b-instruct-q4_K_M"):
        """
        Initializes the Ollama LangChain client.
        
        Args:
            model (str): The Ollama model to use (default: llama3.2:3b-instruct-q4_K_M).
        """
        # Using a timeout of 10 seconds via LangChain's Ollama parameters
        # Unfortunately, standard Langchain Ollama does not expose a top-level timeout
        # in seconds easily without underlying httpx changes, we rely on try/except block.
        self.client = OllamaLLM(
            model=model,
            temperature=0.3,
            base_url="http://localhost:11434"
        )
        
    def generate_explanation(self, chain, inputs: dict) -> str:
        """
        Generates an explanation from the LLM based on the LCEL chain.
        Gracefully handles errors.
        
        Args:
            chain: The LangChain RunnableSequence.
            inputs (dict): The input variables for the chain.
            
        Returns:
            str: The LLM's response or a fallback message.
        """
        fallback_msg = "⚠️ AI explanation unavailable. (Could not connect to local Ollama instance or request timed out.)"
        
        try:
            # We call invoke on the LangChain chain
            response = chain.invoke(inputs)
            if isinstance(response, str):
                return response.strip()
            return str(response).strip()
        except ConnectionError:
            return fallback_msg
        except ReadTimeout:
            return fallback_msg
        except Exception as e:
            logger.error(f"Ollama generation error: {e}")
            return fallback_msg
