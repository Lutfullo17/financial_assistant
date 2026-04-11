from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404

from .models import DayPlan, Task
from .serializers import DayPlanSerializer, TaskSerializer



class TodayPlanView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        today = timezone.now().date()
        plan, created = DayPlan.objects.get_or_create(
            user=request.user,
            date=today
        )
        serializer = DayPlanSerializer(plan)
        return Response({
            'created': created,
            'plan': serializer.data
        })


class PlanByDateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        date_str = request.query_params.get('date')
        if not date_str:
            return Response(
                {'error': 'date parametri kerak'},
                status=status.HTTP_400_BAD_REQUEST
            )

        plan, created = DayPlan.objects.get_or_create(
            user=request.user,
            date=date_str
        )
        serializer = DayPlanSerializer(plan)
        return Response({
            'created': created,
            'plan': serializer.data
        })



class TaskListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        date_str = request.data.get('date', str(timezone.now().date()))
        plan, _ = DayPlan.objects.get_or_create(
            user=request.user,
            date=date_str
        )

        data = request.data.copy()
        data['day_plan'] = plan.id

        serializer = TaskSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TaskDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_task(self, task_id, user):
        return get_object_or_404(Task, id=task_id, day_plan__user=user)

    def patch(self, request, task_id):
        task = self.get_task(task_id, request.user)
        serializer = TaskSerializer(task, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, task_id):
        task = self.get_task(task_id, request.user)
        task.delete()
        return Response(
            {'message': "Vazifa o'chirildi"},
            status=status.HTTP_200_OK
        )