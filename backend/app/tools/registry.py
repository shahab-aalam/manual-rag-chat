import logging

from .calculator import (
    add_numbers,
    subtract_numbers,
    multiply_numbers,
    divide_numbers,
)
from .countries import country_information

logger = logging.getLogger(__name__)

# These schemas are sent to Ollama. Keep the names and argument names in sync
# with the Python functions registered below.
TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "add_numbers",
            "description": "Add two numbers. Use when the user explicitly asks for addition.",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number", "description": "First number"},
                    "b": {"type": "number", "description": "Second number"},
                },
                "required": ["a", "b"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "subtract_numbers",
            "description": "Subtract the second number from the first number.",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number", "description": "Number to subtract from"},
                    "b": {"type": "number", "description": "Number to subtract"},
                },
                "required": ["a", "b"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "multiply_numbers",
            "description": "Multiply two numbers.",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number", "description": "First number"},
                    "b": {"type": "number", "description": "Second number"},
                },
                "required": ["a", "b"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "divide_numbers",
            "description": "Divide the first number by the second number.",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number", "description": "Dividend"},
                    "b": {"type": "number", "description": "Divisor; must not be zero"},
                },
                "required": ["a", "b"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "country_information",
            "description": "Look up country information by country name or ISO 2/3-letter code using REST Countries API v5.",
            "parameters": {
                "type": "object",
                "properties": {
                    "country": {
                        "type": "string",
                        "description": "Country name or ISO code, for example Pakistan, PK, or PAK",
                    }
                },
                "required": ["country"],
            },
        },
    },
]

AVAILABLE_TOOLS = {
    "add_numbers": add_numbers,
    "subtract_numbers": subtract_numbers,
    "multiply_numbers": multiply_numbers,
    "divide_numbers": divide_numbers,
    "country_information": country_information,
}


def run_tool(name: str, arguments: dict):
    """Execute one registered tool and return a JSON-serializable result."""
    function = AVAILABLE_TOOLS.get(name)

    if function is None:
        logger.warning("TOOL REJECTED | unknown_tool=%s", name)
        return {"error": f"Unknown tool: {name}"}

    try:
        logger.info("TOOL DISPATCH | name=%s | arguments=%s", name, arguments)
        result = function(**arguments)
        logger.info("TOOL DISPATCH COMPLETED | name=%s", name)
        return result
    except Exception as exc:
        logger.exception("TOOL EXECUTION FAILED | name=%s", name)
        return {"error": str(exc)}
