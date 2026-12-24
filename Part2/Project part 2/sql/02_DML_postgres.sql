-- =====================================================================
-- Gym Management System - 02_DML_postgres.sql
-- The same rows as the Part 1 script 02_DML.sql. The INSERT syntax is the
-- same in SQL Server and PostgreSQL; only "use GymManagementDB / go" is
-- not needed.
-- =====================================================================

INSERT INTO Members (FirstName, LastName, DateOfBirth, PhoneNr, Email, JoinDate) VALUES
('Alex', 'Popescu', '1995-04-12', '0721111222', 'alex.popescu@gmail.com', '2026-10-01T09:00:00'),
('Elena', 'Ionescu', '2001-08-25', '0732222333', 'elena.ionescu@yahoo.com', '2026-01-01T11:00:00'),
('Mihai', 'Radu', '1988-11-03', '0743333444', 'mihai.radu@outlook.com', '2026-09-01T18:15:00'),
('Diana', 'Stan', '1999-01-19', '0754444555', 'diana.stan@gmail.com', '2026-10-15T16:40:00'),
('Cristian', 'Matei', '1992-06-30', '0765555666', 'cristian.matei@gmail.com', '2026-10-31T07:30:00');

INSERT INTO MembershipTypes (TypeName, MonthlyFee) VALUES
('Basic', 150.00),
('VIP', 1400.00),
('Student', 100.00),
('Day Pass', 30.00);

INSERT INTO Subscriptions (MemberID, MembershipTypeID, StartDate, EndDate, Status) VALUES
(1, 1, '2026-10-01', '2026-11-01', 'Active'),
(2, 2, '2026-01-01', '2027-01-01', 'Active'),
(3, 1, '2026-09-01', '2026-10-01', 'Expired'),
(4, 3, '2026-10-15', '2026-11-15', 'Active'),
(5, 4, '2026-10-31', '2026-11-01', 'Active');

INSERT INTO Payments (SubscriptionID, Amount, PaymentDate, PaymentMethod) VALUES
(1, 150.00, '2026-10-01T09:05:00', 'Credit Card'),
(2, 1400.00, '2026-01-01T11:10:00', 'Bank Transfer'),
(3, 150.00, '2026-09-01T18:20:00', 'Cash'),
(4, 100.00, '2026-10-15T16:45:00', 'Credit Card'),
(5, 30.00, '2026-10-31T07:35:00', 'Cash');

INSERT INTO Trainers (FirstName, LastName, PhoneNr, Email) VALUES
('Gabriel', 'Dumitrescu', '0771112233', 'gabi.fit@gym.com'),
('Andreea', 'Marin', '0772223344', 'andreea.yoga@gym.com'),
('Vlad', 'Stanescu', '0773334455', 'vlad.crossfit@gym.com');

INSERT INTO Specializations (SpecializationName, Description) VALUES
('CrossFit', 'High-intensity functional movements'),
('Yoga', 'Flexibility, posture, and core control'),
('Bodybuilding', 'Hypertrophy and strength resistance'),
('Nutrition Coaching', 'Dietary planning and macro tracking');

INSERT INTO TrainerSpecializations (TrainerID, SpecializationID) VALUES
(1, 1),
(1, 3),
(2, 2),
(2, 4),
(3, 1);

INSERT INTO Classes (ClassName, TrainerID, RoomNumber, ScheduleTime) VALUES
('Morning HIIT', 1, 'Room A', '2026-10-31T08:00:00'),
('Evening Yoga', 2, 'Room B', '2026-11-01T18:30:00'),
('CrossFit Challenge', 3, 'Room C', '2026-11-02T10:00:00');

INSERT INTO ClassBookings (MemberID, ClassID, BookingDate) VALUES
(1, 1, '2026-10-29T12:00:00'),
(2, 2, '2026-10-30T09:20:00'),
(4, 2, '2026-10-30T19:45:00'),
(2, 3, '2026-10-30T09:25:00'),
(5, 1, '2026-10-31T07:40:00');

INSERT INTO Equipment (EquipmentName, Category) VALUES
('Treadmill', 'Cardio'),
('Barbell 20kg', 'Strength'),
('Cable Crossover Machine', 'Strength'),
('Bicycle', 'Cardio');
