# LLM Recommendation Evaluation

The table records ten sample requests run with `uv run python -m scripts.try_recommend` against
the seed data, using the model `openai/gpt-oss-120b` on Groq. "Fallback" shows whether the
cheapest-cars list replaced the model's ranking (`used_fallback`). "Outside candidates" is the
number of car ids returned by the model that were not in the SQL pre-filtered candidate list
(`dropped`). Prices are per day.

| # | Request | First pick | Reason | Fallback | Outside candidates | Suitable? |
|---|---|---|---|---|---|---|
| 1 | Istanbul, 5000 TL, 1 person, 2 days: business trip, comfortable car | Mercedes-Benz E-Class (4500 TL) | Premium comfort and smooth ride, ideal for business meetings. | No | 0 | Yes. A luxury sedan fits a business trip and is within budget. |
| 2 | Ankara, 3000 TL, 5 people, 7 days: family holiday with lots of luggage | Ford Transit (2500 TL) | Spacious van with ample cargo area, comfortably seats 5 passengers plus luggage. | No | 0 | Yes. A van leaves room for both the family and the luggage. |
| 3 | Ankara, 4000 TL, 4 people, 4 days: winter drive on snowy mountain roads | Audi Q5 (3800 TL) | Audi Q5 offers AWD, hybrid power, and automatic transmission—excellent grip and convenience for snowy mountain driving. | No | 0 | Partly. An SUV is a good choice, but the model was not given any information about all-wheel drive. |
| 4 | Istanbul, 1500 TL, 2 people, 3 days: city driving, very small parking spaces | Toyota Yaris (950 TL) | Compact size and easy maneuverability, perfect for tight city parking. | No | 0 | Yes. A small car suits narrow parking spaces. |
| 5 | Izmir, 4000 TL, 2 people, 3 days: low emissions | Tesla Model 3 (3500 TL) | Zero tailpipe emissions, ideal for eco‑friendly travel with two passengers. | No | 0 | Yes. It is an electric car and within budget. |
| 6 | Antalya, 1000 TL, 2 people, 10 days: cheapest car for a student holiday | Opel Corsa (800 TL) | Economy model with enough seats and low daily price, perfect for a budget student holiday. | No | 0 | Yes. It is the cheapest car in Antalya. |
| 7 | Adana, 2000 TL, 7 people, 2 days: team trip to a football match | Volkswagen Caddy (1800 TL) | Seats 7, perfect for the whole team; spacious van suitable for group travel. | No | 0 | Yes. It has enough seats for seven people. |
| 8 | Izmir, 3000 TL, 4 people, 5 days: long coastal road trip, fuel cost matters | Volkswagen Golf (1400 TL) | Diesel sedan with good fuel efficiency and moderate price, suitable for a long coastal trip with four passengers. | No | 0 | Yes. A diesel car keeps fuel costs low on a long trip. |
| 9 | Istanbul, 7000 TL, 2 people, 1 day: wedding, impressive car | Porsche Cayenne (6500 TL) | Spacious luxury SUV with premium features, perfect for a memorable wedding arrival. | No | 0 | Yes. It is the most expensive car within the budget and looks impressive. |
| 10 | Adana, 500 TL, 2 people, 3 days: visit to relatives | None | No car matches the budget, so the model was not called. | No | 0 | Yes. Showing no result is correct here. |

## Summary

Nine requests had at least one candidate car and were ranked by the model. Eight of the nine
first picks were judged suitable and one (request 3) partly suitable. The model returned no car
id outside the candidate list. The tenth request had no matching car, so the page shows an empty
result without calling the model. The fallback was not used in this run. In an earlier run without
an API key, all nine requests with candidates used the fallback.

## Observations and suggestions

- In request 3 the reason mentions all-wheel drive, which is not part of the car data sent to the
  model. Customers could read such a claim as a fact about the car. Suggestion: add a rule to the
  system prompt that reasons may only use the fields given for each candidate.
- Checking candidate ids protects the choice of cars, but not the text of the reasons.
