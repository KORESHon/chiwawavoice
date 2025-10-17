"""
Скрипт автоматической установки Чивава бота
Устанавливает зависимости и скачивает модели
"""

import subprocess
import sys
import os
import argparse
from pathlib import Path


def run_command(cmd, description=""):
    """Выполнить команду с логированием"""
    if description:
        print(f"\n{'='*60}")
        print(f"  {description}")
        print('='*60)
    
    print(f">>> {cmd}\n")
    result = subprocess.run(cmd, shell=True)
    
    if result.returncode != 0:
        print(f"\n❌ Ошибка выполнения команды!")
        print(f"Код ошибки: {result.returncode}")
        return False
    
    return True


def install_pytorch():
    """Установка PyTorch с CUDA"""
    print("\n🔥 Установка PyTorch с CUDA 11.8...")
    
    cmd = (
        f"{sys.executable} -m pip install torch==2.1.0 torchvision==0.16.0 torchaudio==2.1.0 "
        "--index-url https://download.pytorch.org/whl/cu118"
    )
    
    return run_command(cmd, "1️⃣ PyTorch с CUDA 11.8")


def install_llama_cpp_gpu():
    """Установка llama-cpp-python с GPU поддержкой"""
    print("\n🦙 Установка llama-cpp-python с GPU...")
    
    # Установка переменной окружения для CMake
    os.environ['CMAKE_ARGS'] = '-DLLAMA_CUBLAS=on'
    
    cmd = (
        f"{sys.executable} -m pip install llama-cpp-python==0.2.20 "
        "--upgrade --force-reinstall --no-cache-dir"
    )
    
    return run_command(cmd, "2️⃣ llama-cpp-python с GPU поддержкой")


def install_requirements():
    """Установка остальных зависимостей"""
    print("\n📦 Установка остальных библиотек...")
    
    cmd = f"{sys.executable} -m pip install -r requirements.txt"
    
    return run_command(cmd, "3️⃣ Остальные зависимости")


def download_models():
    """Скачивание моделей"""
    print("\n📥 Скачивание моделей...")
    
    try:
        from huggingface_hub import hf_hub_download
        
        # Создание директории для моделей
        models_dir = Path("models")
        models_dir.mkdir(exist_ok=True)
        
        print("\n📥 Скачивание Qwen2.5-3B-Instruct-GGUF...")
        print("   (это может занять несколько минут, ~2GB)")
        
        # Скачивание LLM модели
        model_file = hf_hub_download(
            repo_id="Qwen/Qwen2.5-3B-Instruct-GGUF",
            filename="qwen2.5-3b-instruct-q4_k_m.gguf",
            local_dir="models",
            local_dir_use_symlinks=False
        )
        
        print(f"✅ Модель скачана: {model_file}")
        
        # Whisper и Silero скачаются автоматически при первом запуске
        print("\n✅ Whisper и Silero скачаются автоматически при первом запуске")
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка скачивания моделей: {e}")
        print("\n💡 Скачайте модель вручную:")
        print("   1. Перейдите на: https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF")
        print("   2. Скачайте файл: qwen2.5-3b-instruct-q4_k_m.gguf")
        print("   3. Поместите в папку: models/")
        return False


def setup_env_file():
    """Создание .env файла из .env.example"""
    if not Path(".env").exists():
        if Path(".env.example").exists():
            print("\n📝 Создание .env файла...")
            
            import shutil
            shutil.copy(".env.example", ".env")
            
            print("✅ Файл .env создан")
            print("⚠️ ВАЖНО: Отредактируйте .env и добавьте DISCORD_TOKEN!")
        else:
            print("⚠️ Файл .env.example не найден")
    else:
        print("\n✅ Файл .env уже существует")


def main():
    """Главная функция установки"""
    parser = argparse.ArgumentParser(description="Установка Чивава бота")
    parser.add_argument(
        '--download-models',
        action='store_true',
        help='Скачать только модели (без установки зависимостей)'
    )
    parser.add_argument(
        '--skip-gpu',
        action='store_true',
        help='Пропустить установку GPU компонентов (только CPU)'
    )
    
    args = parser.parse_args()
    
    print(r"""
    ╔═══════════════════════════════════════╗
    ║                                       ║
    ║     УСТАНОВКА ЧИВАВА VOICE BOT       ║
    ║                                       ║
    ╚═══════════════════════════════════════╝
    """)
    
    # Только скачивание моделей
    if args.download_models:
        download_models()
        return
    
    # Полная установка
    print("🚀 Начинаем установку...")
    print(f"Python: {sys.version}")
    print(f"Путь: {sys.executable}\n")
    
    success = True
    
    # 1. PyTorch
    if not args.skip_gpu:
        if not install_pytorch():
            print("\n⚠️ Ошибка установки PyTorch")
            print("Попробуйте установить вручную:")
            print("  pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118")
            success = False
    else:
        print("\n⏩ Пропуск PyTorch (--skip-gpu)")
    
    # 2. llama-cpp-python
    if not args.skip_gpu:
        if not install_llama_cpp_gpu():
            print("\n⚠️ Ошибка установки llama-cpp-python")
            print("Попробуйте установить вручную:")
            print('  $env:CMAKE_ARGS="-DLLAMA_CUBLAS=on"')
            print("  pip install llama-cpp-python --upgrade --force-reinstall --no-cache-dir")
            success = False
    else:
        print("\n⏩ Пропуск llama-cpp-python GPU (--skip-gpu)")
    
    # 3. Остальные зависимости
    if not install_requirements():
        print("\n⚠️ Ошибка установки зависимостей")
        success = False
    
    # 4. Скачивание моделей
    print("\n" + "="*60)
    download_choice = input("📥 Скачать модели сейчас? (y/n): ").strip().lower()
    if download_choice == 'y':
        download_models()
    else:
        print("⏩ Пропуск скачивания моделей")
        print("💡 Запустите позже: python setup.py --download-models")
    
    # 5. Создание .env
    setup_env_file()
    
    # Итог
    print("\n" + "="*60)
    if success:
        print("✅ Установка завершена успешно!")
        print("\n📝 Следующие шаги:")
        print("  1. Отредактируйте .env и добавьте DISCORD_TOKEN")
        print("  2. Запустите бота: python main.py")
        print("  3. ИЛИ используйте: start.bat")
    else:
        print("⚠️ Установка завершена с ошибками")
        print("Проверьте логи выше и попробуйте установить проблемные пакеты вручную")
    
    print("="*60)


if __name__ == "__main__":
    main()
