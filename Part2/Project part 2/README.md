# Gym Management System – Database Project Part II

Python console application that works with the **GymManagementDB** database from Part I, ported to **PostgreSQL** and accessed with **psycopg2**. It retrieves data, changes data after validating it, runs transactions, analyses the data with **pandas**, and exports CSV reports.

## 1. Files

| File | Content |
|---|---|
| `main.py` | Console menu (entry point). Reads input, validates it, calls the other modules, catches errors. |
| `db.py` | `get_connection()`, helpers `fetch_all` / `fetch_df` / `execute`, translation of database errors into messages. |
| `validation.py` | Validation rules that mirror the constraints of the schema. |
| `queries.py` | Retrieval queries (SELECT), all parameterized. |
| `operations.py` | INSERT / UPDATE / DELETE and the transactions. |
| `reports.py` | pandas analysis and CSV export. |
| `setup_db.py` | Creates the database and runs the three SQL scripts. |
| `sql/01_DDL_postgres.sql` | Part I `01_DDL.sql` converted to PostgreSQL. |
| `sql/02_DML_postgres.sql` | The same rows as Part I `02_DML.sql`. |
| `sql/03_extra_data.sql` | Extra sample data for Part II (more members, a year of payments, classes, bookings). |
| `report.csv` | Generated report: monthly revenue per membership type. |
| `revenue_by_payment_method.csv`, `class_occupancy.csv` | Two more generated reports. |
| `requirements.txt` | Python libraries. |
| `.env.example` | Template for the connection settings. |

## 2. Running the project

1. Install PostgreSQL (version 13 or newer) and Python 3.11 or newer.
2. Install the libraries:
   ```
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and write the PostgreSQL password after `DB_PASSWORD=`. Change host, port or user if yours are different.
4. Create and fill the database (drops and recreates `gymmanagementdb`):
   ```
   python setup_db.py
   ```
5. Start the program:
   ```
   python main.py
   ```
   Choose an option by its number. At any prompt, type `cancel` to go back to the menu. Option `21` generates the CSV reports in the project folder.

## 3. The PostgreSQL database

The program uses the 10 tables designed in Part I, converted to PostgreSQL.

### Syntax

The SQL Server syntax was converted to PostgreSQL: `identity(1,1)` became `GENERATED ALWAYS AS IDENTITY`, `datetime` became `TIMESTAMP`, `getdate()` became `CURRENT_TIMESTAMP`, `+` became `||` for text, and `go` / `use` were removed.

### Rules that protect the data

| Constraint | Reason |
|---|---|
| `UNIQUE (Email)` on `Members` | Two members cannot register with the same email. |
| `UNIQUE (Email)` on `Trainers` | Same rule for trainers. |
| `UNIQUE (TypeName)` on `MembershipTypes`, `UNIQUE (SpecializationName)` on `Specializations` | No duplicate plans or specializations. |
| `CHECK (EndDate > StartDate)` on `Subscriptions` | A subscription must end after it starts. |
| `UNIQUE (MemberID, ClassID)` on `ClassBookings` | A member cannot book the same class twice. |

The CHECK and UNIQUE constraints have names (for example `ck_payments_amount`), so the program can say which rule was broken.

**`EndDate` is the first day that is not covered.** A Day Pass from Oct 31 to Nov 1 is valid only on Oct 31, and a new subscription can start on the day the previous one ends. All queries and checks use this rule.

**Sample data.** Members, subscriptions, payments and classes have fixed dates, so the CSV reports are the same every time the database is rebuilt.

## 4. Implemented functionality

### Connection (db.py)
`get_connection()` reads the settings from `.env` and opens the connection. `main.py` opens one connection at the start and closes it in a `finally` block, including after Ctrl+C. Cursors are always used in `with conn.cursor() as cur:` blocks, so they are closed automatically. If the connection is lost, the program tries to reconnect once.

### Retrieving data (options 1-10)
Every query sends the user's values as parameters (`%s` or `%(name)s`); nothing typed by the user is pasted into the SQL text. Several Part I requirements are reused:

| Option | Query | SQL concepts | Part I |
|---|---|---|---|
| 1 | Search members by part of the name/email and minimum birth year | ILIKE, optional parameter | Req 4 |
| 2 | Member profile: details, subscriptions with amount paid, bookings with trainer | JOIN, LEFT JOIN, COALESCE, SUM, AGE() | – |
| 3 | Members who spent more than an amount | JOIN (3 tables), GROUP BY, HAVING, ORDER BY | Req 1 |
| 4 | Class schedule with number of bookings | LEFT JOIN, COUNT, GROUP BY | – |
| 5 | Classes with no bookings | LEFT JOIN … IS NULL | Req 2 |
| 6 | Members whose plan of a chosen type is valid today | EXISTS | Req 3 |
| 7 | Subscriptions, revenue, avg/min/max payment per plan, for a chosen status | COUNT DISTINCT, SUM, AVG, MIN, MAX | Req 7 |
| 8 | Members who never booked a class | NOT IN + subquery | Req 8 |
| 9 | Trainers with their specializations (M:N) | STRING_AGG, HAVING BOOL_OR | – |
| 10 | Number of items per equipment category, then the items of the chosen one | COUNT, GROUP BY, WHERE + parameter | Req 5 |

### Changing data (options 11-17)

| Option | Operation | Type |
|---|---|---|
| 11 | Register a member | INSERT … RETURNING |
| 12 | Change a member's phone/email | UPDATE |
| 13 | Delete a member (and their bookings) | DELETE, transaction |
| 14 | Book a class | INSERT |
| 15 | Cancel a booking | DELETE |
| 16 | Add equipment | INSERT |
| 17 | Change the monthly fee of a plan | UPDATE |

### Validation (validation.py)
Values are checked in Python before any INSERT/UPDATE/DELETE. If a value is wrong, the program explains why and asks again.

| Database rule | Check in Python |
|---|---|
| `NOT NULL` | Required fields cannot be empty. |
| `VARCHAR(n)` | Maximum length (names 50, member email 50, phone 20, equipment 100, category 50). |
| Data types | Whole numbers, amounts with at most 2 decimals, dates in format YYYY-MM-DD. |
| `CHECK (MonthlyFee > 0)`, `CHECK (Amount > 10)` | Numeric ranges. A new fee must be over 10, because a one-month payment equals the fee and payments must be over 10. |
| `CHECK (Status IN …)`, `CHECK (PaymentMethod IN …)` | Only the permitted values are accepted. |
| `CHECK (EndDate > StartDate)` | Checked for every new subscription. |
| `UNIQUE (Email)`, `UNIQUE (MemberID, ClassID)` | The program checks that the email is free and that the class is not already booked. |
| `FOREIGN KEY` | Member, membership type, class and booking must exist. |
| Formats | Email pattern, phone of 10-15 digits, names with letters only. |
| Domain rules | Members are at least 14 years old; birth date not in the future; only upcoming classes can be booked or cancelled; the member's subscription must cover the day of the class; a subscription cannot start in the past or more than a year ahead; a subscription bought for a later date cannot overlap an active one; members with payments cannot be deleted (accounting history). |

The constraints stay in the database as the last line of protection (see the rollback demonstration).

### Transactions (options 18-20, and 13)
- **18. Buy / renew a subscription.** Four dependent steps in one transaction: read the fee of the plan (`SELECT … FOR SHARE`), cancel the member's active subscriptions that overlap the new one (only if it starts today; the program lists them and asks for confirmation), insert the new subscription (`RETURNING SubscriptionID`), insert its payment (amount = monthly fee × months; a Day Pass lasts one day and costs the fee once). `conn.commit()` if all steps succeed, `conn.rollback()` if any fails. The program can therefore never save a subscription without its payment.
- **19. Expire overdue subscriptions.** Part I Req 9 and Req 10 done together: mark active subscriptions that reached their end date as `Expired`, then delete the bookings for upcoming classes that no active subscription covers. Past bookings are kept as history. Committed together.
- **20. Rollback demonstration.** Inserts a subscription, then a payment of 5.00, which breaks `CHECK (Amount > 10)`. The program shows that after `rollback()` the subscription from step 1 is gone too.
- **13. Delete a member.** Deletes the bookings, then the member, as one transaction.

### Analysis with pandas and report (option 21, reports.py)
Data is loaded with SQL JOINs (payments + subscriptions + membership types + members; classes + trainers; bookings), then processed in pandas:

- revenue per month and membership type: number of payments, total, average, share of the month (%), running total per type; also shown as a month × type table with totals;
- revenue per payment method with its share of the total;
- class occupancy per trainer: classes and bookings are combined with `merge()`, then grouped (classes, total bookings, average per class, empty classes, most booked class);
- top 10 members by total spent, with their age calculated from the date of birth, age group (`pd.cut`) and rank, plus spending per age group;
- key indicators: total revenue, average payment, best month, top plan.

Exported automatically: `report.csv` (monthly revenue per membership type), `revenue_by_payment_method.csv`, `class_occupancy.csv`. All contain calculated, aggregated data.

### Error handling
- Server not running or wrong settings: a clear message, no crash.
- Wrong input format, values out of range, unknown IDs: message and the question is asked again.
- Constraint violations (`UniqueViolation`, `ForeignKeyViolation`, `CheckViolation`, `NotNullViolation`): `rollback()` and a message with the name of the constraint.
- A report file that is open in another program (for example Excel): message, the program continues.
- Any other database error: `rollback()`, message, the program continues.
- Errors inside a transaction: `rollback()`, nothing is saved.
- Invalid menu option, `cancel`, Ctrl+C and end of input are handled; the connection is always closed.

## 5. Tests performed

- `setup_db.py` on an empty server: 10 tables created, all rows loaded (20 members, 40 subscriptions, 40 payments, 45 bookings, …).
- Every menu option run with the sample data; results checked against the database (41 automatic checks).
- Invalid input rejected before reaching the database: empty or numeric names, bad email, duplicate email, birth date in the future or under 14 years, impossible date (2030-02-30), bad phone, fee 0 / 5 / 12.345, months 0, start date in the past, unknown payment method, unknown member/class/booking IDs, booking a past class, booking twice, booking without an active subscription, booking a class after the subscription ends, cancelling another member's booking, deleting a member with payments.
- Transactions: the purchase was forced to fail at its last step; the cancelled subscription went back to Active and no payment was saved. The rollback demonstration leaves the number of subscriptions unchanged. A Day Pass bought today does not affect a subscription that starts later, and overlapping subscriptions are rejected.
- Report totals compared with SQL: the CSV revenue equals `SUM(Amount)` and the bookings equal `COUNT(*)`.
- Server not reachable, wrong password, database without tables, connection closed by the server during a session, input ending in the middle of a question: each gives a clear message and the program ends or continues normally.
