## 5. CONCLUSIONS

In this project we built a web platform where customers search for cars and rent them for a
date range, and rental companies manage their own fleet. The aim was a small system with
simple and correct code rather than many features. All seven required features work in the
final version (Table 5.1), and every rule in the services is covered by the 192 automated tests
described in Section 4.1.

**Table 5.1.** Required features and their final state.

| # | Feature | Met? | How it was built | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Car filtering | Yes | Six filters on the car list, kept in the address | Figure 4.2, Table 4.3 |
| 2 | Date range selection | Yes | Pick-up and return dates; only free cars are listed | Figures 4.2 and 4.3 |
| 3 | Payment simulation | Yes | Fake card form; only the last four digits are stored | Figure 4.4 |
| 4 | Fleet management | Yes | Companies add, edit, deactivate and activate their own cars | Figure 4.10 |
| 5 | Map-based filtering | Yes | Leaflet map; "Search this area" filters by the visible area | Figure 4.9 |
| 6 | Concurrency control | Yes | PostgreSQL exclusion constraint on the rental period | Table 4.4, Figure 4.6 |
| 7 | LLM recommendation | Yes | SQL pre-filter, the model ranks, the ids are checked | Table 4.6, Figure 4.8 |

Two results are the most important for us. First, leaving the double-booking rule to the
database was the right choice. In the parallel test, the constraint allowed exactly one of 50
bookings in every run, while the common "check first, then insert" approach let through 366
extra bookings in ten runs. The test on the CI server also showed us a case we had not planned
for, a deadlock between two overlapping bookings, which we then handled in the same way as a
normal conflict. Second, the language model is useful when it only ranks cars that the
database has already chosen. Because the ids are checked, the model could never show a car that
breaks the budget, seat or date rules, and the page still worked without an API key.

**Known limitations.** The system is a school MVP and has the following limits:

- **Payment.** The payment is only a simulation. The car is not held while the customer fills in
  the card form, so a second customer can take it in the meantime; the first one then sees the
  "Not available" page.
- **LLM reasons.** The id check protects which cars are shown, but not what the model writes
  about them. In one evaluation request the reason mentioned all-wheel drive, which is not in our
  car data (Table 4.6, request 3). The recommendation also depends on an external service with a
  free-tier limit; when it fails, the cheapest cars are shown instead.
- **Security.** Forms have no CSRF token. The session cookie uses the `SameSite=Lax` setting,
  which blocks the common cross-site form attacks in modern browsers, but a real deployment
  should add tokens as well.
- **Dates and places.** Reservations use whole days without pick-up times, and a car is picked up
  and returned in the same city.
- **Hosting.** The demo runs on Render's free plan. The service sleeps when it is not used, so
  the first page can take about a minute, and the free database is deleted after 30 days.
- **Map.** The visible area is filtered with simple latitude and longitude ranges. This is
  correct for Türkiye, but not for an area that crosses the 180° meridian.

**Future work.** With more time, we would improve the system in this order:

1. Hold the car for a few minutes during checkout and connect a real payment provider in test
   mode.
2. Add CSRF tokens and move the deployment to a paid plan with a permanent database.
3. Allow the model's reasons to use only the fields that were sent, and evaluate the
   recommendation with more requests and more than one judge.
4. Add pick-up times, different pick-up and return places, and e-mail confirmations.
5. Let customers rate cars and companies, and use these ratings in the recommendation.
