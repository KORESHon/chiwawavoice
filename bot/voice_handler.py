import logging
import asyncio
import io
import wave
import numpy as np
from typing import Optional, Dict
import discord
from discord import VoiceClient

from ai.stt import get_whisper_instance
from ai.llm import get_llm_instance
from ai.tts import get_tts_instance
from config import settings

logger = logging.getLogger(__name__)


class VoiceHandler:
    def __init__(self):
        self.is_listening = False
        self.voice_client: Optional[VoiceClient] = None
        self.bot = None
        self.whisper = None
        self.llm = None
        self.tts = None
        self.audio_data: Dict[int, bytearray] = {}
        self.is_recording = False
        # Защита от повторного запуска записи
        self._recording_active = False
        self._current_sink = None
        self.is_processing = False
        logger.info("VoiceHandler initialized")
    
    async def join_channel(self, channel: discord.VoiceChannel, bot) -> bool:
        try:
            logger.info(f"Connecting to channel: {channel.name}")
            self.bot = bot
            self.voice_client = await channel.connect()
            self.is_listening = False
            logger.info(f"Connected to channel: {channel.name}")
            return True
        except Exception as e:
            logger.error(f"Error connecting to channel: {e}")
            return False
    
    async def leave_channel(self):
        if self.voice_client and self.voice_client.is_connected():
            logger.info("Disconnecting from voice channel")
            if self.is_recording:
                try:
                    self.voice_client.stop_recording()
                    logger.info("Recording stopped")
                except:
                    pass
            self.is_listening = False
            self.is_recording = False
            await self.voice_client.disconnect()
            self.voice_client = None
            self.audio_data.clear()
            logger.info("Disconnected")
    
    async def _load_models_async(self):
        """Асинхронная загрузка всех моделей (не блокирует event loop)"""
        loop = asyncio.get_event_loop()
        
        # Whisper
        if self.whisper is None:
            logger.info("⏳ Загрузка Whisper в фоновом потоке...")
            try:
                self.whisper = await loop.run_in_executor(
                    None,
                    lambda: get_whisper_instance(
                        model_size=settings.WHISPER_MODEL,
                        device="cuda"  # GPU ускорение для Whisper
                    )
                )
                logger.info("✅ Whisper загружен")
            except Exception as e:
                logger.error(f"❌ Ошибка загрузки Whisper: {e}")
                raise
        
        # LLM
        if self.llm is None:
            logger.info("⏳ Загрузка LLM в фоновом потоке...")
            try:
                self.llm = await loop.run_in_executor(
                    None,
                    lambda: get_llm_instance(
                        model_path=settings.LLM_MODEL_PATH,
                        n_gpu_layers=settings.GPU_LAYERS,
                        n_ctx=settings.N_CTX,
                        n_threads=settings.N_THREADS,
                        temperature=settings.TEMPERATURE,
                        max_tokens=settings.MAX_TOKENS
                    )
                )
                logger.info("✅ LLM загружена")
            except Exception as e:
                logger.error(f"❌ Ошибка загрузки LLM: {e}")
                raise
        
        # TTS
        await self._load_tts_async()
    
    async def _load_tts_async(self):
        """Асинхронная загрузка TTS (не блокирует event loop)"""
        if self.tts is None and self.tts != "disabled":
            logger.info("⏳ Загрузка TTS в фоновом потоке...")
            try:
                loop = asyncio.get_event_loop()
                self.tts = await loop.run_in_executor(
                    None,
                    lambda: get_tts_instance(
                        speaker=settings.TTS_SPEAKER,
                        sample_rate=settings.TTS_SAMPLE_RATE,
                        rate=settings.TTS_RATE
                    )
                )
                logger.info("✅ TTS загружен")
            except Exception as e:
                logger.error(f"❌ Не удалось загрузить TTS: {e}")
                logger.warning("⚠️ TTS отключен, бот будет работать без голоса")
                self.tts = "disabled"
    
    async def start_listening(self):
        if not self.voice_client or not self.voice_client.is_connected():
            logger.error("Not connected to voice channel")
            return
        
        try:
            logger.info("Starting voice channel listening (py-cord sinks)...")
            
            self.is_listening = True
            logger.info("Listening activated (py-cord)")
            logger.info("🎧 Слушаю голосовой канал...")
            
            if settings.ACTIVATION_MODE == "command":
                activation_words_str = "', '".join(settings.ACTIVATION_WORDS)
                logger.info(f"💡 Скажите одно из слов: '{activation_words_str}' + ваш запрос")
            else:
                logger.info("💡 Режим диалога активен - просто говорите!")
            
            # Предзагружаем Whisper в фоне чтобы не блокировать event loop при первом чанке
            asyncio.create_task(self._preload_whisper())
            # Запускаем непрерывную запись в фоне (не ждём завершения)
            asyncio.create_task(self._continuous_recording())
            
        except Exception as e:
            logger.error(f"Error starting listening: {e}", exc_info=True)
            self.is_listening = False

    async def _preload_whisper(self):
        """Асинхронно предзагружаем Whisper чтобы первый поток не блокировал heartbeat"""
        try:
            if self.whisper is None:
                logger.info("⏳ Предзагрузка Whisper в фоновом потоке...")
                loop = asyncio.get_event_loop()
                # Используем run_in_executor чтобы не блокировать event loop
                await loop.run_in_executor(None, lambda: get_whisper_instance(model_size=settings.WHISPER_MODEL, device="cuda").load_model())
                self.whisper = get_whisper_instance(model_size=settings.WHISPER_MODEL, device="cuda")
                logger.info("✅ Whisper предзагружен на GPU")
        except Exception as e:
            logger.error(f"❌ Ошибка предзагрузки Whisper: {e}", exc_info=True)
    
    async def _continuous_recording(self):
        """Непрерывная запись чанками"""
        recording_chunk_duration = 5  # секунд
        
        logger.info("🔄 Цикл непрерывной записи запущен")
        
        while self.is_listening:
            try:
                # Проверяем подключение
                if not self.voice_client or not self.voice_client.is_connected():
                    logger.warning("⚠️ Голосовое соединение потеряно, ждём переподключения...")
                    await asyncio.sleep(2)
                    continue
                # Если запись уже запущена нашим флагом - ждём пока она закончится
                if self._recording_active:
                    logger.debug("Запись уже активна (_recording_active=True), ждём завершения чанка...")
                    await asyncio.sleep(recording_chunk_duration + 0.5)
                    continue

                logger.debug(f"📹 Начинаем запись чанка ({recording_chunk_duration}s)...")

                async def chunk_callback(sink: discord.sinks.Sink, channel=None):
                    try:
                        count = len(sink.audio_data) if getattr(sink, 'audio_data', None) is not None else 0
                        logger.info(f"✅ Чанк записан: {count} пользователей")
                        if count == 0:
                            logger.debug("Чанк пустой (нет аудио)")
                            return
                        
                        # ДИАГНОСТИКА: логируем все user_id
                        logger.debug(f"User IDs в чанке: {list(sink.audio_data.keys())}")
                        
                        for user_id, audio in (sink.audio_data or {}).items():
                            logger.debug(f"Проверяем user_id={user_id}, audio={audio}")
                            
                            # ИСПРАВЛЕНИЕ: используем fetch_user вместо get_user
                            # get_user ищет только в кэше, fetch_user делает API запрос
                            try:
                                user = self.bot.get_user(user_id)
                                if not user:
                                    logger.debug(f"User {user_id} не в кэше, делаем fetch_user...")
                                    user = await self.bot.fetch_user(user_id)
                                    logger.debug(f"✅ Получили пользователя: {user.name}")
                            except Exception as e:
                                logger.error(f"❌ Не удалось получить пользователя {user_id}: {e}")
                                continue
                            
                            if user.bot:
                                logger.debug(f"Игнорируем бота: {user.name}")
                                continue
                            
                            # ДИАГНОСТИКА: проверяем размер файла
                            try:
                                audio.file.seek(0, 2)  # Перемещаемся в конец
                                file_size = audio.file.tell()
                                audio.file.seek(0)  # Возвращаемся в начало
                                logger.info(f"🔊 Обработка аудио от {user.name} (id={user_id}), размер: {file_size} байт")
                                
                                if file_size < 100:
                                    logger.warning(f"⚠️ Аудио от {user.name} слишком маленькое ({file_size} байт), пропускаем")
                                    continue
                            except Exception as e:
                                logger.error(f"Ошибка проверки размера файла: {e}")
                            
                            await self._handle_audio_data(user, audio.file)
                    except Exception as e:
                        logger.error(f"Ошибка в chunk_callback: {e}", exc_info=True)

                # КРИТИЧЕСКИ ВАЖНО: установить флаг ДО start_recording!
                self._recording_active = True
                
                try:
                    sink = discord.sinks.WaveSink()
                    self._current_sink = sink
                    self.voice_client.start_recording(sink, chunk_callback, self.voice_client.channel)
                    logger.debug(f"✅ Запись чанка запущена ({recording_chunk_duration}s)")
                except discord.sinks.errors.RecordingException as e:
                    logger.debug(f"Запись уже идёт (нормально): {e}")
                    # Флаг уже True, просто ждём
                    await asyncio.sleep(1)
                    continue

                # Ждём длительность чанка
                await asyncio.sleep(recording_chunk_duration)

                # Останавливаем запись аккуратно
                try:
                    if self.voice_client:
                        self.voice_client.stop_recording()
                        logger.debug("⏸️ Запись чанка остановлена")
                except Exception as e:
                    logger.debug(f"Ошибка остановки записи (нормально): {e}")
                finally:
                    self._recording_active = False
                    self._current_sink = None

                # Небольшая пауза перед следующим чанком
                await asyncio.sleep(0.3)
                
            except discord.sinks.errors.RecordingException as e:
                logger.debug(f"Запись уже идёт: {e}")
                await asyncio.sleep(2)
            except Exception as e:
                logger.error(f"Ошибка в цикле записи: {e}", exc_info=True)
                await asyncio.sleep(2)
        
        logger.info("🛑 Непрерывная запись завершена")
    
    async def _handle_audio_data(self, user, audio_file: io.BytesIO):
        logger.info(f"🎵 _handle_audio_data вызвана для {user.name}")
        try:
            audio_file.seek(0)
            
            # py-cord WaveSink возвращает WAV файл с заголовком
            # Попробуем прочитать как WAV
            try:
                with wave.open(audio_file, 'rb') as wav:
                    sample_rate = wav.getframerate()
                    n_channels = wav.getnchannels()
                    n_frames = wav.getnframes()
                    logger.info(f"📊 Audio: {sample_rate}Hz, {n_channels}ch, {n_frames} frames")
                    
                    if n_frames == 0:
                        # Если WAV пустой, пробуем читать как raw PCM
                        logger.debug("WAV пустой, пробуем raw PCM...")
                        audio_file.seek(0)
                        pcm_data = audio_file.read()
                        logger.info(f"📦 Raw PCM data size: {len(pcm_data)} bytes")
                        
                        # py-cord записывает в 48kHz stereo (16-bit)
                        sample_rate = 48000
                        n_channels = 2
                    else:
                        pcm_data = wav.readframes(n_frames)
                        logger.info(f"📦 PCM data size: {len(pcm_data)} bytes")
            except wave.Error as e:
                # Если не удалось открыть как WAV, читаем как raw PCM
                logger.debug(f"Не удалось открыть как WAV: {e}, читаем raw PCM...")
                audio_file.seek(0)
                pcm_data = audio_file.read()
                logger.info(f"📦 Raw PCM data size: {len(pcm_data)} bytes")
                
                # py-cord записывает в 48kHz stereo (16-bit)
                sample_rate = 48000
                n_channels = 2
            
            if len(pcm_data) < 1000:
                logger.warning(f"⚠️ Audio too short: {len(pcm_data)} bytes (меньше 1KB)")
                return
            
            logger.info(f"✅ Аудио валидно ({len(pcm_data)} bytes), отправляем на обработку...")
            await self.process_audio_chunk(pcm_data, sample_rate, n_channels)
        except Exception as e:
            logger.error(f"❌ Error processing audio: {e}", exc_info=True)
    
    async def process_audio_chunk(self, audio_data: bytes, sample_rate: int = 48000, channels: int = 2):
        logger.info(f"🎬 process_audio_chunk вызвана: {len(audio_data)} bytes, {sample_rate}Hz, {channels}ch")
        
        if self.is_processing:
            logger.warning("⚠️ Already processing, skipping chunk")
            return
        
        try:
            self.is_processing = True
            logger.debug("⏳ Загружаем модели асинхронно...")
            await self._load_models_async()
            
            logger.debug("Конвертируем аудио для Whisper...")
            audio_np = self._to_whisper_audio(audio_data, sample_rate, channels)
            logger.info(f"📏 Whisper audio: {len(audio_np)} samples (нужно >=16000)")
            
            if len(audio_np) < 16000:
                logger.warning(f"⚠️ Audio too short after conversion: {len(audio_np)} samples")
                return
            
            logger.info("🎤 Распознавание речи...")
            text = self.whisper.transcribe(audio_np, language="ru")
            
            if not text or len(text.strip()) < 3:
                logger.debug("Empty or short text after STT")
                return
            
            # ===== ЛОГИРУЕМ ВСЁ РАСПОЗНАННОЕ =====
            logger.info(f"📝 РАСПОЗНАНО (полный текст): '{text}'")
            # =====================================
            
            text_lower = text.lower()
            
            # Проверяем режим активации
            if settings.ACTIVATION_MODE == "command":
                # Режим команды - требуется активационное слово
                # Проверяем все варианты активационных слов
                found_activation_word = None
                activation_pos = -1
                
                for activation_word in settings.ACTIVATION_WORDS:
                    if activation_word in text_lower:
                        found_activation_word = activation_word
                        activation_pos = text_lower.find(activation_word)
                        break
                
                if not found_activation_word:
                    logger.debug(f"❌ Нет активационного слова (доступные: {', '.join(settings.ACTIVATION_WORDS)}) (режим: command)")
                    return
                
                # Убираем активационное слово из текста
                text = text[activation_pos + len(found_activation_word):].strip()
                
                if not text or len(text) < 2:
                    logger.info("⚠️ Текст пустой после удаления активационного слова")
                    text = "Да?"
                
                logger.info(f"✅ Активация обнаружена (слово: '{found_activation_word}')! Запрос: '{text}'")
            
            elif settings.ACTIVATION_MODE == "dialog":
                # Режим диалога - обрабатываем всё
                logger.info(f"💬 Режим диалога: обрабатываем '{text}'")
            
            else:
                logger.error(f"Неизвестный режим активации: {settings.ACTIVATION_MODE}")
                return
            
            logger.info(f"🧠 Обрабатываем запрос: '{text}'")
            logger.info("⏳ Генерация ответа LLM асинхронно...")
            
            # КРИТИЧЕСКИ ВАЖНО: запускаем генерацию в отдельном потоке!
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.llm.generate(text, use_tools=False)  # Отключаем tools для скорости
            )
            
            if response:
                logger.info(f"💡 Ответ LLM: '{response}'")
                await self.speak(response)
            else:
                logger.warning("LLM вернул пустой ответ")
        
        except Exception as e:
            logger.error(f"Error processing audio: {e}", exc_info=True)
        finally:
            self.is_processing = False
    
    async def speak(self, text: str):
        if not self.voice_client or not self.voice_client.is_connected():
            logger.warning("Not connected to voice channel")
            return
        
        try:
            # Загружаем TTS асинхронно если ещё не загружен
            if self.tts is None:
                await self._load_tts_async()
            
            # Проверка что TTS загружен
            if self.tts == "disabled":
                logger.warning("⚠️ TTS отключен, не могу озвучить")
                return
            
            logger.info(f"Synthesizing speech: '{text[:50]}...'")
            
            # Синтез в отдельном потоке (не блокирует event loop)
            import concurrent.futures
            loop = asyncio.get_event_loop()
            with concurrent.futures.ThreadPoolExecutor() as executor:
                audio_np = await loop.run_in_executor(
                    executor,
                    lambda: self.tts.synthesize(text)
                )
            
            if len(audio_np) == 0:
                logger.error("TTS returned empty audio")
                return
            
            import tempfile
            import soundfile as sf
            
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
                temp_path = temp_file.name
                sf.write(temp_path, audio_np, settings.TTS_SAMPLE_RATE)
            
            audio_source = discord.FFmpegPCMAudio(temp_path)
            self.voice_client.play(audio_source)
            
            while self.voice_client.is_playing():
                await asyncio.sleep(0.1)
            
            import os
            os.unlink(temp_path)
            logger.info("Playback completed")
            
        except Exception as e:
            logger.error(f"Error speaking: {e}", exc_info=True)
    
    def _to_whisper_audio(self, audio_bytes: bytes, sample_rate: int, channels: int) -> np.ndarray:
        try:
            audio_int16 = np.frombuffer(audio_bytes, dtype=np.int16)
            if channels == 2:
                audio_int16 = audio_int16[::2]
            audio_float = audio_int16.astype(np.float32) / 32768.0
            if sample_rate == 48000:
                audio_float = audio_float[::3]
            elif sample_rate != 16000:
                ratio = sample_rate / 16000
                indices = np.arange(0, len(audio_float), ratio).astype(int)
                audio_float = audio_float[indices]
            return audio_float
        except Exception as e:
            logger.error(f"Error converting audio: {e}", exc_info=True)
            return np.array([], dtype=np.float32)


_voice_handler: Optional[VoiceHandler] = None


def get_voice_handler() -> VoiceHandler:
    global _voice_handler
    if _voice_handler is None:
        _voice_handler = VoiceHandler()
    return _voice_handler
