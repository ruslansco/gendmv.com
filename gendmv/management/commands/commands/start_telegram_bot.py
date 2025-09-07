# management/commands/start_telegram_bot.py
from django.core.management.base import BaseCommand
from gendmv.utils import TelegramBot

class Command(BaseCommand):
    help = "Starts the Telegram bot"

    def handle(self, *args, **options):
        bot = TelegramBot()
        bot.start_bot()
