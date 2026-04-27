from django.urls import path
from django.contrib.auth.views import *
from .views import *

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('verify/', VerifyView.as_view(), name='verify'),
    path('login/', LoginView.as_view(template_name='auth/login.html'), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),

    path('', VideoListView.as_view(), name='home'),
    path('video/<int:pk>/', VideoDetailView.as_view(), name='video_detail'),
    path('video/add/', VideoCreateView.as_view(), name='video_add'),

    path('video/<int:pk>/like/', ToggleLikeView.as_view(), name='toggle_like'),
    path('my-content/', MyContentListView.as_view(), name='my_content'),
    path('video/<int:pk>/edit/', VideoUpdateView.as_view(), name='video_edit'),
    path('video/<int:pk>/delete/', VideoDeleteView.as_view(), name='video_delete'),
    path('subscribe/<int:author_id>/', ToggleSubscribeView.as_view(), name='toggle_subscribe'),

    path('@<str:username>/', UserProfileView.as_view(), name='user_profile'),
    path('subscriptions/', SubscriptionsListView.as_view(), name='subscriptions'),
]