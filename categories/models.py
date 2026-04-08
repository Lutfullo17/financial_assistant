from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models.signals import post_save
from django.dispatch import receiver
from datetime import timedelta



class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    points = models.IntegerField(default=0)
    streak_days = models.IntegerField(default=0)
    last_active_date = models.DateField(null=True, blank=True)
    weekly_budget = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    notify_before_min = models.IntegerField(default=10)

    def add_points(self, amount):
        self.points += amount
        self.save(update_fields=['points'])

    def update_streak(self):
        today = timezone.localdate()
        if self.last_active_date == today:
            return
        if self.last_active_date == today - timedelta(days=1):
            self.streak_days += 1
        else:
            self.streak_days = 1
        self.last_active_date = today
        self.save(update_fields=['streak_days', 'last_active_date'])

    def __str__(self):
        return f"{self.user.username} — {self.points} pts"


@receiver(post_save, sender=User)
def create_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)




class DayPlan(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='day_plans')
    date = models.DateField()
    notes = models.TextField(blank=True)
    daily_budget = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_notified_budget = models.BooleanField(default=False)
    mood_score = models.IntegerField(null=True, blank=True)   # 1-5
    reflection = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'date')
        ordering = ['-date']

    @property
    def total_spent(self):
        result = self.transactions.aggregate(total=models.Sum('amount'))
        return result['total'] or 0

    @property
    def budget_remaining(self):
        return self.daily_budget - self.total_spent

    @property
    def is_over_budget(self):
        return self.daily_budget > 0 and self.total_spent > self.daily_budget

    @property
    def task_completion_rate(self):
        total = self.tasks.count()
        if total == 0:
            return 0
        done = self.tasks.filter(status='done').count()
        return round(done / total * 100, 1)

    def __str__(self):
        return f"{self.user.username} — {self.date}"


class Task(models.Model):
    PRIORITY_CHOICES = [
        ('high','Muhim'),
        ('mid', "O'rtacha"),
        ('low', 'Past'),
    ]
    STATUS_CHOICES = [
        ('pending','Bajarilmagan'),
        ('done', 'Bajarilgan'),
        ('skipped', "O'tkazib yuborilgan"),
    ]
    POINTS_MAP = {'high': 30, 'mid': 15, 'low': 5}

    day_plan = models.ForeignKey(DayPlan, on_delete=models.CASCADE, related_name='tasks')
    parent_task = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='subtasks')
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='mid')
    scheduled_time = models.TimeField(null=True, blank=True)
    estimated_min = models.IntegerField(null=True, blank=True)
    is_notified = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['scheduled_time', '-priority']

    @property
    def subtask_progress(self):
        subs = self.subtasks.all()
        total = subs.count()
        if total == 0:
            return None
        done = subs.filter(status='done').count()
        return {'done': done, 'total': total, 'percent': round(done / total * 100)}

    def mark_done(self, user):
        self.status = 'done'
        self.completed_at = timezone.now()
        self.save(update_fields=['status', 'completed_at'])
        profile = user.profile
        earned = self.POINTS_MAP.get(self.priority, 5)
        profile.add_points(earned)
        profile.update_streak()
        return earned

    def __str__(self):
        return f"[{self.priority}] {self.title} ({self.status})"



class Transaction(models.Model):
    CATEGORY_CHOICES = [
        ('food', 'Oziq-ovqat'),
        ('transport', 'Transport'),
        ('study',  "O'qish"),
        ('health', 'Salomatlik'),
        ('entertainment', "Ko'ngil ochar"),
        ('other', 'Boshqa'),
    ]

    day_plan = models.ForeignKey(DayPlan, on_delete=models.CASCADE, related_name='transactions')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default='other')
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.category}: {self.amount} ({self.day_plan.date})"


@receiver(post_save, sender=Transaction)
def budget_watchdog(sender, instance, created, **kwargs):
    if not created:
        return
    plan = instance.day_plan
    if plan.daily_budget <= 0 or plan.is_notified_budget:
        return
    if plan.is_over_budget:
        plan.is_notified_budget = True
        plan.save(update_fields=['is_notified_budget'])
