from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import CustomUser
from src.utils import ModelPropertiesMixin


class UserSerializer(ModelPropertiesMixin):
    user_permissions = serializers.SerializerMethodField()
    groups = serializers.SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = (
            'id', 'username', 'email', 'first_name', 'last_name', 
            'is_superuser', 'is_staff', 'is_active', 'user_permissions', 'groups',
            # Profile fields
            'theme_mode', 'theme_color', 'layout_preference', 'allowed_pages',
            'last_connected',
            # Employee fields
            'employee_number', 'department', 'position', 'employee_active',
            'is_direction_des_achat',
            # Password field
            'password'
        )
        read_only_fields = ('id', 'is_superuser', 'user_permissions', 'groups')
        properties = ['desc', 'is_employee', 'is_manager']
        expandable_fields = {
            'department': ('apps.core.serializers.DepartmentSerializer', {'many': False}),
        }
        extra_kwargs = {
            'password': {'write_only': True, 'required': False}
        }

    def get_user_permissions(self, obj):
        if obj.is_superuser:
            return ['*']
        permissions = obj.get_all_permissions()
        return [str(perm) for perm in permissions]

    def get_groups(self, obj):
        return [group.name for group in obj.groups.all()]
    
    def create(self, validated_data):
        password = validated_data.pop('password', None)
        if not password:
            raise serializers.ValidationError({'password': 'Password is required when creating a user.'})
        # Validate password using Django's password validators
        validate_password(password)
        user = CustomUser(**validated_data)
        user.set_password(password)
        user.save()
        return user
    
    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class UserListSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = ('id', 'first_name', 'last_name', 'full_name')
        read_only_fields = ('id', 'full_name')

    def get_full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}".strip()


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class UpdateUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = (
            'first_name', 'last_name', 'email',
            'theme_mode', 'theme_color', 'layout_preference'
        )


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=False, allow_blank=True)
    new_password = serializers.CharField(required=True)

    def validate_new_password(self, value):
        validate_password(value)
        return value
