# 🎤 ChiwawaVoice - Elevator Pitch

## Что это?

**Полностью локальный голосовой AI бот для Discord** - слушает голосовой канал, распознаёт речь, генерирует ответы и синтезирует голос без облачных сервисов.

## В чём фишка?

- ✅ **100% локально** - никаких API ключей, никаких облачных сервисов
- ✅ **Полный pipeline** - Whisper STT → Qwen LLM → Silero TTS
- ✅ **GPU ускорение** - использует вашу видеокарту эффективно
- ✅ **Модульная архитектура** - легко заменить любой компонент
- ✅ **Открытый код** - MIT лицензия, форки приветствуются

## Почему архивный?

**Честно о производительности:**
- Локальные модели: ~3-4 секунды ответ (RTX 4050)
- Облачные API: <1 секунда ответ (OpenAI, ElevenLabs)

**Вывод:** Для продакшена нужны облачные API или серверное железо (A100/H100).

Этот проект показывает **как это работает** и служит **отправной точкой** для ваших улучшений.

## Для кого?

### 🎓 Студенты
- Изучение voice AI pipelines
- Курсовые/дипломные работы
- Практика с ML моделями

### 💻 Разработчики
- Референс архитектуры
- База для cloud-версии
- Интеграция в свои проекты

### 🔬 Исследователи
- Бенчмарки локальных моделей
- Эксперименты с оптимизацией
- Сравнение подходов

## Технологии

```
Discord → py-cord (voice recording)
    ↓
Whisper → Speech-to-Text (OpenAI)
    ↓
Qwen 2.5 → Language Model (Alibaba)
    ↓
Silero → Text-to-Speech (Russian)
    ↓
Discord → Voice output
```

## Быстрый старт

```bash
git clone https://github.com/yourusername/chiwawavoice
cd chiwawavoice
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Добавить DISCORD_TOKEN в .env
python main.py
```

**В Discord:** `$join` → Скажите "Эй, привет!" → Бот ответит голосом

## Реальные цифры

| Компонент | Время | GPU VRAM |
|-----------|-------|----------|
| Whisper (tiny) | 0.3с | 150MB |
| Qwen (3B Q4) | 2.0с | 3GB |
| Silero TTS | 1.0с | 100MB |
| **Итого** | **~3.3с** | **~3.3GB** |

Протестировано на RTX 4050 Laptop (6GB VRAM).

## Что можно улучшить?

### 🔥 Производительность
- Streaming TTS (начать говорить раньше)
- Параллельная обработка (STT + LLM одновременно)
- Кэширование частых ответов
- Переход на облачные API (OpenAI, ElevenLabs)

### ✨ Функционал
- Мультиязычность (English, Spanish...)
- Распознавание эмоций
- RAG интеграция (векторные БД)
- Голосовые команды (музыка, модерация)

### 🎨 Качество
- Whisper large для точности
- Qwen 7B/14B для умных ответов
- Больше голосов TTS

## Кредиты

**Автор идеи:** ebluffy  
**Разработано с помощью:** ChatGPT (GPT-4o)  
**Год:** 2025  
**Лицензия:** MIT

## Призыв к действию

1. ⭐ **Star** репозиторий
2. 🔀 **Fork** и улучшайте
3. 📢 **Share** с сообществом
4. 💬 **Discuss** в Issues/Discussions

**Создайте что-то лучше на основе этого!** 🚀

---

## One-liner для README badges

```markdown
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Status: Archived](https://img.shields.io/badge/status-archived-red.svg)]()
[![PRs: Forks Welcome](https://img.shields.io/badge/PRs-forks%20welcome-brightgreen.svg)](CONTRIBUTING.md)
[![Made with ❤️](https://img.shields.io/badge/Made%20with-%E2%9D%A4%EF%B8%8F-red.svg)]()
[![Built with ChatGPT](https://img.shields.io/badge/Built%20with-ChatGPT-00A67E.svg)](https://openai.com/chatgpt)
```

## Social Media Posts

### Twitter/X
```
🎤 ChiwawaVoice - полностью локальный voice AI бот для Discord

✅ Whisper STT + Qwen LLM + Silero TTS
✅ GPU ускорение
✅ Без облачных API
⚠️ Архивный (proof-of-concept)

~3-4с ответ на RTX 4050
MIT лицензия, форки welcome!

https://github.com/yourusername/chiwawavoice

#AI #Discord #OpenSource #ML #Python
```

### Reddit (/r/Discord, /r/discordapp)
```
Title: [Open Source] ChiwawaVoice - Local Voice AI Bot (Archived PoC)

I built a fully local Discord voice bot as a learning project:
- Whisper for speech recognition
- Qwen LLM for responses
- Silero TTS for speech synthesis
- ~3-4s response time on consumer GPU

Status: Archived (educational/reference)
Why? Local models can't match cloud speeds without compromises.

Perfect for:
- Learning voice AI pipelines
- Student projects
- Starting point for cloud-based bots

MIT licensed, forks welcome!
GitHub: [link]
```

---

**Удачи с публикацией!** 🎉
