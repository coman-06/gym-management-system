-- =====================================================================
-- Gym Management System - 03_extra_data.sql
-- Extra sample data for Part 2, so the queries, statistics and the
-- pandas report have enough rows (payments spread over 2026).
--
-- Run it after 01_DDL_postgres.sql and 02_DML_postgres.sql on a fresh
-- database (setup_db.py does this). The IDs used below (Members 6-20,
-- Subscriptions 6-40, Trainers 4-5, Specializations 5-6, Classes 4-15)
-- are the ones the identity columns generate in that case.
--
-- Every row respects all the constraints from 01_DDL_postgres.sql.
-- Payment amount = MonthlyFee x number of months of the subscription.
-- =====================================================================

-- ---------------------------------------------------------------------
-- Members 6-20
-- ---------------------------------------------------------------------
INSERT INTO Members (FirstName, LastName, DateOfBirth, PhoneNr, Email, JoinDate) VALUES
('Andrei', 'Georgescu', '1990-02-14', '0766111222', 'andrei.georgescu@gmail.com', '2026-01-05 09:30'),
('Ioana', 'Dobre', '2003-05-09', '0767222333', 'ioana.dobre@yahoo.com', '2026-02-01 17:10'),
('Stefan', 'Munteanu', '1985-12-01', '0768333444', 'stefan.munteanu@outlook.com', '2026-02-10 08:45'),
('Raluca', 'Pavel', '1997-07-22', '0769444555', 'raluca.pavel@gmail.com', '2026-03-14 12:00'),
('Bogdan', 'Lazar', '2002-03-17', '0721555666', 'bogdan.lazar@gmail.com', '2026-01-10 18:20'),
('Ana', 'Constantin', '1979-09-05', '0722666777', 'ana.constantin@yahoo.com', '2026-06-01 07:50'),
('Florin', 'Barbu', '1994-11-28', '0723777888', 'florin.barbu@gmail.com', '2026-04-20 19:05'),
('Maria', 'Enache', '2004-01-30', '0724888999', 'maria.enache@gmail.com', '2026-09-01 10:40'),
('Victor', 'Nistor', '1968-06-12', '0725999000', 'victor.nistor@outlook.com', '2026-01-15 11:15'),
('Laura', 'Ciobanu', '2000-10-03', '0726000111', 'laura.ciobanu@gmail.com', '2026-02-20 16:30'),
('Paul', 'Toma', '1991-04-25', '0727111000', 'paul.toma@yahoo.com', '2026-03-01 08:05'),
('Carmen', 'Ilie', '1983-08-08', '0728222111', 'carmen.ilie@gmail.com', '2026-04-01 13:25'),
('Sorin', 'Moldovan', '2005-02-11', '0729333222', 'sorin.moldovan@gmail.com', '2026-11-20 17:45'),
('Irina', 'Vasile', '1996-12-19', '0731444333', 'irina.vasile@outlook.com', '2026-08-08 09:00'),
('Daniel', 'Petrescu', '1975-03-07', '0732555444', 'daniel.petrescu@gmail.com', '2026-05-05 18:35');

-- ---------------------------------------------------------------------
-- Subscriptions 6-40 (MembershipTypeID: 1 Basic, 2 VIP, 3 Student, 4 Day Pass)
-- Past subscriptions are Expired or Cancelled, current ones are Active.
-- ---------------------------------------------------------------------
INSERT INTO Subscriptions (MemberID, MembershipTypeID, StartDate, EndDate, Status) VALUES
(6, 1, '2026-01-05', '2026-04-05', 'Expired'),     -- 6
(6, 1, '2026-04-06', '2026-07-06', 'Expired'),     -- 7
(6, 2, '2026-07-07', '2026-08-07', 'Expired'),     -- 8
(6, 1, '2026-12-01', '2027-06-01', 'Active'),      -- 9
(7, 3, '2026-02-01', '2026-03-01', 'Expired'),     -- 10
(7, 3, '2026-03-01', '2026-06-01', 'Expired'),     -- 11
(7, 3, '2026-09-15', '2027-03-15', 'Active'),      -- 12
(8, 2, '2026-02-10', '2026-03-10', 'Expired'),     -- 13
(8, 2, '2026-03-10', '2026-04-10', 'Cancelled'),   -- 14
(8, 1, '2026-11-01', '2027-05-01', 'Active'),      -- 15
(9, 4, '2026-03-14', '2026-03-15', 'Expired'),     -- 16
(9, 1, '2026-05-01', '2026-08-01', 'Expired'),     -- 17
(9, 2, '2026-10-01', '2027-04-01', 'Active'),      -- 18
(10, 3, '2026-01-10', '2026-07-10', 'Expired'),    -- 19
(10, 3, '2026-10-10', '2027-04-10', 'Active'),     -- 20
(11, 1, '2026-06-01', '2026-09-01', 'Expired'),    -- 21
(11, 1, '2026-09-01', '2026-10-01', 'Cancelled'),  -- 22
(12, 4, '2026-04-20', '2026-04-21', 'Expired'),    -- 23
(12, 4, '2026-05-18', '2026-05-19', 'Expired'),    -- 24
(12, 1, '2026-08-01', '2027-08-01', 'Active'),     -- 25
(13, 3, '2026-09-01', '2027-06-01', 'Active'),     -- 26
(14, 2, '2026-01-15', '2026-02-15', 'Expired'),    -- 27
(14, 2, '2026-06-01', '2026-07-01', 'Expired'),    -- 28
(14, 2, '2026-11-15', '2027-05-15', 'Active'),     -- 29
(15, 3, '2026-02-20', '2026-05-20', 'Expired'),    -- 30
(15, 1, '2026-12-02', '2027-03-02', 'Active'),     -- 31
(16, 1, '2026-03-01', '2026-06-01', 'Expired'),    -- 32
(16, 4, '2026-07-19', '2026-07-20', 'Expired'),    -- 33
(17, 1, '2026-04-01', '2026-10-01', 'Expired'),    -- 34
(17, 2, '2026-10-01', '2027-04-01', 'Active'),     -- 35
(18, 3, '2026-11-20', '2027-05-20', 'Active'),     -- 36
(19, 4, '2026-08-08', '2026-08-09', 'Expired'),    -- 37
(19, 1, '2026-08-10', '2026-11-10', 'Expired'),    -- 38
(20, 2, '2026-05-05', '2026-06-05', 'Expired'),    -- 39
(20, 1, '2026-06-05', '2026-09-05', 'Cancelled');  -- 40

-- ---------------------------------------------------------------------
-- One payment per subscription above, paid on the start date.
-- ---------------------------------------------------------------------
INSERT INTO Payments (SubscriptionID, Amount, PaymentDate, PaymentMethod) VALUES
(6, 450.00, '2026-01-05 09:35', 'Credit Card'),
(7, 450.00, '2026-04-06 18:10', 'Credit Card'),
(8, 1400.00, '2026-07-07 10:00', 'Bank Transfer'),
(9, 900.00, '2026-12-01 08:20', 'Credit Card'),
(10, 100.00, '2026-02-01 17:15', 'Cash'),
(11, 300.00, '2026-03-01 16:40', 'Credit Card'),
(12, 600.00, '2026-09-15 12:30', 'Credit Card'),
(13, 1400.00, '2026-02-10 08:50', 'Bank Transfer'),
(14, 1400.00, '2026-03-10 09:05', 'Bank Transfer'),
(15, 900.00, '2026-11-01 07:55', 'Bank Transfer'),
(16, 30.00, '2026-03-14 12:05', 'Cash'),
(17, 450.00, '2026-05-01 18:45', 'Cash'),
(18, 8400.00, '2026-10-01 11:00', 'Bank Transfer'),
(19, 600.00, '2026-01-10 18:25', 'Credit Card'),
(20, 600.00, '2026-10-10 19:10', 'Credit Card'),
(21, 450.00, '2026-06-01 07:55', 'Credit Card'),
(22, 150.00, '2026-09-01 08:30', 'Credit Card'),
(23, 30.00, '2026-04-20 19:10', 'Cash'),
(24, 30.00, '2026-05-18 18:00', 'Cash'),
(25, 1800.00, '2026-08-01 10:15', 'Bank Transfer'),
(26, 900.00, '2026-09-01 10:45', 'Credit Card'),
(27, 1400.00, '2026-01-15 11:20', 'Bank Transfer'),
(28, 1400.00, '2026-06-01 09:40', 'Bank Transfer'),
(29, 8400.00, '2026-11-15 10:30', 'Bank Transfer'),
(30, 300.00, '2026-02-20 16:35', 'Cash'),
(31, 450.00, '2026-12-02 17:00', 'Cash'),
(32, 450.00, '2026-03-01 08:10', 'Credit Card'),
(33, 30.00, '2026-07-19 09:15', 'Cash'),
(34, 900.00, '2026-04-01 13:30', 'Credit Card'),
(35, 8400.00, '2026-10-01 14:00', 'Credit Card'),
(36, 600.00, '2026-11-20 17:50', 'Credit Card'),
(37, 30.00, '2026-08-08 09:05', 'Cash'),
(38, 450.00, '2026-08-10 18:30', 'Credit Card'),
(39, 1400.00, '2026-05-05 18:40', 'Bank Transfer'),
(40, 450.00, '2026-06-05 19:00', 'Credit Card');

-- ---------------------------------------------------------------------
-- Trainers 4-5, Specializations 5-6 and their M:N links
-- ---------------------------------------------------------------------
INSERT INTO Trainers (FirstName, LastName, PhoneNr, Email) VALUES
('Cristina', 'Rusu', '0774445566', 'cristina.pilates@gym.com'),
('Marius', 'Oprea', '0775556677', 'marius.boxing@gym.com');

INSERT INTO Specializations (SpecializationName, Description) VALUES
('Pilates', 'Core strength, stability and controlled movement'),
('Boxing', NULL);

INSERT INTO TrainerSpecializations (TrainerID, SpecializationID) VALUES
(3, 3),
(4, 5),
(4, 2),
(5, 6),
(5, 3);

-- ---------------------------------------------------------------------
-- Classes 4-15: some already held (2026), some upcoming (2027).
-- Class 15 is left without bookings on purpose.
-- ---------------------------------------------------------------------
INSERT INTO Classes (ClassName, TrainerID, RoomNumber, ScheduleTime) VALUES
('Pilates Core', 4, 'Room B', '2026-11-05 17:00'),         -- 4
('Boxing Basics', 5, 'Room C', '2026-11-10 19:00'),        -- 5
('Strength Lab', 1, 'Room A', '2026-12-03 18:00'),         -- 6
('Sunrise Yoga', 2, 'Room B', '2026-12-10 07:30'),         -- 7
('Morning HIIT', 1, 'Room A', '2027-01-12 08:00'),         -- 8
('Evening Yoga', 2, 'Room B', '2027-01-14 18:30'),         -- 9
('CrossFit Challenge', 3, 'Room C', '2027-01-16 10:00'),   -- 10
('Pilates Core', 4, 'Room B', '2027-02-03 17:00'),         -- 11
('Boxing Basics', 5, 'Room C', '2027-02-05 19:00'),        -- 12
('Strength Lab', 1, 'Room A', '2027-03-02 18:00'),         -- 13
('Nutrition Workshop', 2, 'Room D', '2027-03-10 16:00'),   -- 14
('Weekend Bootcamp', 3, 'Room C', '2027-06-12 09:00');     -- 15

-- ---------------------------------------------------------------------
-- Bookings: each one is dated 3 days before its class (or now, if that
-- date would be in the future).
-- ---------------------------------------------------------------------
INSERT INTO ClassBookings (MemberID, ClassID, BookingDate)
SELECT v.MemberID, v.ClassID,
       LEAST(C.ScheduleTime - INTERVAL '3 days', CURRENT_TIMESTAMP)
FROM (VALUES
    (8, 4), (7, 4), (9, 4), (13, 4),
    (8, 5), (10, 5), (12, 5), (17, 5),
    (6, 6), (9, 6), (12, 6), (14, 6), (15, 6),
    (7, 7), (13, 7), (18, 7),
    (6, 8), (9, 8), (12, 8), (14, 8), (18, 8),
    (7, 9), (13, 9), (15, 9), (17, 9),
    (9, 10), (10, 10), (12, 10),
    (13, 11), (17, 11),
    (8, 12), (10, 12), (14, 12), (18, 12),
    (6, 13), (12, 13),
    (9, 14), (12, 14),
    -- members 1 and 4 booked upcoming classes, but their subscriptions have
    -- run out since then: menu option "Expire overdue subscriptions" removes these
    (1, 9), (4, 11)
) AS v (MemberID, ClassID)
JOIN Classes C ON C.ClassID = v.ClassID;

-- ---------------------------------------------------------------------
-- More equipment
-- ---------------------------------------------------------------------
INSERT INTO Equipment (EquipmentName, Category) VALUES
('Rowing Machine', 'Cardio'),
('Elliptical Trainer', 'Cardio'),
('Dumbbell Set 2-40kg', 'Strength'),
('Kettlebell 16kg', 'Strength'),
('Yoga Mat', 'Flexibility'),
('Foam Roller', 'Flexibility'),
('Heavy Punching Bag', 'Combat');
