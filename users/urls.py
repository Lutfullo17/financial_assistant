from django.urls import path
from .views import RegisterView, UserProfileView, CustomAuthToken

urlpatterns = [
    path('register/', RegisterView.as_view(), name='api_register'),
    path('login/', CustomAuthToken.as_view(), name='api_login'),
    path('profile/', UserProfileView.as_view(), name='api_profile'),
]