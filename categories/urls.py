from django.urls import path
from . import views

urlpatterns = [
    path('login/',  views.login_view,  name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('',                      views.today_view,       name='today'),
    path('tasks/',                views.tasks_view,        name='tasks'),
    path('tasks/<int:task_id>/',  views.task_detail_view, name='task_detail'),
    path('budget/',               views.budget_view,       name='budget'),
    path('stats/',                views.stats_view,        name='stats'),
    path('profile/',              views.profile_view,      name='profile'),
]