"""
Discord бот Чивава - основной файл (py-cord)
Префиксные команды, события, интеграция с голосовым обработчиком
"""

import logging
import discord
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
intents.members = True  # Для кэширования пользователей (fetch_user будет быстрее)


class ChiwawaBot(commands.Bot):
    """Главный класс Discord бота"""
    
    def __init__(self):
        super().__init__(
            command_prefix=commands.when_mentioned_or("$"),  # $ или @бот
            intents=intents,
            help_command=None,
            case_insensitive=True  # Команды регистронезависимые
        )
        
        self.voice_handler = get_voice_handler()
        self.audio_sink = None
        
        logger.info("ChiwawaBot инициализирован (py-cord)")
        
        # Регистрируем команды сразу в __init__ (в py-cord setup_hook может не вызваться)
        logger.info("Регистрация команд...")
        self.add_cog(VoiceCommands(self))
        logger.info(f"✅ Зарегистрировано команд: {len(self.commands)}")
    
    async def on_command_error(self, ctx: commands.Context, error: Exception):
        """Обработчик ошибок команд"""
        if isinstance(error, commands.CommandNotFound):
            logger.warning(f"⚠️ Команда не найдена: {ctx.message.content}")
            await ctx.send(f"❌ Команда не найдена! Используй `$help` для списка команд.")
        else:
            logger.error(f"❌ Ошибка команды: {error}", exc_info=True)
            await ctx.send(f"❌ Ошибка: {error}")
    
    async def on_message(self, message: discord.Message):
        """Событие: новое сообщение (для отладки команд)"""
        # Игнорируем сообщения от ботов
        if message.author.bot:
            return
        
        # Логируем сообщения с префиксом или упоминанием
        if message.content.startswith("$") or self.user in message.mentions:
            logger.info(f"📨 Команда от {message.author}: {message.content}")
        
        # ВАЖНО: обрабатываем команды
        await self.process_commands(message)
    
    async def on_ready(self):
        """Событие: бот готов к работе"""
        logger.info(f"🤖 Бот залогинен как {self.user} (ID: {self.user.id})")
        logger.info(f"Подключен к {len(self.guilds)} серверам")
        
        # Выводим ID серверов
        if self.guilds:
            logger.info("📋 Серверы:")
            for guild in self.guilds:
                logger.info(f"   {guild.name}: {guild.id}")
        
        # 🚀 ПРЕДЗАГРУЗКА МОДЕЛЕЙ ДЛЯ БЫСТРЫХ ОТВЕТОВ
        logger.info("⏳ Предзагрузка моделей (Whisper, LLM, TTS)...")
        try:
            await self.voice_handler._load_models_async()
            logger.info("✅ Все модели предзагружены! Бот готов к быстрым ответам.")
        except Exception as e:
            logger.error(f"❌ Ошибка предзагрузки моделей: {e}")
            logger.warning("⚠️ Модели будут загружены при первом использовании")
        
        # Статус бота
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.listening,
                name=f'"{settings.ACTIVATION_WORDS[0]}" или $help'
            )
        )
        
        logger.info("✅ Бот готов к работе!")
        logger.info(f"💡 Команды: $join, $leave, $status, $test_tts или @{self.user.name} join")
    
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
# Cog с голосовыми командами
# ===================================

class VoiceCommands(commands.Cog):
    """Команды для работы с голосовым каналом"""
    
    def __init__(self, bot: ChiwawaBot):
        self.bot = bot
        logger.info("VoiceCommands Cog инициализирован")
    
    async def cog_command_error(self, ctx: commands.Context, error: Exception):
        """Обработчик ошибок команд"""
        logger.error(f"Ошибка выполнения команды {ctx.command}: {error}", exc_info=True)
        await ctx.send(f"❌ Ошибка выполнения команды: {error}")
    
    @commands.command(name="join", aliases=["j", "connect"])
    async def join_command(self, ctx: commands.Context):
        """Подключить бота к голосовому каналу
        
        Использование:
            $join
            @ChiwawaVoice join
        """
        
        # Проверяем что пользователь в голосовом канале
        if not ctx.author.voice:
            await ctx.send("❌ Ты не в голосовом канале, братан!")
            return
        
        channel = ctx.author.voice.channel
        
        # Показываем что бот печатает
        async with ctx.typing():
            # Подключаемся к каналу
            success = await self.bot.voice_handler.join_channel(channel, self.bot)
            
            if success:
                await ctx.send(
                    f"✅ Подключился к каналу **{channel.name}**!\n"
                    f"🎤 Слушаю канал, жду слово **'{settings.ACTIVATION_WORD}'**..."
                )
                
                # Запускаем прослушивание
                await self.bot.voice_handler.start_listening()
            else:
                await ctx.send("❌ Не смог подключиться, чёт сломалось.")
    
    @commands.command(name="leave", aliases=["l", "disconnect", "stop"])
    async def leave_command(self, ctx: commands.Context):
        """Отключить бота от голосового канала
        
        Использование:
            $leave
            @ChiwawaVoice leave
        """
        
        if not self.bot.voice_handler.voice_client or not self.bot.voice_handler.voice_client.is_connected():
            await ctx.send("❌ Я не в голосовом канале, братан!")
            return
        
        await self.bot.voice_handler.leave_channel()
        await ctx.send("✅ Отключился. Позовёшь - приду!")
    
    @commands.command(name="test_tts", aliases=["tts", "test"])
    async def test_tts_command(self, ctx: commands.Context):
        """Проверить TTS (озвучить тестовую фразу)
        
        Использование:
            $test_tts
            @ChiwawaVoice test_tts
        """
        
        # Проверяем что бот в голосовом канале
        if not self.bot.voice_handler.voice_client or not self.bot.voice_handler.voice_client.is_connected():
            await ctx.send("❌ Я не в голосовом канале! Используй `$join` сначала.")
            return
        
        # Тестовая фраза
        test_phrase = "Йоу братан! Это тест ТТС. Слышишь нормально?"
        
        async with ctx.typing():
            try:
                # Проверяем доступность TTS
                if self.bot.voice_handler.tts == "disabled":
                    await ctx.send("❌ TTS недоступен (GitHub rate limit). Попробуй позже или перезапусти бота.")
                    return
                
                # Озвучиваем
                await self.bot.voice_handler.speak(test_phrase)
                await ctx.send(f"✅ Озвучил: '{test_phrase}'")
            except Exception as e:
                await ctx.send(f"❌ Ошибка TTS: {e}")
                logger.error(f"TTS test error: {e}", exc_info=True)
    
    @commands.command(name="status", aliases=["info", "stats"])
    async def status_command(self, ctx: commands.Context):
        """Показать статус бота
        
        Использование:
            $status
            @ChiwawaVoice status
        """
        
        # Информация о подключении
        if self.bot.voice_handler.voice_client and self.bot.voice_handler.voice_client.is_connected():
            channel_name = self.bot.voice_handler.voice_client.channel.name
            connected = f"✅ Подключён к **{channel_name}**"
        else:
            connected = "❌ Не подключён к голосовому каналу"
        
        # Информация о моделях (ленивая загрузка)
        models_status = []
        if self.bot.voice_handler.whisper:
            models_status.append("✅ Whisper STT (загружен)")
        else:
            models_status.append("⏳ Whisper STT (загрузится при первом использовании)")
        
        if self.bot.voice_handler.llm:
            models_status.append("✅ LLM Qwen (загружен)")
        else:
            models_status.append("⏳ LLM Qwen (загрузится при первом использовании)")
        
        if self.bot.voice_handler.tts:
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
        
        # Статус прослушивания
        if self.bot.voice_handler.is_listening:
            listening_status = "🎧 **Активно** - слушаю канал"
        else:
            listening_status = "⏸️ Не слушает"
        
        # Проверяем версию Discord библиотеки
        discord_version = discord.__version__
        if hasattr(discord, 'sinks'):
            voice_support = "✅ py-cord с поддержкой записи"
        else:
            voice_support = "⚠️ discord.py (нужен py-cord для записи)"
        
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
        
        await ctx.send(status_msg)
    
    @commands.command(name="help", aliases=["commands", "помощь"])
    async def help_command(self, ctx: commands.Context):
        """Показать список команд
        
        Использование:
            $help
            @ChiwawaVoice help
        """
        
        # Определяем режим активации
        mode_text = {
            "command": f"**Режим команды**: требуется слово '{settings.ACTIVATION_WORD}'",
            "dialog": "**Режим диалога**: постоянное прослушивание (без команды)"
        }.get(settings.ACTIVATION_MODE, "Неизвестный режим")
        
        help_msg = f"""
🤖 **Чивава - Голосовой Бот Гопник**

**Команды:**
`$join` или `$j` - Подключиться к голосовому каналу
`$leave` или `$l` - Отключиться от голосового канала
`$test_tts` - Проверить TTS (озвучить тестовую фразу)
`$status` - Показать статус бота
`$mode` - Переключить режим активации (command/dialog)
`$help` - Эта справка

**Упоминание бота:**
Можно использовать упоминание вместо `$`:
`@{self.bot.user.name} join`
`@{self.bot.user.name} help`
`@{self.bot.user.name} mode`

**Голосовое управление:**
{mode_text}

**Примеры:**
• `$join` или `@{self.bot.user.name} join` - бот присоединится к вашему каналу
• Скажите: "{settings.ACTIVATION_WORD} привет" - бот ответит голосом (режим command)
• Или просто говорите - бот будет отвечать (режим dialog)
• `$mode` - переключить режим
• `$leave` - бот отключится
        """
        
        await ctx.send(help_msg)
    
    @commands.command(name="mode", aliases=["режим", "activate"])
    async def mode_command(self, ctx: commands.Context, new_mode: str = None):
        """Переключить режим активации
        
        Использование:
            $mode           - показать текущий режим
            $mode command   - режим с активационным словом
            $mode dialog    - режим постоянного диалога
        """
        
        if new_mode is None:
            # Показываем текущий режим
            mode_emoji = {"command": "🔑", "dialog": "💬"}.get(settings.ACTIVATION_MODE, "❓")
            mode_desc = {
                "command": f"требуется слово **'{settings.ACTIVATION_WORD}'**",
                "dialog": "постоянное прослушивание (без команды)"
            }.get(settings.ACTIVATION_MODE, "неизвестно")
            
            await ctx.send(f"{mode_emoji} **Текущий режим:** `{settings.ACTIVATION_MODE}` ({mode_desc})")
            return
        
        # Меняем режим
        new_mode = new_mode.lower()
        if new_mode not in ["command", "dialog"]:
            await ctx.send("❌ Неверный режим! Используй: `$mode command` или `$mode dialog`")
            return
        
        # Обновляем настройку
        settings.ACTIVATION_MODE = new_mode
        
        mode_emoji = {"command": "🔑", "dialog": "💬"}[new_mode]
        mode_desc = {
            "command": f"Теперь требуется слово **'{settings.ACTIVATION_WORD}'**",
            "dialog": "Теперь бот слушает постоянно (без команды)"
        }[new_mode]
        
        await ctx.send(f"{mode_emoji} **Режим изменён на:** `{new_mode}`\n{mode_desc}")
        logger.info(f"🔄 Режим активации изменён на: {new_mode}")


def create_bot() -> ChiwawaBot:
    """Создать экземпляр бота"""
    return ChiwawaBot()
