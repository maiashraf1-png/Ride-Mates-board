import os

from flask import Flask, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from . import db, rules
from .rules import RuleError

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def create_app(config=None):
    app = Flask(__name__, static_folder="static", static_url_path="")
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    app.config["DATABASE"] = os.path.join(BASE_DIR, "ridemates.db")
    if config:
        app.config.update(config)

    app.teardown_appcontext(db.close_db)
    with app.app_context():
        db.init_db()

    # ---------- helpers ----------
    def current_user():
        uid = session.get("user_id")
        if uid is None:
            return None
        return db.get_db().execute(
            "SELECT * FROM users WHERE id = ?", (uid,)).fetchone()

    def require_login(role=None):
        user = current_user()
        if user is None:
            raise RuleError("Please log in first.", 401)
        if role and user["role"] != role:
            raise RuleError("You are not allowed to do this.", 403)
        return user

    def user_dict(u):
        return {"id": u["id"], "name": u["name"], "email": u["email"],
                "phone": u["phone"], "role": u["role"]}

    def ride_dict(r):
        # BR-3: the driver's phone is never included here
        return {"id": r["id"], "driver_id": r["driver_id"],
                "driver_name": r["driver_name"], "area": r["area"],
                "destination": r["destination"],
                "departure_time": r["departure_time"],
                "arrival_time": r["arrival_time"],
                "total_seats": r["total_seats"], "free_seats": r["free_seats"],
                "status": r["status"]}

    RIDE_SELECT = ("SELECT rides.*, users.name AS driver_name FROM rides "
                   "JOIN users ON users.id = rides.driver_id ")

    @app.errorhandler(RuleError)
    def handle_rule_error(e):
        return jsonify(error=e.message), e.status

    # ---------- pages ----------
    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.get("/api/areas")
    def areas():
        return jsonify(rules.AREAS)

    @app.get("/api/destinations")
    def destinations():
        return jsonify(rules.DESTINATIONS)

    # ---------- US-01: register / login ----------
    @app.post("/api/register")
    def register():
        data = request.get_json(silent=True) or {}
        rules.validate_registration(data)
        email = data["email"].strip().lower()
        d = db.get_db()
        if d.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
            raise RuleError("This email is already registered.", 409)
        cur = d.execute(
            "INSERT INTO users (name, email, phone, password_hash, role) "
            "VALUES (?, ?, ?, ?, ?)",
            (data["name"].strip(), email, data["phone"].strip(),
             generate_password_hash(data["password"]), data["role"]))
        d.commit()
        return jsonify(id=cur.lastrowid, message="Account created."), 201

    @app.post("/api/login")
    def login():
        data = request.get_json(silent=True) or {}
        email = str(data.get("email", "")).strip().lower()
        user = db.get_db().execute(
            "SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user is None:
            raise RuleError("No account found with this email.", 401)
        if not check_password_hash(user["password_hash"], data.get("password", "")):
            raise RuleError("Incorrect email or password.", 401)
        session["user_id"] = user["id"]
        return jsonify(user_dict(user))

    @app.post("/api/logout")
    def logout():
        session.clear()
        return jsonify(message="Logged out.")

    @app.get("/api/me")
    def me():
        return jsonify(user_dict(require_login()))

    # ---------- US-02: offer a ride ----------
    @app.post("/api/rides")
    def offer_ride():
        user = require_login("driver")
        data = request.get_json(silent=True) or {}
        seats = rules.validate_ride(data)
        destination = data.get("destination") or rules.DESTINATIONS[0]
        d = db.get_db()
        cur = d.execute(
            "INSERT INTO rides (driver_id, area, destination, departure_time, "
            "arrival_time, total_seats, free_seats) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user["id"], data["area"], destination, data["departure_time"],
             data["arrival_time"], seats, seats))
        d.commit()
        return jsonify(id=cur.lastrowid, message="Ride published."), 201

    # ---------- US-03: my offered rides ----------
    @app.get("/api/rides/mine")
    def my_rides():
        user = require_login("driver")
        rows = db.get_db().execute(
            RIDE_SELECT + "WHERE rides.driver_id = ? "
            "ORDER BY rides.departure_time", (user["id"],)).fetchall()
        return jsonify([ride_dict(r) for r in rows])

    # ---------- US-06 / US-07 / US-08: search ----------
    @app.get("/api/rides")
    def search_rides():
        area = request.args.get("area", "").strip()
        destination = request.args.get("destination", "").strip()
        date = request.args.get("date", "").strip()
        arrive_before = request.args.get("arrive_before", "").strip()
        if area and area not in rules.AREAS:
            raise RuleError("Unknown area.")
        if destination and destination not in rules.DESTINATIONS:
            raise RuleError("Unknown destination.")
        sql = (RIDE_SELECT + "WHERE rides.status = 'active' "
               "AND rides.free_seats > 0 AND rides.departure_time > ? ")
        params = [rules.datetime.now().strftime(rules.DATETIME_FMT)]
        user = current_user()
        if user is not None:
            # hide rides this user already booked (pending or confirmed)
            sql += ("AND rides.id NOT IN (SELECT ride_id FROM bookings "
                    "WHERE passenger_id = ? "
                    "AND status IN ('pending', 'confirmed')) ")
            params.append(user["id"])
        if area:
            sql += "AND rides.area = ? "
            params.append(area)
        if destination:
            sql += "AND rides.destination = ? "
            params.append(destination)
        if date:
            try:
                rules.datetime.strptime(date, "%Y-%m-%d")
            except ValueError:
                raise RuleError("Date must look like YYYY-MM-DD.")
            sql += "AND substr(rides.departure_time, 1, 10) = ? "
            params.append(date)
        if arrive_before:
            try:
                rules.datetime.strptime(arrive_before, "%H:%M")
            except ValueError:
                raise RuleError("Arrival time must look like HH:MM.")
            sql += "AND substr(rides.arrival_time, 12, 5) <= ? "
            params.append(arrive_before)
        sql += "ORDER BY rides.arrival_time ASC"
        rows = db.get_db().execute(sql, params).fetchall()
        return jsonify([ride_dict(r) for r in rows])

    # ---------- US-10: request a seat ----------
    @app.post("/api/rides/<int:ride_id>/book")
    def book_ride(ride_id):
        user = require_login()
        d = db.get_db()
        ride = d.execute(
            "SELECT * FROM rides WHERE id = ?", (ride_id,)).fetchone()
        if ride is None:
            raise RuleError("Ride not found.", 404)
        active = d.execute(
            "SELECT 1 FROM bookings WHERE ride_id = ? AND passenger_id = ? "
            "AND status IN ('pending', 'confirmed')",
            (ride_id, user["id"])).fetchone()
        rules.can_request_seat(ride, user["id"], active is not None)
        cur = d.execute(
            "INSERT INTO bookings (ride_id, passenger_id) VALUES (?, ?)",
            (ride_id, user["id"]))
        d.execute(
            "INSERT INTO notifications (user_id, ride_id, message) "
            "VALUES (?, ?, ?)",
            (ride["driver_id"], ride_id,
             user["name"] + " requested a seat on your " + ride["area"] + " ride."))
        d.commit()
        return jsonify(id=cur.lastrowid, message="Seat requested."), 201

    # ---------- my bookings (passenger) ----------
    @app.get("/api/bookings/mine")
    def my_bookings():
        user = require_login()
        rows = db.get_db().execute(
            "SELECT bookings.id, bookings.ride_id, bookings.status, "
            "rides.area, rides.destination, "
            "rides.departure_time, rides.arrival_time, "
            "users.name AS driver_name, users.phone AS driver_phone "
            "FROM bookings "
            "JOIN rides ON rides.id = bookings.ride_id "
            "JOIN users ON users.id = rides.driver_id "
            "WHERE bookings.passenger_id = ? "
            "ORDER BY rides.departure_time", (user["id"],)).fetchall()
        return jsonify([{
            "id": r["id"], "ride_id": r["ride_id"],
            "status": r["status"], "area": r["area"],
            "destination": r["destination"],
            "departure_time": r["departure_time"],
            "arrival_time": r["arrival_time"],
            "driver_name": r["driver_name"],
            # BR-3: the phone is shown only once the booking is confirmed
            "driver_phone": (r["driver_phone"]
                             if rules.phone_visible(r["status"]) else None),
        } for r in rows])

    # ---------- driver: booking requests on my rides ----------
    @app.get("/api/bookings/requests")
    def booking_requests():
        user = require_login("driver")
        rows = db.get_db().execute(
            "SELECT bookings.id, bookings.status, rides.area, "
            "rides.destination, "
            "rides.departure_time, rides.arrival_time, "
            "users.name AS passenger_name, users.phone AS passenger_phone "
            "FROM bookings "
            "JOIN rides ON rides.id = bookings.ride_id "
            "JOIN users ON users.id = bookings.passenger_id "
            "WHERE rides.driver_id = ? "
            "ORDER BY rides.departure_time", (user["id"],)).fetchall()
        return jsonify([{
            "id": r["id"], "status": r["status"], "area": r["area"],
            "destination": r["destination"],
            "departure_time": r["departure_time"],
            "arrival_time": r["arrival_time"],
            "passenger_name": r["passenger_name"],
            # BR-3: the phone is shown only once the booking is confirmed
            "passenger_phone": (r["passenger_phone"]
                                if rules.phone_visible(r["status"]) else None),
        } for r in rows])

    # ---------- US-11: driver confirms a booking ----------
    @app.post("/api/bookings/<int:booking_id>/confirm")
    def confirm_booking(booking_id):
        user = require_login("driver")
        d = db.get_db()
        booking = d.execute(
            "SELECT bookings.*, rides.driver_id, rides.area "
            "FROM bookings JOIN rides ON rides.id = bookings.ride_id "
            "WHERE bookings.id = ?", (booking_id,)).fetchone()
        if booking is None or booking["driver_id"] != user["id"]:
            raise RuleError("Booking not found.", 404)
        if booking["status"] != "pending":
            raise RuleError("This booking is already " + booking["status"] + ".", 409)
        # BR-1: one atomic UPDATE, so two confirmations can never overbook
        cur = d.execute(
            "UPDATE rides SET free_seats = free_seats - 1 "
            "WHERE id = ? AND free_seats > 0 AND status = 'active'",
            (booking["ride_id"],))
        if cur.rowcount == 0:
            raise RuleError("No seats are available on this ride.", 409)
        d.execute(
            "UPDATE bookings SET status = 'confirmed' WHERE id = ?",
            (booking_id,))
        d.execute(
            "INSERT INTO notifications (user_id, ride_id, message) "
            "VALUES (?, ?, ?)",
            (booking["passenger_id"], booking["ride_id"],
             "Your seat on the " + booking["area"] + " ride was confirmed."))
        d.commit()
        return jsonify(message="Booking confirmed."), 200

    # ---------- US-12: driver rejects a booking ----------
    @app.post("/api/bookings/<int:booking_id>/reject")
    def reject_booking(booking_id):
        user = require_login("driver")
        d = db.get_db()
        booking = d.execute(
            "SELECT bookings.*, rides.driver_id, rides.area "
            "FROM bookings JOIN rides ON rides.id = bookings.ride_id "
            "WHERE bookings.id = ?", (booking_id,)).fetchone()
        if booking is None or booking["driver_id"] != user["id"]:
            raise RuleError("Booking not found.", 404)
        if booking["status"] != "pending":
            raise RuleError("This booking is already " + booking["status"] + ".", 409)
        d.execute(
            "UPDATE bookings SET status = 'rejected' WHERE id = ?",
            (booking_id,))
        d.execute(
            "INSERT INTO notifications (user_id, ride_id, message) "
            "VALUES (?, ?, ?)",
            (booking["passenger_id"], booking["ride_id"],
             "Your seat request on the " + booking["area"] + " ride was rejected."))
        d.commit()
        return jsonify(message="Booking rejected."), 200

    # ---------- US-13: passenger cancels a booking ----------
    @app.post("/api/bookings/<int:booking_id>/cancel")
    def cancel_booking(booking_id):
        user = require_login()
        d = db.get_db()
        booking = d.execute(
            "SELECT bookings.*, rides.driver_id, rides.area "
            "FROM bookings JOIN rides ON rides.id = bookings.ride_id "
            "WHERE bookings.id = ?", (booking_id,)).fetchone()
        if booking is None or booking["passenger_id"] != user["id"]:
            raise RuleError("Booking not found.", 404)
        if booking["status"] not in ("pending", "confirmed"):
            raise RuleError("This booking is already " + booking["status"] + ".", 409)
        if booking["status"] == "confirmed":
            d.execute(
                "UPDATE rides SET free_seats = free_seats + 1 "
                "WHERE id = ?", (booking["ride_id"],))
        d.execute(
            "UPDATE bookings SET status = 'cancelled' WHERE id = ?",
            (booking_id,))
        d.execute(
            "INSERT INTO notifications (user_id, ride_id, message) "
            "VALUES (?, ?, ?)",
            (booking["driver_id"], booking["ride_id"],
             user["name"] + " cancelled their seat on your " +
             booking["area"] + " ride."))
        d.commit()
        return jsonify(message="Booking cancelled."), 200

    # ---------- US-14: driver cancels a ride ----------
    @app.post("/api/rides/<int:ride_id>/cancel")
    def cancel_ride(ride_id):
        user = require_login("driver")
        d = db.get_db()
        ride = d.execute(
            "SELECT * FROM rides WHERE id = ?", (ride_id,)).fetchone()
        if ride is None or ride["driver_id"] != user["id"]:
            raise RuleError("Ride not found.", 404)
        if ride["status"] != "active":
            raise RuleError("This ride is already " + ride["status"] + ".", 409)
        affected = d.execute(
            "SELECT id, passenger_id FROM bookings "
            "WHERE ride_id = ? AND status IN ('pending', 'confirmed')",
            (ride_id,)).fetchall()
        d.execute(
            "UPDATE rides SET status = 'cancelled' WHERE id = ?", (ride_id,))
        d.execute(
            "UPDATE bookings SET status = 'cancelled' "
            "WHERE ride_id = ? AND status IN ('pending', 'confirmed')",
            (ride_id,))
        for b in affected:
            d.execute(
                "INSERT INTO notifications (user_id, ride_id, message) "
                "VALUES (?, ?, ?)",
                (b["passenger_id"], ride_id,
                 "The " + ride["area"] + " ride on " +
                 ride["departure_time"].replace("T", " ") +
                 " was cancelled by the driver."))
        d.commit()
        return jsonify(message="Ride cancelled.",
                       notified=len(affected)), 200

    # ---------- US-16: notifications ----------
    @app.get("/api/notifications")
    def my_notifications():
        user = require_login()
        rows = db.get_db().execute(
            "SELECT id, message, is_read, created_at FROM notifications "
            "WHERE user_id = ? ORDER BY id DESC", (user["id"],)).fetchall()
        return jsonify([{
            "id": r["id"], "message": r["message"],
            "is_read": bool(r["is_read"]), "created_at": r["created_at"],
        } for r in rows])

    @app.post("/api/notifications/read")
    def read_notifications():
        user = require_login()
        d = db.get_db()
        d.execute(
            "UPDATE notifications SET is_read = 1 WHERE user_id = ?",
            (user["id"],))
        d.commit()
        return jsonify(message="Notifications marked as read.")

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
