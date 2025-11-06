from django.contrib.auth import login, logout, authenticate, get_user_model
from rest_framework import status, permissions, viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import IsAuthenticated
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_protect
from django.utils.decorators import method_decorator
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
import logging
from rest_framework.permissions import IsAuthenticated
from rest_framework import viewsets, status
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.response import Response
from rest_framework.decorators import action
from .filters import CustomUserFilter
from .serializers import (
    UserSerializer, 
    LoginSerializer, 
    UpdateUserSerializer,
    ChangePasswordSerializer,
    UserListSerializer
)

User = get_user_model()  # This will get CustomUser
logger = logging.getLogger(__name__)


# ============================================
# Authentication Views
# ============================================

@method_decorator(ensure_csrf_cookie, name='dispatch')
class LoginView(APIView):
    """User login endpoint"""
    permission_classes = (permissions.AllowAny,)
    
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            username = serializer.validated_data['username']
            password = serializer.validated_data['password']
            user = authenticate(username=username, password=password)
            
            if user is not None:
                login(request, user)
                
                # Update last connection time
                user.last_connected = timezone.now()
                user.save(update_fields=['last_connected'])
                
                logger.info(f"User {user.username} logged in successfully")
                
                return Response({
                    'user': UserSerializer(user).data,
                    'message': 'Login successful.'
                }, status=status.HTTP_200_OK)
            
            return Response(
                {'error': 'Invalid credentials'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@method_decorator(csrf_protect, name='dispatch')
class LogoutView(APIView):
    """User logout endpoint"""
    
    def post(self, request):
        try:
            if request.user.is_authenticated:
                logger.info(f"User {request.user.username} logged out")
                logout(request)
                response = Response({'message': 'Logged out successfully'})
                response.delete_cookie('sessionid')
                response.delete_cookie('csrftoken')
                return response
            return Response(
                {'error': 'Not logged in'}, 
                status=status.HTTP_401_UNAUTHORIZED
            )
        except Exception as e:
            logger.error(f"Error during logout: {str(e)}")
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


@method_decorator(ensure_csrf_cookie, name='dispatch')
class VerifySessionView(APIView):
    """Verify if user session is valid"""
    
    def get(self, request):
        if request.user.is_authenticated:
            return Response({
                'isAuthenticated': True,
                'user': UserSerializer(request.user).data
            })
        return Response({
            'isAuthenticated': False,
            'user': None
        }, status=status.HTTP_401_UNAUTHORIZED)


# ============================================
# User Profile Views
# ============================================

@method_decorator(ensure_csrf_cookie, name='dispatch')
class UserView(APIView):
    """Get current user details"""
    
    def get(self, request):
        if not request.user.is_authenticated:
            return Response(
                {'error': 'Not authenticated'}, 
                status=status.HTTP_401_UNAUTHORIZED
            )
        serializer = UserSerializer(request.user)
        return Response(serializer.data)


@method_decorator(csrf_protect, name='dispatch')
class UpdateUserView(APIView):
    """Update user profile information"""
    
    def put(self, request):
        if not request.user.is_authenticated:
            return Response(
                {'error': 'Not authenticated'}, 
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        serializer = UpdateUserSerializer(
            request.user, 
            data=request.data, 
            partial=True
        )
        if serializer.is_valid():
            serializer.save()
            logger.info(f"User {request.user.username} updated profile")
            return Response({
                'message': 'User updated successfully',
                'user': UserSerializer(request.user).data
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def update_profile(request):
    """Update user profile settings (theme, layout, etc.)"""
    try:
        user = request.user
        updated_fields = []
        
        # Validate and update theme_mode
        if 'theme_mode' in request.data:
            if request.data['theme_mode'] not in ['light', 'dark']:
                return Response(
                    {'error': 'Invalid theme_mode. Must be "light" or "dark".'}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
            user.theme_mode = request.data['theme_mode']
            updated_fields.append('theme_mode')
        
        # Update theme_color
        if 'theme_color' in request.data:
            user.theme_color = request.data['theme_color']
            updated_fields.append('theme_color')
        
        # Validate and update layout_preference
        if 'layout_preference' in request.data:
            if request.data['layout_preference'] not in ['top', 'side']:
                return Response(
                    {'error': 'Invalid layout_preference. Must be "top" or "side".'}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
            user.layout_preference = request.data['layout_preference']
            updated_fields.append('layout_preference')
        
        # Update allowed_pages (admin can update this)
        if 'allowed_pages' in request.data and (user.is_superuser or user.is_staff):
            user.allowed_pages = request.data['allowed_pages']
            updated_fields.append('allowed_pages')
        
        if updated_fields:
            user.save(update_fields=updated_fields)
            logger.info(f"User {user.username} updated profile fields: {', '.join(updated_fields)}")
        
        return Response({
            'user': UserSerializer(user).data,
            'message': 'Profile updated successfully'
        })
        
    except Exception as e:
        logger.error(f"Error updating profile for user {request.user.username}: {str(e)}")
        return Response(
            {'error': 'Failed to update profile'}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@method_decorator(csrf_protect, name='dispatch')
class ChangePasswordView(APIView):
    """Change user password"""
    
    def post(self, request):
        if not request.user.is_authenticated:
            return Response(
                {'error': 'Not authenticated'}, 
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        serializer = ChangePasswordSerializer(data=request.data)
        if serializer.is_valid():
            user = request.user
            if user.check_password(serializer.validated_data['old_password']):
                user.set_password(serializer.validated_data['new_password'])
                user.save()
                logger.info(f"User {user.username} changed password")
                return Response({'message': 'Password updated successfully'})
            return Response(
                {'error': 'Invalid old password'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# ============================================
# User Management Views (Admin)
# ============================================

@method_decorator(csrf_protect, name='dispatch')
class UserListView(APIView):
    """List all users (for admin)"""
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        users = User.objects.all()
        serializer = UserListSerializer(users, many=True)
        return Response(serializer.data)


class UserViewSet(viewsets.ModelViewSet):
    """
    Full CRUD API endpoint for User model
    Supports filtering, searching, and ordering
    """
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = CustomUserFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering_fields = ['id', 'username', 'email', 'date_joined', 'last_connected']
    ordering = ['-id']
    
    def get_queryset(self):
        """
        Optionally restricts the returned users based on user permissions
        """
        queryset = User.objects.all()
        
        # Non-staff users can only see themselves
        if not self.request.user.is_staff:
            queryset = queryset.filter(id=self.request.user.id)
        
        return queryset
    
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def me(self, request):
        """Get current user details"""
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)
    
    @action(detail=False, methods=['patch'], permission_classes=[IsAuthenticated])
    def update_me(self, request):
        """Update current user profile"""
        serializer = UpdateUserSerializer(
            request.user,
            data=request.data,
            partial=True
        )
        if serializer.is_valid():
            serializer.save()
            return Response({
                'message': 'Profile updated successfully',
                'user': UserSerializer(request.user).data
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def set_password(self, request, pk=None):
        """Admin endpoint to set user password"""
        user = self.get_object()
        
        # Only superusers can change other users' passwords
        if not request.user.is_superuser and user.id != request.user.id:
            return Response(
                {'error': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # If superuser is changing someone else's password, old_password is optional
        is_superuser_changing_other = request.user.is_superuser and user.id != request.user.id
        
        serializer = ChangePasswordSerializer(data=request.data)
        if serializer.is_valid():
            # If user is changing their own password, old_password is required
            if not is_superuser_changing_other:
                old_password = serializer.validated_data.get('old_password')
                if not old_password:
                    return Response(
                        {'old_password': ['This field is required.']},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                if not user.check_password(old_password):
                    return Response(
                        {'error': 'Invalid old password'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            user.set_password(serializer.validated_data['new_password'])
            user.save()
            if is_superuser_changing_other:
                logger.info(f"Superuser {request.user.username} changed password for user {user.username}")
            else:
                logger.info(f"Password changed for user {user.username}")
            return Response({'message': 'Password updated successfully'})
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['patch'], permission_classes=[IsAuthenticated])
    def update_pages(self, request, pk=None):
        """Update user's allowed pages (admin only)"""
        user = self.get_object()
        
        # Only staff can update allowed pages
        if not request.user.is_staff:
            return Response(
                {'error': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if 'allowed_pages' in request.data:
            user.allowed_pages = request.data['allowed_pages']
            user.save(update_fields=['allowed_pages'])
            logger.info(f"Allowed pages updated for user {user.username}")
            return Response({
                'message': 'Allowed pages updated successfully',
                'user': UserSerializer(user).data
            })
        
        return Response(
            {'error': 'allowed_pages field is required'},
            status=status.HTTP_400_BAD_REQUEST
        )


class UsersViewSet(viewsets.ModelViewSet):
    """
    API endpoint for Employee model
    """
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
    filterset_class = CustomUserFilter
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    search_fields = []
    ordering_fields = ['id']
    ordering = ['-id']