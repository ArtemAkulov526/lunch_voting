from rest_framework import viewsets, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from datetime import date
from django.contrib.auth.models import User
from .models import Restaurant, Menu, Vote
from .serializers import RestaurantSerializer, MenuSerializer, EmployeeSerializer, EmployeeLoginSerializer, VoteSerializer


class RestaurantViewSet(viewsets.ModelViewSet):
    """
    API endpoint for restaurants
    """
    queryset = Restaurant.objects.all()
    serializer_class = RestaurantSerializer
    http_method_names = ['get', 'post']


class MenuViewSet(viewsets.ModelViewSet):
    """
    API endpoint for adding new menus and getting today's menu
    """
    queryset = Menu.objects.all()
    serializer_class = MenuSerializer
    http_method_names = ['get', 'post']

    @action(detail=False, methods=['get'])
    def current(self, request):
        """Get today's menu"""
        today = date.today()
        menus = Menu.objects.filter(date=today).select_related('restaurant')
        serializer = self.get_serializer(menus, many=True)
        return Response(serializer.data)


class EmployeeViewSet(viewsets.ModelViewSet):
    """
    API endpoint for creating users
    """
    queryset = User.objects.all()
    serializer_class = EmployeeSerializer
    http_method_names = ['post']


class EmployeeLoginView(generics.GenericAPIView):
    """
    API endpoint for employee login
    """
    serializer_class = EmployeeLoginSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data, status=status.HTTP_200_OK)


class VoteViewSet(viewsets.ModelViewSet):
    queryset = Vote.objects.all()
    serializer_class = VoteSerializer
    http_method_names = ['post']

    def create(self, request, *args, **kwargs):
        menu_id = request.data.get('menu_id')

        try:
            menu = Menu.objects.get(id=menu_id)
        except Menu.DoesNotExist:
            return Response(
                {'error': 'Menu not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        Vote.objects.filter(
            employee=request.user,
            menu__date=menu.date
        ).delete()

        vote = Vote.objects.create(employee=request.user, menu=menu)
        serializer = self.get_serializer(vote)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ResultsViewSet(viewsets.ViewSet):
    @action(detail=False, methods=['get'])
    def current(self, request):
        """Get results for current day"""
        today = date.today()

        menus = Menu.objects.filter(date=today).select_related('restaurant')

        if not menus.exists():
            return Response(
                {'error': 'No menus available for today'},
                status=status.HTTP_404_NOT_FOUND
            )

        results = []
        for menu in menus:
            vote_count = Vote.objects.filter(menu=menu).count()
            results.append({
                'restaurant': menu.restaurant.name,
                'menu_id': menu.id,
                'votes': vote_count
            })

        results.sort(key=lambda x: x['votes'], reverse=True)

        return Response({
            'date': today,
            'results': results
        })
