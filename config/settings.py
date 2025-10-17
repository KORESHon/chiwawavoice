"""
Настройки проекта из .env файла
"""

import os
from dotenv import load_dotenv
from pathlib import Path

# Загрузка .env файла
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

# ===================================
# Discord Configuration
# ===================================
DISCORD_TOKEN = os.getenv('DISCORD_TOKEN', '')

if not DISCORD_TOKEN:
    raise ValueError("❌ DISCORD_TOKEN не найден в .env файле!")

# ===================================
# Model Paths
# ===================================
WHISPER_MODEL = os.getenv('WHISPER_MODEL', 'small')
LLM_MODEL_PATH = os.getenv('LLM_MODEL_PATH', 'models/qwen2.5-3b-instruct-q4_k_m.gguf')
TTS_SPEAKER = os.getenv('TTS_SPEAKER', 'eugene')

# ===================================
# Performance Settings
# ===================================
GPU_LAYERS = int(os.getenv('GPU_LAYERS', '999'))
MAX_TOKENS = int(os.getenv('MAX_TOKENS', '100'))
TEMPERATURE = float(os.getenv('TEMPERATURE', '0.85'))
N_CTX = int(os.getenv('N_CTX', '2048'))
N_THREADS = int(os.getenv('N_THREADS', '8'))

# ===================================
# Voice Activation
# ===================================
# Поддержка нескольких слов активации через запятую
_activation_words_str = os.getenv('ACTIVATION_WORD', 'чивава').lower()
ACTIVATION_WORDS = [word.strip() for word in _activation_words_str.split(',') if word.strip()]
# Для обратной совместимости оставляем ACTIVATION_WORD как первое слово
ACTIVATION_WORD = ACTIVATION_WORDS[0] if ACTIVATION_WORDS else 'чивава'
ACTIVATION_MODE = os.getenv('ACTIVATION_MODE', 'command').lower()  # command или dialog
VAD_THRESHOLD = float(os.getenv('VAD_THRESHOLD', '0.5'))
RECORDING_DURATION = int(os.getenv('RECORDING_DURATION', '5'))

# ===================================
# TTS Settings
# ===================================
TTS_RATE = float(os.getenv('TTS_RATE', '1.1'))
TTS_SAMPLE_RATE = int(os.getenv('TTS_SAMPLE_RATE', '48000'))

# ===================================
# Miscellaneous
# ===================================
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
AUTO_LEAVE_TIMEOUT = int(os.getenv('AUTO_LEAVE_TIMEOUT', '300'))
MAX_HISTORY_MESSAGES = int(os.getenv('MAX_HISTORY_MESSAGES', '10'))

# ===================================
# Paths
# ===================================
BASE_DIR = Path(__file__).parent.parent
MODELS_DIR = BASE_DIR / 'models'
LOGS_DIR = BASE_DIR / 'logs'

# Создание директорий если не существуют
MODELS_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

# ===================================
# Validation
# ===================================
def validate_settings():
    """Проверка корректности настроек"""
    issues = []
    
    if not DISCORD_TOKEN or DISCORD_TOKEN == 'your_discord_bot_token_here':
        issues.append("DISCORD_TOKEN не настроен в .env")
    
    if not Path(LLM_MODEL_PATH).exists() and not LLM_MODEL_PATH.startswith('models/'):
        issues.append(f"LLM модель не найдена: {LLM_MODEL_PATH}")
    
    if WHISPER_MODEL not in ['tiny', 'small', 'medium', 'large', 'large-v2']:
        issues.append(f"Неверный размер Whisper модели: {WHISPER_MODEL}")
    
    if GPU_LAYERS < 0:
        issues.append(f"GPU_LAYERS должен быть >= 0: {GPU_LAYERS}")
    
    if TEMPERATURE < 0 or TEMPERATURE > 2:
        issues.append(f"TEMPERATURE должна быть между 0 и 2: {TEMPERATURE}")
    
    return issues


# Проверка при импорте (только предупреждения)
_issues = validate_settings()
if _issues:
    print("⚠️ Предупреждения настроек:")
    for issue in _issues:
        print(f"  - {issue}")

# Информация о словах активации
print(f"✅ Загружено слов активации: {len(ACTIVATION_WORDS)} - {', '.join(ACTIVATION_WORDS)}")
