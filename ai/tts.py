"""
Text-to-Speech модуль на основе Silero TTS (GPU ускорение)
Синтезирует речь с возможностью настройки голоса и скорости
"""

import logging
import torch
import io
from typing import Optional
import numpy as np

logger = logging.getLogger(__name__)


class SileroTTS:
    """Text-to-Speech с использованием Silero на GPU"""
    
    def __init__(self, speaker: str = "baya", sample_rate: int = 24000, rate: float = 1.4):
        """
        Инициализация Silero TTS
        
        Args:
            speaker: Голос (aidar = мужской мягкий, baya = женский, eugene = грубый)
            sample_rate: Частота дискретизации (48000 для лучшего качества)
            rate: Скорость речи (1.0 = нормально, >1 = быстрее)
        """
        self.speaker = speaker
        self.sample_rate = sample_rate
        self.rate = rate
        # Автоматически выбираем GPU если доступен
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = None
        
        logger.info(f"Инициализация SileroTTS (голос: {speaker}, rate: {rate}x, sample_rate: {sample_rate}Hz, device: {self.device})")
    
    def load_model(self):
        """Загрузка модели Silero TTS"""
        if self.model is not None:
            logger.info("Модель Silero TTS уже загружена")
            return
        
        try:
            logger.info("Загрузка Silero TTS модели...")
            
            # Попытка загрузки из локального кеша или с GitHub
            import time
            max_retries = 3
            last_error = None
            
            for attempt in range(max_retries):
                try:
                    # Загрузка из torch.hub с skip_validation для обхода rate limit
                    self.model, _ = torch.hub.load(
                        repo_or_dir='snakers4/silero-models',
                        model='silero_tts',
                        language='ru',
                        speaker='v4_ru',
                        force_reload=False,  # Использовать кеш если есть
                        skip_validation=True  # Пропустить проверку репозитория
                    )
                    break
                except Exception as e:
                    last_error = e
                    if "rate limit" in str(e).lower() or "403" in str(e):
                        logger.warning(f"⚠️ Rate limit при загрузке TTS (попытка {attempt+1}/{max_retries})")
                        if attempt < max_retries - 1:
                            wait_time = (attempt + 1) * 2
                            logger.info(f"Ждём {wait_time} секунд...")
                            time.sleep(wait_time)
                    else:
                        raise
            
            if self.model is None:
                raise Exception(f"Не удалось загрузить модель после {max_retries} попыток: {last_error}")
            
            self.model.to(self.device)
            
            logger.info(f"✅ Silero TTS модель успешно загружена на {self.device}")
            
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки Silero TTS: {e}")
            # Пробуем загрузить напрямую из локального кеша
            try:
                logger.warning("Пытаюсь загрузить из локального кеша...")
                torch_home = torch.hub.get_dir()
                logger.info(f"Кеш torch.hub: {torch_home}")
                
                # Если модель уже скачана ранее, она будет в кеше
                self.model, _ = torch.hub.load(
                    repo_or_dir='snakers4/silero-models',
                    model='silero_tts',
                    language='ru',
                    speaker='v4_ru',
                    force_reload=False
                )
                self.model.to(self.device)
                logger.info("✅ Модель загружена из кеша")
            except Exception as e2:
                logger.error(f"❌ Не удалось загрузить из кеша: {e2}")
                logger.error("💡 Попробуйте скачать модель вручную или позже (GitHub rate limit)")
                raise
    
    def synthesize(self, text: str) -> np.ndarray:
        """
        Синтез речи из текста
        
        Args:
            text: Текст для озвучивания
            
        Returns:
            Аудио данные (numpy array)
        """
        if self.model is None:
            self.load_model()
        
        try:
            logger.info(f"Синтез речи: '{text[:50]}...'")
            
            # Генерация аудио
            audio = self.model.apply_tts(
                text=text,
                speaker=self.speaker,
                sample_rate=self.sample_rate,
                put_accent=True,
                put_yo=True
            )
            
            # Принудительно ждём завершения GPU операций
            if self.device.type == 'cuda':
                torch.cuda.synchronize()
            
            # Конвертация в numpy
            audio_np = audio.cpu().numpy()
            
            # Изменение скорости (если нужно)
            if self.rate != 1.0:
                audio_np = self._change_speed(audio_np, self.rate)
            
            logger.info("✅ Синтез речи завершён")
            return audio_np
            
        except Exception as e:
            logger.error(f"❌ Ошибка синтеза речи: {e}")
            return np.array([])
    
    def synthesize_to_file(self, text: str, output_path: str):
        """
        Синтез речи и сохранение в файл
        
        Args:
            text: Текст для озвучивания
            output_path: Путь к выходному файлу
        """
        audio = self.synthesize(text)
        
        if len(audio) > 0:
            import soundfile as sf
            sf.write(output_path, audio, self.sample_rate)
            logger.info(f"Аудио сохранено: {output_path}")
    
    def _change_speed(self, audio: np.ndarray, speed: float) -> np.ndarray:
        """
        Изменение скорости аудио
        
        Args:
            audio: Аудио данные
            speed: Коэффициент скорости
            
        Returns:
            Модифицированное аудио
        """
        try:
            from scipy.signal import resample
            
            # Ресемплинг для изменения скорости
            new_length = int(len(audio) / speed)
            return resample(audio, new_length)
            
        except ImportError:
            logger.warning("scipy не установлен, скорость не изменена")
            return audio
    
    def unload_model(self):
        """Выгрузка модели из памяти"""
        if self.model is not None:
            logger.info("Выгрузка Silero TTS модели")
            del self.model
            self.model = None
            
            import gc
            gc.collect()


# Синглтон для переиспользования модели
_tts_instance: Optional[SileroTTS] = None


def get_tts_instance(speaker: str = "baya", sample_rate: int = 24000, rate: float = 1.4) -> SileroTTS:
    """
    Получить синглтон экземпляр Silero TTS
    
    Args:
        speaker: Голос
        sample_rate: Частота дискретизации
        rate: Скорость речи
        
    Returns:
        Экземпляр SileroTTS
    """
    global _tts_instance
    
    if _tts_instance is None:
        _tts_instance = SileroTTS(speaker, sample_rate, rate)
        _tts_instance.load_model()
    
    return _tts_instance
