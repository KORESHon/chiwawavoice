"""
Bot модули: Discord bot и Voice handler
"""

from bot.discord_bot import create_bot, ChiwawaBot
from bot.voice_handler import get_voice_handler, VoiceHandler

__all__ = [
    'create_bot',
    'ChiwawaBot',
    'get_voice_handler',
    'VoiceHandler'
]
