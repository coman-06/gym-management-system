"""
queries.py - data retrieval (SELECT) functions.

Every function returns (column_names, rows). All values that come from the
user are passed as parameters (%s or %(name)s), never pasted into the SQL.
Several queries are the Part 1 requirements (03_Functionality.sql) adapted
to PostgreSQL: "||" instead of "+" for text, ILIKE, CURRENT_DATE, etc.
"""

from db import fetch_all


def list_membership_types(conn):
    return fetch_all(conn, """
        SELECT MembershipTypeID AS id, TypeName AS type_name, MonthlyFee AS monthly_fee
        FROM MembershipTypes
        ORDER BY MonthlyFee""")


def list_equipment_categories(conn):
    """Part 1 Req 5: number of items in each equipment category."""
    return fetch_all(conn, """
        SELECT Category AS category, COUNT(*) AS items
        FROM Equipment
        GROUP BY Category
        ORDER BY Category""")


def escape_like(text):
    """In LIKE patterns % and _ are wildcards; escape them so they are searched literally."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search_members(conn, text, born_from_year=None):
    """
    Search members by part of the name or email, optionally only those born
    in or after a given year (Part 1 Req 4).
    """
    return fetch_all(conn, """
        SELECT MemberID AS id,
               FirstName || ' ' || LastName AS full_name,
               DateOfBirth AS birth_date,
               PhoneNr AS phone,
               Email AS email,
               JoinDate::date AS joined
        FROM Members
        WHERE (FirstName ILIKE %(pattern)s
               OR LastName ILIKE %(pattern)s
               OR Email ILIKE %(pattern)s)
          AND (%(year)s::int IS NULL OR EXTRACT(YEAR FROM DateOfBirth) >= %(year)s::int)
        ORDER BY LastName, FirstName""",
        {"pattern": f"%{escape_like(text)}%", "year": born_from_year})


def member_details(conn, member_id):
    return fetch_all(conn, """
        SELECT MemberID AS id, FirstName || ' ' || LastName AS full_name,
               DateOfBirth AS birth_date,
               DATE_PART('year', AGE(DateOfBirth))::int AS age,
               PhoneNr AS phone, Email AS email, JoinDate::date AS joined
        FROM Members
        WHERE MemberID = %s""", (member_id,))


def member_subscriptions(conn, member_id):
    """Subscriptions of one member with the plan name and what was paid (JOIN + LEFT JOIN)."""
    return fetch_all(conn, """
        SELECT S.SubscriptionID AS sub_id, MT.TypeName AS plan,
               S.StartDate AS start_date, S.EndDate AS end_date, S.Status AS status,
               COALESCE(SUM(P.Amount), 0) AS paid
        FROM Subscriptions S
        JOIN MembershipTypes MT ON MT.MembershipTypeID = S.MembershipTypeID
        LEFT JOIN Payments P ON P.SubscriptionID = S.SubscriptionID
        WHERE S.MemberID = %s
        GROUP BY S.SubscriptionID, MT.TypeName
        ORDER BY S.StartDate""", (member_id,))


def member_bookings(conn, member_id):
    """Classes booked by one member, with the trainer (3-table JOIN)."""
    return fetch_all(conn, """
        SELECT CB.BookingID AS booking_id, C.ClassID AS class_id, C.ClassName AS class_name,
               C.ScheduleTime AS starts_at, C.RoomNumber AS room,
               T.FirstName || ' ' || T.LastName AS trainer,
               CASE WHEN C.ScheduleTime > CURRENT_TIMESTAMP THEN 'upcoming' ELSE 'done' END AS state
        FROM ClassBookings CB
        JOIN Classes C ON C.ClassID = CB.ClassID
        JOIN Trainers T ON T.TrainerID = C.TrainerID
        WHERE CB.MemberID = %s
        ORDER BY C.ScheduleTime""", (member_id,))


def top_spenders(conn, min_total):
    """
    Part 1 Req 1: members who spent more than min_total, with payment count and
    total. The member of a payment is found through its subscription.
    """
    return fetch_all(conn, """
        SELECT M.MemberID AS id, M.FirstName || ' ' || M.LastName AS full_name,
               COUNT(P.PaymentID) AS payments, SUM(P.Amount) AS total_spent
        FROM Members M
        JOIN Subscriptions S ON S.MemberID = M.MemberID
        JOIN Payments P ON P.SubscriptionID = S.SubscriptionID
        GROUP BY M.MemberID, M.FirstName, M.LastName
        HAVING SUM(P.Amount) > %s
        ORDER BY total_spent DESC""", (min_total,))


def class_schedule(conn, upcoming_only):
    """Classes with their trainer and the number of bookings (LEFT JOIN + COUNT)."""
    return fetch_all(conn, """
        SELECT C.ClassID AS id, C.ClassName AS class_name, C.ScheduleTime AS starts_at,
               C.RoomNumber AS room, T.FirstName || ' ' || T.LastName AS trainer,
               COUNT(CB.BookingID) AS bookings
        FROM Classes C
        JOIN Trainers T ON T.TrainerID = C.TrainerID
        LEFT JOIN ClassBookings CB ON CB.ClassID = C.ClassID
        WHERE (NOT %s OR C.ScheduleTime > CURRENT_TIMESTAMP)
        GROUP BY C.ClassID, T.FirstName, T.LastName
        ORDER BY C.ScheduleTime""", (upcoming_only,))


def classes_without_bookings(conn):
    """Part 1 Req 2: classes that have zero bookings (LEFT JOIN ... IS NULL)."""
    return fetch_all(conn, """
        SELECT C.ClassID AS id, C.ClassName AS class_name, C.RoomNumber AS room,
               C.ScheduleTime AS starts_at
        FROM Classes C
        LEFT JOIN ClassBookings CB ON C.ClassID = CB.ClassID
        WHERE CB.BookingID IS NULL
        ORDER BY C.ScheduleTime""")


def members_with_active_plan(conn, type_id):
    """Part 1 Req 3 (generalised): members whose plan of the chosen type is valid today (EXISTS)."""
    return fetch_all(conn, """
        SELECT M.MemberID AS id, M.FirstName || ' ' || M.LastName AS full_name, M.Email AS email
        FROM Members M
        WHERE EXISTS (SELECT 1
                      FROM Subscriptions S
                      WHERE S.MemberID = M.MemberID
                        AND S.MembershipTypeID = %s
                        AND S.Status = 'Active'
                        AND S.StartDate <= CURRENT_DATE
                        AND S.EndDate > CURRENT_DATE)
        ORDER BY full_name""", (type_id,))


def revenue_by_membership_type(conn, status):
    """Part 1 Req 7: subscriptions, revenue and avg/min/max payment per plan for one status."""
    return fetch_all(conn, """
        SELECT MT.TypeName AS plan,
               COUNT(DISTINCT S.SubscriptionID) AS subscriptions,
               SUM(P.Amount) AS total_revenue,
               ROUND(AVG(P.Amount), 2) AS avg_payment,
               MIN(P.Amount) AS min_payment,
               MAX(P.Amount) AS max_payment
        FROM MembershipTypes MT
        JOIN Subscriptions S ON MT.MembershipTypeID = S.MembershipTypeID
        JOIN Payments P ON S.SubscriptionID = P.SubscriptionID
        WHERE S.Status = %s
        GROUP BY MT.TypeName
        ORDER BY total_revenue DESC""", (status,))


def members_without_bookings(conn):
    """Part 1 Req 8: members who never booked a class (NOT IN + subquery)."""
    return fetch_all(conn, """
        SELECT MemberID AS id, FirstName || ' ' || LastName AS full_name,
               PhoneNr AS phone, Email AS email
        FROM Members
        WHERE MemberID NOT IN (SELECT DISTINCT MemberID FROM ClassBookings)
        ORDER BY MemberID""")


def trainers_with_specializations(conn, specialization=None):
    """Trainers with their specializations (M:N through TrainerSpecializations)."""
    return fetch_all(conn, """
        SELECT T.TrainerID AS id, T.FirstName || ' ' || T.LastName AS trainer, T.Email AS email,
               STRING_AGG(S.SpecializationName, ', ' ORDER BY S.SpecializationName) AS specializations,
               (SELECT COUNT(*) FROM Classes C WHERE C.TrainerID = T.TrainerID) AS classes
        FROM Trainers T
        JOIN TrainerSpecializations TS ON TS.TrainerID = T.TrainerID
        JOIN Specializations S ON S.SpecializationID = TS.SpecializationID
        GROUP BY T.TrainerID
        HAVING %(spec)s::text IS NULL
            OR BOOL_OR(LOWER(S.SpecializationName) = LOWER(%(spec)s::text))
        ORDER BY T.TrainerID""", {"spec": specialization})


def equipment_by_category(conn, category):
    """Equipment of the chosen category."""
    return fetch_all(conn, """
        SELECT EquipmentID AS id, EquipmentName AS name, Category AS category
        FROM Equipment
        WHERE Category = %s
        ORDER BY EquipmentName""", (category,))
