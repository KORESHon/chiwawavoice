"""Проверка команд бота"""
import asyncio
from bot import create_bot

async def test_commands():
    bot = create_bot()
    
    # Добавляем Cog (в py-cord синхронный метод)
    from bot.discord_bot import VoiceCommands
    bot.add_cog(VoiceCommands(bot))
    
    print("Зарегистрированные команды:")
    for cmd in bot.commands:
        print(f"  - {cmd.name} (aliases: {cmd.aliases})")
    
    print(f"\nПрефикс: $")
    print(f"Поддержка упоминания: Да")

asyncio.run(test_commands())
