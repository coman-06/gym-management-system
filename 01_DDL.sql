create database GymManagementDB
go

use GymManagementDB
go

create table Members
(
MemberID int identity (1, 1) primary key,
FirstName varchar(50) not null,
LastName varchar(50) not null,
DateOfBirth date,
PhoneNr varchar(20) not null,
Email varchar(50) not null unique,
JoinDate datetime not null default getdate()
)

create table MembershipTypes
(
MembershipTypeID int identity (1, 1) primary key,
TypeName varchar(50) not null unique,
MonthlyFee decimal(10, 2) not null check (MonthlyFee > 0)
)

create table Subscriptions
(
SubscriptionID int identity (1, 1) primary key,
MemberID int not null foreign key references Members(MemberID),
MembershipTypeID int not null foreign key references MembershipTypes(MembershipTypeID),
StartDate date not null,
EndDate date not null, -- first day that is no longer covered
Status varchar(20) not null check (Status in ('Active', 'Expired', 'Cancelled')),
check (EndDate > StartDate)
)

create table Payments
(
PaymentID int identity (1, 1) primary key,
SubscriptionID int not null foreign key references Subscriptions(SubscriptionID),
Amount decimal(10, 2) not null check (Amount > 10),
PaymentDate datetime not null default getdate(),
PaymentMethod varchar(30) not null check (PaymentMethod IN ('Credit Card', 'Cash', 'Bank Transfer'))
)

create table Trainers
(
TrainerID int identity(1, 1) primary key,
FirstName varchar(50) not null,
LastName varchar(50) not null,
PhoneNr varchar(20) not null,
Email varchar(100) not null unique
)

create table Specializations
(
SpecializationID int identity(1, 1) primary key,
SpecializationName varchar(50) not null unique,
Description varchar(255) null
)

create table TrainerSpecializations
(
TrainerID int not null foreign key references Trainers(TrainerID),
SpecializationID int not null foreign key references Specializations(SpecializationID),
primary key (TrainerID, SpecializationID)
)

create table Classes
(
ClassID int identity(1, 1) primary key,
ClassName varchar(100) not null,
TrainerID int not null foreign key references Trainers(TrainerID),
RoomNumber varchar(10) not null,
ScheduleTime datetime not null
)

create table ClassBookings
(
BookingID int identity(1, 1) primary key,
MemberID int not null foreign key references Members(MemberID),
ClassID int not null foreign key references Classes(ClassID),
BookingDate datetime not null default getdate(),
unique (MemberID, ClassID)
)

create table Equipment
(
EquipmentID int identity(1, 1) primary key,
EquipmentName varchar(100) not null,
Category varchar(50) not null
)
