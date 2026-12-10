from django.core.management.base import BaseCommand

from notes.models import Account, Note
from notes.views import create_account


class Command(BaseCommand):
    help = "Create demo accounts (alice, bob, admin) and a few notes."

    def handle(self, *args, **options):
        if Account.objects.exists():
            self.stdout.write("Database already has accounts, nothing to do.")
            return
        alice = create_account("alice", "alice-pass-2026")
        bob = create_account("bob", "bob-pass-2026")
        create_account("admin", "admin-pass-2026", is_admin=True)
        Note.objects.create(owner=alice, title="Shopping list", body="Milk, bread, coffee.")
        Note.objects.create(owner=alice, title="Diary: secret plans", body="Alice's private diary entry. Only Alice should ever see this.")
        Note.objects.create(owner=bob, title="Bob's todo", body="Finish the cyber security course project.")
        self.stdout.write(self.style.SUCCESS("Seeded accounts alice, bob, admin and 3 notes."))
