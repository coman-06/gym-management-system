# Gym Management System

A relational database for a gym, with a Python console application on top of it. University database project in two parts:

- **Part I:** the database design, written for SQL Server: 10 tables, sample data and 10 SQL queries.
- **Part II:** the database converted to PostgreSQL, and a Python program that searches and changes the data, runs transactions and creates reports.

**Built with:** Python, PostgreSQL, psycopg2, pandas, SQL Server (T-SQL)

## Database

The database stores members, membership plans, subscriptions, payments, trainers and their specializations, classes, class bookings and equipment.

ER diagram (the same in both parts):

```mermaid
erDiagram
    Members ||--o{ Subscriptions : has
    MembershipTypes ||--o{ Subscriptions : defines
    Subscriptions ||--o{ Payments : "is paid by"
    Members ||--o{ ClassBookings : makes
    Classes ||--o{ ClassBookings : has
    Trainers ||--o{ Classes : teaches
    Trainers ||--o{ TrainerSpecializations : has
    Specializations ||--o{ TrainerSpecializations : "belongs to"

    Members {
        int MemberID PK
        varchar FirstName
        varchar LastName
        date DateOfBirth
        varchar PhoneNr
        varchar Email UK
        timestamp JoinDate
    }
    MembershipTypes {
        int MembershipTypeID PK
        varchar TypeName UK
        decimal MonthlyFee
    }
    Subscriptions {
        int SubscriptionID PK
        int MemberID FK
        int MembershipTypeID FK
        date StartDate
        date EndDate
        varchar Status
    }
    Payments {
        int PaymentID PK
        int SubscriptionID FK
        decimal Amount
        timestamp PaymentDate
        varchar PaymentMethod
    }
    Trainers {
        int TrainerID PK
        varchar FirstName
        varchar LastName
        varchar PhoneNr
        varchar Email UK
    }
    Specializations {
        int SpecializationID PK
        varchar SpecializationName UK
        varchar Description
    }
    TrainerSpecializations {
        int TrainerID PK, FK
        int SpecializationID PK, FK
    }
    Classes {
        int ClassID PK
        varchar ClassName
        int TrainerID FK
        varchar RoomNumber
        timestamp ScheduleTime
    }
    ClassBookings {
        int BookingID PK
        int MemberID FK
        int ClassID FK
        timestamp BookingDate
    }
    Equipment {
        int EquipmentID PK
        varchar EquipmentName
        varchar Category
    }
```

A member can book a class only once: the pair (`MemberID`, `ClassID`) is unique in `ClassBookings`.

The design and the normalization up to 3NF are explained in [Database_Documentation.pdf](Database_Documentation.pdf), and the Python application in the [Part II README](Part2/Project%20part%202/README.md).

## What the program does

`main.py` opens a console menu with 21 options:

- **Search:** members, member profiles, class schedule, trainers, equipment, revenue per plan
- **Change data:** register, update or delete members, book and cancel classes, add equipment, change fees
- **Transactions:** buy a subscription together with its payment, expire overdue subscriptions, and a demonstration of a rollback
- **Reports:** revenue and class bookings analysed with pandas and saved as CSV files

User input is checked in Python before it reaches the database, and all values are sent as query parameters.

Example from the generated [report.csv](Part2/Project%20part%202/report.csv):

| month | membership_type | payments | total_revenue | share_of_month_pct |
|---|---|---|---|---|
| 2026-01 | Basic | 1 | 450.0 | 11.7 |
| 2026-01 | Student | 1 | 600.0 | 15.6 |
| 2026-01 | VIP | 2 | 2800.0 | 72.7 |

## How to run it

You need PostgreSQL 13 or newer and Python 3.11 or newer.

1. Open a terminal in the application folder:
   ```
   cd "Part2/Project part 2"
   ```
2. Install the libraries:
   ```
   pip install -r requirements.txt
   ```
3. Make a copy of `.env.example` named `.env` in the same folder, and write your PostgreSQL password after `DB_PASSWORD=`.
4. Create the database with its sample data. This deletes and recreates the database `gymmanagementdb` if it already exists:
   ```
   python setup_db.py
   ```
5. Start the program:
   ```
   python main.py
   ```

The Part I scripts run separately in SQL Server 2017 or newer, in this order: `01_DDL.sql`, `02_DML.sql`, `03_Functionality.sql`.

## Project structure

```
├── 01_DDL.sql                    Part I: tables (SQL Server)
├── 02_DML.sql                    Part I: sample data
├── 03_Functionality.sql          Part I: 10 queries
├── Database_Documentation.pdf    Part I: documentation
└── Part2/Project part 2/         Part II: Python application
    ├── main.py                   console menu
    ├── db.py                     database connection
    ├── validation.py             input checks
    ├── queries.py                searches
    ├── operations.py             changes and transactions
    ├── reports.py                pandas analysis and CSV export
    ├── setup_db.py               creates the PostgreSQL database
    ├── sql/                      PostgreSQL scripts
    └── README.md                 detailed documentation
```

All members, trainers and payments in the sample data are invented.
