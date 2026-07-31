import datetime
import requests
from config.settings import settings
from logs.logger import logger
from memory.db_manager import db

class RoutinePredictor:
    @staticmethod
    def get_greeting():
        """Generates a dynamic Gujarati greeting based on time, news, and user app usage."""
        hour = datetime.datetime.now().hour
        
        if hour < 12:
            greeting = "સુપ્રભાત! મારી સિસ્ટમ બરાબર ચાલુ થઈ ગઈ છે."
        elif hour < 17:
            greeting = "ગુડ આફ્ટરનૂન! હું તમારી મદદ માટે તૈયાર છું."
        else:
            greeting = "ગુડ ઈવનિંગ! સિસ્ટમ ઓનલાઈન છે."
            
        news_text = RoutinePredictor._get_quick_news()
        app_suggestion = RoutinePredictor._get_app_suggestion()
        
        final_message = greeting
        if news_text:
            final_message += " " + news_text
        if app_suggestion:
            final_message += " " + app_suggestion
            
        return final_message
        
    @staticmethod
    def _get_quick_news():
        if not settings.NEWS_API_KEY:
            return ""
            
        try:
            url = f"https://newsapi.org/v2/top-headlines?language=en&apiKey={settings.NEWS_API_KEY.strip()}"
            headers = {'User-Agent': 'Mozilla/5.0'}
            response = requests.get(url, headers=headers, timeout=5).json()
            
            if response.get("status") == "ok":
                articles = response.get("articles", [])[:1] # Just get 1 top news for quick routine
                if articles:
                    title = articles[0].get("title", "").split("-")[0].strip()
                    english_text = f"Today's top news: {title}."
                    
                    try:
                        from deep_translator import GoogleTranslator
                        translated_text = GoogleTranslator(source='en', target='gu').translate(english_text)
                        return translated_text
                    except:
                        pass
        except Exception as e:
            logger.error(f"Routine News Error: {e}")
            
        return ""
        
    @staticmethod
    def _get_app_suggestion():
        try:
            top_apps = db.get_top_apps(limit=1)
            if top_apps and top_apps[0]["count"] > 2:
                app_name = top_apps[0]["app_name"]
                return f"તમે રોજ {app_name} નો ઉપયોગ કરો છો. શું હું તેને અત્યારે ઓપન કરી દઉં?"
        except Exception as e:
            logger.error(f"Routine DB Error: {e}")
        return ""
