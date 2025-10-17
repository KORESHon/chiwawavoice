"""
Чивава - Discord Voice Bot
Точка входа приложения
"""

import logging
import sys
import asyncio
from pathlib import Path
from datetime import datetime

# Настройка логирования
from config import settings

# Создаём имя файла с timestamp
log_timestamp = datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
log_filename = settings.LOGS_DIR / f"bot-{log_timestamp}.log"

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(log_filename, encoding='utf-8')
    ]
)

logger = logging.getLogger(__name__)
logger.info(f"📝 Лог-файл: {log_filename}")


def print_banner():
    """Вывод баннера при запуске"""
    banner = r"""
    ╔═══════════════════════════════════════╗
    ║                                       ║
    ║          ЧИВАВА VOICE BOT            ║
    ║     Гопник-бот с голосовым ИИ       ║
    ║                                       ║
    ╚═══════════════════════════════════════╝
    """
    print(banner)
    print(f"    🐕 Активация: '{', '.join(settings.ACTIVATION_WORDS)}'")
    print(f"    🧠 LLM: {settings.LLM_MODEL_PATH}")
    print(f"    🎤 STT: Whisper ({settings.WHISPER_MODEL})")
    print(f"    🔊 TTS: Silero ({settings.TTS_SPEAKER})")
    print()


def check_requirements():
    """Проверка установленных библиотек"""
    logger.info("Проверка зависимостей...")
    
    required_packages = {
        'discord': 'discord.py',
        'torch': 'PyTorch',
        'llama_cpp': 'llama-cpp-python',
        'faster_whisper': 'faster-whisper',
        'numpy': 'NumPy',
        'requests': 'requests'
    }
    
    missing = []
    
    for package, name in required_packages.items():
        try:
            __import__(package)
            logger.info(f"  ✅ {name}")
        except ImportError:
            logger.error(f"  ❌ {name}")
            missing.append(name)
    
    if missing:
        logger.error(f"\n❌ Не установлены пакеты: {', '.join(missing)}")
        logger.error("Запустите: pip install -r requirements.txt")
        logger.error("Для llama-cpp-python с GPU: python setup.py")
        return False
    
    return True


def check_model_files():
    """Проверка наличия моделей"""
    logger.info("Проверка файлов моделей...")
    
    # Проверка LLM модели
    llm_path = Path(settings.LLM_MODEL_PATH)
    if llm_path.exists():
        logger.info(f"  ✅ LLM модель найдена: {llm_path}")
    else:
        logger.warning(f"  ⚠️ LLM модель не найдена: {llm_path}")
        logger.warning("     Скачайте модель: python setup.py --download-models")
        logger.warning("     Или вручную из: https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF")
        return False
    
    # Whisper и Silero скачаются автоматически
    logger.info("  ℹ️ Whisper и Silero скачаются при первом запуске")
    
    return True


def check_gpu():
    """Проверка доступности GPU"""
    logger.info("Проверка GPU...")
    
    try:
        import torch
        
        if torch.cuda.is_available():
            gpu_name = torch.cuda.get_device_name(0)
            gpu_memory = torch.cuda.get_device_properties(0).total_memory / 1024**3
            logger.info(f"  ✅ GPU: {gpu_name}")
            logger.info(f"  💾 VRAM: {gpu_memory:.1f} GB")
            
            # Проверка llama-cpp с GPU
            try:
                from llama_cpp import LLAMA_SUPPORTS_GPU_OFFLOAD
                if LLAMA_SUPPORTS_GPU_OFFLOAD:
                    logger.info("  ✅ llama-cpp-python поддерживает GPU")
                else:
                    logger.warning("  ⚠️ llama-cpp-python без GPU поддержки!")
                    logger.warning("     Установите заново: CMAKE_ARGS=\"-DLLAMA_CUBLAS=on\" pip install llama-cpp-python --force-reinstall")
            except ImportError:
                pass
            
            return True
        else:
            logger.warning("  ⚠️ CUDA недоступна")
            logger.warning("     LLM будет работать на CPU (медленно)")
            return True
            
    except ImportError:
        logger.warning("  ⚠️ PyTorch не установлен")
        return False


async def main():
    """Главная функция"""
    
    # Баннер
    print_banner()
    
    # Проверки
    logger.info("=" * 50)
    logger.info("ПРЕДЗАПУСКНЫЕ ПРОВЕРКИ")
    logger.info("=" * 50)
    
    if not check_requirements():
        logger.error("❌ Не все зависимости установлены!")
        sys.exit(1)
    
    logger.info("")
    check_gpu()
    
    logger.info("")
    if not check_model_files():
        logger.error("❌ Не все модели доступны!")
        logger.error("Запустите: python setup.py --download-models")
        sys.exit(1)
    
    logger.info("")
    logger.info("=" * 50)
    logger.info("ЗАПУСК БОТА")
    logger.info("=" * 50)
    
    # Импорт и запуск бота
    bot = None
    try:
        from bot.discord_bot import create_bot
        
        bot = create_bot()
        
        logger.info("🚀 Запуск Discord бота...")
        logger.info(f"🔑 Токен: {settings.DISCORD_TOKEN[:20]}...")
        
        await bot.start(settings.DISCORD_TOKEN)
        
    except KeyboardInterrupt:
        logger.info("\n⏹️ Остановка бота (Ctrl+C)...")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}", exc_info=True)
    finally:
        # Корректное закрытие бота
        if bot is not None:
            try:
                logger.info("🔄 Закрываем соединения...")
                await bot.close()
                logger.info("✅ Бот корректно остановлен")
            except Exception as e:
                logger.error(f"Ошибка при закрытии бота: {e}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Бот остановлен")
