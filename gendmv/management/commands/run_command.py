from django.core.management.base import BaseCommand, CommandError
from django.core.management import call_command

class Command(BaseCommand):
    help = 'Run specified management commands'

    def add_arguments(self, parser):
        parser.add_argument('commands', nargs='+', help='List of management commands to run')

    def handle(self, *args, **kwargs):
        commands = kwargs['commands']
        for command in commands:
            try:
                self.stdout.write(self.style.NOTICE(f'Executing command: {command}'))
                call_command(command)  # Calls the management command
                self.stdout.write(self.style.SUCCESS(f'Successfully executed: {command}'))
            except CommandError as e:
                self.stderr.write(self.style.ERROR(f'Error executing {command}: {str(e)}'))
            except Exception as e:
                self.stderr.write(self.style.ERROR(f'Unexpected error executing {command}: {str(e)}'))
