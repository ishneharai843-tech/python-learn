"""
Meeting Room Scheduling System
--------------------------------
This program demonstrates a simple Object-Oriented Programming (OOP) design
for scheduling a shared meeting room.

Classes used:
1. User
2. Booking
3. MeetingRoom

The system prevents time conflicts and allows users to:
1. Add a booking
2. View all bookings
3. Exit
"""

from datetime import datetime


class User:
    """
    Represents a user who can make a booking.
    Encapsulation:
    - _name is kept private and accessed using get_name().
    """

    def __init__(self, name):
        self._name = name

    def get_name(self):
        return self._name


class Booking:
    """
    Represents a single meeting room booking.
    Stores:
    - user
    - booking_date
    - start_time
    - end_time
    """

    def __init__(self, user, booking_date, start_time, end_time):
        self._user = user
        self._booking_date = booking_date
        self._start_time = start_time
        self._end_time = end_time

    def get_user(self):
        return self._user

    def get_booking_date(self):
        return self._booking_date

    def get_start_time(self):
        return self._start_time

    def get_end_time(self):
        return self._end_time

    def __str__(self):
        """
        String format used when displaying booking details.
        """
        return (
            f"User: {self._user.get_name()} | "
            f"Date: {self._booking_date} | "
            f"Time: {self._start_time}-{self._end_time}"
        )


class MeetingRoom:
    """
    Represents a meeting room.
    Stores:
    - room_name
    - bookings (a list of Booking objects)
    """

    def __init__(self, room_name):
        self._room_name = room_name
        self._bookings = []

    def add_booking(self, new_booking):
        """
        Adds a booking only if there is no conflict.
        Returns a message to inform success or rejection.
        """
        if self.check_conflict(new_booking):
            return "Booking rejected: This time slot overlaps with an existing booking."

        self._bookings.append(new_booking)
        return "Booking added successfully."

    def check_conflict(self, new_booking):
        """
        Checks if new_booking overlaps with any existing booking on the same date.

        Overlap rule:
        A and B overlap if:
            new_start < existing_end and new_end > existing_start
        """
        for existing_booking in self._bookings:
            # Compare only bookings on the same date
            if existing_booking.get_booking_date() == new_booking.get_booking_date():
                new_start = convert_time_to_minutes(new_booking.get_start_time())
                new_end = convert_time_to_minutes(new_booking.get_end_time())
                existing_start = convert_time_to_minutes(existing_booking.get_start_time())
                existing_end = convert_time_to_minutes(existing_booking.get_end_time())

                # Check for overlap between time intervals
                if new_start < existing_end and new_end > existing_start:
                    return True

        return False

    def display_bookings(self):
        """
        Displays all confirmed bookings in the room.
        """
        print(f"\nConfirmed bookings for room: {self._room_name}")

        if len(self._bookings) == 0:
            print("No bookings found.")
            return

        # Sort bookings by date and start time for easier reading
        sorted_bookings = sorted(
            self._bookings,
            key=lambda booking: (
                booking.get_booking_date(),
                convert_time_to_minutes(booking.get_start_time()),
            ),
        )

        for booking in sorted_bookings:
            print(booking)


def is_valid_date(date_text):
    """
    Validates date in YYYY-MM-DD format.
    Returns True if valid, otherwise False.
    """
    try:
        datetime.strptime(date_text, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def is_valid_time(time_text):
    """
    Validates time in HH:MM (24-hour) format.
    Returns True if valid, otherwise False.
    """
    try:
        datetime.strptime(time_text, "%H:%M")
        return True
    except ValueError:
        return False


def convert_time_to_minutes(time_text):
    """
    Converts HH:MM into total minutes from 00:00.
    Example: "09:30" -> 570
    """
    hour_text, minute_text = time_text.split(":")
    return int(hour_text) * 60 + int(minute_text)


def get_booking_input():
    """
    Collects and validates booking data from the user.
    Returns a tuple:
    (name, booking_date, start_time, end_time)
    or None if any value is invalid.
    """
    name = input("Enter user name: ").strip()
    if name == "":
        print("Invalid input: Name cannot be empty.")
        return None

    booking_date = input("Enter booking date (YYYY-MM-DD): ").strip()
    if not is_valid_date(booking_date):
        print("Invalid date format. Please use YYYY-MM-DD.")
        return None

    start_time = input("Enter start time (HH:MM, 24-hour): ").strip()
    if not is_valid_time(start_time):
        print("Invalid start time format. Please use HH:MM.")
        return None

    end_time = input("Enter end time (HH:MM, 24-hour): ").strip()
    if not is_valid_time(end_time):
        print("Invalid end time format. Please use HH:MM.")
        return None

    if convert_time_to_minutes(end_time) <= convert_time_to_minutes(start_time):
        print("Invalid time range: End time must be after start time.")
        return None

    return name, booking_date, start_time, end_time


def main():
    """
    Main menu loop for the Meeting Room Scheduling System.
    """
    meeting_room = MeetingRoom("Room A")

    while True:
        print("\n=== Meeting Room Scheduling System ===")
        print("1. Add Booking")
        print("2. View Bookings")
        print("3. Exit")

        choice = input("Choose an option (1-3): ").strip()

        if choice == "1":
            booking_data = get_booking_input()
            if booking_data is None:
                continue

            name, booking_date, start_time, end_time = booking_data
            user = User(name)
            booking = Booking(user, booking_date, start_time, end_time)

            result_message = meeting_room.add_booking(booking)
            print(result_message)

        elif choice == "2":
            meeting_room.display_bookings()

        elif choice == "3":
            print("Exiting program. Goodbye!")
            break

        else:
            print("Invalid choice. Please enter 1, 2, or 3.")


if __name__ == "__main__":
    main()
