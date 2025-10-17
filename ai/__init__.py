"""
AI модули: STT, LLM, TTS, Tools
"""

from ai.stt import get_whisper_instance
from ai.llm import get_llm_instance
from ai.tts import get_tts_instance
from ai.tools import WebTools, AVAILABLE_TOOLS

__all__ = [
    'get_whisper_instance',
    'get_llm_instance', 
    'get_tts_instance',
    'WebTools',
    'AVAILABLE_TOOLS'
]
