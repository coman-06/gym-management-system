-- =====================================================================
-- Gym Management System - 01_DDL_postgres.sql
-- PostgreSQL version of the Part 1 script 01_DDL.sql (SQL Server).
--
-- Same 10 tables, columns and rules as Part 1. Syntax changes:
--   identity(1, 1)  ->  GENERATED ALWAYS AS IDENTITY
--   datetime        ->  TIMESTAMP
--   getdate()       ->  CURRENT_TIMESTAMP
--   "go" / "use"    ->  not needed (setup_db.py creates the database)
--
-- The CHECK and UNIQUE constraints have names, so the Python program can
-- say which rule was broken.
-- =====================================================================

-- Drop in reverse dependency order so the script can be run again.
DROP TABLE IF EXISTS ClassBookings, Classes, TrainerSpecializations,
    Specializations, Trainers, Payments, Subscriptions, MembershipTypes,
    Members, Equipment CASCADE;

CREATE TABLE Members
(
    MemberID    INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    FirstName   VARCHAR(50) NOT NULL,
    LastName    VARCHAR(50) NOT NULL,
    DateOfBirth DATE,
    PhoneNr     VARCHAR(20) NOT NULL,
    Email       VARCHAR(50) NOT NULL CONSTRAINT uq_members_email UNIQUE,
    JoinDate    TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE MembershipTypes
(
    MembershipTypeID INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    TypeName         VARCHAR(50)    NOT NULL CONSTRAINT uq_membershiptypes_name UNIQUE,
    MonthlyFee       DECIMAL(10, 2) NOT NULL
        CONSTRAINT ck_membershiptypes_fee CHECK (MonthlyFee > 0)
);

CREATE TABLE Subscriptions
(
    SubscriptionID   INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    MemberID         INT NOT NULL REFERENCES Members (MemberID),
    MembershipTypeID INT NOT NULL REFERENCES MembershipTypes (MembershipTypeID),
    StartDate        DATE NOT NULL,
    EndDate          DATE NOT NULL,  -- first day that is no longer covered
    Status           VARCHAR(20) NOT NULL
        CONSTRAINT ck_subscriptions_status
            CHECK (Status IN ('Active', 'Expired', 'Cancelled')),
    CONSTRAINT ck_subscriptions_dates CHECK (EndDate > StartDate)
);

CREATE TABLE Payments
(
    PaymentID      INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    SubscriptionID INT NOT NULL REFERENCES Subscriptions (SubscriptionID),
    Amount         DECIMAL(10, 2) NOT NULL
        CONSTRAINT ck_payments_amount CHECK (Amount > 10),
    PaymentDate    TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PaymentMethod  VARCHAR(30) NOT NULL
        CONSTRAINT ck_payments_method
            CHECK (PaymentMethod IN ('Credit Card', 'Cash', 'Bank Transfer'))
);

CREATE TABLE Trainers
(
    TrainerID INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    FirstName VARCHAR(50)  NOT NULL,
    LastName  VARCHAR(50)  NOT NULL,
    PhoneNr   VARCHAR(20)  NOT NULL,
    Email     VARCHAR(100) NOT NULL CONSTRAINT uq_trainers_email UNIQUE
);

CREATE TABLE Specializations
(
    SpecializationID   INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    SpecializationName VARCHAR(50)  NOT NULL CONSTRAINT uq_specializations_name UNIQUE,
    Description        VARCHAR(255) NULL
);

-- M:N between Trainers and Specializations
CREATE TABLE TrainerSpecializations
(
    TrainerID        INT NOT NULL REFERENCES Trainers (TrainerID),
    SpecializationID INT NOT NULL REFERENCES Specializations (SpecializationID),
    PRIMARY KEY (TrainerID, SpecializationID)
);

CREATE TABLE Classes
(
    ClassID      INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ClassName    VARCHAR(100) NOT NULL,
    TrainerID    INT          NOT NULL REFERENCES Trainers (TrainerID),
    RoomNumber   VARCHAR(10)  NOT NULL,
    ScheduleTime TIMESTAMP    NOT NULL
);

-- M:N between Members and Classes
CREATE TABLE ClassBookings
(
    BookingID   INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    MemberID    INT       NOT NULL REFERENCES Members (MemberID),
    ClassID     INT       NOT NULL REFERENCES Classes (ClassID),
    BookingDate TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_classbookings_member_class UNIQUE (MemberID, ClassID)
);

CREATE TABLE Equipment
(
    EquipmentID   INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    EquipmentName VARCHAR(100) NOT NULL,
    Category      VARCHAR(50)  NOT NULL
);
