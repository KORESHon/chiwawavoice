# 🐕 ChiwawaVoice - Discord Voice AI Bot (Archived)

> ⚠️ **Статус проекта: Архивный / Proof of Concept**  
> Этот проект был создан как эксперимент и демонстрация возможностей локальных AI моделей для голосовых ботов Discord.  
> Активная разработка **не ведётся**, но код открыт для изучения, форков и улучшений сообществом.

**Голосовой Discord бот с полностью локальными AI моделями** - распознавание речи, генерация ответов и синтез голоса без облачных сервисов.

---

## 📢 О проекте

Этот бот был разработан с помощью **Claude Sonnet 4.5** как proof-of-concept для демонстрации:
- ✅ Возможности создания полностью **локального** voice-to-voice AI бота
- ✅ Интеграции **Whisper STT + LLM + Silero TTS** в единый pipeline
- ✅ Работы с **Discord Voice API** через py-cord
- ✅ Использования GPU ускорения для оптимизации производительности

### 🎯 Цель проекта

Показать **архитектуру и подход** к созданию голосовых ботов с локальными моделями. Код может служить основой для:
- 🔧 Учебных проектов по AI/ML
- 🚀 Создания улучшенных версий с облачными API
- 💡 Интеграции в другие платформы (Telegram, Slack и т.д.)
- 🎓 Изучения работы с voice pipelines

---

## ⚠️ Ограничения (почему проект архивный)

### Проблема производительности на локальном железе:

| Компонент | Минимальное время | Требования |
|-----------|-------------------|------------|
| **STT (Whisper tiny GPU)** | ~0.3с | RTX 3060+ (6GB VRAM) |
| **LLM (Qwen 3B)** | ~2-4с | RTX 4060+ (8GB VRAM) |
| **TTS (Silero)** | ~1-2с | RTX 3060+ (6GB VRAM) |
| **Итого минимум** | **3.5-7 секунд** | Мощная видеокарта + оптимизация |

**Вывод:** Для по-настоящему быстрых ответов (<1 секунды) требуются:
- 🔥 Облачные API (OpenAI Whisper API, GPT-4o Realtime, ElevenLabs)
- 💰 Серверное железо (A100/H100 с большим количеством VRAM)
- ⚡ Квантованные модели на специализированном железе

Локальные модели на потребительском железе не могут достичь "ChatGPT-подобной" скорости без существенных компромиссов в качестве.

---

## 🎨 Основные возможности

- 🎤 **Непрерывное прослушивание** Discord голосового канала
- 🗣️ **Whisper STT** - распознавание русской речи (поддержка CPU и GPU)
- 🧠 **Qwen2.5-3B LLM** - генерация ответов на русском языке с персонажем
- 🔊 **Silero TTS** - синтез естественной русской речи
- 🌐 **Веб-инструменты** без API ключей (DuckDuckGo, Wikipedia, погода)
- 🎯 **Wake word detection** - активация по ключевым словам
- ⚡ **GPU ускорение** для всех компонентов
- 🛠️ **Модульная архитектура** - легко заменить любой компонент

---

## 🏗️ Архитектура

```
Discord Voice Channel
       ↓
   AudioSink: Непрерывная запись (5 сек чанки)
       ↓
   Whisper STT: Распознавание речи (0.3-1.5с)
       ↓
   Активационное слово? (эй, привет, чивава...)
       ↓
   Qwen LLM: Генерация ответа (2-4с)
       ↓
   Silero TTS: Синтез речи (1-2с)
       ↓
   Discord Voice: Воспроизведение
```

### Основные компоненты:

1. **bot/voice_handler.py** - управление voice pipeline
2. **ai/stt.py** - Whisper интеграция (faster-whisper)
3. **ai/llm.py** - LLM интеграция (llama-cpp-python)
4. **ai/tts.py** - Silero TTS интеграция
5. **ai/tools.py** - веб-инструменты (search, weather, wikipedia)

---

## 📊 Производительность (реальные данные)

Тесты на **RTX 4050 Laptop (6GB VRAM):**

| Конфигурация | STT | LLM | TTS | Итого |
|--------------|-----|-----|-----|-------|
| **Все на CPU** | 2.0с | 5.0с | 5.0с | ~12с |
| **STT tiny GPU** | 0.3с | 2.5с | 1.0с | ~3.8с |
| **Все на GPU (оптимально)** | 0.3с | 2.0с | 1.0с | **~3.3с** ✅ |

**Настройки для 3.3с:**
```env
WHISPER_MODEL=tiny
MAX_TOKENS=20
TTS_SAMPLE_RATE=24000
TTS_RATE=1.4
```

---

## 🚀 Быстрый старт

### Требования

- **Python**: 3.10 или 3.11
- **GPU**: NVIDIA с 6GB+ VRAM (для оптимальной работы)
- **CUDA**: 11.8 или выше
- **RAM**: 8GB+ (рекомендуется 16GB)
- **ОС**: Windows 10/11 или Linux

### Установка

```bash
# 1. Клонировать репозиторий
git clone https://github.com/yourusername/chiwawavoice.git
cd chiwawavoice

# 2. Создать виртуальное окружение
python -m venv venv
.\venv\Scripts\Activate.ps1  # Windows
# source venv/bin/activate    # Linux

# 3. Установить зависимости
pip install -r requirements.txt

# 4. Настроить .env
copy .env.example .env
# Отредактируйте .env и добавьте свой DISCORD_TOKEN

# 5. Скачать LLM модель (1.8GB)
python setup.py --download-models

# 6. Запустить
python main.py
```

### Discord команды

```
$join        - Подключиться к вашему голосовому каналу
$leave       - Отключиться от канала
$status      - Показать статус бота (GPU, модели)
$test_tts    - Проверить синтез речи
$help        - Справка по командам
```

### Голосовое управление

Скажите **"эй"** (или другие keywords из `.env`) + ваш вопрос:
```
"Эй, как дела?"
"Эй, какая погода в Москве?"
"Привет, расскажи анекдот"
```

---

## 🔧 Конфигурация

Все настройки в файле `.env`:

```ini
# Модели
WHISPER_MODEL=tiny              # tiny/small/medium (tiny = быстро)
LLM_MODEL_PATH=models/qwen2.5-3b-instruct-q4_k_m.gguf
TTS_SPEAKER=baya                # baya/aidar/eugene

# Производительность
GPU_LAYERS=999                  # Количество LLM слоёв на GPU
MAX_TOKENS=20                   # Максимальная длина ответа (меньше = быстрее)
TTS_SAMPLE_RATE=24000           # 24kHz = быстрый синтез

# Активация
ACTIVATION_WORD=эй,ей,привет,слушай   # Ключевые слова (через запятую)
ACTIVATION_MODE=command         # command/dialog
```

---

## 📚 Технологический стек

- **Discord**: [py-cord](https://github.com/Pycord-Development/pycord) (форк discord.py с voice recording)
- **STT**: [faster-whisper](https://github.com/guillaumekln/faster-whisper) (CTranslate2 оптимизация)
- **LLM**: [llama-cpp-python](https://github.com/abetlen/llama-cpp-python) (GGUF модели с CUDA)
- **TTS**: [Silero TTS](https://github.com/snakers4/silero-models) (PyTorch, русский язык)
- **Models**:
  - Whisper tiny/small (OpenAI)
  - Qwen2.5-3B-Instruct (Alibaba Cloud, квантизация Q4_K_M)
  - Silero v4 (Russian TTS)

---

## 🤝 Как улучшить проект (для форков)

### 🔥 Рекомендуемые улучшения:

1. **Переход на облачные API:**
   ```python
   # Заменить ai/stt.py на OpenAI Whisper API
   # Заменить ai/llm.py на GPT-4 API
   # Заменить ai/tts.py на ElevenLabs API
   ```
   **Результат:** Время ответа <1 секунды

2. **Streaming TTS:**
   - Начинать воспроизведение до завершения генерации
   - Использовать потоковые TTS API (ElevenLabs, Azure)

3. **Улучшение качества:**
   - Whisper large модель для лучшего распознавания
   - Qwen 7B/14B для умных ответов
   - Множественные голоса TTS

4. **Расширение функционала:**
   - Мультиязычность (English, Spanish и т.д.)
   - Распознавание эмоций
   - Голосовые команды (управление музыкой, модерация)
   - Интеграция с RAG (векторные БД)

5. **Оптимизация:**
   - Параллельная обработка (STT и LLM одновременно)
   - Кэширование частых ответов
   - WebSocket для realtime streaming

### 🛠️ Готовые точки интеграции:

```python
# ai/stt.py - замените на любой STT сервис
class WhisperSTT:
    def transcribe(self, audio_data: np.ndarray) -> str:
        # Ваша реализация

# ai/llm.py - замените на любую LLM
class ChiwawaLLM:
    def generate(self, user_message: str) -> str:
        # Ваша реализация

# ai/tts.py - замените на любой TTS
class SileroTTS:
    def synthesize(self, text: str) -> np.ndarray:
        # Ваша реализация
```

---

## 🎓 Использование в обучении

Этот проект подходит для:
- 📚 Учебных курсов по AI/ML
- 🎯 Дипломных/курсовых работ
- 💻 Практики работы с voice AI
- 🔬 Исследований в области NLP

**Требования при использовании:**
- ✅ Указать оригинальный репозиторий в ссылках
- ✅ Упомянуть автора идеи (ebluffy)
- ✅ Сохранить лицензию MIT

---

## 📜 Лицензия и кредиты

### Лицензия: MIT

Свободное использование, модификация и распространение кода.

### Авторство:

**Идея и концепция:** ebluffy  
**Разработка:** С помощью ChatGPT (GPT-4o), 2025  
**Архитектура:** Модульный voice pipeline для Discord ботов

### При создании форков / улучшений:

1. ⭐ Поставьте звезду оригинальному репозиторию
2. 🔀 Сделайте Fork (не клонируйте напрямую)
3. 📝 Укажите в README:
   ```markdown
   Based on [ChiwawaVoice](https://github.com/yourusername/chiwawavoice) by ebluffy
   ```
4. 🎉 Поделитесь вашими улучшениями через Pull Request!

---

## 🌟 Примеры использования проекта

Если вы создали улучшенную версию или интересный форк:

1. Откройте Issue с тегом `showcase`
2. Опишите ваши улучшения
3. Приложите ссылку на репозиторий
4. Ваш проект будет добавлен в список ниже! 👇

### Известные форки:

- *Пока пусто - станьте первым!*

---

## ❓ FAQ

<details>
<summary><b>Почему проект архивный?</b></summary>

Локальные модели на потребительском железе не могут достичь скорости облачных сервисов (<1с) без критических компромиссов в качестве. Проект создан как proof-of-concept и учебный материал.
</details>

<details>
<summary><b>Можно ли использовать коммерчески?</b></summary>

Да, лицензия MIT позволяет коммерческое использование. Но учтите лицензии используемых моделей (Whisper, Qwen, Silero).
</details>

<details>
<summary><b>Как сделать бота быстрым?</b></summary>

Используйте облачные API вместо локальных моделей:
- OpenAI Whisper API (STT)
- GPT-4o Realtime API (LLM + TTS в одном)
- ElevenLabs (премиум TTS)

Или арендуйте сервер с A100/H100 GPU.
</details>

<details>
<summary><b>Поддерживаются ли другие языки?</b></summary>

Whisper поддерживает 90+ языков. LLM Qwen оптимизирована для русского и английского. Silero TTS - только русский. Для других языков замените TTS модель.
</details>

<details>
<summary><b>Можно ли запустить без GPU?</b></summary>

Да, но будет очень медленно (15-30 секунд на ответ). Установите в .env:
```env
GPU_LAYERS=0
WHISPER_MODEL=tiny
```
</details>

---

## 🙏 Благодарности

- **OpenAI** - Whisper модель
- **Alibaba Cloud** - Qwen2.5 LLM
- **Silero Team** - Silero TTS
- **py-cord team** - Discord library с voice recording
- **Сообщество Discord** - за тестирование и фидбек
- **ChatGPT (OpenAI)** - за помощь в разработке

---

## 📞 Контакты

- **Issues**: [GitHub Issues](https://github.com/yourusername/chiwawavoice/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/chiwawavoice/discussions)

> 💡 **Помните:** Этот проект - отправная точка. Используйте его как основу для создания чего-то лучшего!

---

<div align="center">

**Сделано с ❤️ для open-source AI сообщества**

[⬆ Наверх](#-chiwawavoice---discord-voice-ai-bot-archived)

</div>
