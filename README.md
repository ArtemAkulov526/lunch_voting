Lunch Voting System - Backend API
Django REST API for employee lunch voting system. Employees vote for restaurant menus daily via mobile app.
Setup
Clone repo
git clone 
Using Docker Compose
Start services

docker-compose up --build

Run migrations

docker-compose exec web python manage.py migrate

Run tests

docker-compose exec web python manage.py test