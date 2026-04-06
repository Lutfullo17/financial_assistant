
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    # path('categories', include('categories.urls')),
    # path('planner', include('planner.urls')),
    # path('reminders', include('reminders.urls')),
    # path('transactions', include('transactions.urls')),
    # path('users', include('users.urls'))
]
