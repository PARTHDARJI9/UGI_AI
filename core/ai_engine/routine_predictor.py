import datetime
from logs.logger import logger
from memory.db_manager import db

class RoutinePredictor:
    """Friendly personalized startup greeting generator."""

    def predict_and_greet(self) -> str:
        """Plays the friendly time-aware 'Welcome Boss! Bolo boss, aaje su karvu che?' startup greeting."""
        hour = datetime.datetime.now().hour
        if 5 <= hour < 12:
            time_prefix = "શુભ સવાર!"
        elif 12 <= hour < 17:
            time_prefix = "શુભ બપોર!"
        elif 17 <= hour < 21:
            time_prefix = "શુભ સાંજ!"
        else:
            time_prefix = ""
            
        if time_prefix:
            return f"{time_prefix} Welcome Boss! બોલો બોસ, આજે શું કરવું છે? હું તમારી મદદ કરવા માટે એકદમ તૈયાર છું."
        return "Welcome Boss! બોલો બોસ, આજે શું કરવું છે? હું તમારી મદદ કરવા માટે એકદમ તૈયાર છું."

    @staticmethod
    def get_greeting() -> str:
        return "Welcome Boss! બોલો બોસ, આજે શું કરવું છે? હું તમારી મદદ કરવા માટે એકદમ તૈયાર છું."
