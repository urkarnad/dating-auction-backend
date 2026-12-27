from django.urls import path, include
from rest_framework_simplejwt.views import TokenRefreshView

from backend.user.discord import DiscordConnectView
from backend.user.email_notifications import EmailNotificationsView
from backend.user.views import logout_view, auth_success, fresh_social_login, RegisterView, LoginView

urlpatterns = [
    # must stay above the social_django urls, whose login view it replaces
    path('auth/login/<str:backend>/', fresh_social_login),
    path('auth/', include('social_django.urls', namespace='social')),
    path('auth/success/', auth_success, name='auth_success'),
    path('logout/', logout_view, name='logout'),
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('discord/connect/', DiscordConnectView.as_view(), name='discord_connect'),
    path('notifications/email/', EmailNotificationsView.as_view(), name='email_notifications'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]
