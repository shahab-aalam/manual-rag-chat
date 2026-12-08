import logging

logger = logging.getLogger(__name__)


def add_numbers(a: float, b: float) -> float:
    """Add two numbers."""
    logger.info("CALCULATOR | operation=addition | a=%s | b=%s", a, b)
    result = float(a) + float(b)
    logger.info("CALCULATOR RESULT | operation=addition | result=%s", result)
    return result


def subtract_numbers(a: float, b: float) -> float:
    """Subtract b from a."""
    logger.info("CALCULATOR | operation=subtraction | a=%s | b=%s", a, b)
    result = float(a) - float(b)
    logger.info("CALCULATOR RESULT | operation=subtraction | result=%s", result)
    return result


def multiply_numbers(a: float, b: float) -> float:
    """Multiply two numbers."""
    logger.info("CALCULATOR | operation=multiplication | a=%s | b=%s", a, b)
    result = float(a) * float(b)
    logger.info("CALCULATOR RESULT | operation=multiplication | result=%s", result)
    return result


def divide_numbers(a: float, b: float) -> float:
    """Divide a by b."""
    logger.info("CALCULATOR | operation=division | a=%s | b=%s", a, b)

    numerator = float(a)
    denominator = float(b)

    if denominator == 0:
        logger.warning("CALCULATOR FAILED | reason=division_by_zero")
        raise ValueError("Cannot divide by zero.")

    result = numerator / denominator
    logger.info("CALCULATOR RESULT | operation=division | result=%s", result)
    return result
