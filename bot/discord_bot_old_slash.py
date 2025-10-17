"""
Discord бот Чивава - основной файл
Команды, события, интеграция с голосовым обработчиком
"""

import logging
import discord
from discord import app_commands
from discord.ext import commands
import asyncio
from typing import Optional

from config import settings
from bot.voice_handler import get_voice_handler

logger = logging.getLogger(__name__)


# Intents для бота
intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True
intents.guilds = True


class ChiwawaBot(commands.Bot):
    """Главный класс Discord бота"""
    
    def __init__(self):
        super().__init__(
            command_prefix="!",
            intents=intents,
            help_command=None
        )
        
        self.voice_handler = get_voice_handler()
        self.audio_sink = None
        
        logger.info("ChiwawaBot инициализирован")
    
    async def setup_hook(self):
        """Инициализация при запуске"""
        logger.info("Регистрация slash команд...")
        
        # Регистрируем команды
        self.tree.add_command(join_command)
        self.tree.add_command(leave_command)
        self.tree.add_command(status_command)
        self.tree.add_command(test_tts_command)
        
        # Глобальная синхронизация команд (занимает до 1 часа)
        # Для быстрого тестирования можно указать guild_id:
        guild = discord.Object(id=718113384377221232)
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)
        logger.info(f"✅ Команды синхронизированы для сервера {guild.id}")
        
        # Также глобально (для других серверов)
        synced = await self.tree.sync()
        logger.info(f"✅ Синхронизировано {len(synced)} команд глобально")
        logger.info("⏰ Команды появятся в Discord через ~1 час (глобальная синхронизация)")
        logger.info("💡 Для быстрого тестирования раскомментируйте guild sync в setup_hook()")
    
    async def on_ready(self):
        """Событие: бот готов к работе"""
        logger.info(f"🤖 Бот залогинен как {self.user} (ID: {self.user.id})")
        logger.info(f"Подключен к {len(self.guilds)} серверам")
        
        # Выводим ID серверов для настройки guild_id
        if self.guilds:
            logger.info("📋 ID серверов для быстрой синхронизации команд:")
            for guild in self.guilds:
                logger.info(f"   {guild.name}: {guild.id}")
        
        # Статус бота
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.listening,
                name=f'"{settings.ACTIVATION_WORD}"'
            )
        )
        
        logger.info("✅ Бот готов к работе!")
    
    async def on_voice_state_update(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState
    ):
        """Событие: изменение голосового состояния"""
        
        # Если бот остался один в канале - отключаемся
        if self.voice_handler.voice_client and self.voice_handler.voice_client.is_connected():
            channel = self.voice_handler.voice_client.channel
            
            # Считаем реальных участников (исключая ботов)
            real_members = [m for m in channel.members if not m.bot]
            
            if len(real_members) == 0:
                logger.info("Все вышли из канала, отключаемся...")
                await self.voice_handler.leave_channel()


# ===================================
# Slash команды
# ===================================

@app_commands.command(name="join", description="Подключить бота к голосовому каналу")
async def join_command(interaction: discord.Interaction):
    """Команда /join"""
    
    # Проверяем что пользователь в голосовом канале
    if not interaction.user.voice:
        await interaction.response.send_message(
            "❌ Ты не в голосовом канале, братан!",
            ephemeral=True
        )
        return
    
    channel = interaction.user.voice.channel
    
    # Отвечаем сразу (чтобы не истекло время)
    await interaction.response.defer()
    
    # Подключаемся к каналу
    bot: ChiwawaBot = interaction.client
    success = await bot.voice_handler.join_channel(channel, bot)
    
    if success:
        await interaction.followup.send(
            f"✅ Подключился к каналу **{channel.name}**!\n"
            f"🎤 Слушаю канал, жду слово **'{settings.ACTIVATION_WORD}'**..."
        )
        
        # Запускаем прослушивание
        await bot.voice_handler.start_listening()
    else:
        await interaction.followup.send("❌ Не смог подключиться, чёт сломалось.")


@app_commands.command(name="leave", description="Отключить бота от голосового канала")
async def leave_command(interaction: discord.Interaction):
    """Команда /leave"""
    
    bot: ChiwawaBot = interaction.client
    
    if not bot.voice_handler.voice_client or not bot.voice_handler.voice_client.is_connected():
        await interaction.response.send_message(
            "❌ Я не в голосовом канале, братан!",
            ephemeral=True
        )
        return
    
    await bot.voice_handler.leave_channel()
    await interaction.response.send_message("✅ Отключился. Позовёшь - приду!")


@app_commands.command(name="test_tts", description="Проверить TTS (озвучить тестовую фразу)")
async def test_tts_command(interaction: discord.Interaction):
    """Команда /test_tts для проверки TTS"""
    
    bot: ChiwawaBot = interaction.client
    
    # Проверяем что бот в голосовом канале
    if not bot.voice_handler.voice_client or not bot.voice_handler.voice_client.is_connected():
        await interaction.response.send_message(
            "❌ Я не в голосовом канале! Используй `/join` сначала.",
            ephemeral=True
        )
        return
    
    await interaction.response.defer()
    
    # Тестовая фраза
    test_phrase = "Йоу братан! Это тест ТТС. Слышишь нормально?"
    
    try:
        # Озвучиваем
        await bot.voice_handler.speak(test_phrase)
        await interaction.followup.send(f"✅ Озвучил: '{test_phrase}'")
    except Exception as e:
        await interaction.followup.send(f"❌ Ошибка TTS: {e}")


@app_commands.command(name="status", description="Показать статус бота")
async def status_command(interaction: discord.Interaction):
    """Команда /status"""
    
    bot: ChiwawaBot = interaction.client
    
    # Информация о подключении
    if bot.voice_handler.voice_client and bot.voice_handler.voice_client.is_connected():
        channel_name = bot.voice_handler.voice_client.channel.name
        connected = f"✅ Подключён к **{channel_name}**"
    else:
        connected = "❌ Не подключён к голосовому каналу"
    
    # Информация о моделях (ленивая загрузка)
    models_status = []
    if bot.voice_handler.whisper:
        models_status.append("✅ Whisper STT (загружен)")
    else:
        models_status.append("⏳ Whisper STT (загрузится при первом использовании)")
    
    if bot.voice_handler.llm:
        models_status.append("✅ LLM Qwen (загружен)")
    else:
        models_status.append("⏳ LLM Qwen (загрузится при первом использовании)")
    
    if bot.voice_handler.tts:
        models_status.append("✅ Silero TTS (загружен)")
    else:
        models_status.append("⏳ Silero TTS (загрузится при первом использовании)")
    
    # GPU информация
    try:
        import torch
        if torch.cuda.is_available():
            gpu_mem_allocated = torch.cuda.memory_allocated() / 1024**3
            gpu_mem_reserved = torch.cuda.memory_reserved() / 1024**3
            gpu_info = (
                f"🎮 GPU: {gpu_mem_allocated:.1f}GB используется, "
                f"{gpu_mem_reserved:.1f}GB зарезервировано"
            )
        else:
            gpu_info = "❌ CUDA недоступна"
    except:
        gpu_info = "⚠️ PyTorch не установлен"
    
    # Формируем сообщение
    # Статус прослушивания
    if bot.voice_handler.is_listening:
        listening_status = "🎧 **Активно** - слушаю канал"
    else:
        listening_status = "⏸️ Не слушает"
    
    # Проверяем версию Discord библиотеки
    try:
        import discord
        discord_version = discord.__version__
        # Проверяем py-cord
        if hasattr(discord, 'sinks'):
            voice_support = "✅ py-cord с поддержкой записи"
        else:
            voice_support = "⚠️ discord.py (нужен py-cord для записи)"
    except:
        discord_version = "Unknown"
        voice_support = "❌ Ошибка определения версии"
    
    status_msg = f"""
🤖 **Статус бота Чивава**

**Голосовой канал:**
{connected}
{listening_status}

**Discord библиотека:**
📚 Версия: **{discord_version}**
{voice_support}

**Модели (ленивая загрузка):**
{chr(10).join(models_status)}

**Производительность:**
{gpu_info}

**Настройки:**
🔊 Активация: **"{settings.ACTIVATION_WORD}"**
🌡️ Temperature: **{settings.TEMPERATURE}**
⚙️ GPU Layers: **{settings.GPU_LAYERS}**
    """
    
    await interaction.response.send_message(status_msg)


def create_bot() -> ChiwawaBot:
    """Создать экземпляр бота"""
    return ChiwawaBot()
