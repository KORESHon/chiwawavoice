"""
Веб-инструменты для LLM без API ключей
Поиск, погода, Wikipedia и другие функции
"""

import logging
import requests
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class WebTools:
    """Набор инструментов для поиска информации в интернете"""
    
    @staticmethod
    def search_web(query: str, max_results: int = 3) -> str:
        """
        Поиск в интернете через DuckDuckGo
        
        Args:
            query: Поисковый запрос
            max_results: Максимальное количество результатов
            
        Returns:
            Текст с результатами поиска
        """
        try:
            from duckduckgo_search import DDGS
            
            logger.info(f"🔍 Поиск в DuckDuckGo: '{query}'")
            
            results = DDGS().text(query, max_results=max_results, region='ru-ru')
            
            if results:
                # Берём первый результат
                first = results[0]
                response = f"{first['title']}: {first['body']}"
                logger.info(f"✅ Найдено: {first['title']}")
                return response
            else:
                return "Ничё не нашёл, братан."
                
        except Exception as e:
            logger.error(f"❌ Ошибка поиска: {e}")
            return f"Чёт сломалось с поиском: {str(e)}"
    
    @staticmethod
    def get_weather(city: str) -> Dict[str, Any]:
        """
        Получить погоду через wttr.in (бесплатно, без API)
        
        Args:
            city: Название города
            
        Returns:
            Словарь с данными о погоде
        """
        try:
            logger.info(f"🌤️ Запрос погоды для: {city}")
            
            url = f"https://wttr.in/{city}?format=j1&lang=ru"
            response = requests.get(url, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                current = data['current_condition'][0]
                
                weather_data = {
                    "temp": current['temp_C'],
                    "feels_like": current['FeelsLikeC'],
                    "description": current['lang_ru'][0]['value'] if current.get('lang_ru') else current['weatherDesc'][0]['value'],
                    "humidity": current['humidity'],
                    "wind_speed": current['windspeedKmph']
                }
                
                logger.info(f"✅ Погода получена: {weather_data['temp']}°C")
                return weather_data
            else:
                return {"error": "Город не найден"}
                
        except Exception as e:
            logger.error(f"❌ Ошибка получения погоды: {e}")
            return {"error": str(e)}
    
    @staticmethod
    def get_time() -> str:
        """
        Получить текущее время
        
        Returns:
            Текущее время в формате HH:MM:SS
        """
        current_time = datetime.now().strftime("%H:%M:%S")
        logger.info(f"🕐 Текущее время: {current_time}")
        return current_time
    
    @staticmethod
    def get_date() -> str:
        """
        Получить текущую дату
        
        Returns:
            Текущая дата в формате DD.MM.YYYY
        """
        current_date = datetime.now().strftime("%d.%m.%Y")
        logger.info(f"📅 Текущая дата: {current_date}")
        return current_date
    
    @staticmethod
    def wikipedia_search(query: str, sentences: int = 2) -> str:
        """
        Поиск в Wikipedia
        
        Args:
            query: Запрос для поиска
            sentences: Количество предложений в резюме
            
        Returns:
            Краткое описание из Wikipedia
        """
        try:
            import wikipedia
            
            logger.info(f"📚 Поиск в Wikipedia: '{query}'")
            
            wikipedia.set_lang("ru")
            summary = wikipedia.summary(query, sentences=sentences)
            
            logger.info(f"✅ Найдено в Wikipedia")
            return summary
            
        except wikipedia.exceptions.DisambiguationError as e:
            # Если несколько вариантов - берём первый
            logger.warning(f"Неоднозначный запрос, беру первый вариант")
            try:
                return wikipedia.summary(e.options[0], sentences=sentences)
            except:
                return "Чёт много вариантов, уточни запрос."
                
        except wikipedia.exceptions.PageError:
            logger.warning(f"Страница не найдена в Wikipedia")
            return "Чёт не нашёл в Википедии."
            
        except Exception as e:
            logger.error(f"❌ Ошибка Wikipedia: {e}")
            return f"Чёт с Википедией сломалось: {str(e)}"
    
    @staticmethod
    def get_exchange_rate(from_currency: str = "USD", to_currency: str = "RUB") -> Optional[float]:
        """
        Получить курс валют (без API)
        
        Args:
            from_currency: Исходная валюта
            to_currency: Целевая валюта
            
        Returns:
            Курс обмена или None
        """
        try:
            logger.info(f"💱 Запрос курса {from_currency} -> {to_currency}")
            
            url = f"https://cdn.jsdelivr.net/gh/fawazahmed0/currency-api@1/latest/currencies/{from_currency.lower()}/{to_currency.lower()}.json"
            response = requests.get(url, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                rate = data.get(to_currency.lower())
                logger.info(f"✅ Курс: {rate}")
                return rate
            else:
                return None
                
        except Exception as e:
            logger.error(f"❌ Ошибка получения курса: {e}")
            return None


# Словарь доступных инструментов для LLM
AVAILABLE_TOOLS = {
    "search_web": {
        "function": WebTools.search_web,
        "description": "Поиск информации в интернете через DuckDuckGo",
        "parameters": {
            "query": "string - поисковый запрос"
        }
    },
    "get_weather": {
        "function": WebTools.get_weather,
        "description": "Получить текущую погоду в городе",
        "parameters": {
            "city": "string - название города"
        }
    },
    "get_time": {
        "function": WebTools.get_time,
        "description": "Узнать текущее время",
        "parameters": {}
    },
    "get_date": {
        "function": WebTools.get_date,
        "description": "Узнать текущую дату",
        "parameters": {}
    },
    "wikipedia_search": {
        "function": WebTools.wikipedia_search,
        "description": "Поиск информации в Wikipedia",
        "parameters": {
            "query": "string - запрос для поиска"
        }
    },
    "get_exchange_rate": {
        "function": WebTools.get_exchange_rate,
        "description": "Получить курс обмена валют",
        "parameters": {
            "from_currency": "string - исходная валюта (USD, EUR и т.д.)",
            "to_currency": "string - целевая валюта (RUB, USD и т.д.)"
        }
    }
}
