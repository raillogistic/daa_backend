from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import UserViewSet, LoginView, LogoutView, VerifySessionView, UserView, UpdateUserView, ChangePasswordView, UserListView, update_profile

router = DefaultRouter()
router.register(r'users', UserViewSet)

urlpatterns = [
    # Include router URLs (includes /users/ and /users/{id}/set_password/ endpoints)
    path('', include(router.urls)),
    
    # Authentication endpoints
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('verify-session/', VerifySessionView.as_view(), name='verify-session'),
    
    # User management endpoints
    path('user/', UserView.as_view(), name='user-detail'),
    path('user/update/', UpdateUserView.as_view(), name='user-update'),
    path('user/change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('user/update-profile/', update_profile, name='update-profile'),
    # Note: 'users/' list endpoint is now handled by router.urls above
]