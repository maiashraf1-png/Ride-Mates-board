Feature: RideMates rides and bookings

  Scenario: Passenger sees the areas list
    Given the RideMates app is running
    When the passenger opens the areas list
    Then the list contains "Nasr City"

  Scenario: Passenger cannot publish a ride
    Given the RideMates app is running
    And a logged-in passenger
    When the passenger tries to publish a ride
    Then the response status is 403

  Scenario: Driver publishes a ride
    Given the RideMates app is running
    And a logged-in driver
    When the driver publishes a ride
    Then the response status is 201

  Scenario: Booking is confirmed by the driver
    Given the RideMates app is running
    And a logged-in driver
    And a logged-in passenger
    And the driver has published a ride
    When the passenger books the ride
    And the driver confirms the booking
    Then the passenger sees the booking as "confirmed"
    