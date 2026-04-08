from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.utils import timezone
from django.db import models as db_models
from datetime import timedelta

from .models import DayPlan, Task, Transaction, UserProfile



def _migrate_pending_tasks(yesterday_plan, today_plan):
    pending = yesterday_plan.tasks.filter(status='pending', parent_task__isnull=True)
    count = 0
    for task in pending:
        subtasks = list(task.subtasks.all())
        task.pk = None
        task.day_plan = today_plan
        task.is_notified = False
        task.save()
        count += 1
        for sub in subtasks:
            if sub.status == 'pending':
                sub.pk = None
                sub.day_plan = today_plan
                sub.parent_task = task
                sub.is_notified = False
                sub.save()
    return count



def login_view(request):

    if request.user.is_authenticated:
        return redirect('today')

    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('today')
        error = "Username yoki parol noto'g'ri"

    return render(request, 'categories/login.html', {'error': error})


def logout_view(request):
    logout(request)
    return redirect('login')




@login_required
def today_view(request):

    today = timezone.localdate()
    yesterday = today - timedelta(days=1)

    plan, created = DayPlan.objects.get_or_create(
        user=request.user,
        date=today,
        defaults={'daily_budget': request.user.profile.weekly_budget / 7 if request.user.profile.weekly_budget else 0}
    )

    migrated_count = 0
    if created:
        try:
            yesterday_plan = DayPlan.objects.get(user=request.user, date=yesterday)
            migrated_count = _migrate_pending_tasks(yesterday_plan, plan)
        except DayPlan.DoesNotExist:
            pass

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        priority = request.POST.get('priority', 'mid')
        scheduled_time = request.POST.get('scheduled_time') or None
        estimated_min = request.POST.get('estimated_min') or None
        parent_id = request.POST.get('parent_task') or None

        if title:
            Task.objects.create(
                day_plan=plan,
                title=title,
                priority=priority,
                scheduled_time=scheduled_time,
                estimated_min=estimated_min,
                parent_task_id=parent_id,
            )
            messages.success(request, f'"{title}" vazifasi qo\'shildi!')
        return redirect('today')

    tasks = plan.tasks.filter(parent_task__isnull=True).prefetch_related('subtasks')

    context = {
        'plan': plan,
        'tasks': tasks,
        'profile': request.user.profile,
        'migrated_count': migrated_count,
        'today_str': str(today),
    }
    return render(request, 'categories/today.html', context)



@login_required
def tasks_view(request):
    today = timezone.localdate()
    try:
        today_plan = DayPlan.objects.get(user=request.user, date=today)
    except DayPlan.DoesNotExist:
        today_plan = None

    if request.method == 'POST':
        action  = request.POST.get('action')
        task_id = request.POST.get('task_id')
        task = get_object_or_404(Task, pk=task_id, day_plan__user=request.user)

        if action == 'done':
            earned = task.mark_done(request.user)
            messages.success(request, f' Bajarildi! +{earned} ball')
        elif action == 'skip':
            task.status = 'skipped'
            task.save(update_fields=['status'])
            messages.info(request, 'Vazifa o\'tkazib yuborildi')
        elif action == 'delete':
            task.delete()
            messages.warning(request, 'Vazifa o\'chirildi')
        elif action == 'reopen':
            task.status = 'pending'
            task.completed_at = None
            task.save(update_fields=['status', 'completed_at'])

        return redirect('tasks')

    filter_status   = request.GET.get('status', 'all')
    filter_priority = request.GET.get('priority', 'all')

    tasks = Task.objects.filter(
        day_plan__user=request.user
    ).select_related('day_plan').prefetch_related('subtasks').order_by('-day_plan__date', 'scheduled_time')

    if filter_status != 'all':
        tasks = tasks.filter(status=filter_status)
    if filter_priority != 'all':
        tasks = tasks.filter(priority=filter_priority)

    context = {
        'tasks': tasks,
        'filter_status': filter_status,
        'filter_priority': filter_priority,
        'today_plan': today_plan,
    }
    return render(request, 'categories/tasks.html', context)



@login_required
def task_detail_view(request, task_id):

    task = get_object_or_404(Task, pk=task_id, day_plan__user=request.user)

    if request.method == 'POST':
        title    = request.POST.get('title', '').strip()
        priority = request.POST.get('priority', 'mid')
        if title:
            Task.objects.create(
                day_plan=task.day_plan,
                parent_task=task,
                title=title,
                priority=priority,
            )
            messages.success(request, 'Sub-task qo\'shildi!')
        return redirect('task_detail', task_id=task_id)

    subtasks = task.subtasks.all()
    context = {
        'task': task,
        'subtasks': subtasks,
        'progress': task.subtask_progress,
    }
    return render(request, 'categories/task_detail.html', context)



@login_required
def budget_view(request):

    today = timezone.localdate()
    plan, _ = DayPlan.objects.get_or_create(
        user=request.user,
        date=today,
        defaults={'daily_budget': request.user.profile.weekly_budget / 7 if request.user.profile.weekly_budget else 0}
    )

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'add_transaction':
            amount   = request.POST.get('amount')
            category = request.POST.get('category', 'other')
            note     = request.POST.get('note', '')
            if amount:
                Transaction.objects.create(
                    day_plan=plan,
                    amount=amount,
                    category=category,
                    note=note,
                )
                plan.refresh_from_db()
                if plan.is_over_budget:
                    messages.warning(request, f' Budget limitdan {plan.total_spent - plan.daily_budget:.0f} so\'m oshdi!')
                else:
                    messages.success(request, 'Xarajat qo\'shildi!')

        elif action == 'set_budget':
            budget = request.POST.get('daily_budget')
            if budget:
                plan.daily_budget = budget
                plan.is_notified_budget = False
                plan.save(update_fields=['daily_budget', 'is_notified_budget'])
                messages.success(request, 'Budget yangilandi!')

        elif action == 'delete_transaction':
            tx_id = request.POST.get('transaction_id')
            Transaction.objects.filter(pk=tx_id, day_plan=plan).delete()

        return redirect('budget')

    transactions = plan.transactions.all()

    categories = (
        transactions
        .values('category')
        .annotate(total=db_models.Sum('amount'), count=db_models.Count('id'))
        .order_by('-total')
    )

    context = {
        'plan': plan,
        'transactions': transactions,
        'total_spent': plan.total_spent,
        'budget_remaining': plan.budget_remaining,
        'is_over_budget': plan.is_over_budget,
        'categories': categories,
        'category_choices': Transaction.CATEGORY_CHOICES,
    }
    return render(request, 'categories/budget.html', context)



@login_required
def stats_view(request):
    period = int(request.GET.get('period', 7))
    today  = timezone.localdate()
    start  = today - timedelta(days=period - 1)

    plans = DayPlan.objects.filter(
        user=request.user,
        date__range=[start, today]
    ).prefetch_related('tasks', 'transactions')

    total_tasks = completed_tasks = total_spent = budget_breached = estimated_min = 0
    daily_breakdown = []

    for plan in plans:
        day_total     = plan.tasks.count()
        day_done      = plan.tasks.filter(status='done').count()
        day_spent     = plan.total_spent
        total_tasks   += day_total
        completed_tasks += day_done
        total_spent   += day_spent
        if plan.is_over_budget:
            budget_breached += 1
        for task in plan.tasks.filter(status='done'):
            if task.estimated_min:
                estimated_min += task.estimated_min
        daily_breakdown.append({
            'date':            str(plan.date),
            'day_name':        plan.date.strftime('%a'),
            'completion_rate': plan.task_completion_rate,
            'spent':           float(day_spent),
            'budget':          float(plan.daily_budget),
            'mood':            plan.mood_score,
            'total_tasks':     day_total,
            'done_tasks':      day_done,
        })

    profile = request.user.profile

    context = {
        'completion_rate':  round(completed_tasks / total_tasks * 100, 1) if total_tasks else 0,
        'total_tasks':      total_tasks,
        'completed_tasks':  completed_tasks,
        'total_spent':      total_spent,
        'budget_breached':  budget_breached,
        'study_hours':      round(estimated_min / 60, 1),
        'streak_days':      profile.streak_days,
        'total_points':     profile.points,
        'daily_breakdown':  daily_breakdown,
        'period':           period,
    }
    return render(request, 'categories/stats.html', context)



@login_required
def profile_view(request):

    profile = request.user.profile

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'update_profile':
            weekly_budget     = request.POST.get('weekly_budget')
            notify_before_min = request.POST.get('notify_before_min')
            if weekly_budget:
                profile.weekly_budget = weekly_budget
            if notify_before_min:
                profile.notify_before_min = notify_before_min
            profile.save()
            messages.success(request, 'Profil yangilandi!')

        elif action == 'day_review':
            mood       = request.POST.get('mood_score')
            reflection = request.POST.get('reflection', '')
            today      = timezone.localdate()
            try:
                plan = DayPlan.objects.get(user=request.user, date=today)
                if mood and 1 <= int(mood) <= 5:
                    plan.mood_score = mood
                plan.reflection = reflection
                plan.save(update_fields=['mood_score', 'reflection'])

                if plan.task_completion_rate == 100 and plan.tasks.count() > 0:
                    profile.add_points(20)
                    messages.success(request, ' Barcha vazifalar bajarildi! +20 bonus ball!')
                else:
                    messages.success(request, 'Kun yakuni saqlandi!')
            except DayPlan.DoesNotExist:
                messages.error(request, 'Bugungi plan topilmadi')

        return redirect('profile')

    total_plans = DayPlan.objects.filter(user=request.user).count()

    context = {
        'profile':     profile,
        'user':        request.user,
        'total_plans': total_plans,
    }
    return render(request, 'categories/profile.html', context)
