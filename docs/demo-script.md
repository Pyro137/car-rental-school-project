# Demo Script (5 minutes)

## Before the demo

1. `docker compose up -d`
2. `uv run python -m scripts.seed` (resets the database; run it again before every rehearsal)
3. Put `LLM_API_KEY` in `.env`, then `uv run uvicorn app.main:app --reload`
4. Open a normal browser window on <http://localhost:8000/login> for the customer, and a private
   window on the same address for the company. Two windows keep the two logins separate.

All passwords are `demo1234`. Below, **D** is the day of the demo, so "D+5" means five days later.

## Flow

| Time | Who | Click | Say |
|---|---|---|---|
| 0:00 | Metin | Log in as `customer@example.com`. | "This is a car rental platform. Customers find and book cars, rental companies manage their fleet." |
| 0:20 | Gizem | **Cars**: choose *Sedan* and *Automatic*, pick-up D+5, return D+7, **Filter**. | "Cars can be filtered by their properties and dates. Only cars that are free for these dates are listed." |
| 1:00 | Enes | Map: move to Izmir, **Search this area**, then **Clear area**. See the note below. | "The list can also be limited to the area visible on the map." |
| 1:30 | Gizem | **Recommend**: budget 2000, 2 passengers, D+5 to D+7, Adana, purpose "A two-day city trip with small luggage", **Get recommendations**. | "The database first removes cars that do not fit. The language model only ranks what is left, and we check every id it returns. If it is unavailable, we show the cheapest cars." |
| 2:20 | Gizem | On **Renault Clio**: **View and book**, then **Book now**. Right-click the tab, **Duplicate**. | "The price is calculated from the dates. We keep this second tab for later." |
| 2:45 | Gizem | First tab: name "Demo Customer", card `4242 4242 4242 4242`, expiry `12/30`, CVV `123`, **Pay and book**. | "Payment is simulated. Only the last four digits of the card are stored." |
| 3:15 | Metin | Second tab: enter the same card, **Pay and book**. The page says the car was just booked. | "Both tabs saw the car as free. The database has an exclusion constraint that rejects overlapping reservations, so the second request gets a 409 error. A check in Python alone could let both through." |
| 4:00 | Enes | Private window: log in as `acme@example.com`. **My fleet**, then **Incoming reservations**. | "A company sees the reservations for its own cars, including the one we just made." |
| 4:30 | Enes | **My fleet**: **Deactivate** a car, then **Activate** it. | "Cars are never deleted, only deactivated. A company cannot open another company's car." |
| 4:55 | Metin | Stop. | "Thank you. We are happy to take questions." |

**Map step:** the map (cards 3.2a and 3.3a) is not in the application yet. Until it is merged,
skip the 1:00 row.

## If something goes wrong

- **Blue box "Smart ranking is unavailable":** the model did not answer. Continue and explain the
  fallback.
- **Renault Clio is not recommended:** open it from **Cars** and choose D+5 to D+7 on its page.
- **The first payment says the car is already booked:** the database was not reset. Run the seed
  command again and log in again.
