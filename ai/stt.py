"""
Speech-to-Text модуль на основе Whisper (GPU ускорение)
Использует faster-whisper для ускоренного распознавания речи
"""

import logging
from typing import Optional
from faster_whisper import WhisperModel
import numpy as np

logger = logging.getLogger(__name__)


class WhisperSTT:
    """Speech-to-Text с использованием Whisper на GPU"""
    
    def __init__(self, model_size: str = "small", device: str = "cuda"):
        """
        Инициализация Whisper модели
        
        Args:
            model_size: Размер модели (tiny, small, medium, large)
            device: Устройство (cpu или cuda)
        """
        self.model_size = model_size
        self.device = device
        self.model: Optional[WhisperModel] = None
        
        logger.info(f"Инициализация WhisperSTT (модель: {model_size}, устройство: {device})")
    
    def load_model(self):
        """Загрузка модели Whisper"""
        if self.model is not None:
            logger.info("Модель Whisper уже загружена")
            return
        
        try:
            logger.info(f"Загрузка Whisper модели '{self.model_size}' на {self.device.upper()}...")
            
            # faster-whisper с оптимизацией для GPU/CPU
            self.model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type="int8" if self.device == "cpu" else "float16",
                num_workers=1 if self.device == "cuda" else 4,  # GPU = 1 worker, CPU = 4
            )
            
            logger.info(f"✅ Whisper модель успешно загружена на {self.device.upper()}")
            
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки Whisper: {e}")
            raise
    
    def transcribe(self, audio_data: np.ndarray, language: str = "ru") -> str:
        """
        Распознавание речи из аудио
        
        Args:
            audio_data: Аудио данные (numpy array, 16kHz)
            language: Язык распознавания (по умолчанию русский)
            
        Returns:
            Распознанный текст
        """
        if self.model is None:
            self.load_model()
        
        try:
            logger.info("Распознавание речи...")
            
            # Транскрибирование (МАКСИМАЛЬНО БЫСТРЫЕ ПАРАМЕТРЫ)
            segments, info = self.model.transcribe(
                audio_data,
                language=language,
                beam_size=1,  # 1 = жадный поиск (быстро, точность -5%)
                best_of=1,    # Без сэмплирования
                temperature=0,  # Детерминированный выбор
                vad_filter=True,  # Фильтрация тишины
                vad_parameters={
                    "threshold": 0.5,
                    "min_speech_duration_ms": 250,
                }
            )
            
            # Собираем текст из всех сегментов
            text = " ".join([segment.text for segment in segments]).strip()
            
            logger.info(f"✅ Распознано: '{text}'")
            return text
            
        except Exception as e:
            logger.error(f"❌ Ошибка распознавания: {e}")
            return ""
    
    def unload_model(self):
        """Выгрузка модели из памяти"""
        if self.model is not None:
            logger.info("Выгрузка Whisper модели")
            del self.model
            self.model = None
            
            # Очистка памяти
            import gc
            gc.collect()


# Синглтон для переиспользования модели
_whisper_instance: Optional[WhisperSTT] = None


def get_whisper_instance(model_size: str = "small", device: str = "cuda") -> WhisperSTT:
    """
    Получить синглтон экземпляр Whisper
    
    Args:
        model_size: Размер модели
        device: Устройство
        
    Returns:
        Экземпляр WhisperSTT
    """
    global _whisper_instance
    
    if _whisper_instance is None:
        _whisper_instance = WhisperSTT(model_size, device)
        _whisper_instance.load_model()
    
    return _whisper_instance
