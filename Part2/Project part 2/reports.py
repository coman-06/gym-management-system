"""
reports.py - data analysis with pandas and CSV export.

Pipeline:  PostgreSQL -> SQL (JOINs) -> Python -> pandas (group, aggregate,
calculate indicators) -> CSV report files.
"""

import os
from datetime import date

import pandas as pd

from db import BASE_DIR, fetch_df

REPORT_FILES = {
    "monthly": "report.csv",
    "methods": "revenue_by_payment_method.csv",
    "classes": "class_occupancy.csv",
}


# ---------------------------------------------------------------------------
# Loading the data (SQL)
# ---------------------------------------------------------------------------

def load_payments(conn):
    """Every payment with its plan and member (4-table JOIN)."""
    df = fetch_df(conn, """
        SELECT P.PaymentID AS payment_id, P.PaymentDate AS payment_date, P.Amount AS amount,
               P.PaymentMethod AS payment_method, MT.TypeName AS membership_type,
               M.MemberID AS member_id, M.FirstName || ' ' || M.LastName AS full_name,
               M.DateOfBirth AS date_of_birth
        FROM Payments P
        JOIN Subscriptions S ON S.SubscriptionID = P.SubscriptionID
        JOIN MembershipTypes MT ON MT.MembershipTypeID = S.MembershipTypeID
        JOIN Members M ON M.MemberID = S.MemberID""")
    df["amount"] = df["amount"].astype(float)              # Decimal -> float for pandas
    df["payment_date"] = pd.to_datetime(df["payment_date"])
    df["date_of_birth"] = pd.to_datetime(df["date_of_birth"])
    return df


def load_classes_and_bookings(conn):
    """Two separate result sets that are combined later with pandas (merge)."""
    classes = fetch_df(conn, """
        SELECT C.ClassID AS class_id, C.ClassName AS class_name, C.ScheduleTime AS starts_at,
               T.TrainerID AS trainer_id, T.FirstName || ' ' || T.LastName AS trainer
        FROM Classes C
        JOIN Trainers T ON T.TrainerID = C.TrainerID""")
    bookings = fetch_df(conn, "SELECT BookingID AS booking_id, ClassID AS class_id FROM ClassBookings")
    return classes, bookings


# ---------------------------------------------------------------------------
# Analyses (pandas)
# ---------------------------------------------------------------------------

def monthly_revenue_by_type(payments):
    """Revenue per month and membership type, with share of the month and running total."""
    df = payments.assign(month=payments["payment_date"].dt.strftime("%Y-%m"))
    report = (df.groupby(["month", "membership_type"], as_index=False)
                .agg(payments=("payment_id", "count"),
                     total_revenue=("amount", "sum"),
                     avg_payment=("amount", "mean")))

    month_total = report.groupby("month")["total_revenue"].transform("sum")
    report["share_of_month_pct"] = (report["total_revenue"] / month_total * 100).round(1)

    report = report.sort_values(["month", "membership_type"]).reset_index(drop=True)
    report["cumulative_type_revenue"] = report.groupby("membership_type")["total_revenue"].cumsum()
    report["avg_payment"] = report["avg_payment"].round(2)
    return report


def monthly_pivot(monthly):
    """Month x membership type table with totals (for the console)."""
    return monthly.pivot_table(index="month", columns="membership_type", values="total_revenue",
                               aggfunc="sum", fill_value=0, margins=True, margins_name="TOTAL")


def revenue_by_payment_method(payments):
    report = (payments.groupby("payment_method", as_index=False)
                      .agg(payments=("payment_id", "count"),
                           total_revenue=("amount", "sum"),
                           avg_payment=("amount", "mean"))
                      .sort_values("total_revenue", ascending=False))
    report["share_pct"] = (report["total_revenue"] / report["total_revenue"].sum() * 100).round(1)
    report["avg_payment"] = report["avg_payment"].round(2)
    return report.reset_index(drop=True)


def class_occupancy_by_trainer(classes, bookings):
    """Combine classes and bookings with merge(), then aggregate per trainer."""
    per_class = bookings.groupby("class_id").size().rename("bookings").reset_index()
    merged = classes.merge(per_class, on="class_id", how="left")
    merged["bookings"] = merged["bookings"].fillna(0).astype(int)

    # group by the ID as well: two trainers may have the same name
    report = (merged.groupby(["trainer_id", "trainer"], as_index=False)
                    .agg(classes=("class_id", "count"),
                         total_bookings=("bookings", "sum"),
                         avg_bookings_per_class=("bookings", "mean"),
                         empty_classes=("bookings", lambda b: int((b == 0).sum()))))
    report["avg_bookings_per_class"] = report["avg_bookings_per_class"].round(2)

    # most booked class of each trainer
    top = (merged.sort_values(["bookings", "class_id"], ascending=[False, True])
                 .drop_duplicates("trainer_id"))
    report = report.merge(top[["trainer_id", "class_name"]].rename(columns={"class_name": "most_booked_class"}),
                          on="trainer_id")
    return (report.sort_values(["total_bookings", "trainer_id"], ascending=[False, True])
                  .drop(columns="trainer_id").reset_index(drop=True))


def age_in_years(born, today):
    """Completed years on `today`; missing birth dates stay missing."""
    birthday_later = (born.dt.month * 100 + born.dt.day) > (today.month * 100 + today.day)
    return (today.year - born.dt.year - birthday_later.astype(int)).astype("Int64")


def member_ranking(payments, top=10):
    """Total spent per member, their age group and rank."""
    per_member = (payments.groupby(["member_id", "full_name", "date_of_birth"], dropna=False, as_index=False)
                          .agg(payments=("payment_id", "count"),
                               total_spent=("amount", "sum"),
                               last_payment=("payment_date", "max")))
    per_member["age"] = age_in_years(per_member["date_of_birth"], date.today())
    per_member["age_group"] = (pd.cut(per_member["age"], bins=[0, 24, 34, 49, 120],
                                      labels=["under 25", "25-34", "35-49", "50+"])
                                 .cat.add_categories("unknown").fillna("unknown"))
    per_member["rank"] = per_member["total_spent"].rank(ascending=False, method="min").astype(int)
    per_member["last_payment"] = per_member["last_payment"].dt.date
    ranking = per_member.sort_values("rank").drop(columns="date_of_birth")

    by_age_group = (per_member.groupby("age_group", observed=True, as_index=False)
                              .agg(members=("member_id", "count"),
                                   avg_spent=("total_spent", "mean"),
                                   total_spent=("total_spent", "sum")))
    by_age_group["avg_spent"] = by_age_group["avg_spent"].round(2)
    return ranking.head(top).reset_index(drop=True), by_age_group


def key_indicators(payments, monthly):
    by_month = monthly.groupby("month")["total_revenue"].sum()
    by_type = monthly.groupby("membership_type")["total_revenue"].sum()
    return {
        "Total revenue": f"{payments['amount'].sum():,.2f} RON",
        "Number of payments": len(payments),
        "Average payment": f"{payments['amount'].mean():,.2f} RON",
        "Paying members": payments["member_id"].nunique(),
        "Best month": f"{by_month.idxmax()} ({by_month.max():,.2f} RON)",
        "Top membership type": f"{by_type.idxmax()} ({by_type.max():,.2f} RON)",
    }


# ---------------------------------------------------------------------------
# Run everything and export
# ---------------------------------------------------------------------------

def run_analysis(conn, out_dir=BASE_DIR):
    """Load, analyse and save the CSV reports. Returns the results and file paths."""
    payments = load_payments(conn)
    if payments.empty:
        raise ValueError("There are no payments in the database, nothing to analyse.")
    classes, bookings = load_classes_and_bookings(conn)

    results = {
        "monthly": monthly_revenue_by_type(payments),
        "methods": revenue_by_payment_method(payments),
        "classes": class_occupancy_by_trainer(classes, bookings),
    }
    results["pivot"] = monthly_pivot(results["monthly"])
    results["ranking"], results["age_groups"] = member_ranking(payments)
    results["kpis"] = key_indicators(payments, results["monthly"])

    files = []
    for key, file_name in REPORT_FILES.items():
        path = os.path.join(out_dir, file_name)
        results[key].to_csv(path, index=False)
        files.append(path)
    results["files"] = files
    return results
