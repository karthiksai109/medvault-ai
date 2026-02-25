"""MedVault AI — API Clients for AkashML and Venice AI"""
import structlog
from openai import OpenAI

logger = structlog.get_logger()


def get_venice_client(config):
    """Venice AI client — zero data retention, HIPAA-safe."""
    return OpenAI(api_key=config.venice.api_key, base_url=config.venice.base_url)


def get_akashml_client(config):
    """AkashML client — decentralized compute for structured output."""
    return OpenAI(api_key=config.akashml.api_key, base_url=config.akashml.base_url)


def test_venice(config):
    try:
        c = get_venice_client(config)
        r = c.chat.completions.create(
            model=config.venice.chat_model,
            messages=[{"role": "user", "content": "Reply OK"}],
            max_tokens=5,
        )
        logger.info("venice_ok", model=config.venice.chat_model)
        return True
    except Exception as e:
        logger.error("venice_fail", error=str(e))
        return False


def test_akashml(config):
    try:
        c = get_akashml_client(config)
        r = c.chat.completions.create(
            model=config.akashml.model,
            messages=[{"role": "user", "content": "Reply OK"}],
            max_tokens=5,
        )
        logger.info("akashml_ok", model=config.akashml.model)
        return True
    except Exception as e:
        logger.error("akashml_fail", error=str(e))
        return False
