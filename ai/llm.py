"""
LLM модуль с поддержкой tool calling (веб-инструментов)
Использует Qwen2.5-3B на GPU через llama-cpp-python
"""

import logging
import re
import json
from typing import Optional, List, Dict, Any
from llama_cpp import Llama

from config.prompts import SYSTEM_PROMPT, TOOL_RESPONSE_PROMPT
from ai.tools import AVAILABLE_TOOLS, WebTools

logger = logging.getLogger(__name__)


class ChiwawaLLM:
    """LLM с поддержкой tool calling для бота Чивава"""
    
    def __init__(
        self,
        model_path: str,
        n_gpu_layers: int = 999,
        n_ctx: int = 2048,
        n_threads: int = 8,
        temperature: float = 0.85,
        max_tokens: int = 100
    ):
        """
        Инициализация LLM
        
        Args:
            model_path: Путь к GGUF модели
            n_gpu_layers: Количество слоёв на GPU (999 = все)
            n_ctx: Размер контекста
            n_threads: Потоки CPU
            temperature: Креативность (0.7-0.9)
            max_tokens: Максимальная длина ответа
        """
        self.model_path = model_path
        self.n_gpu_layers = n_gpu_layers
        self.n_ctx = n_ctx
        self.n_threads = n_threads
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.model: Optional[Llama] = None
        self.conversation_history: List[Dict[str, str]] = []
        
        logger.info(f"Инициализация ChiwawaLLM (модель: {model_path})")
    
    def load_model(self):
        """Загрузка LLM модели"""
        if self.model is not None:
            logger.info("LLM модель уже загружена")
            return
        
        try:
            # Проверяем существование файла
            import os
            if not os.path.exists(self.model_path):
                raise FileNotFoundError(f"Файл модели не найден: {self.model_path}")
            
            file_size_mb = os.path.getsize(self.model_path) / (1024 * 1024)
            logger.info(f"Найден файл модели: {self.model_path} ({file_size_mb:.1f} MB)")
            
            # Пробуем загрузить с оптимальными параметрами
            logger.info(f"Загрузка LLM модели (GPU layers: {self.n_gpu_layers})...")
            
            self.model = Llama(
                model_path=self.model_path,
                n_gpu_layers=self.n_gpu_layers,
                n_ctx=self.n_ctx,
                n_threads=self.n_threads,
                verbose=False,  # Отключаем verbose чтобы не спамить логи
                use_mlock=False,  # Отключаем mlock для стабильности
                n_batch=512  # Размер батча для обработки
            )
            
            logger.info(f"✅ LLM модель загружена ({self.n_gpu_layers} GPU layers)")
            
        except Exception as e:
            logger.error(f"❌ Ошибка загрузки LLM: {e}", exc_info=True)
            
            # Фолбэк: пробуем на CPU с 0 GPU layers
            if self.n_gpu_layers > 0:
                logger.warning("⚠️ Попытка загрузки на CPU (0 GPU layers)...")
                try:
                    self.model = Llama(
                        model_path=self.model_path,
                        n_gpu_layers=0,
                        n_ctx=self.n_ctx,
                        n_threads=self.n_threads,
                        verbose=False,
                        use_mlock=False,
                        n_batch=512
                    )
                    logger.info("✅ LLM модель загружена на CPU")
                except Exception as e2:
                    logger.error(f"❌ Фолбэк на CPU не удался: {e2}", exc_info=True)
                    raise
            else:
                raise
    
    def generate(self, user_message: str, use_tools: bool = True) -> str:
        """
        Генерация ответа (с возможностью использования инструментов)
        
        Args:
            user_message: Сообщение пользователя
            use_tools: Использовать ли веб-инструменты
            
        Returns:
            Ответ от LLM
        """
        if self.model is None:
            self.load_model()
        
        try:
            # Добавляем сообщение в историю
            self.conversation_history.append({
                "role": "user",
                "content": user_message
            })
            
            # Ограничение истории (не более N сообщений)
            if len(self.conversation_history) > 20:
                self.conversation_history = self.conversation_history[-20:]
            
            # Генерируем ответ
            logger.info(f"💭 Генерация ответа на: '{user_message[:50]}...'")
            
            response = self._generate_with_history(use_tools)
            
            # Проверяем, есть ли вызов инструмента
            if use_tools and "<tool>" in response:
                logger.info("🔧 Обнаружен вызов инструмента")
                response = self._handle_tool_call(response, user_message)
            
            # Добавляем ответ в историю
            self.conversation_history.append({
                "role": "assistant",
                "content": response
            })
            
            logger.info(f"✅ Ответ сгенерирован: '{response[:100]}...'")
            return response
            
        except Exception as e:
            logger.error(f"❌ Ошибка генерации: {e}")
            return "Чёт у меня мозги зависли, братан. Попробуй ещё раз."
    
    def _generate_with_history(self, use_tools: bool) -> str:
        """Генерация с учётом истории диалога"""
        
        # Формируем промпт
        system_prompt = SYSTEM_PROMPT if use_tools else SYSTEM_PROMPT.split("ДОСТУПНЫЕ ИНСТРУМЕНТЫ:")[0]
        
        messages = [
            {"role": "system", "content": system_prompt},
            *self.conversation_history
        ]
        
        # Генерация с оптимизацией для скорости
        response = self.model.create_chat_completion(
            messages=messages,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            stop=["User:", "\n\nUser:", "Пользователь:", "\n\n", "***", "---"],  # Расширенные stop tokens
            top_p=0.9,  # Немного ограничиваем выбор для скорости
            repeat_penalty=1.1  # Избегаем повторений
        )
        
        return response['choices'][0]['message']['content'].strip()
    
    def _handle_tool_call(self, response: str, user_message: str) -> str:
        """
        Обработка вызова инструмента
        
        Args:
            response: Ответ LLM с вызовом инструмента
            user_message: Исходное сообщение пользователя
            
        Returns:
            Финальный ответ после выполнения инструмента
        """
        try:
            # Извлекаем имя инструмента
            tool_match = re.search(r'<tool>(.*?)</tool>', response)
            if not tool_match:
                return response
            
            tool_name = tool_match.group(1).strip()
            
            # Извлекаем аргументы
            args_match = re.search(r'<args>(.*?)</args>', response, re.DOTALL)
            args = {}
            if args_match:
                args_str = args_match.group(1).strip()
                try:
                    args = json.loads(args_str)
                except json.JSONDecodeError:
                    logger.warning(f"Не удалось распарсить аргументы: {args_str}")
                    args = {}
            
            logger.info(f"🔧 Вызов инструмента: {tool_name}({args})")
            
            # Выполняем инструмент
            tool_result = self._execute_tool(tool_name, args)
            
            logger.info(f"✅ Результат инструмента: {str(tool_result)[:100]}")
            
            # Генерируем финальный ответ на основе результата
            final_response = self._generate_response_with_tool_result(
                user_message,
                tool_name,
                tool_result
            )
            
            return final_response
            
        except Exception as e:
            logger.error(f"❌ Ошибка обработки инструмента: {e}")
            return "Чёт с инструментом не вышло, братан. Попробуй по-другому спросить."
    
    def _execute_tool(self, tool_name: str, args: Dict[str, Any]) -> Any:
        """Выполнение инструмента"""
        
        if tool_name not in AVAILABLE_TOOLS:
            logger.warning(f"Неизвестный инструмент: {tool_name}")
            return f"Инструмент '{tool_name}' не найден"
        
        tool_func = AVAILABLE_TOOLS[tool_name]["function"]
        
        try:
            result = tool_func(**args)
            return result
        except Exception as e:
            logger.error(f"Ошибка выполнения {tool_name}: {e}")
            return f"Ошибка: {str(e)}"
    
    def _generate_response_with_tool_result(
        self,
        user_message: str,
        tool_name: str,
        tool_result: Any
    ) -> str:
        """Генерация финального ответа с учётом результата инструмента"""
        
        # Форматируем результат инструмента
        if isinstance(tool_result, dict):
            if "error" in tool_result:
                formatted_result = f"Ошибка: {tool_result['error']}"
            elif tool_name == "get_weather":
                formatted_result = (
                    f"Температура: {tool_result.get('temp')}°C, "
                    f"Ощущается как: {tool_result.get('feels_like')}°C, "
                    f"Описание: {tool_result.get('description')}, "
                    f"Влажность: {tool_result.get('humidity')}%"
                )
            else:
                formatted_result = str(tool_result)
        else:
            formatted_result = str(tool_result)
        
        # Создаём промпт для финального ответа
        prompt = TOOL_RESPONSE_PROMPT.format(
            tool_result=formatted_result,
            user_question=user_message
        )
        
        # Генерируем ответ
        response = self.model.create_chat_completion(
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT.split("ДОСТУПНЫЕ ИНСТРУМЕНТЫ:")[0]},
                {"role": "user", "content": prompt}
            ],
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            stop=["User:", "\n\nUser:"]
        )
        
        return response['choices'][0]['message']['content'].strip()
    
    def clear_history(self):
        """Очистка истории диалога"""
        logger.info("Очистка истории диалога")
        self.conversation_history = []
    
    def unload_model(self):
        """Выгрузка модели из памяти"""
        if self.model is not None:
            logger.info("Выгрузка LLM модели")
            del self.model
            self.model = None
            
            # Очистка GPU памяти
            try:
                import torch
                torch.cuda.empty_cache()
            except:
                pass
            
            import gc
            gc.collect()


# Синглтон для переиспользования модели
_llm_instance: Optional[ChiwawaLLM] = None


def get_llm_instance(
    model_path: str,
    n_gpu_layers: int = 999,
    n_ctx: int = 2048,
    n_threads: int = 8,
    temperature: float = 0.85,
    max_tokens: int = 100
) -> ChiwawaLLM:
    """
    Получить синглтон экземпляр LLM
    
    Args:
        model_path: Путь к модели
        n_gpu_layers: Слои на GPU
        n_ctx: Размер контекста
        n_threads: Потоки CPU
        temperature: Креативность
        max_tokens: Макс токены
        
    Returns:
        Экземпляр ChiwawaLLM
    """
    global _llm_instance
    
    if _llm_instance is None:
        _llm_instance = ChiwawaLLM(
            model_path=model_path,
            n_gpu_layers=n_gpu_layers,
            n_ctx=n_ctx,
            n_threads=n_threads,
            temperature=temperature,
            max_tokens=max_tokens
        )
        _llm_instance.load_model()
    
    return _llm_instance
