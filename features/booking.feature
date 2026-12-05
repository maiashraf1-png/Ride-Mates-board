Feature: Booking a seat

  Background:
    Given the RideMates app is running
    And a logged-in driver
    And a logged-in passenger
    And the driver has published a ride

  Scenario: Passenger books a ride successfully
    When the passenger books the ride
    Then the response status is 201
    And the passenger sees the booking as "pending"

  Scenario: Driver cannot book their own ride
    When the driver tries to book their own ride
    Then the response status is 403

  Scenario: Phone is shown only after confirmation
    When the passenger books the ride
    Then the driver phone is hidden
    When the driver confirms the booking
    Then the driver phone is shown

  Scenario Outline: Cancelling a booking keeps the seats correct
    When the passenger books the ride
    And the driver chooses to "<action>" the booking
    And the passenger cancels the booking
    Then the ride has 2 free seats

    Examples:
      | action  |
      | confirm |
      | wait    |

  Scenario: Cancelled ride disappears from search
    When the driver cancels the ride
    Then the search shows no rides