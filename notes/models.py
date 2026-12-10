from django.db import models


class Account(models.Model):
    """Custom user account used by the notes site (instead of django.contrib.auth)."""

    username = models.CharField(max_length=150, unique=True)
    # FLAW 2: this column holds the password exactly as the user typed it
    # (plaintext). See create_account() and check_account_password() in
    # notes/views.py for the vulnerable code and the commented-out fix.
    password = models.CharField(max_length=256)
    is_admin = models.BooleanField(default=False)
    # Used by FIX 4 (login throttling / lockout).
    failed_logins = models.IntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.username


class Note(models.Model):
    owner = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="notes")
    title = models.CharField(max_length=200)
    body = models.TextField()
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created"]

    def __str__(self):
        return self.title
