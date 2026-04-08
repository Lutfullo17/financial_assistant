from rest_framework import serializers
from .models import DayPlan, Task, Transaction, UserProfile
from django.utils import timezone


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = ["id", "amount", "category", "note", "created_at"]
        read_only_fields = ["id", "created_at"]

    def create(self, validated_data):
        plan = self.context["day_plan"]
        return Transaction.objects.create(day_plan=plan, **validated_data)


class SubTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ["id", "title", "status", "priority", "scheduled_time", "is_notified", "estimated_min"]


class TaskSerializer(serializers.ModelSerializer):
    subtasks = SubTaskSerializer(many=True, read_only=True)
    subtask_progress = serializers.SerializerMethodField()
    points_on_done = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            "id", "title", "description", "status", "priority",
            "scheduled_time", "estimated_min", "is_notified",
            "parent_task", "subtasks", "subtask_progress",
            "points_on_done", "completed_at", "created_at",
        ]
        read_only_fields = ["id", "is_notified", "completed_at", "created_at"]

    def get_subtask_progress(self, obj):
        return obj.subtask_progress

    def get_points_on_done(self, obj):
        return Task.POINTS_MAP.get(obj.priority, 5)


class TaskCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ["title", "description", "priority", "scheduled_time", "estimated_min", "parent_task"]


class TaskPatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ["status", "title", "description", "priority", "scheduled_time"]


class DayPlanSerializer(serializers.ModelSerializer):
    tasks = TaskSerializer(many=True, read_only=True)
    transactions = TransactionSerializer(many=True, read_only=True)
    total_spent = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    budget_remaining = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    is_over_budget = serializers.BooleanField(read_only=True)
    task_completion_rate = serializers.FloatField(read_only=True)

    class Meta:
        model = DayPlan
        fields = [
            "id", "date", "notes", "daily_budget", "is_notified_budget",
            "mood_score", "reflection", "tasks", "transactions",
            "total_spent", "budget_remaining", "is_over_budget",
            "task_completion_rate", "created_at",
        ]
        read_only_fields = ["id", "is_notified_budget", "created_at"]


class WeeklyStatsSerializer(serializers.Serializer):
    period_start = serializers.DateField()
    period_end = serializers.DateField()
    total_tasks = serializers.IntegerField()
    completed_tasks = serializers.IntegerField()
    completion_rate = serializers.FloatField()
    total_spent = serializers.DecimalField(max_digits=10, decimal_places=2)
    budget_breached_days = serializers.IntegerField()
    estimated_study_hours = serializers.FloatField()
    streak_days = serializers.IntegerField()
    total_points = serializers.IntegerField()
    daily_breakdown = serializers.ListField()


class UserProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = UserProfile
        fields = ["username", "points", "streak_days", "weekly_budget", "notify_before_min", "telegram_chat_id"]
