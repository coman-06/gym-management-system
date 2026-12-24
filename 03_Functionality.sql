use GymManagementDB
go

-- Requirement 1: Total spending per member
-- Description: Members who spent more than 100.00 RON across all payments, with the payment count and total spent.
select M.MemberID, M.FirstName + ' ' + M.LastName as FullName, count(P.PaymentID) as TotalPayments,
sum(P.Amount) as TotalSpent from Members M join Subscriptions S on M.MemberID = S.MemberID
join Payments P on S.SubscriptionID = P.SubscriptionID group by M.MemberID, M.FirstName, M.LastName
having sum(P.Amount) > 100.00 order by TotalSpent desc

-- Requirement 2: Classes with no bookings
-- Description: All classes that currently have zero member bookings.
select C.ClassID, C.ClassName, C.RoomNumber, C.ScheduleTime from Classes C left join ClassBookings CB on
C.ClassID = CB.ClassID where CB.BookingID is null

-- Requirement 3: Active VIP members
-- Description: Members with an active VIP membership plan.
select M.MemberID, M.FirstName + ' ' + M.LastName as FullName, M.Email from Members M
where exists (select 1 from Subscriptions S join MembershipTypes MT on
S.MembershipTypeID = MT.MembershipTypeID where S.MemberID = M.MemberID and
MT.TypeName = 'VIP' and S.Status = 'Active')

-- Requirement 4: Young members and their activity
-- Description: Members born in or after the year 2000, with the number of classes each one booked.
select M.MemberID, M.FirstName + ' ' + M.LastName as FullName, M.DateOfBirth, count(CB.BookingID) as TotalBookings
from Members M left join ClassBookings CB on M.MemberID = CB.MemberID where M.DateOfBirth >= '2000-01-01'
group by M.MemberID, M.FirstName, M.LastName, M.DateOfBirth order by TotalBookings desc, M.DateOfBirth desc

-- Requirement 5: Equipment per category
-- Description: Equipment categories with at least 2 items, with the item count and the names of the items.
select Category, count(*) as TotalItems, string_agg(EquipmentName, ', ') as Items from Equipment
group by Category having count(*) >= 2 order by TotalItems desc, Category

-- Requirement 6: Members per email provider
-- Description: How many members use each email provider (the part of the address after @).
select substring(Email, charindex('@', Email) + 1, len(Email)) as EmailProvider, count(*) as TotalMembers
from Members group by substring(Email, charindex('@', Email) + 1, len(Email)) order by TotalMembers desc, EmailProvider

-- Requirement 7: Revenue per membership type
-- Description: Number of active subscriptions, total revenue and average, minimum and maximum payment for each plan.
select MT.TypeName, count(distinct S.SubscriptionID) as ActiveSubscriptions, sum(P.Amount) as TotalRevenue,
avg(P.Amount) as AveragePayment, min(P.Amount) as MinPayment, max(P.Amount) as MaxPayment from
MembershipTypes MT join Subscriptions S on MT.MembershipTypeID = S.MembershipTypeID join Payments P on
S.SubscriptionID = P.SubscriptionID where S.Status = 'Active' group by MT.TypeName order by TotalRevenue desc

-- Requirement 8: Members without bookings
-- Description: Members who do not have any class bookings.
select MemberID, FirstName + ' ' + LastName as FullName, PhoneNr, Email from Members where
MemberID not in (select MemberID from ClassBookings)

-- Requirement 9: Expire overdue subscriptions
-- Description: Active subscriptions that reached their end date become Expired.
update Subscriptions set Status = 'Expired' where EndDate < getdate() and Status = 'Active'

-- Requirement 10: Remove bookings that are no longer covered
-- Description: Deletes the bookings for upcoming classes that no active subscription of the member covers.
delete CB from ClassBookings CB join Classes C on CB.ClassID = C.ClassID where C.ScheduleTime > getdate()
and not exists (select 1 from Subscriptions S where S.MemberID = CB.MemberID and S.Status = 'Active'
and S.StartDate <= C.ScheduleTime and S.EndDate > cast(C.ScheduleTime as date))
