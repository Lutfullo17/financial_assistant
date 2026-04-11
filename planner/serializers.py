from rest_framework import serializers
from .models import DayPlan, Task


class TaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = [
            'id', 'day_plan', 'title', 'description',
            'start_time', 'end_time', 'status',
            'priority', 'is_important', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def validate_title(self, value):
        if not value.strip():
            raise serializers.ValidationError("title bo'sh bo'lmasin")
        return value

    def validate(self, data):
        start = data.get('start_time')
        end = data.get('end_time')
        if start and end and end <= start:
            raise serializers.ValidationError("end_time start_time dan katta bo'lishi kerak")
        return data


class DayPlanSerializer(serializers.ModelSerializer):
    tasks = TaskSerializer(many=True, read_only=True)

    class Meta:
        model = DayPlan
        fields = ['id', 'user', 'date', 'created_at', 'tasks']
        read_only_fields = ['id', 'user', 'created_at']