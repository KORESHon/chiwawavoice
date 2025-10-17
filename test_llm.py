"""Тест загрузки LLM модели"""
import sys
from llama_cpp import Llama

model_path = "models/qwen2.5-3b-instruct-q4_k_m.gguf"

print(f"Попытка загрузки: {model_path}")
print(f"Размер файла: {sys.getsizeof(model_path)} bytes")

try:
    print("\n1. Загрузка с 0 GPU layers, n_ctx=512...")
    model = Llama(
        model_path=model_path,
        n_gpu_layers=0,
        n_ctx=512,
        n_threads=4,
        verbose=True
    )
    print("✅ Модель загружена!")
    
    # Пробуем сгенерировать
    print("\n2. Генерация текста...")
    output = model("Q: Hello! A:", max_tokens=32, stop=["Q:", "\n"], echo=True)
    print(f"Ответ: {output['choices'][0]['text']}")
    
    print("\n✅ Тест успешно завершён!")
    
except Exception as e:
    print(f"\n❌ ОШИБКА: {e}")
    import traceback
    traceback.print_exc()
