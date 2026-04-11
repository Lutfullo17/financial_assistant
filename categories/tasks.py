from celery import shared_task
from django.utils import timezone
from datetime import timedelta


@shared_task
def send_task_reminders():

    from .models import Task

    now = timezone.localtime()
    target_time = (now + timedelta(minutes=10)).time()

    from datetime import datetime, time as dtime
    target_dt = datetime.combine(now.date(), target_time)
    low = (target_dt - timedelta(seconds=30)).time()
    high = (target_dt + timedelta(seconds=30)).time()

    tasks = Task.objects.filter(
        status="pending",
        is_notified=False,
        scheduled_time__range=(low, high),
        day_plan__date=now.date(),
    ).select_related("day_plan__user__profile")

    sent = 0
    for task in tasks:
        user = task.day_plan.user
        message = (
            f" {task.title} — 10 daqiqadan keyin boshlanadi!\n"
            f"Priority: {task.get_priority_display()} | "
            f"{task.estimated_min or '?'} daqiqa"
        )
        _send_notification(user, message)
        task.is_notified = True
        task.save(update_fields=["is_notified"])
        sent += 1

    return f"Sent {sent} reminders"


@shared_task
def daily_streak_check():
    from .models import DayPlan
    from django.contrib.auth.models import User

    today = timezone.localdate()

    for user in User.objects.filter(is_active=True).select_related("profile"):
        profile = user.profile
        try:
            plan = DayPlan.objects.get(user=user, date=today)
            rate = plan.task_completion_rate
            if rate == 100:
                msg = f" {user.username}, barcha tasklarni bajardingiz  {profile.streak_days} kun"
            elif rate >= 70:
                msg = f" {user.username}, yaxshi kun! {rate}% vazifalar bajarildi."
            else:
                msg = f" {user.username}, ertaga yanada yaxshiroq bo'lasiz!"
        except DayPlan.DoesNotExist:
            msg = f" {user.username}, ertaga yangi plan tuzing!"

        _send_notification(user, msg)

    return "Daily streak check done"


@shared_task
def check_budget_weekly():
    from .models import DayPlan
    from django.contrib.auth.models import User
    from django.db.models import Sum

    today = timezone.localdate()
    week_start = today - timedelta(days=7)

    for user in User.objects.filter(is_active=True).select_related("profile"):
        plans = DayPlan.objects.filter(user=user, date__range=[week_start, today])
        total = plans.aggregate(s=Sum("transactions__amount"))["s"] or 0
        weekly_budget = user.profile.weekly_budget

        if weekly_budget > 0:
            pct = round(total / weekly_budget * 100)
            msg = f"📊 Haftalik hisobot: {total:.0f}/{weekly_budget:.0f} so'm ({pct}%)"
            _send_notification(user, msg)


def _send_notification(user, message: str):

    profile = getattr(user, "profile", None)
    if profile and profile.telegram_chat_id:
        _send_telegram(profile.telegram_chat_id, message)
    else:
        print(f"[NOTIFY → {user.username}] {message}")


def _send_telegram(chat_id: str, message: str):

    import requests
    from django.conf import settings

    token = getattr(settings, "TELEGRAM_BOT_TOKEN", None)
    if not token:
        print(f"[TELEGRAM] Token yo'q. Message: {message}")
        return

    requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": message, "parse_mode": "HTML"},
        timeout=5,
    )
