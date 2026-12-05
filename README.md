# Ride Mates

Agile Software Engineering - RideMates Board

**Live demo:** https://malakelmligy.pythonanywhere.com/

A ride-sharing website for ECU students, where drivers can create and publish ride offers by specifying their destination, departure time, date, and available seats. Passengers can browse available rides, view ride details, and book seats. Once a booking is confirmed by the driver, the passenger can access the driver's phone number to coordinate the trip.

## Team
- Mai Ashraf
- Maram Mostafa
- Gana Ahmed
- Menna allah Mostafa 
- Malak Mohamed

## Tech
Python, Flask, SQLite, pytest, Docker, gunicorn


## Project structure
```
ride-mates
├── src
│   ├── app.py        Flask app: create_app(), API routes, error handlers
│   ├── db.py         SQLite connection and database schema
│   ├── rules.py      Business rules (BR-1, BR-2, BR-3), pure Python without Flask
│   └── static        Front-end files served by the app
├── tests
│   ├── conftest.py   Shared fixtures: app, client, driver, passenger, ride
│   └── test_*.py     Test files
├── docs              Project documentation
├── Dockerfile        Image for deployment (gunicorn)
├── requirements.txt  Runtime dependencies
└── requirements-dev.txt  Development and test dependencies
```


## Run locally
```
pip install -r requirements.txt
python -m flask --app src.app run
```
Then open http://127.0.0.1:5000

## Run the tests
```
pip install -r requirements-dev.txt
python -m pytest
```

## Run with Docker
```
docker build -t ride-mates .
docker run -p 8000:8000 -e SECRET_KEY=change-me ride-mates
```
Then open http://localhost:8000

## Configuration
| Variable   | Purpose                           | Default              |
|------------|-----------------------------------|----------------------|
| SECRET_KEY | Flask session signing key         | dev-secret-change-me |
| PORT       | Port gunicorn listens on (Docker) | 8000                 |

## Workflow
Every change goes through a feature branch and a pull request with at least one review.