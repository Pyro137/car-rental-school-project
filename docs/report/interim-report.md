# Interim Report

**ÇUKUROVA UNIVERSITY**
**FACULTY OF ENGINEERING**
**DEPARTMENT OF COMPUTER ENGINEERING**
**CEN317 ENGINEERING DESIGN**

**INTERIM REPORT**

**WEB-BASED CAR RENTAL PLATFORM WITH FLEET MANAGEMENT AND LLM-BASED RECOMMENDATIONS**

2022556033 - Metin Işıkcan
2023555001 - Gizem Acer
[STUDENT NUMBER] - Enes [SURNAME]

NOVEMBER 2026
ADANA

---

## INTERIM REPORT ABSTRACT

This project is a web platform where customers can search for and rent cars, and rental
companies can manage their own fleet. Customers filter cars by brand, category, transmission,
fuel type, number of seats and price. In later stages they will choose a date range, see only
the cars that are free in that range, complete a simulated payment, filter cars on a map and
ask for a car suggestion from a large language model (LLM).

The application is built with Python, FastAPI and PostgreSQL. Pages are rendered on the server
with Jinja2 templates and styled with Bootstrap. The code is split into three layers: routers
for HTTP, services for business rules and models for database tables. To prevent the same car
from being booked twice for overlapping dates, we use a PostgreSQL exclusion constraint on the
reservation table instead of checking availability in application code.

The work is planned in three milestones. Milestone 1 is complete: user registration and login
with two roles, the car list with six filters, the car details page, fleet management for
companies (add, edit, deactivate) and demo data with 30 cars. Automated tests run on every pull
request. Reservations, payment simulation, the map and the LLM recommendation are planned for
the remaining milestones.

**Keywords:** car rental, web application, FastAPI, PostgreSQL, large language models

---

## CONTENTS

| Section | Page |
| --- | --- |
| INTERIM REPORT ABSTRACT | i |
| CONTENTS | ii |
| ABBREVIATIONS AND SYMBOLS | iii |
| LIST OF TABLES | iv |
| LIST OF FIGURES | v |
| 1. PROJECT INTRODUCTION | 1 |
| 2. RELEVANT STUDIES AND LITERATURE REVIEW | |
| 3. PROJECT MATERIALS | |
| 3.1. Software and Tools | |
| 3.2. System Architecture | |
| 3.3. Data Model | |
| 3.4. Methods | |
| 3.5. Development Process | |
| 4. CURRENT STATE OF THE PROJECT | |
| 5. FUTURE IMPROVEMENTS FOR THE PROJECT | |
| ACKNOWLEDGEMENTS | |
| REFERENCES | |
| ABOUT THE AUTHORS AND AUTHOR CONTRIBUTIONS | |
| APPENDICES | |

## ABBREVIATIONS AND SYMBOLS

| Abbreviation | Meaning |
| --- | --- |
| API | Application Programming Interface |
| CI | Continuous Integration |
| HTML | HyperText Markup Language |
| LLM | Large Language Model |
| ORM | Object-Relational Mapping |
| PR | Pull Request |
| SQL | Structured Query Language |
| TL | Turkish Lira |

## LIST OF TABLES

| Table | Page |
| --- | --- |
| Table 3.1. Software, versions and purposes | |
| Table 4.1. Pages completed in Milestone 1 | |

## LIST OF FIGURES

| Figure | Page |
| --- | --- |
| Figure 3.1. Use case diagram | |
| Figure 4.1. Car list with filters | |
| Figure 4.2. Car details page | |
| Figure 4.3. "My fleet" page | |
| Figure 4.4. Add car form | |

---

## 1. PROJECT INTRODUCTION

Renting a car online is common today. Large companies run their own booking sites, and
comparison sites collect offers from many companies in one list. Most of these sites let users
pick dates and filter the results, but they differ in what they show and how much control
small rental companies have over their own listings.

In this project we build a simpler version of such a platform as a school MVP. It has two kinds
of users. A customer searches for a car, looks at its details and, in later milestones, rents
it for a date range with a fake card payment. A company is a user who adds its own cars, edits
them and takes them out of the list when needed. On top of this we add two parts that are
interesting from an engineering point of view: preventing double bookings when two customers
try to rent the same car at the same time, and suggesting cars with an LLM based on the
customer's budget, number of passengers and purpose of travel.

The project has seven required features: car filtering, date range selection, payment
simulation, fleet management, map-based filtering, concurrency control and LLM recommendation.
Our aim is to have all seven working by the final presentation, with simple and correct code
rather than many extra features.

The rest of the report is organised as follows. Section 2 looks at similar platforms and at
studies on concurrency control and LLM-based recommendation. Section 3 describes the software,
architecture and data model. Section 4 explains what works at the moment, and Section 5 lists
the work left until the final presentation.

## 2. RELEVANT STUDIES AND LITERATURE REVIEW

**Similar platforms.** We looked at three car rental services. Hertz Türkiye rents out the
company's own fleet through a four-step booking flow: dates and location, vehicle group,
extras, and a review before payment. Cars are shown by category without user-facing filters
(Hertz Türkiye, n.d.). Turo is a peer-to-peer marketplace where individual hosts list their own
cars; after choosing location and dates, users can filter by price, vehicle type, make, year,
seats and fuel type (Turo, n.d.). Rentalcars.com collects offers from many suppliers in one
list and lets users filter by supplier, transmission, category, price, rating and fuel type
(Rentalcars.com, n.d.). Our filters are close to Turo and Rentalcars.com, while our company role
is closer to Turo, where each owner manages only their own cars. Sahu et al. (2024) describe a
web-based vehicle rental system with a vehicle provider role and machine learning based
recommendations, which is similar in scope to our project.

**Concurrency control.** When two customers try to book the same car for overlapping dates at
the same time, a simple "check first, then insert" approach can let both bookings through.
Chaudhry and Yousaf (2022) review concurrency control methods and the problems that appear
when many transactions work on the same data. PostgreSQL offers explicit table and row locks,
but its documentation warns that explicit locking can increase the risk of deadlocks
(PostgreSQL Global Development Group, n.d.-b). Another option is an exclusion constraint, which
guarantees that no two rows satisfy a given condition at the same time and can be limited to
some rows with a `WHERE` clause (PostgreSQL Global Development Group, n.d.-a). Combined with
range types such as `DATERANGE` and the overlap operator, it can reject overlapping reservations
directly in the database (PostgreSQL Global Development Group, n.d.-c). We chose this approach.

**LLM-based recommendation.** LLMs can produce answers that sound right but are not based on
real data. Fan et al. (2024) survey retrieval-augmented LLMs, which first retrieve relevant
data and then let the model generate an answer from it, to reduce such errors. Zhu et al.
(2025) combine an LLM with collaborative filtering for conversational recommendation and report
better results than several baselines. Our planned design follows the same idea in a simple
form: the database first selects cars that match the customer's budget and passenger count,
the LLM only ranks these candidates, and the returned car ids are checked against the
candidate list.

## 3. PROJECT MATERIALS

### 3.1. Software and Tools

The project is a Python web application with server-rendered HTML and a PostgreSQL database.
Table 3.1 lists the software we use. Python package versions are taken from the project's
dependency list.

**Table 3.1.** Software, versions and purposes.

| Software or tool | Version | Purpose |
| --- | --- | --- |
| Python | 3.13 | Programming language |
| FastAPI | 0.143.0 | HTTP routes, form handling and dependencies |
| Uvicorn | 0.54.0 | Application server |
| SQLAlchemy | 2.1.4 | Database access and ORM models |
| PostgreSQL | 16 | Database and reservation constraint |
| psycopg | 3.3.6 | PostgreSQL driver |
| Jinja2 | 3.1.6 | Server-rendered HTML templates |
| pydantic-settings | 2.15.0 | Settings from environment variables |
| python-multipart | 0.0.32 | Form data parsing |
| pwdlib (Argon2) | 0.3.1 | Password hashing |
| itsdangerous | 2.2.0 | Signed session cookies |
| Bootstrap | 5.3 | Page layout and form styling |
| Leaflet | 1.x | Interactive map with OpenStreetMap tiles (planned) |
| pytest | 9.1.1 | Automated tests |
| Ruff | 0.17.0 | Code formatting and linting |
| uv, Docker Compose, Git and GitHub | | Dependency management, database setup, version control and review |

### 3.2. System Architecture

The system is a single web application organised in three layers. Routers handle HTTP
requests, check the user's role and return a page or a redirect. Services contain the business
rules and the database queries. Models define the database tables. Requests always flow from
routers to services to models. PostgreSQL runs in Docker during development, and the
application runs locally with uv. Logged-in users are kept in a signed session cookie, and each
protected page states which role (customer or company) may open it.

Figure 3.1 shows the use case diagram with the two actors, Customer and Company, and the LLM
service as a secondary actor.

[Figure 3.1. Use case diagram — to be added from docs/diagrams/use-case.png]

**Figure 3.1.** Use case diagram.

### 3.3. Data Model

The database has three tables: `users`, `cars` and `reservations`. The `users` table stores
account details, a password hash and the role (`customer` or `company`); a company is a user
with a company name. Each car belongs to a company through `owner_id` and stores its brand,
model, category, seats, transmission, fuel type, daily price, location and an active flag. Each
reservation links a customer to a car and stores the rental period as a `DATERANGE`, the total
price, the status and only the last four digits of the card. Prices use `Decimal` values in TL.
Nothing is deleted: cars are deactivated and reservations are cancelled.

### 3.4. Methods

**Concurrency control.** The reservation table has an exclusion constraint named
`no_double_booking`. It rejects a new confirmed reservation if the same car already has a
confirmed reservation with an overlapping period. The constraint was created together with the
tables in Milestone 1 and will be used by the booking service in Milestone 2.

**LLM-based recommendation.** Planned for Milestone 3: an SQL query pre-filters the cars, the
LLM ranks the candidates, and the returned ids are validated before they are shown.

### 3.5. Development Process

Work is split into small task cards, and each card is one branch and one pull request. Every
pull request is reviewed by the team lead before it is merged. A CI pipeline on GitHub runs
code formatting, linting and the test suite against a real PostgreSQL database for every pull
request. Team members used AI coding assistants; a shared instruction file in the repository
keeps the generated code in the same style, and each pull request states which tool was used
and what was changed by hand.

## 4. CURRENT STATE OF THE PROJECT

Milestone 1 is complete. A user can register as a customer or as a company, log in and log
out. Pages are protected by role: a customer who opens a company page gets an error, and a user
who is not logged in is sent to the login page. Table 4.1 lists the pages built in this
milestone.

**Table 4.1.** Pages completed in Milestone 1.

| Page | Who uses it | What it does |
| --- | --- | --- |
| Sign up, Log in | Everyone | Creates an account or logs in |
| Cars | Everyone | Lists active cars with six filters |
| Car details | Everyone | Shows one car and the company offering it |
| My fleet | Company | Lists the company's own cars with their status |
| Add car, Edit car | Company | Adds a new car or changes an existing one |

The car list shows only active cars, sorted by price, and can be filtered by brand, category,
transmission, fuel type, minimum seats and a price range (Figure 4.1). The selected filters
stay in the address bar, so a search can be shared as a link. Each car has a details page with
its features and the company that offers it (Figure 4.2).

[Figure 4.1. Screenshot of the car list page with filters]

**Figure 4.1.** Car list with filters.

[Figure 4.2. Screenshot of a car details page]

**Figure 4.2.** Car details page.

A company sees only its own cars on the "My fleet" page (Figure 4.3). It can add a car with a
form (Figure 4.4), edit it later and deactivate it. A deactivated car disappears from the
customer list but stays in the company's fleet and can be activated again. If a company tries
to open another company's car, the page answers "not found", so it cannot even tell whether
that car exists.

[Figure 4.3. Screenshot of the "My fleet" page]

**Figure 4.3.** "My fleet" page.

[Figure 4.4. Screenshot of the add car form]

**Figure 4.4.** Add car form.

All form input is checked on the server, not only in the browser; invalid input shows a
readable error page. A seed script resets the database and loads demo data: three companies,
one customer and 30 cars in five cities, chosen so that every filter option returns at least
one car. The test suite has more than 60 automated tests and uses a separate test database.
The source code is available in the project repository (Appendix A).

## 5. FUTURE IMPROVEMENTS FOR THE PROJECT

The remaining work until the final presentation is:

- **Date range and availability:** the customer chooses pick-up and return dates and sees only
  the cars that are free in that range.
- **Reservation and payment simulation:** a fake card form; only the last four digits are
  stored. Customers can see and cancel their own reservations, and companies can see the
  reservations for their cars.
- **Concurrency control:** the booking service will rely on the `no_double_booking` constraint
  and show a clear message when a car has just been taken by someone else.
- **Map-based filtering:** a Leaflet map with a "Search this area" button that filters cars by
  the visible map area.
- **LLM recommendation:** the customer enters a budget, number of passengers and purpose, and
  the system suggests suitable cars as described in Section 3.4.
- **Report:** completing the use case diagram, adding an architecture figure and moving the
  report into the final template.

## ACKNOWLEDGEMENTS

We would like to thank the instructors of the CEN317 Engineering Design course for their
guidance. This project did not receive any financial or institutional support.

## REFERENCES

Chaudhry, N., & Yousaf, M. M. (2022). Concurrency control for real-time and mobile transactions: Historical view, challenges, and evolution of practices. *Concurrency and Computation: Practice and Experience, 34*(3), Article e6549. https://doi.org/10.1002/cpe.6549

Fan, W., Ding, Y., Ning, L., Wang, S., Li, H., Yin, D., Chua, T.-S., & Li, Q. (2024). A survey on RAG meeting LLMs: Towards retrieval-augmented large language models. In *Proceedings of the 30th ACM SIGKDD Conference on Knowledge Discovery and Data Mining* (pp. 6491–6501). Association for Computing Machinery. https://doi.org/10.1145/3637528.3671470

Hertz Türkiye. (n.d.). *Hertz Türkiye* [Website]. Retrieved October 21, 2026, from https://www.hertz.com.tr

PostgreSQL Global Development Group. (n.d.-a). *CREATE TABLE* (PostgreSQL 18 documentation). Retrieved October 21, 2026, from https://www.postgresql.org/docs/current/sql-createtable.html

PostgreSQL Global Development Group. (n.d.-b). *Explicit locking* (PostgreSQL 18 documentation, Section 13.3). Retrieved October 21, 2026, from https://www.postgresql.org/docs/current/explicit-locking.html

PostgreSQL Global Development Group. (n.d.-c). *Range types* (PostgreSQL 18 documentation, Section 8.17). Retrieved October 21, 2026, from https://www.postgresql.org/docs/current/rangetypes.html

Rentalcars.com. (n.d.). *Cheap car rental, price match guarantee*. Retrieved October 21, 2026, from https://www.rentalcars.com

Sahu, A., Katlana, A., Sharma, A., Baniya, M. Y., Sureliya, S., & Kanungo, S. (2024). Vehicle rental management system: OnDemand Vehicle Ride. In *2024 International Conference on Advances in Computing Research on Science Engineering and Technology (ACROSET)* (pp. 1–11). IEEE. https://doi.org/10.1109/ACROSET62108.2024.10743592

Turo. (n.d.). *Turo* [Website]. Retrieved October 21, 2026, from https://turo.com

Zhu, Y., Wan, C., Steck, H., Liang, D., Feng, Y., Kallus, N., & Li, J. (2025). Collaborative retrieval for large language model-based conversational recommender systems. In *Proceedings of the ACM on Web Conference 2025* (pp. 3323–3334). Association for Computing Machinery. https://doi.org/10.1145/3696410.3714908

## ABOUT THE AUTHORS AND AUTHOR CONTRIBUTIONS

**Metin Işıkcan** is the team lead. He planned the project, split the work into task cards and
wrote the shared coding rules for the team. He set up the project skeleton, the Docker
database, the GitHub repository and the CI pipeline. He built the database models with the
double-booking constraint, the test setup, registration and login with role-based access, the
shared page template and error page, the car list with filters and the first version of the
seed script. He also built the edit car page, the activate/deactivate button and the car
details page, prepared the APA reference list, and reviewed and merged every pull request.

**Gizem Acer** prepared the demo data: she extended the seed script to three companies and 30
cars across five cities, making sure every filter option has results. She also collected and
summarised the sources for the literature review on similar platforms, concurrency control and
LLM-based recommendation.

**Enes [SURNAME]** built the fleet management features for companies: the fleet service with
the car form validation, the "My fleet" page, the add car form, and the ownership check, update
and activate/deactivate functions, together with their tests. He also wrote the first draft of
the Project Materials section of this report.

## APPENDICES

### Appendix A: Source Code

The full source code is available at:
https://github.com/Pyro137/car-rental-school-project

The `README.md` file explains how to set up and run the project and gives a short scenario to
try it from start to end.

### Appendix B: Folder Structure

```text
car-rental-school-project
->app
    ->main.py            (application setup)
    ->models.py          (database tables)
    ->routers            (HTTP layer: auth, cars, fleet)
    ->services           (business rules and queries)
    ->templates          (HTML pages)
    ->static
->scripts
    ->seed.py            (demo data)
->tests                  (automated tests)
->docs                   (plans, task cards, report drafts)
->docker-compose.yml
->pyproject.toml
->README.md
```
