# Görev kartları: Milestone 2

Oct 10, 2026 · @Metin

Milestone 2 kartları Milestone 1 biter bitmez kullanılır; Milestone 1 sırasında kodda bir şey değişirse önce bu kartlar güncellenir.

## Kart dizini

22 kart var: 7'si Metin'de, 6'sı B'de, 9'u C'de. Rezervasyon çekirdeği (2.1a, 2.2a) diğer her şeyin ön koşuludur ve ilk hafta biter.

| Kart | Başlık | Sahip | Bağımlı | Durum |
| --- | --- | --- | --- | --- |
| 2.1a | Tarih kuralları ve tutar | Metin | 1.2b | Başlamadı |
| 2.1b | Müsaitlik koşulu ve tarih filtresi | Metin | 2.1a, 1.5a | Başlamadı |
| 2.2a | Rezervasyon oluşturma | Metin | 2.1b | Başlamadı |
| 2.3a | Eşzamanlılık testi | Metin | 2.2a | Başlamadı |
| 2.1c | Liste sayfasına tarih alanları | B | 2.1b | Başlamadı |
| 2.4a | Detayda tarih seçimi ve tutar önizlemesi | B | 2.1a, 1.10a | Başlamadı |
| 2.5a | Ödeme formu modeli | C | 2.1a | Başlamadı |
| 2.5b | Ödeme sayfası | C | 2.5a, 2.4a | Başlamadı |
| 2.5c | Rezervasyon kaydı | Metin | 2.2a, 2.5b | Başlamadı |
| 2.6a | Rezervasyonlarım ve iptal servisi | C | 2.2a | Başlamadı |
| 2.6b | Rezervasyonlarım sayfası ve iptal düğmesi | C | 2.6a, 2.5c | Başlamadı |
| 2.7a | Şirket rezervasyonları servisi | B | 2.2a | Başlamadı |
| 2.7b | Gelen rezervasyonlar sayfası | B | 2.7a | Başlamadı |
| 2.8a | Manuel test senaryoları | C | 2.6b | Başlamadı |
| 2.9a | ER ve mimari diyagramları | C | 1.12b | Başlamadı |
| 2.10a | Rapor 1: Introduction | C | 1.11b | Başlamadı |
| 2.10b | Rapor 2: Literature Review | C | 1.11b | Başlamadı |
| 2.10c | Rapor 3: Project Materials | B | 1.12a, 2.9a | Başlamadı |
| 2.11a | Rapor 4: Current State ve ekran görüntüleri | B | 2.6b, 2.7b | Başlamadı |
| 2.11b | Rapor 5: Future Improvements | Metin | 2.5c | Başlamadı |
| 2.12a | Ara rapor derleme | C | 2.10a–2.11b | Başlamadı |
| 2.12b | Ara rapor son okuma | Metin | 2.12a | Başlamadı |

Rapor kartları (2.10a–2.12b) teslimden en az bir hafta önce başlar; vize tarihi kesinleşince bu satırlar takvime bağlanır.

## Rezervasyon çekirdeği kartları (Metin)

Bu beş kartın kodu 10 Ekim'de PostgreSQL 16'ya karşı çalıştırıldı: kesişen ikinci kayıt reddedildi, iade günü başlayan kayıt kabul edildi, 50 paralel denemeden yalnız biri kaydedildi. Kod aşağıda olduğu gibi kullanılabilir.

### 2.1a · Tarih kuralları ve tutar

**Sahip:** Metin · **Bağımlı:** 1.2b · **Dosyalar:** `app/services/booking.py` (yeni), `tests/test_booking.py` (yeni)

```python
class InvalidDates(ValueError):
    pass


def validate_dates(start: date, end: date, today: date | None = None) -> None:
    today = today or date.today()
    if start < today:
        raise InvalidDates("Pick-up date cannot be in the past.")
    if end <= start:
        raise InvalidDates("Return date must be after the pick-up date.")


def rental_days(start: date, end: date) -> int:
    return (end - start).days


def quote(car: Car, start: date, end: date) -> Decimal:
    return car.daily_price * rental_days(start, end)
```

Testler: geçmiş tarih ve aynı günlük aralık reddedilir; 3 gün × 1200.50 = 3601.50.

### 2.1b · Müsaitlik koşulu ve tarih filtresi

**Sahip:** Metin · **Bağımlı:** 2.1a, 1.5a · **Dosyalar:** `app/services/booking.py`, `app/services/cars.py`, `tests/test_cars.py`

```python
# app/services/booking.py
def is_available(start: date, end: date) -> ColumnElement[bool]:
    """SQL condition: the car has no confirmed reservation overlapping [start, end)."""
    return ~exists().where(
        Reservation.car_id == Car.id,
        Reservation.status == "confirmed",
        Reservation.period.overlaps(Range(start, end)),
    )
```

`CarFilters`'a `start: date | None` ve `end: date | None` eklenir. `model_validator(mode="after")` iki kuralı uygular: ikisi birlikte verilir ya da hiç verilmez; `end > start`. `list_cars` ikisi de varsa `stmt.where(booking.is_available(filters.start, filters.end))` ekler. Testler: rezerve araç kesişen aralıkta listeden çıkar, bitişik aralıkta görünür; tek tarih 422 verir.

### 2.2a · Rezervasyon oluşturma

**Sahip:** Metin · **Bağımlı:** 2.1b · **Dosyalar:** `app/services/booking.py`, `tests/test_booking.py`

```python
EXCLUSION_VIOLATION = "23P01"


class CarUnavailable(Exception):
    """The car is missing, inactive, or already booked for the requested dates."""


def create_reservation(
    db: Session, *, user_id: int, car_id: int, start: date, end: date, card_last4: str
) -> Reservation:
    validate_dates(start, end)
    car = db.get(Car, car_id)
    if car is None or not car.is_active:
        raise CarUnavailable("This car is not available.")
    reservation = Reservation(
        car_id=car.id,
        user_id=user_id,
        period=Range(start, end),
        total_price=quote(car, start, end),
        card_last4=card_last4,
    )
    db.add(reservation)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if getattr(exc.orig, "sqlstate", None) == EXCLUSION_VIOLATION:
            raise CarUnavailable("This car was just booked for these dates.") from exc
        raise
    return reservation
```

Testler: tutar doğru yazılır; kesişen ikinci kayıt `CarUnavailable` fırlatır; iade günü başlayan kayıt kabul edilir; pasif araç `CarUnavailable` fırlatır.

### 2.3a · Eşzamanlılık testi

**Sahip:** Metin · **Bağımlı:** 2.2a · **Dosyalar:** `tests/test_booking_concurrency.py` (yeni)

Her thread kendi bağlantısını yarıştan önce alır; böylece 50 deneme gerçekten aynı anda veritabanına ulaşır. Uygulamanın varsayılan havuzu 15 bağlantıyla sınırlı olduğu için test kendi motorunu kurar.

```python
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.models import Reservation
from app.services import booking

ATTEMPTS = 50


def test_only_one_of_parallel_bookings_succeeds(make_user, make_car):
    customer = make_user()
    car = make_car(make_user("company"))
    start = date.today() + timedelta(days=10)
    end = start + timedelta(days=3)
    # One connection per thread, so all attempts really hit the database at the same time.
    engine = create_engine(settings.database_url, pool_size=ATTEMPTS, max_overflow=0)
    Session = sessionmaker(engine)
    barrier = threading.Barrier(ATTEMPTS)

    def attempt(_: int) -> str:
        with Session() as session:
            session.connection()  # check out the connection before the race starts
            barrier.wait()
            try:
                booking.create_reservation(
                    session, user_id=customer.id, car_id=car.id,
                    start=start, end=end, card_last4="4242",
                )
                return "booked"
            except booking.CarUnavailable:
                return "conflict"

    with ThreadPoolExecutor(max_workers=ATTEMPTS) as pool:
        results = list(pool.map(attempt, range(ATTEMPTS)))
    with Session() as session:
        stored = session.scalar(select(func.count()).select_from(Reservation))
    engine.dispose()

    assert results.count("booked") == 1
    assert results.count("conflict") == ATTEMPTS - 1
    assert stored == 1
```

Rapor için: test çıktısının ekran görüntüsü alınır ve sonuç "1 booked, 49 conflict" olarak bir tabloya yazılır.

### 2.5c · Rezervasyon kaydı

**Sahip:** Metin · **Bağımlı:** 2.2a, 2.5b · **Dosyalar:** `app/routers/reservations.py`, `tests/test_reservations.py`

```python
def _error(request: Request, title: str, message: str, status_code: int):
    return templates.TemplateResponse(
        request, "error.html", {"title": title, "messages": [message]}, status_code=status_code
    )


@router.post("/reservations")
def create(request: Request, db: Db, user: Customer, form: Annotated[PaymentForm, Form()]):
    try:
        booking.create_reservation(
            db,
            user_id=user.id,
            car_id=form.car_id,
            start=form.start,
            end=form.end,
            card_last4=form.card_last4,
        )
    except InvalidDates as exc:
        return _error(request, "Invalid dates", str(exc), 400)
    except CarUnavailable as exc:
        return _error(request, "Not available", str(exc), 409)
    request.session["flash"] = "Reservation confirmed."
    return RedirectResponse("/reservations", status_code=303)
```

Testler: geçerli ödeme 303 ile `/reservations`'a gider; aynı form ikinci kez 409 döner; 16 haneli olmayan kart 422 döner. `/reservations` sayfası 2.6b'de gelir; o zamana kadar yönlendirme 404 görür, test yalnız durum kodunu kontrol eder.

## Tarih seçimi ve şirket rezervasyonları kartları (B)

### 2.1c · Liste sayfasına tarih alanları

**Sahip:** B · **Bağımlı:** 2.1b · **Dosyalar:** `app/templates/cars/list.html`, `tests/test_cars.py` · **Yapay zekâya ver:** bu iki dosya, `app/services/cars.py`, `tests/conftest.py`

**Yapılacak**

- Filtre formuna iki `type="date"` alanı: `start` ("Pick-up") ve `end` ("Return"); değerleri `{{ filters.start or '' }}` ile korunur.
- Tarih seçiliyse listenin üstünde "Available from 2026-10-17 to 2026-10-20" biçiminde bir satır.
- Tarih seçiliyse kartlardaki "Details" bağlantısı tarihleri taşır: `/cars/12?start=2026-10-17&end=2026-10-20`.
- Testler: rezerve araç kesişen tarihlerde listede yoktur; seçilen tarihler formda kalır; "Details" bağlantısı `start=` içerir.

**Kabul**

- [ ] Seed verisinde bir aracı rezerve et; aynı tarihlerle listede görünmediğini, ertesi tarihlerde göründüğünü kontrol et.

**Anlama soruları**

1. Liste sayfası bir aracın o tarihlerde müsait olduğunu hangi fonksiyon sayesinde biliyor?
2. Yalnız alış tarihi seçilince neden hata sayfası çıkıyor? Bu kural hangi dosyada?

### 2.4a · Detayda tarih seçimi ve tutar önizlemesi

**Sahip:** B · **Bağımlı:** 2.1a, 1.10a · **Dosyalar:** `app/routers/cars.py`, `app/templates/cars/detail.html`, `tests/test_cars.py` · **Yapay zekâya ver:** bu üç dosya, `app/services/booking.py`, `tests/conftest.py`

**Yapılacak**

- `car_detail` rotası isteğe bağlı `start: date | None = None` ve `end: date | None = None` alır. İkisi de varsa `booking.validate_dates` çağrılır; `InvalidDates` hata sayfasına değil, aynı sayfada kırmızı bir uyarı olarak gösterilir. Geçerliyse `booking.rental_days` ve `booking.quote` şablona verilir.
- Şablon: "Pick-up" ve "Return" alanlı, "Check price" düğmeli bir `GET` formu. İki tarih alanı da required olur; boş gönderilen tarih boş metin olarak gelir ve 422 verir. Tutar varsa "3 days · 3600.00 ₺". Müşteri giriş yapmışsa (`request.session.role == "customer"`) `/cars/{id}/checkout?start=...&end=...` adresine giden "Book now" bağlantısı; değilse "Log in as a customer to book."
- Testler: geçerli tarihlerde müşteri `3600.00` ve "Book now" görür; giriş yapmamış kullanıcı giriş mesajını görür; geçmiş tarih "Pick-up date cannot be in the past." uyarısını gösterir ve sayfa 200 döner.

**Kabul**

- [ ] Listeden tarihli gelinen detay sayfası tutarı hemen gösterir.

**Anlama soruları**

1. Tutarı şablon değil servis hesaplıyor. Neden?
2. Bu sayfada tutar göründüğü halde ödeme sırasında neden "Not available" çıkabilir?

### 2.7a · Şirket rezervasyonları servisi

**Sahip:** B · **Bağımlı:** 2.2a · **Dosyalar:** `app/services/booking.py`, `tests/test_booking.py` · **Yapay zekâya ver:** bu iki dosya, `app/models.py`, `tests/conftest.py`

**Yapılacak**

- `list_for_company(db, owner_id) -> Sequence[Reservation]`: şirketin araçlarına ait bütün rezervasyonlar (iptal edilenler dahil), en yeni önce (`created_at` azalan).
- Testler: başka şirket boş liste alır; iptal edilen rezervasyon listede durur.

**Kabul**

- [ ] `uv run pytest tests/test_booking.py` geçer.

**Anlama soruları**

1. Sorgudaki `join(Car)` neden gerekli? `Reservation` tablosunda şirket bilgisi var mı?
2. İptal edilen rezervasyonlar neden listeden çıkarılmıyor?

### 2.7b · Gelen rezervasyonlar sayfası

**Sahip:** B · **Bağımlı:** 2.7a · **Dosyalar:** `app/routers/fleet.py`, `app/templates/fleet/reservations.html` (yeni), `app/templates/fleet/list.html`, `tests/test_fleet.py` · **Yapay zekâya ver:** bu dört dosyadan var olanlar, `app/services/booking.py`, `tests/conftest.py`

**Yapılacak**

- `GET /fleet/reservations`: `user: Company`; `booking.list_for_company` sonucunu gösterir.
- Tablo sütunları: Car, Customer (`r.user.full_name`), Pick-up (`r.period.lower`), Return (`r.period.upper`), Total, Status. Liste boşsa "No reservations for your cars yet."
- "My fleet" sayfasına "Incoming reservations" bağlantısı.
- Testler: A şirketi kendi aracının rezervasyonunu görür; B şirketi görmez; müşteri 403 alır.

**Kabul**

- [ ] Bir müşteri rezervasyon yapınca aracın şirketi kaydı bu sayfada görür.

**Anlama soruları**

1. `r.user.full_name` hangi model ilişkisinden geliyor?
2. Bu sayfa neden `reservations.py` değil de `fleet.py` içinde?

## Ödeme ve rezervasyonlarım kartları (C)

### 2.5a · Ödeme formu modeli

**Sahip:** C · **Bağımlı:** 2.1a · **Dosyalar:** `app/services/booking.py`, `tests/test_booking.py` · **Yapay zekâya ver:** bu iki dosya, `app/services/fleet.py` (`CarForm` örneği)

**Yapılacak**

- `PaymentForm` (Pydantic) alanları: `car_id: int`, `start: date`, `end: date`, `card_name` (en az 1 karakter), `card_number`, `expiry`, `cvv`.
- `card_number`: boşluklar silinir, tam 16 rakam olmalı; temizlenmiş hali saklanır. Hata: "Card number must have 16 digits."
- `expiry`: `MM/YY` biçimi, ay 01 ile 12 arası, bu aydan önce olamaz. Hatalar: "Expiry must be in MM/YY format.", "Card has expired."
- `cvv`: tam 3 rakam.
- `card_last4` property'si kart numarasının son 4 hanesini döndürür.
- Gerçek kart doğrulaması (Luhn vb.) yok; yalnız biçim kontrolü.
- Testler: `"4242 4242 4242 4242"` kabul edilir ve `card_last4 == "4242"`; şunlar reddedilir: 4 haneli kart, `13/30`, geçmiş bir ay, 2 haneli CVV.

**Kabul**

- [ ] `uv run pytest tests/test_booking.py` geçer.

**Anlama soruları**

1. Kart numarasının tamamı neden veritabanına yazılmıyor?
2. `card_last4` neden alan değil de property?
3. Son kullanma kontrolünde ay ve yıl neden ikili olarak karşılaştırılıyor?

### 2.5b · Ödeme sayfası

**Sahip:** C · **Bağımlı:** 2.5a, 2.4a · **Dosyalar:** `app/routers/reservations.py`, `app/templates/reservations/checkout.html` (yeni), `tests/test_reservations.py` (yeni) · **Yapay zekâya ver:** `app/routers/reservations.py`, `app/services/booking.py`, `app/services/cars.py`, `app/deps.py`, `app/templates/cars/detail.html` (örnek), `tests/conftest.py`

**Yapılacak**

- `GET /cars/{car_id}/checkout?start=...&end=...`: `user: Customer`; `cars.get_active_car` `None` ise 404; `booking.validate_dates` `InvalidDates` fırlatırsa `error.html` ile 400; değilse özet ve form.
- Şablon: araç adı, tarihler, gün sayısı, toplam tutar; `action="/reservations"` olan bir `POST` formu: gizli `car_id`, `start`, `end` alanları ve `card_name`, `card_number`, `expiry` (placeholder `MM/YY`), `cvv` alanları; "Pay and book" düğmesi. Formun altında "This is a simulated payment. No money is charged." notu.
- Kaydı yapan `POST /reservations` rotası 2.5c'de Metin'dedir; bu kart yalnız sayfayı kurar.
- Testler: müşteri sayfayı görür ve toplam `3600.00` olur; şirket 403 alır; geçmiş tarih 400 döner; olmayan araç 404 döner.

**Kabul**

- [ ] Detay sayfasındaki "Book now" bu sayfayı doğru tutarla açar.

**Anlama soruları**

1. Tarihler ve araç numarası forma neden gizli alan olarak konuyor? Kullanıcı bunları değiştirirse ne olur?
2. Bu sayfa neden yalnız müşteriye açık?

### 2.6a · Rezervasyonlarım ve iptal servisi

**Sahip:** C · **Bağımlı:** 2.2a · **Dosyalar:** `app/services/booking.py`, `tests/test_booking.py` · **Yapay zekâya ver:** bu iki dosya, `app/models.py`, `tests/conftest.py`

**Yapılacak**

- `list_for_customer(db, user_id) -> Sequence[Reservation]`: müşterinin bütün rezervasyonları, en yeni önce.
- `cancel(db, *, user_id, reservation_id, today=None) -> bool`: yalnız müşterinin kendi `confirmed` rezervasyonu ve alış gününden önce iptal edilir; `status` `cancelled` olur ve `True` döner. Diğer her durumda hiçbir şey değişmez ve `False` döner. `today` testte tarihi sabitlemek içindir.
- Testler: başkasının rezervasyonu `False`; kendi rezervasyonu `True`; ikinci iptal `False`; alış günü `False`; iptalden sonra aynı tarihler başka müşteriye kiralanabilir.

**Kabul**

- [ ] `uv run pytest tests/test_booking.py` geçer.

**Anlama soruları**

1. İptal edilen tarih aralığı neden hemen yeniden kiralanabiliyor? Hangi dosyadaki hangi kısıt buna izin veriyor?
2. `cancel` neden hata fırlatmıyor da `False` dönüyor?

### 2.6b · Rezervasyonlarım sayfası ve iptal düğmesi

**Sahip:** C · **Bağımlı:** 2.6a, 2.5c · **Dosyalar:** `app/routers/reservations.py`, `app/templates/reservations/list.html` (yeni), `tests/test_reservations.py` · **Yapay zekâya ver:** bu üç dosya, `app/services/booking.py`, `app/templates/fleet/list.html` (tablo örneği), `tests/conftest.py`

**Yapılacak**

- `GET /reservations`: `user: Customer`; `booking.list_for_customer` sonucu ve `today` şablona verilir.
- `POST /reservations/{reservation_id}/cancel`: `booking.cancel` `True` ise "Reservation cancelled.", değilse "This reservation cannot be cancelled." bildirimi; 303 ile `/reservations`.
- Tablo sütunları: Car, Pick-up, Return, Total, Card (`•••• 4242`), Status. İptal düğmesi yalnız `confirmed` ve alış tarihi `today`'den sonra olan satırda görünür. Liste boşsa "No reservations yet."
- Testler: ödeme sonrası liste rezervasyonu gösterir; iptal mesajı görünür ve durum `cancelled` olur; başka müşterinin rezervasyonu listede yoktur.

**Kabul**

- [ ] Ödemeden sonra "Reservation confirmed." mesajıyla bu sayfa açılır; iptal edilen rezervasyonun tarihleri listede yeniden müsait görünür.

**Anlama soruları**

1. İptal düğmesini şablonda gizlemek güvenlik için yeterli mi? Neden servis de kontrol ediyor?
2. Bildirim mesajı hangi satırda yazılıyor, hangi satırda siliniyor?

## Test ve ara rapor kartları

Rapor bölümleri `docs/report/` altında ayrı Markdown dosyaları olarak yazılır ve en son Word şablonuna aktarılır. Yapay zekâ taslak çıkarır; metindeki her iddia dokümana, koda ya da `references.md`'deki bir kaynağa dayanmalıdır.

### 2.8a · Manuel test senaryoları

**Sahip:** C · **Bağımlı:** 2.6b · **Dosyalar:** `docs/report/manual-tests.md` (yeni) · **Yapay zekâya ver:** ana sekmedeki "Sayfalar ve rotalar" tablosu ve "İş kuralları" listesi

- En az 15 senaryo; tablo sütunları: No, Senaryo, Adımlar, Beklenen, Gerçekleşen, Sonuç (Pass ya da Fail).
- Dağılım: giriş ve yetki 3, filtreleme 3, filo 3, rezervasyon ve ödeme 4, iptal 2. Her alanda en az bir hata durumu olsun.
- Yapay zekâ senaryoları önerir; her birini tarayıcıda kendin çalıştırır ve "Gerçekleşen" sütununu sen doldurursun. Fail olan her satır Metin'e bildirilir.

* [ ] 15 senaryo çalıştırıldı ve sonuçları yazıldı.

### 2.9a · ER ve mimari diyagramları

**Sahip:** C · **Bağımlı:** 1.12b · **Dosyalar:** `docs/diagrams/er.drawio`, `er.png`, `architecture.drawio`, `architecture.png` · **Yapay zekâya ver:** `app/models.py`

- ER: üç tablo, birincil ve yabancı anahtarlar, ilişki yönleri; `reservations` kutusunun yanında `no_double_booking` kısıtını anlatan bir not.
- Mimari: ana sekmedeki bileşen çiziminin draw.io'da yeniden çizilmiş hali.
- Yapay zekâdan `models.py`'den tablo ve ilişki listesini çıkarmasını iste; çizimi sen yap.

* [ ] Diyagramlardaki her alan adı `models.py` ile aynı.

- Anlama sorusu: `users` ile `reservations` arasında kaç farklı yol var, ne anlama geliyor?

### 2.10a · Rapor 1: Introduction

**Sahip:** C · **Bağımlı:** 1.11b · **Dosyalar:** `docs/report/01-introduction.md` · **Yapay zekâya ver:** ana sekmedeki "Kapsam" bölümü, `docs/report/references.md`

- Şablonun istediği sıra: genel bağlam, alanın bugünkü durumu, kısa literatür özeti, projenin kapsamı ve yedi hedefi, raporun yapısını anlatan son paragraf. Yaklaşık bir buçuk sayfa.
- Atıflar yalnız `references.md`'deki kaynaklara, APA biçiminde (Yazar, Yıl).

* [ ] Metin İngilizce ve her atıf kaynakçada var.

### 2.10b · Rapor 2: Literature Review

**Sahip:** C · **Bağımlı:** 1.11b · **Dosyalar:** `docs/report/02-literature-review.md` · **Yapay zekâya ver:** `docs/report/sources.md`, `docs/report/references.md`

- Üç alt başlık: benzer platformlar, eşzamanlılık kontrolü yöntemleri, LLM tabanlı öneri. Son paragraf bizim seçimlerimizi bu kaynaklara bağlar.
- Yapay zekâ yeni kaynak ekleyemez; yalnız senin özetlerinden yazar.

* [ ] Kaynakçadaki her kaynak metinde en az bir kez anılıyor.

### 2.10c · Rapor 3: Project Materials

**Sahip:** B · **Bağımlı:** 1.12a, 2.9a · **Dosyalar:** `docs/report/03-project-materials.md`

- 1.12a taslağına mimari ve ER figürlerini ekle ("Figure 3.1." biçiminde numaralı).
- "Methods" altında eşzamanlılık kontrolünü ana sekmedeki bölümden İngilizce anlat; LLM önerisi için planlanan adımları yaz.

* [ ] Metin onayladı.

### 2.11a · Rapor 4: Current State ve ekran görüntüleri

**Sahip:** B · **Bağımlı:** 2.6b, 2.7b · **Dosyalar:** `docs/report/04-current-state.md`, `docs/report/figures/*.png`

- Çalışan her sayfanın ekran görüntüsü, seed verisiyle; her biri numaralı figür ve bir cümlelik açıklama.
- Eşzamanlılık testinin çıktısı tablo olarak (2.3a).
- Kod ekte durur; bu bölüm ekteki dosya adlarına atıf yapar.

* [ ] Her figür metinde anılıyor.

### 2.11b · Rapor 5: Future Improvements

**Sahip:** Metin · **Bağımlı:** 2.5c · **Dosyalar:** `docs/report/05-future-improvements.md`

- Milestone 3 planı (harita filtresi, LLM önerisi) ve bilinen kısıtlar: ödeme sırasında aracı geçici tutma yok, CSRF token yok, deploy yok.

### 2.12a · Ara rapor derleme

**Sahip:** C · **Bağımlı:** 2.10a–2.11b · **Dosyalar:** ara rapor `.docx` dosyası

- Word şablonunu doldur: kapak, en fazla 500 kelimelik özet, en fazla 5 anahtar kelime, içindekiler, kısaltmalar, tablo ve figür listeleri, 1 ila 5. bölümler, teşekkür, kaynakça (1,25 cm askılı girinti), yazar katkıları (ana sekmedeki roller tablosundan), ekler.
- Ek A kaynak kod: şablonun istediği gibi her dosya, adı üstte, kenarlıksız tek hücreli tabloda ve renklendirilmiş. Ek C klasör yapısı.
- Yapay zekâ özet ve anahtar kelime taslaklarında kullanılabilir; Word biçimlendirmesi elle yapılır.

* [ ] Şablondaki her başlık dolu; figür ve tablo numaraları listelerle tutarlı.

### 2.12b · Ara rapor son okuma

**Sahip:** Metin · **Bağımlı:** 2.12a

- Baştan sona oku: teknik iddialar kodla tutarlı mı, her figür ve kaynak anılıyor mu, İngilizce anlaşılır mı. Düzeltmeleri C'ye yorum olarak ver; teslimi C yapar.
