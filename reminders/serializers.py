from rest_framework import serializers
from .models import Reminder


class ReminderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reminder
        fields = [
            'id', 'user', 'title', 'description',
            'remind_time', 'is_done', 'created_at'
        ]
        read_only_fields = ['id', 'user', 'created_at']

    def validate_title(self, value):
        if not value.strip():
            raise serializers.ValidationError("title bo'sh bo'lmasin")
        return value