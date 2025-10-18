import pytest
from datetime import date
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from .models import Restaurant, Menu, Vote


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username="testuser",
        first_name="test",
        last_name="user",
        password="testpass123"
    )


@pytest.fixture
def auth_client(client, user):
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def restaurant():
    return Restaurant.objects.create(name="Test Restaurant", description="Test Description")


@pytest.fixture
def menu(restaurant):
    return Menu.objects.create(
        restaurant=restaurant,
        date=date.today(),
        items=[{"name": "Item", "price": 10.00}]
    )


@pytest.mark.django_db
def test_get_token(client, user):
    response = client.post("/api/auth/token/", {
        "username": "testuser",
        "password": "testpass123"
    })
    assert response.status_code == status.HTTP_200_OK
    assert "access" in response.data
    assert "refresh" in response.data


@pytest.mark.django_db
def test_create_restaurant(auth_client):
    data = {"name": "Test Restaurant", "description": "A test restaurant"}
    response = auth_client.post("/api/restaurants/", data)
    assert response.status_code == status.HTTP_201_CREATED
    assert Restaurant.objects.count() == 1
    assert Restaurant.objects.first().name == "Test Restaurant"


@pytest.mark.django_db
def test_create_menu(auth_client, restaurant):
    data = {
        "restaurant_id": restaurant.id,
        "date": str(date.today()),
        "items": [
            {"name": "Pizza", "price": 10.99},
            {"name": "Pasta", "price": 12.50}
        ]
    }
    response = auth_client.post("/api/menus/", data, format="json")
    assert response.status_code == status.HTTP_201_CREATED
    assert Menu.objects.count() == 1


@pytest.mark.django_db
def test_get_current_menu(auth_client, restaurant):
    Menu.objects.create(
        restaurant=restaurant,
        date=date.today(),
        items=[{"name": "Burger", "price": 9.99}]
    )

    response = auth_client.get("/api/menus/current/")
    assert response.status_code == status.HTTP_200_OK
    assert len(response.data) == 1


@pytest.mark.django_db
def test_duplicate_menu_same_day(auth_client, restaurant):
    Menu.objects.create(
        restaurant=restaurant,
        date=date.today(),
        items=[{"name": "Item 1", "price": 10.00}]
    )

    data = {
        "restaurant_id": restaurant.id,
        "date": str(date.today()),
        "items": [{"name": "Item 2", "price": 15.00}]
    }
    response = auth_client.post("/api/menus/", data, format="json")
    assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_create_employee(client):
    data = {
        "username": "newemployee",
        "first_name": "new",
        "last_name": "employee",
        "password": "newpass123"
    }
    response = client.post("/api/employees/", data)
    assert response.status_code == status.HTTP_201_CREATED
    assert User.objects.filter(username="newemployee").exists()


@pytest.mark.django_db
def test_create_vote(auth_client, user, menu):
    data = {"menu_id": menu.id}
    response = auth_client.post("/api/votes/", data)
    assert response.status_code == status.HTTP_201_CREATED
    assert Vote.objects.count() == 1


@pytest.mark.django_db
def test_change_vote(auth_client, user, menu, restaurant):
    menu2 = Menu.objects.create(
        restaurant=Restaurant.objects.create(
            name="Restaurant 2",
            description="Description 2"
        ),
        date=date.today(),
        items=[{"name": "Item 2", "price": 12.00}]
    )

    auth_client.post("/api/votes/", {"menu_id": menu.id})
    assert Vote.objects.count() == 1

    auth_client.post("/api/votes/", {"menu_id": menu2.id})
    assert Vote.objects.count() == 1
    assert Vote.objects.first().menu.id == menu2.id


@pytest.mark.django_db
def test_get_current_results(auth_client):
    restaurant1 = Restaurant.objects.create(name="Restaurant 1", description="Description 1")
    restaurant2 = Restaurant.objects.create(name="Restaurant 2", description="Description 2")

    menu1 = Menu.objects.create(restaurant=restaurant1, date=date.today(), items=[{"name": "Item 1", "price": 10.00}])
    menu2 = Menu.objects.create(restaurant=restaurant2, date=date.today(), items=[{"name": "Item 2", "price": 12.00}])

    for i in range(3):
        user = User.objects.create_user(username=f"user{i}", password="pass")
        Vote.objects.create(employee=user, menu=menu1 if i < 2 else menu2)

    response = auth_client.get("/api/results/current/")
    assert response.status_code == status.HTTP_200_OK
    assert len(response.data["results"]) == 2
    assert response.data["results"][0]["restaurant"] == "Restaurant 1"
    assert response.data["results"][0]["votes"] == 2
