"""
operations.py - INSERT / UPDATE / DELETE operations and the transactions.

The values reaching these functions have already been validated by
validation.py (see main.py). All statements are parameterized.

Single-statement operations use db.execute(), which commits on success and
rolls back on error. The multi-step operations manage their transaction
explicitly with conn.commit() / conn.rollback().
"""

import calendar
from datetime import date, timedelta
from decimal import Decimal

import psycopg2

from db import execute, fetch_all, fetch_one
from validation import ValidationError

DAY_PASS = "Day Pass"


# ---------------------------------------------------------------------------
# Simple DML (one statement = one transaction)
# ---------------------------------------------------------------------------

def add_member(conn, first_name, last_name, birth_date, phone, email):
    """INSERT a member; JoinDate gets its DEFAULT (CURRENT_TIMESTAMP)."""
    _, row = execute(conn, """
        INSERT INTO Members (FirstName, LastName, DateOfBirth, PhoneNr, Email)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING MemberID""", (first_name, last_name, birth_date, phone, email))
    return row[0]


def update_member_contact(conn, member_id, phone, email):
    count, _ = execute(conn, """
        UPDATE Members SET PhoneNr = %s, Email = %s
        WHERE MemberID = %s""", (phone, email, member_id))
    return count


def book_class(conn, member_id, class_id):
    """INSERT a booking; BookingDate gets its DEFAULT (CURRENT_TIMESTAMP)."""
    _, row = execute(conn, """
        INSERT INTO ClassBookings (MemberID, ClassID)
        VALUES (%s, %s)
        RETURNING BookingID""", (member_id, class_id))
    return row[0]


def cancel_booking(conn, booking_id):
    count, _ = execute(conn, "DELETE FROM ClassBookings WHERE BookingID = %s", (booking_id,))
    return count


def add_equipment(conn, name, category):
    _, row = execute(conn, """
        INSERT INTO Equipment (EquipmentName, Category)
        VALUES (%s, %s)
        RETURNING EquipmentID""", (name, category))
    return row[0]


def update_membership_fee(conn, type_id, new_fee):
    count, _ = execute(conn, """
        UPDATE MembershipTypes SET MonthlyFee = %s
        WHERE MembershipTypeID = %s""", (new_fee, type_id))
    return count


# ---------------------------------------------------------------------------
# Helpers for subscriptions
# ---------------------------------------------------------------------------

def add_months(start, months):
    """start + months, keeping the day when possible (Jan 31 + 1 month = Feb 28)."""
    month_index = start.month - 1 + months
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def subscription_terms(type_name, monthly_fee, start, months):
    """
    Return (end_date, amount) for a new subscription.
    A Day Pass lasts one day and costs the fee once; the other plans last
    `months` months and cost MonthlyFee x months.
    """
    if type_name == DAY_PASS:
        return start + timedelta(days=1), Decimal(monthly_fee)
    return add_months(start, months), Decimal(monthly_fee) * months


def overlapping_active_subscriptions(conn, member_id, start, end):
    """
    Active subscriptions of the member that share at least one day with the
    period [start, end). EndDate is the first day that is not covered, so a
    subscription may start on the day the previous one ends.
    """
    return fetch_all(conn, """
        SELECT S.SubscriptionID AS sub_id, MT.TypeName AS plan, S.StartDate AS start_date,
               S.EndDate AS end_date
        FROM Subscriptions S
        JOIN MembershipTypes MT ON MT.MembershipTypeID = S.MembershipTypeID
        WHERE S.MemberID = %s AND S.Status = 'Active'
          AND S.StartDate < %s AND S.EndDate > %s
        ORDER BY S.StartDate""", (member_id, end, start))


def check_no_future_overlap(start, overlapping):
    """
    Domain rule: a plan that starts today may replace the current one, but a
    plan bought for later must not overlap another one. Otherwise the current
    plan would be cancelled now and the member would have no plan until then.
    """
    if overlapping and start > date.today():
        raise ValidationError(
            f"The member already has an active subscription until {overlapping[-1][3]}. "
            "Start the new one on or after that date, or start it today to replace it.")


# ---------------------------------------------------------------------------
# TRANSACTION 1: buy / renew a subscription
# ---------------------------------------------------------------------------

def purchase_subscription(conn, member_id, type_id, start, months, payment_method):
    """
    One transaction with several dependent steps:
      1. read the plan's fee (row locked with FOR SHARE so it cannot change meanwhile);
      2. cancel the member's active subscriptions that overlap the new one
         (only if it starts today, see check_no_future_overlap);
      3. INSERT the new subscription and get its ID (RETURNING);
      4. INSERT the payment for that subscription (amount = fee x months).
    If every step succeeds -> commit(). If any step fails -> rollback(),
    so there can never be a subscription without its payment.
    """
    try:
        with conn.cursor() as cur:
            # Step 1
            cur.execute("""
                SELECT TypeName, MonthlyFee FROM MembershipTypes
                WHERE MembershipTypeID = %s
                FOR SHARE""", (type_id,))
            plan = cur.fetchone()
            if plan is None:
                raise ValidationError(f"There is no membership type with ID {type_id}.")
            type_name, fee = plan
            end, amount = subscription_terms(type_name, fee, start, months)
            if amount <= 10:  # same rule as CHECK (Amount > 10)
                raise ValidationError(f"The payment would be {amount}, but payments must be over 10.")

            # Step 2
            cur.execute("""
                UPDATE Subscriptions SET Status = 'Cancelled'
                WHERE MemberID = %s AND Status = 'Active'
                  AND StartDate < %s AND EndDate > %s
                RETURNING SubscriptionID, MembershipTypeID, StartDate, EndDate""",
                (member_id, end, start))
            overlapping = sorted(cur.fetchall(), key=lambda row: row[3])
            check_no_future_overlap(start, overlapping)  # an error here is rolled back
            cancelled = [row[0] for row in overlapping]

            # Step 3
            cur.execute("""
                INSERT INTO Subscriptions (MemberID, MembershipTypeID, StartDate, EndDate, Status)
                VALUES (%s, %s, %s, %s, 'Active')
                RETURNING SubscriptionID""", (member_id, type_id, start, end))
            subscription_id = cur.fetchone()[0]

            # Step 4
            cur.execute("""
                INSERT INTO Payments (SubscriptionID, Amount, PaymentMethod)
                VALUES (%s, %s, %s)
                RETURNING PaymentID""", (subscription_id, amount, payment_method))
            payment_id = cur.fetchone()[0]

        conn.commit()
    except Exception:
        conn.rollback()
        raise

    return {"subscription_id": subscription_id, "payment_id": payment_id,
            "plan": type_name, "start": start, "end": end, "amount": amount,
            "cancelled": cancelled}


# ---------------------------------------------------------------------------
# TRANSACTION 2: expire overdue subscriptions + clean up their bookings
# (Part 1 Req 9 and Req 10 executed together)
# ---------------------------------------------------------------------------

def expire_overdue_subscriptions(conn):
    """
    1. mark as 'Expired' every 'Active' subscription that reached its EndDate;
    2. delete the bookings for UPCOMING classes that are not covered by an
       active subscription on the day of the class (the same rule as when a
       class is booked). Past bookings are kept as history.
    Both steps are committed together or not at all.
    """
    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE Subscriptions SET Status = 'Expired'
                WHERE Status = 'Active' AND EndDate <= CURRENT_DATE
                RETURNING SubscriptionID, MemberID""")
            expired = cur.fetchall()

            cur.execute("""
                DELETE FROM ClassBookings CB
                USING Classes C
                WHERE C.ClassID = CB.ClassID
                  AND C.ScheduleTime > CURRENT_TIMESTAMP
                  AND NOT EXISTS (SELECT 1 FROM Subscriptions S
                                  WHERE S.MemberID = CB.MemberID
                                    AND S.Status = 'Active'
                                    AND S.StartDate <= C.ScheduleTime::date
                                    AND S.EndDate > C.ScheduleTime::date)
                RETURNING CB.BookingID, CB.MemberID, C.ClassName""")
            removed = cur.fetchall()
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return expired, removed


# ---------------------------------------------------------------------------
# TRANSACTION 3: delete a member together with their bookings
# ---------------------------------------------------------------------------

def delete_member(conn, member_id):
    """Delete the member's bookings, then the member: both or neither."""
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM ClassBookings WHERE MemberID = %s", (member_id,))
            bookings = cur.rowcount
            cur.execute("DELETE FROM Members WHERE MemberID = %s", (member_id,))
            members = cur.rowcount
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return members, bookings


# ---------------------------------------------------------------------------
# Rollback demonstration
# ---------------------------------------------------------------------------

def rollback_demo(conn, member_id, type_id):
    """
    Show what rollback() does: step 1 inserts a subscription, step 2 inserts
    a payment of 5.00, which breaks CHECK (Amount > 10). Python validation is
    skipped ON PURPOSE here, so the database constraint is the one that stops
    it. Because both steps are in the same transaction, the subscription
    from step 1 is undone as well.
    """
    count_sql = "SELECT COUNT(*) FROM Subscriptions WHERE MemberID = %s"
    before = fetch_one(conn, count_sql, (member_id,))[0]
    steps = []
    error = None
    new_id = None
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO Subscriptions (MemberID, MembershipTypeID, StartDate, EndDate, Status)
                VALUES (%s, %s, CURRENT_DATE, CURRENT_DATE + 30, 'Active')
                RETURNING SubscriptionID""", (member_id, type_id))
            new_id = cur.fetchone()[0]
            steps.append(f"Step 1 OK: subscription {new_id} inserted (not committed yet)")

            cur.execute("""
                INSERT INTO Payments (SubscriptionID, Amount, PaymentMethod)
                VALUES (%s, %s, 'Cash')""", (new_id, Decimal("5.00")))
            steps.append("Step 2 OK: payment inserted")
        conn.commit()
        steps.append("commit() - both rows saved")
    except psycopg2.Error as e:
        conn.rollback()
        error = e
        steps.append("Step 2 FAILED -> rollback() called")

    after = fetch_one(conn, count_sql, (member_id,))[0]
    still_there = fetch_one(conn, "SELECT 1 FROM Subscriptions WHERE SubscriptionID = %s",
                            (new_id,)) is not None if new_id else False
    return {"steps": steps, "error": error, "before": before, "after": after,
            "new_id": new_id, "still_there": still_there}
