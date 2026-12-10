import logging
from datetime import timedelta
from functools import wraps

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import connection
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .models import Account, Note

# Logger for security events. It only produces output once FIX 5 (LOGGING in
# notesite/settings.py and the security_log.* calls below) is applied.
security_log = logging.getLogger("notes.security")

MAX_FAILED_LOGINS = 5
LOCKOUT_MINUTES = 15


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def current_account(request):
    account_id = request.session.get("account_id")
    if account_id is None:
        return None
    return Account.objects.filter(id=account_id).first()


def login_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        account = current_account(request)
        if account is None:
            return redirect("login")
        request.account = account
        return view(request, *args, **kwargs)
    return wrapper


def create_account(username, password, is_admin=False):
    # --- FLAW 2 (vulnerable): password stored in plaintext ---
    return Account.objects.create(username=username, password=password, is_admin=is_admin)
    # --- end FLAW 2 ---

    # --- FIX 2 (uncomment): store a salted PBKDF2 hash instead ---
    # return Account.objects.create(username=username, password=make_password(password), is_admin=is_admin)
    # --- end FIX 2 ---


def check_account_password(account, password):
    # --- FLAW 2 (vulnerable): plaintext comparison ---
    return account.password == password
    # --- end FLAW 2 ---

    # --- FIX 2 (uncomment): verify against the stored hash ---
    # return check_password(password, account.password)
    # --- end FIX 2 ---


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------

def register_view(request):
    error = None
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        if not username or not password:
            error = "Username and password are required."
        elif Account.objects.filter(username=username).exists():
            error = "That username is already taken."
        else:
            # --- FLAW 4 (vulnerable): any password is accepted, even "1" ---
            pass
            # --- end FLAW 4 ---

            # --- FIX 4 (uncomment): enforce Django's password validators ---
            # try:
            #     validate_password(password)
            # except ValidationError as e:
            #     error = " ".join(e.messages)
            # --- end FIX 4 ---
        if error is None:
            account = create_account(username, password)
            # --- FIX 5 (uncomment) ---
            # security_log.info("register user=%s ip=%s", username, request.META.get("REMOTE_ADDR"))
            # --- end FIX 5 ---
            request.session["account_id"] = account.id
            return redirect("index")
    return render(request, "notes/register.html", {"error": error})


def login_view(request):
    error = None
    if request.method == "POST":
        username = request.POST.get("username", "")
        password = request.POST.get("password", "")
        ip = request.META.get("REMOTE_ADDR")
        account = Account.objects.filter(username=username).first()

        # --- FLAW 4 (vulnerable): unlimited guesses, no lockout ---
        # (nothing here: an attacker can try passwords forever)
        # --- end FLAW 4 ---

        # --- FIX 4 (uncomment): refuse logins while the account is locked ---
        # if account and account.locked_until and account.locked_until > timezone.now():
        #     # --- FIX 5 (uncomment) ---
        #     # security_log.warning("login blocked (locked) user=%s ip=%s", username, ip)
        #     # --- end FIX 5 ---
        #     return render(request, "notes/login.html",
        #                   {"error": "Too many failed attempts. Account locked for %d minutes." % LOCKOUT_MINUTES})
        # --- end FIX 4 ---

        if account and check_account_password(account, password):
            # --- FIX 4 (uncomment): reset the failure counter ---
            # account.failed_logins = 0
            # account.locked_until = None
            # account.save()
            # --- end FIX 4 ---
            # --- FIX 5 (uncomment) ---
            # security_log.info("login success user=%s ip=%s", username, ip)
            # --- end FIX 5 ---
            request.session.cycle_key()
            request.session["account_id"] = account.id
            return redirect("index")

        # --- FIX 4 (uncomment): count failures and lock the account ---
        # if account:
        #     account.failed_logins += 1
        #     if account.failed_logins >= MAX_FAILED_LOGINS:
        #         account.locked_until = timezone.now() + timedelta(minutes=LOCKOUT_MINUTES)
        #         # --- FIX 5 (uncomment) ---
        #         # security_log.warning("account locked user=%s ip=%s", username, ip)
        #         # --- end FIX 5 ---
        #     account.save()
        # --- end FIX 4 ---

        # --- FLAW 5 (vulnerable): the failed attempt is silently dropped ---
        # --- end FLAW 5 ---

        # --- FIX 5 (uncomment): record every failed login ---
        # security_log.warning("login failed user=%s ip=%s", username, ip)
        # --- end FIX 5 ---
        error = "Invalid username or password."
    return render(request, "notes/login.html", {"error": error})


def logout_view(request):
    request.session.flush()
    return redirect("login")


# ---------------------------------------------------------------------------
# Notes
# ---------------------------------------------------------------------------

@login_required
def index(request):
    notes = Note.objects.filter(owner=request.account)
    return render(request, "notes/index.html", {"notes": notes, "account": request.account})


@login_required
def create_note(request):
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        body = request.POST.get("body", "").strip()
        if title:
            Note.objects.create(owner=request.account, title=title, body=body)
            return redirect("index")
    return render(request, "notes/create.html", {"account": request.account})


@login_required
def note_detail(request, note_id):
    # --- FLAW 1 (vulnerable): no ownership check, any logged-in user can read any note ---
    note = get_object_or_404(Note, id=note_id)
    # --- end FLAW 1 ---

    # --- FIX 1 (uncomment): only the owner may read the note ---
    # note = get_object_or_404(Note, id=note_id)
    # if note.owner_id != request.account.id:
    #     # --- FIX 5 (uncomment) ---
    #     # security_log.warning("access denied note=%s user=%s", note_id, request.account.username)
    #     # --- end FIX 5 ---
    #     return HttpResponseForbidden("403 Forbidden: this note belongs to another user.")
    # --- end FIX 1 ---
    return render(request, "notes/detail.html", {"note": note, "account": request.account})


@login_required
def search(request):
    q = request.GET.get("q", "")
    results = []
    if q:
        # --- FLAW 3 (vulnerable): user input concatenated into raw SQL ---
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT id, title, body FROM notes_note WHERE owner_id = "
                + str(request.account.id) + " AND title LIKE '%" + q + "%'"
            )
            results = [{"id": r[0], "title": r[1], "body": r[2]} for r in cursor.fetchall()]
        # --- end FLAW 3 ---

        # --- FIX 3 (uncomment): use the ORM (parameterised SQL under the hood) ---
        # results = Note.objects.filter(owner=request.account, title__icontains=q).values("id", "title", "body")
        # --- end FIX 3 ---
    return render(request, "notes/search.html", {"q": q, "results": results, "account": request.account})


# ---------------------------------------------------------------------------
# Admin: security event log
# ---------------------------------------------------------------------------

@login_required
def security_log_view(request):
    if not request.account.is_admin:
        return HttpResponseForbidden("403 Forbidden: administrators only.")
    lines = []
    try:
        with open(settings.SECURITY_LOG_FILE, encoding="utf-8") as fh:
            lines = fh.read().splitlines()[-100:]
    except FileNotFoundError:
        pass
    return render(request, "notes/security_log.html", {"lines": lines, "account": request.account})
