from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404

from .models import Reminder
from .serializers import ReminderSerializer


class ReminderListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        reminders = Reminder.objects.filter(user=request.user)
        serializer = ReminderSerializer(reminders, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = ReminderSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(user=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ReminderDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_reminder(self, reminder_id, user):
        return get_object_or_404(Reminder, id=reminder_id, user=user)

    def patch(self, request, reminder_id):
        reminder = self.get_reminder(reminder_id, request.user)
        serializer = ReminderSerializer(reminder, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, reminder_id):
        reminder = self.get_reminder(reminder_id, request.user)
        reminder.delete()
        return Response(
            {'message': "Reminder o'chirildi"},
            status=status.HTTP_200_OK
        )