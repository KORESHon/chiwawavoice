# ChiwawaVoice - Discord Voice AI Bot

Proof-of-concept voice bot for Discord using fully local AI models (Whisper + LLM + Silero TTS).

**Status:** ⚠️ Archived (educational/demo purposes only)

## Quick Overview

- 🎤 Voice recognition (Whisper)
- 🧠 AI responses (Qwen 3B LLM)  
- 🔊 Speech synthesis (Silero TTS)
- 💬 Wake word detection
- 🌐 Web tools (no API keys)
- ⚡ GPU accelerated

## Performance

~3-4 seconds response time (local RTX 4050)

**Limitation:** Local models can't match cloud API speeds (<1s)

## Tech Stack

- py-cord (Discord voice recording)
- faster-whisper (STT)
- llama-cpp-python (LLM with CUDA)
- Silero TTS (Russian speech synthesis)

## Why Archived?

Local consumer hardware can't achieve ChatGPT-like speeds without quality compromises. This is a learning resource and starting point for better implementations with cloud APIs.

## For Forks

Credit: ebluffy (original concept)  
Developed with: ChatGPT (GPT-4o)  
License: MIT

**Feel free to build something better!** 🚀

---

[Full Documentation](README_NEW.md) | [Issues](issues) | [Discussions](discussions)
