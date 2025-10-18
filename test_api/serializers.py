from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken    
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from .models import Restaurant, Menu, Vote


class RestaurantSerializer(serializers.ModelSerializer):
    """Serializer for adding restaurants"""
    class Meta:
        model = Restaurant
        fields = ['id', 'name', 'description', 'created_at']
        read_only_fields = ['id', 'created_at']


class MenuSerializer(serializers.ModelSerializer):
    """Serializer for adding items from the menu and validating them"""
    restaurant_id = serializers.IntegerField(write_only=True)
    restaurant = RestaurantSerializer(read_only=True)

    class Meta:
        model = Menu
        fields = ['id', 'restaurant', 'restaurant_id', 'date', 'items', 'created_at']
        read_only_fields = ['id', 'created_at']

    def validate_restaurant_id(self, value):
        if not Restaurant.objects.filter(id=value).exists():
            raise serializers.ValidationError("Restaurant does not exist")
        return value

    def validate(self, data):
        """Check if menu already exists for this restaurant on this date"""
        restaurant_id = data.get('restaurant_id')
        date = data.get('date')

        if restaurant_id and date:
            if Menu.objects.filter(restaurant_id=restaurant_id, date=date).exists():
                raise serializers.ValidationError(
                    "A menu already exists for this restaurant on this date"
                )

        return data


class EmployeeSerializer(serializers.ModelSerializer):
    """Serializer for creating users or employees (using built-in Django User model)"""
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'password']
        extra_kwargs = {
            'password': {'write_only': True}
        }

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            password=validated_data['password']
        )
        return user


class EmployeeLoginSerializer(serializers.Serializer):
    """
    Serializer for user login and JWT token retrieval
    """
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)
    access = serializers.CharField(read_only=True)
    refresh = serializers.CharField(read_only=True)
    
    def validate(self, attrs):
        username = attrs.get('username')
        password = attrs.get('password')
        
        user = authenticate(username=username, password=password)
        
        if not user:
            raise serializers.ValidationError('Invalid username or password.')
        
        refresh = RefreshToken.for_user(user)
        
        return {
            'username': user.username,
            'access': str(refresh.access_token),
            'refresh': str(refresh)
        }


class VoteSerializer(serializers.ModelSerializer):
    menu_id = serializers.IntegerField(write_only=True)

    class Meta:
        model = Vote
        fields = ['id', 'menu_id', 'created_at']
        read_only_fields = ['id', 'created_at']
