"""
validation.py - checks done in Python BEFORE data is sent to the database.

The rules mirror the constraints of 01_DDL_postgres.sql:
  NOT NULL            -> required()
  VARCHAR(n)          -> max length in required() / email() / phone()
  DATE / DECIMAL      -> parse_date() / parse_money()
  CHECK (MonthlyFee > 0), CHECK (Amount > 10)        -> parse_money(min_value=...)
  CHECK (Status IN ...), CHECK (PaymentMethod IN ...) -> choice()
  CHECK (EndDate > StartDate)                        -> check_period()
  UNIQUE (Email), UNIQUE (MemberID, ClassID)         -> email_in_use(), already_booked()
  FOREIGN KEY                                        -> *_exists()
plus a few domain rules (age, booking only future classes that are covered
by an active subscription).

Every parse/check function either returns the cleaned value or raises
ValidationError with a message for the user. The database is still the
final protection: its constraints stay in place.
"""

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from db import fetch_one

# Allowed values, identical to the CHECK constraints in the DDL.
SUBSCRIPTION_STATUSES = ("Active", "Expired", "Cancelled")
PAYMENT_METHODS = ("Credit Card", "Cash", "Bank Transfer")

EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")
PHONE_PATTERN = re.compile(r"^\+?[0-9]{10,15}$")

MIN_MEMBER_AGE = 14          # domain rule: the gym accepts members from 14 years old
MAX_DECIMAL_10_2 = Decimal("99999999.99")  # largest value of DECIMAL(10, 2)


class ValidationError(Exception):
    """Raised when a value entered by the user is not valid."""


# ---------------------------------------------------------------------------
# Checks on a single value (no database needed)
# ---------------------------------------------------------------------------

def required(value, field, max_length):
    """NOT NULL + VARCHAR(max_length): the text must not be empty or too long."""
    value = value.strip()
    if not value:
        raise ValidationError(f"{field} is required.")
    if len(value) > max_length:
        raise ValidationError(f"{field} can have at most {max_length} characters.")
    return value


def person_name(value, field):
    """First/last name: required, max 50 characters, letters, spaces, - and '."""
    value = required(value, field, 50)
    if not re.fullmatch(r"[^\W\d_]+([ '\-][^\W\d_]+)*", value):
        raise ValidationError(f"{field} can contain only letters, spaces, '-' and \"'\".")
    return value


def email(value, max_length=50):
    """Email: required, valid format, max length of the column."""
    value = required(value, "Email", max_length).lower()
    if not EMAIL_PATTERN.match(value):
        raise ValidationError("Email must look like name@domain.com.")
    return value


def phone(value):
    """Phone: 10 to 15 digits, an optional + in front (fits VARCHAR(20))."""
    value = re.sub(r"[ .\-]", "", value.strip())  # allow 0721 111 222 / 0721-111-222
    if not value:
        raise ValidationError("Phone number is required.")
    if not PHONE_PATTERN.match(value):
        raise ValidationError("Phone number must have 10-15 digits (an optional + in front).")
    return value


def parse_int(value, field, min_value=None, max_value=None):
    """Whole number, optionally inside [min_value, max_value]."""
    try:
        number = int(value.strip())
    except ValueError:
        raise ValidationError(f"{field} must be a whole number.") from None
    if min_value is not None and number < min_value:
        raise ValidationError(f"{field} must be at least {min_value}.")
    if max_value is not None and number > max_value:
        raise ValidationError(f"{field} must be at most {max_value}.")
    return number


def parse_money(value, field, min_value):
    """DECIMAL(10, 2) strictly greater than min_value (mirrors the CHECK rules)."""
    try:
        amount = Decimal(value.strip().replace(",", "."))
    except InvalidOperation:
        raise ValidationError(f"{field} must be a number, e.g. 150 or 99.50.") from None
    if not amount.is_finite():
        raise ValidationError(f"{field} must be a number.")
    if amount.as_tuple().exponent < -2:
        raise ValidationError(f"{field} can have at most 2 decimals.")
    if amount <= min_value:
        raise ValidationError(f"{field} must be greater than {min_value}.")
    if amount > MAX_DECIMAL_10_2:
        raise ValidationError(f"{field} is too large (max {MAX_DECIMAL_10_2}).")
    return amount.quantize(Decimal("0.01"))  # 35 -> 35.00, like DECIMAL(10, 2)


def parse_date(value, field):
    """Date in the format YYYY-MM-DD."""
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ValidationError(f"{field} must be a valid date in the format YYYY-MM-DD.") from None


def birth_date(value):
    """Date of birth is optional (NULL allowed); if given it must be realistic."""
    if not value.strip():
        return None
    born = parse_date(value, "Date of birth")
    today = date.today()
    if born > today:
        raise ValidationError("Date of birth cannot be in the future.")
    if born.year < 1900:
        raise ValidationError("Date of birth must be after 1900.")
    age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    if age < MIN_MEMBER_AGE:
        raise ValidationError(f"Members must be at least {MIN_MEMBER_AGE} years old.")
    return born


def choice(value, allowed, field):
    """The value must be one of the allowed values (like CHECK ... IN (...))."""
    for option in allowed:
        if value.strip().lower() == option.lower():
            return option
    raise ValidationError(f"{field} must be one of: {', '.join(allowed)}.")


def check_period(start, end):
    """CHECK (EndDate > StartDate)."""
    if end <= start:
        raise ValidationError("The end date must be after the start date.")


def subscription_start(value):
    """A new subscription can start today or later, at most one year ahead."""
    start = parse_date(value, "Start date") if value.strip() else date.today()
    today = date.today()
    if start < today:
        raise ValidationError("A new subscription cannot start in the past.")
    if (start - today).days > 365:
        raise ValidationError("A new subscription can start at most one year from today.")
    return start


# ---------------------------------------------------------------------------
# Checks that need the database (foreign keys and domain rules)
# ---------------------------------------------------------------------------

def member_exists(conn, member_id):
    row = fetch_one(conn, "SELECT FirstName || ' ' || LastName FROM Members WHERE MemberID = %s",
                    (member_id,))
    if row is None:
        raise ValidationError(f"There is no member with ID {member_id}.")
    return row[0]


def membership_type_exists(conn, type_id):
    row = fetch_one(conn,
                    "SELECT TypeName, MonthlyFee FROM MembershipTypes WHERE MembershipTypeID = %s",
                    (type_id,))
    if row is None:
        raise ValidationError(f"There is no membership type with ID {type_id}.")
    return row  # (TypeName, MonthlyFee)


def class_exists(conn, class_id):
    row = fetch_one(conn, "SELECT ClassName, ScheduleTime FROM Classes WHERE ClassID = %s",
                    (class_id,))
    if row is None:
        raise ValidationError(f"There is no class with ID {class_id}.")
    return row  # (ClassName, ScheduleTime)


def booking_exists(conn, booking_id):
    row = fetch_one(conn, """
        SELECT CB.MemberID, M.FirstName || ' ' || M.LastName, C.ClassName, C.ScheduleTime
        FROM ClassBookings CB
        JOIN Members M ON M.MemberID = CB.MemberID
        JOIN Classes C ON C.ClassID = CB.ClassID
        WHERE CB.BookingID = %s""", (booking_id,))
    if row is None:
        raise ValidationError(f"There is no booking with ID {booking_id}.")
    return row  # (MemberID, member name, class name, ScheduleTime)


def member_has_no_financial_history(conn, member_id):
    """Domain rule: members with subscriptions/payments are kept for the accounting history."""
    row = fetch_one(conn, """
        SELECT COUNT(DISTINCT S.SubscriptionID), COUNT(P.PaymentID)
        FROM Subscriptions S
        LEFT JOIN Payments P ON P.SubscriptionID = S.SubscriptionID
        WHERE S.MemberID = %s""", (member_id,))
    if row[0]:  # a payment always belongs to a subscription
        raise ValidationError(f"This member has {row[0]} subscription(s) and {row[1]} payment(s); "
                              "members with a payment history cannot be deleted.")


def email_in_use(conn, address, exclude_id=None):
    """UNIQUE (Email): stop before the database rejects a duplicate."""
    row = fetch_one(conn, "SELECT 1 FROM Members WHERE LOWER(Email) = %s AND MemberID <> %s",
                    (address.lower(), exclude_id or -1))
    if row is not None:
        raise ValidationError(f"The email {address} is already used by another member.")


def has_active_subscription(conn, member_id):
    """Domain rule: only members with a subscription that has not ended can book classes."""
    row = fetch_one(conn,
                    """SELECT 1 FROM Subscriptions
                       WHERE MemberID = %s AND Status = 'Active' AND EndDate > CURRENT_DATE""",
                    (member_id,))
    if row is None:
        raise ValidationError("This member has no valid active subscription, so they cannot book classes.")


def subscription_covers(conn, member_id, class_day):
    """
    Domain rule: the subscription must be valid on the day of the class.
    EndDate is the first day that is not covered (a Day Pass from Oct 31 to
    Nov 1 is valid only on Oct 31).
    """
    row = fetch_one(conn,
                    """SELECT 1 FROM Subscriptions
                       WHERE MemberID = %s AND Status = 'Active'
                         AND StartDate <= %s AND EndDate > %s""",
                    (member_id, class_day, class_day))
    if row is None:
        raise ValidationError(f"The member's subscription does not cover {class_day}, the day of this class.")


def class_is_upcoming(schedule_time, action="booked"):
    """Domain rule: a class can be booked / cancelled only before it starts."""
    if schedule_time <= datetime.now():
        raise ValidationError(f"This class has already taken place and cannot be {action}.")


def already_booked(conn, member_id, class_id):
    """UNIQUE (MemberID, ClassID): a member cannot book the same class twice."""
    row = fetch_one(conn, "SELECT BookingID FROM ClassBookings WHERE MemberID = %s AND ClassID = %s",
                    (member_id, class_id))
    if row is not None:
        raise ValidationError(f"The member already has this class booked (booking {row[0]}).")
