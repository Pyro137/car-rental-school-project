# Manual test scenarios

Environment: local app (`uv run uvicorn app.main:app --reload`) with fresh seed data (`uv run python -m scripts.seed`). Demo password: `demo1234`. Dates below are examples; use dates in the future.

| No | Scenario | Steps | Expected | Actual | Result |
| --- | --- | --- | --- | --- | --- |
| 1 | Customer signs up and logs in | 1. Open /register. 2. Choose "Customer", fill the form, submit. 3. Check the menu. | Account is created, user is logged in, menu shows "My reservations". | | |
| 2 | Login with a wrong password | 1. Open /login. 2. Enter `customer@example.com` and a wrong password. | Login is rejected with an error and the user stays logged out. | | |
| 3 | Access rules | 1. Log in as customer, open /fleet. 2. Log out, open /reservations. | Customer gets 403 on /fleet. Anonymous user is redirected to /login. | | |
| 4 | Filter by brand | 1. Open /cars. 2. Choose a brand in the filter, submit. | Only cars of that brand are listed. | | |
| 5 | Filter by price range | 1. Open /cars. 2. Enter min and max price, submit. | Only cars whose daily price is inside the range are listed. | | |
| 6 | Only one date in the filter (error) | 1. Open /cars?start=2026-12-20 (no end date). | "Invalid input" page (422) says pick-up and return dates must be given together. | | |
| 7 | Company adds a car | 1. Log in as `acme@example.com`. 2. My fleet, Add car, fill the form, save. | "Car added." is shown once and the car appears in My fleet as Active. | | |
| 8 | Company deactivates a car | 1. In My fleet click Edit, change the price, save. 2. Click Deactivate. 3. Log out and open /cars and the car's details page. | Price is updated, badge shows Inactive, car is missing from /cars and its details page returns 404. | | |
| 9 | Invalid car form (error) | 1. Add car with daily price 0 (or a negative price). | Form is rejected with an "Invalid input" page (422), no car is saved. | | |
| 10 | Successful booking | 1. Log in as customer. 2. Open /cars/1/checkout?start=2026-12-20&end=2026-12-23. 3. Pay with 4242 4242 4242 4242, 12/28, CVV 123. | Total is days x daily price. "Reservation confirmed." appears and /reservations shows the booking with "•••• 4242" and status Confirmed. | | |
| 11 | Booking with a past date (error) | 1. Open checkout with start in the past. | Error page (400): "Pick-up date cannot be in the past." | | |
| 12 | Invalid card data (error) | 1. On checkout enter a 4-digit card number, submit. 2. Repeat with expiry 01/20. | Card number "must have 16 digits" error, expired card "Card has expired." error. No reservation is created. | | |
| 13 | Double booking is blocked (error) | 1. Book a car for 2026-12-20 to 2026-12-23. 2. Log in as a second customer. 3. Open /cars?start=2026-12-21&end=2026-12-22. 4. Open checkout for the same car and dates and pay. | Car is missing from the filtered list. Payment returns 409 "Not available". | | |
| 14 | Cancel a reservation and rebook | 1. In /reservations click Cancel on a future booking. 2. Book the same car and dates again. | "Reservation cancelled." is shown, status is Cancelled, Cancel button disappears. The same dates can be booked again. | | |
| 15 | Cancel is not offered when it must not be (error) | 1. Book a car with pick-up today. 2. Open /reservations. 3. Log in as another customer and open /reservations. | No Cancel button for the booking that starts today. The other customer sees "No reservations yet." | | |