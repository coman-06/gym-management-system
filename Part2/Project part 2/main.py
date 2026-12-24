"""
main.py - console menu of the Gym Management System (Part II).

Run:  python main.py

The menu reads the user's input, validates it (validation.py), and then
calls the query / operation / report functions. Errors are caught for each
menu option, so one invalid value or database error never stops the program.
Type "cancel" at any prompt to go back to the menu.
"""

import sys
from datetime import date
from decimal import Decimal

import pandas as pd
import psycopg2

import operations as ops
import queries as q
import reports
import validation as v
from db import describe_db_error, fetch_all, get_connection
from validation import ValidationError

pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 20)


class Cancelled(Exception):
    """The user typed 'cancel'."""


# ---------------------------------------------------------------------------
# Input / output helpers
# ---------------------------------------------------------------------------

def ask(prompt, parse=lambda value: value):
    """Ask until parse() accepts the value. parse() raises ValidationError for bad input."""
    while True:
        raw = input(f"{prompt}: ")
        if raw.strip().lower() == "cancel":
            raise Cancelled()
        try:
            return parse(raw)
        except ValidationError as e:
            print(f"  ! {e}")


def confirm(prompt):
    answer = ask(f"{prompt} (y/n)", lambda value: v.choice(value, ("y", "n"), "Answer"))
    return answer == "y"


def show(result, empty_message="No results."):
    """Print (columns, rows) as a table."""
    columns, rows = result
    if not rows:
        print(f"  {empty_message}")
    else:
        print(pd.DataFrame(rows, columns=columns).to_string(index=False))
        print(f"  ({len(rows)} row(s))")


def title(text):
    print(f"\n--- {text} ---")


def ask_member(conn, prompt="Member ID"):
    """Ask for a member ID that exists (FOREIGN KEY check)."""
    def parse(raw):
        member_id = v.parse_int(raw, "Member ID", min_value=1)
        return member_id, v.member_exists(conn, member_id)
    member_id, name = ask(prompt, parse)
    print(f"  -> {name}")
    return member_id


def ask_membership_type(conn):
    show(q.list_membership_types(conn))

    def parse(raw):
        type_id = v.parse_int(raw, "Membership type ID", min_value=1)
        return type_id, v.membership_type_exists(conn, type_id)
    return ask("Membership type ID", parse)  # (type_id, (TypeName, MonthlyFee))


def parse_payment_method(raw):
    """Accept 1/2/3 or the name of the method (CHECK PaymentMethod IN (...))."""
    raw = raw.strip()
    if raw in ("1", "2", "3"):
        return v.PAYMENT_METHODS[int(raw) - 1]
    return v.choice(raw, v.PAYMENT_METHODS, "Payment method")


# ---------------------------------------------------------------------------
# 1-10: retrieving data
# ---------------------------------------------------------------------------

def search_members(conn):
    title("Search members")
    text = ask("Part of the name or email (Enter = all members)").strip()
    current_year = date.today().year
    year = ask("Born in or after year (Enter = any)",
               lambda raw: v.parse_int(raw, "Year", 1900, current_year) if raw.strip() else None)
    show(q.search_members(conn, text, year), "No member matches the search.")


def member_profile(conn):
    title("Member profile")
    member_id = ask_member(conn)
    show(q.member_details(conn, member_id))
    print("\nSubscriptions:")
    show(q.member_subscriptions(conn, member_id), "No subscriptions.")
    print("\nClass bookings:")
    show(q.member_bookings(conn, member_id), "No bookings.")


def top_spenders(conn):
    title("Members who spent more than an amount (Part 1 Req 1)")
    minimum = ask("Minimum total in RON (Enter = 100)",
                  lambda raw: v.parse_money(raw, "Minimum total", Decimal("0"))
                  if raw.strip() else Decimal("100"))
    show(q.top_spenders(conn, minimum), "No member spent that much.")


def class_schedule(conn):
    title("Class schedule with number of bookings")
    upcoming = confirm("Show only upcoming classes?")
    show(q.class_schedule(conn, upcoming), "No classes.")


def classes_without_bookings(conn):
    title("Classes with no bookings (Part 1 Req 2)")
    show(q.classes_without_bookings(conn), "Every class has at least one booking.")


def members_with_plan(conn):
    title("Members with an active plan of a type (Part 1 Req 3)")
    type_id, (type_name, _) = ask_membership_type(conn)
    print(f"\nMembers with an active {type_name} subscription:")
    show(q.members_with_active_plan(conn, type_id), "None.")


def revenue_by_type(conn):
    title("Revenue statistics per membership type (Part 1 Req 7)")
    status = ask("Subscription status - Active / Expired / Cancelled (Enter = Active)",
                 lambda raw: v.choice(raw, v.SUBSCRIPTION_STATUSES, "Status")
                 if raw.strip() else "Active")
    show(q.revenue_by_membership_type(conn, status), f"No {status} subscriptions with payments.")


def members_without_bookings(conn):
    title("Members who never booked a class (Part 1 Req 8)")
    show(q.members_without_bookings(conn), "Every member has booked at least one class.")


def trainers(conn):
    title("Trainers and their specializations")
    spec = ask("Filter by specialization, e.g. Yoga (Enter = all)").strip() or None
    show(q.trainers_with_specializations(conn, spec), "No trainer has this specialization.")


def equipment(conn):
    title("Equipment by category (Part 1 Req 5)")
    columns, rows = q.list_equipment_categories(conn)
    show((columns, rows))
    categories = [row[0] for row in rows]
    category = ask("Category", lambda raw: v.choice(raw, categories, "Category"))
    show(q.equipment_by_category(conn, category))


# ---------------------------------------------------------------------------
# 11-17: changing data (INSERT / UPDATE / DELETE)
# ---------------------------------------------------------------------------

def register_member(conn):
    title("Register a new member (INSERT)")
    first = ask("First name", lambda raw: v.person_name(raw, "First name"))
    last = ask("Last name", lambda raw: v.person_name(raw, "Last name"))
    born = ask("Date of birth YYYY-MM-DD (Enter = skip)", v.birth_date)
    phone = ask("Phone number", v.phone)

    def parse_email(raw):
        address = v.email(raw, max_length=50)
        v.email_in_use(conn, address)
        return address
    address = ask("Email", parse_email)

    member_id = ops.add_member(conn, first, last, born, phone, address)
    print(f"Member registered with ID {member_id}.")


def update_member(conn):
    title("Update a member's phone and email (UPDATE)")
    member_id = ask_member(conn)
    _, rows = q.member_details(conn, member_id)
    current = rows[0]
    current_phone, current_email = current[4], current[5]

    new_phone = ask(f"New phone (Enter = keep {current_phone})",
                    lambda raw: v.phone(raw) if raw.strip() else current_phone)

    def parse_email(raw):
        if not raw.strip():
            return current_email
        address = v.email(raw, max_length=50)
        v.email_in_use(conn, address, exclude_id=member_id)
        return address
    new_email = ask(f"New email (Enter = keep {current_email})", parse_email)

    if (new_phone, new_email) == (current_phone, current_email):
        print("Nothing changed.")
        return
    ops.update_member_contact(conn, member_id, new_phone, new_email)
    print("Contact details updated.")


def delete_member(conn):
    title("Delete a member (DELETE, transaction)")
    member_id = ask_member(conn)
    v.member_has_no_financial_history(conn, member_id)
    _, bookings = q.member_bookings(conn, member_id)
    if not confirm(f"Delete member {member_id} and their {len(bookings)} booking(s)?"):
        raise Cancelled()
    deleted, removed = ops.delete_member(conn, member_id)
    print(f"Deleted {deleted} member and {removed} booking(s).")


def book_class(conn):
    title("Book a class (INSERT)")
    member_id = ask_member(conn)
    v.has_active_subscription(conn, member_id)

    print("\nUpcoming classes:")
    show(q.class_schedule(conn, True), "There are no upcoming classes.")

    def parse_class(raw):
        class_id = v.parse_int(raw, "Class ID", min_value=1)
        class_name, starts_at = v.class_exists(conn, class_id)
        v.class_is_upcoming(starts_at)
        v.subscription_covers(conn, member_id, starts_at.date())
        v.already_booked(conn, member_id, class_id)
        return class_id, class_name, starts_at
    class_id, class_name, starts_at = ask("Class ID", parse_class)

    booking_id = ops.book_class(conn, member_id, class_id)
    print(f"Booking {booking_id} created: {class_name} on {starts_at:%Y-%m-%d %H:%M}.")


def cancel_booking(conn):
    title("Cancel a booking (DELETE)")
    member_id = ask_member(conn)
    show(q.member_bookings(conn, member_id), "This member has no bookings.")

    def parse_booking(raw):
        booking_id = v.parse_int(raw, "Booking ID", min_value=1)
        owner_id, name, class_name, starts_at = v.booking_exists(conn, booking_id)
        if owner_id != member_id:
            raise ValidationError(f"Booking {booking_id} belongs to another member.")
        v.class_is_upcoming(starts_at, "cancelled")  # past bookings stay as attendance history
        return booking_id, name, class_name, starts_at
    booking_id, name, class_name, starts_at = ask("Booking ID", parse_booking)

    if confirm(f"Cancel {name}'s booking for {class_name} on {starts_at:%Y-%m-%d %H:%M}?"):
        ops.cancel_booking(conn, booking_id)
        print("Booking cancelled.")
    else:
        raise Cancelled()


def add_equipment(conn):
    title("Add equipment (INSERT)")
    name = ask("Equipment name", lambda raw: v.required(raw, "Equipment name", 100))
    _, rows = q.list_equipment_categories(conn)
    existing = [row[0] for row in rows]
    print(f"  Existing categories: {', '.join(existing)}")

    def parse_category(raw):
        category = v.required(raw, "Category", 50)
        for known in existing:  # reuse the existing spelling, e.g. "cardio" -> "Cardio"
            if known.lower() == category.lower():
                return known
        return category
    category = ask("Category", parse_category)
    equipment_id = ops.add_equipment(conn, name, category)
    print(f"Equipment added with ID {equipment_id}.")


def change_fee(conn):
    title("Change a membership fee (UPDATE)")
    type_id, (type_name, old_fee) = ask_membership_type(conn)
    # CHECK (MonthlyFee > 0) in the database. Because a one-month payment equals
    # the fee and payments must be > 10 (CHECK Amount > 10), the fee must be > 10.
    new_fee = ask(f"New monthly fee for {type_name} (now {old_fee})",
                  lambda raw: v.parse_money(raw, "Monthly fee", Decimal("10")))
    ops.update_membership_fee(conn, type_id, new_fee)
    print(f"{type_name}: fee changed from {old_fee} to {new_fee}.")


# ---------------------------------------------------------------------------
# 18-20: transactions
# ---------------------------------------------------------------------------

def buy_subscription(conn):
    title("Buy / renew a subscription (TRANSACTION: subscription + payment)")
    member_id = ask_member(conn)
    type_id, (type_name, fee) = ask_membership_type(conn)

    if type_name == ops.DAY_PASS:
        months = 1
    else:
        months = ask("Number of months (1-24)", lambda raw: v.parse_int(raw, "Months", 1, 24))
    start = ask("Start date YYYY-MM-DD (Enter = today)", v.subscription_start)
    end, amount = ops.subscription_terms(type_name, fee, start, months)
    v.check_period(start, end)
    _, overlapping = ops.overlapping_active_subscriptions(conn, member_id, start, end)
    ops.check_no_future_overlap(start, overlapping)
    if amount <= 10:
        raise ValidationError(f"The payment would be {amount}; payments must be over 10 RON.")

    print("  Payment method: 1 = Credit Card, 2 = Cash, 3 = Bank Transfer")
    method = ask("Payment method", parse_payment_method)

    print(f"\n  Plan: {type_name}, {start} -> {end}, amount {amount} RON, paid by {method}")
    for sub_id, plan, sub_start, sub_end in overlapping:
        print(f"  Active subscription {sub_id} ({plan}, {sub_start} -> {sub_end}) will be CANCELLED.")
    if not confirm("Confirm the purchase?"):
        raise Cancelled()

    result = ops.purchase_subscription(conn, member_id, type_id, start, months, method)
    print(f"Committed: subscription {result['subscription_id']} and payment "
          f"{result['payment_id']} ({result['amount']} RON).")
    if result["cancelled"]:
        print(f"Cancelled previous subscription(s): {result['cancelled']}")


def expire_subscriptions(conn):
    title("Expire overdue subscriptions and remove their upcoming bookings (TRANSACTION)")
    overdue = fetch_all(conn, """
        SELECT S.SubscriptionID AS sub_id, M.FirstName || ' ' || M.LastName AS member,
               S.EndDate AS end_date
        FROM Subscriptions S JOIN Members M ON M.MemberID = S.MemberID
        WHERE S.Status = 'Active' AND S.EndDate <= CURRENT_DATE
        ORDER BY S.EndDate""")
    show(overdue, "No overdue subscriptions.")
    if overdue[1] and not confirm("Mark these as Expired and clean up bookings?"):
        raise Cancelled()
    expired, removed = ops.expire_overdue_subscriptions(conn)
    print(f"Committed: {len(expired)} subscription(s) expired, "
          f"{len(removed)} upcoming booking(s) removed.")
    for booking_id, member_id, class_name in removed:
        print(f"  removed booking {booking_id} (member {member_id}, {class_name})")


def rollback_demo(conn):
    title("Rollback demonstration")
    print("Step 1 inserts a subscription, step 2 inserts a payment of 5.00 RON,")
    print("which breaks CHECK (Amount > 10). Python validation is skipped on purpose.")
    member_id = ask_member(conn)
    result = ops.rollback_demo(conn, member_id, type_id=1)
    for step in result["steps"]:
        print(f"  {step}")
    if result["error"] is not None:
        print(f"  Database said: {describe_db_error(result['error'])}")
    print(f"  Subscriptions of member {member_id}: before = {result['before']}, "
          f"after = {result['after']}")
    if result["new_id"]:
        state = "still exists" if result["still_there"] else "does not exist anymore"
        print(f"  Subscription {result['new_id']} from step 1 {state}.")


# ---------------------------------------------------------------------------
# 21: analysis and report
# ---------------------------------------------------------------------------

def analysis_report(conn):
    title("Revenue and activity analysis (pandas) + CSV export")
    results = reports.run_analysis(conn)

    print("\nKey indicators:")
    for name, value in results["kpis"].items():
        print(f"  {name:<22}{value}")

    print("\nRevenue per month and membership type (RON):")
    print(results["pivot"].to_string())
    print("\nRevenue per payment method:")
    print(results["methods"].to_string(index=False))
    print("\nClass occupancy per trainer:")
    print(results["classes"].to_string(index=False))
    print("\nTop 10 members by total spent:")
    print(results["ranking"].to_string(index=False))
    print("\nSpending per age group:")
    print(results["age_groups"].to_string(index=False))

    print("\nSaved reports:")
    for path in results["files"]:
        print(f"  {path}")


# ---------------------------------------------------------------------------
# Menu
# ---------------------------------------------------------------------------

MENU = [
    ("Retrieve data", [
        ("1", "Search members by name / email / birth year", search_members),
        ("2", "Member profile (subscriptions, payments, bookings)", member_profile),
        ("3", "Members who spent more than an amount", top_spenders),
        ("4", "Class schedule with number of bookings", class_schedule),
        ("5", "Classes with no bookings", classes_without_bookings),
        ("6", "Members with an active plan of a given type", members_with_plan),
        ("7", "Revenue statistics per membership type", revenue_by_type),
        ("8", "Members who never booked a class", members_without_bookings),
        ("9", "Trainers and specializations", trainers),
        ("10", "Equipment by category", equipment),
    ]),
    ("Change data", [
        ("11", "Register a new member", register_member),
        ("12", "Update a member's phone / email", update_member),
        ("13", "Delete a member", delete_member),
        ("14", "Book a class", book_class),
        ("15", "Cancel a booking", cancel_booking),
        ("16", "Add equipment", add_equipment),
        ("17", "Change a membership fee", change_fee),
    ]),
    ("Transactions", [
        ("18", "Buy / renew a subscription (subscription + payment)", buy_subscription),
        ("19", "Expire overdue subscriptions and clean up bookings", expire_subscriptions),
        ("20", "Rollback demonstration", rollback_demo),
    ]),
    ("Reports", [
        ("21", "Analysis with pandas + export CSV reports", analysis_report),
    ]),
]
ACTIONS = {key: action for _, items in MENU for key, _, action in items}


def print_menu():
    print("\n================ GYM MANAGEMENT SYSTEM ================")
    for section, items in MENU:
        print(f" {section}")
        for key, label, _ in items:
            print(f"  {key:>2}. {label}")
    print("   0. Exit")


def run_action(conn, action):
    """Run one menu option; report every error instead of crashing."""
    try:
        action(conn)
    except Cancelled:
        print("Cancelled, nothing was changed.")
    except ValidationError as e:
        print(f"  ! {e}")
    except (psycopg2.OperationalError, psycopg2.InterfaceError) as e:
        print(f"  ! {describe_db_error(e)}")
    except psycopg2.Error as e:
        if not conn.closed:
            conn.rollback()
        print(f"  ! {describe_db_error(e)}")
    except PermissionError as e:  # e.g. report.csv is open in Excel
        print(f"  ! Cannot write {e.filename}. Close the file if it is open and try again.")
    except (ValueError, OSError) as e:
        print(f"  ! {e}")


def connect():
    """Open the connection and check that the tables exist; None on failure."""
    try:
        conn = get_connection()
    except (psycopg2.OperationalError, ValueError) as e:  # ValueError: DB_PORT is not a number
        print("Cannot connect to PostgreSQL. Check that the server is running and that "
              "the settings in .env are correct.")
        print("  " + str(e).strip().splitlines()[0])
        return None
    try:
        fetch_all(conn, "SELECT COUNT(*) FROM Members")
    except psycopg2.Error as e:
        print(describe_db_error(e))
        conn.close()
        return None
    return conn


def main():
    conn = connect()
    if conn is None:
        return 1
    print("Connected to the gym database.")
    try:
        while True:
            print_menu()
            choice = input("Choose an option: ").strip()
            if choice == "0":
                break
            action = ACTIONS.get(choice)
            if action is None:
                print("  ! Please choose one of the numbers from the menu.")
                continue
            run_action(conn, action)

            if conn.closed:  # the server went away: try to reconnect once
                print("Reconnecting...")
                conn = connect()
                if conn is None:
                    return 1
    except (KeyboardInterrupt, EOFError):
        print("\nStopped by the user.")
    finally:
        if conn is not None and not conn.closed:
            conn.close()
        print("Connection closed. Goodbye!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
