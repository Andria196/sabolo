# 📚 Library Management System — Django REST Framework API

ბიბლიოთეკის მართვის სისტემის REST API: წიგნები, ავტორები, ჟანრები, წევრები, გასესხებები და შეფასებები.

## 🧱 ტექნოლოგიები

- **Django 5 + Django REST Framework**
- **PostgreSQL** — მთავარი ბაზა
- **Redis** — Cache + Celery Broker
- **Celery** — ასინქრონული Task-ები (email-ები)
- **Flower** — Celery-ის მონიტორინგი
- **drf-spectacular** — Swagger / OpenAPI დოკუმენტაცია
- **JWT (SimpleJWT)** — ავთენტიკაცია
- **Docker Compose** — ყველა სერვისის ერთად გაშვება

## 📦 მოდელები და რელაციები

| მოდელი | რელაცია |
|---|---|
| `Member` (accounts) | `OneToOneField` → `User` |
| `Book` | `ForeignKey` → `Author` |
| `Book` | `ManyToManyField` → `Genre` |
| `Loan` | `ForeignKey` → `Member`, `ForeignKey` → `Book` |
| `Review` | `ForeignKey` → `Member`, `ForeignKey` → `Book` |

სულ **6 მოდელი**: `Member`, `Author`, `Genre`, `Book`, `Loan`, `Review`.

---

## 🚀 გაშვება (Docker Compose)

### 1. წინაპირობები
დარწმუნდი რომ დაინსტალირებული გაქვს:
- **Docker Desktop** (Windows/Mac) ან **Docker Engine + Docker Compose** (Linux)
- შემოწმება: `docker --version` და `docker compose version`

### 2. გარემოს ცვლადები
პროექტში უკვე ჩადებულია მუშა `.env` ფაილი (დემო-მნიშვნელობებით). თუ გინდა შენი მნიშვნელობები:
```bash
cp .env.example .env
# შემდეგ გახსენი .env და შეცვალე საჭირო ცვლადები
```

### 3. გაშვება
პროექტის root დირექტორიაში (სადაც `docker-compose.yml` ფაილია):
```bash
docker compose up --build
```
> ძველი Docker ვერსიებზე შესაძლოა საჭირო იყოს `docker-compose up --build` (ტირით).

ეს ავტომატურად:
- ააწყობს Docker image-ს
- გააშვებს PostgreSQL-ს და დაელოდება მის მზაობას (healthcheck)
- გააშვებს Redis-ს
- გაუშვებს migration-ებს ავტომატურად
- შექმნის superuser-ს: **username: `admin`, password: `admin12345`**
- გააშვებს Django სერვერს, Celery Worker-ს და Flower-ს

### 4. წვდომის წერტილები
| სერვისი | URL |
|---|---|
| Django API | http://localhost:8000/ |
| Swagger UI | http://localhost:8000/api/docs/ |
| ReDoc | http://localhost:8000/api/redoc/ |
| Django Admin | http://localhost:8000/admin/ |
| Flower (Celery monitor) | http://localhost:5555/ |

### 5. გაჩერება
```bash
docker compose down
```
მონაცემების სრული წაშლით (volume-ების ჩათვლით):
```bash
docker compose down -v
```

---

## 🛠️ ხშირი Docker პრობლემები და მათი მოგვარება

თუ docker-ი არ მუშაობდა, აქ არის ყველაზე ხშირი მიზეზები:

1. **პორტი დაკავებულია** (`port is already allocated`)
   → შეამოწმე ხომ არ გაქვს ლოკალურად გაშვებული PostgreSQL/Redis 5432/6379 პორტებზე. გათავისუფლე ან შეცვალე `docker-compose.yml`-ში პორტები.

2. **`exec format error` ან entrypoint.sh არ მუშაობს**
   → ხდება Windows-ზე CRLF სტრიქონის დაბოლოებების გამო. ეს პროექტი უკვე მომზადებულია LF-ით, მაგრამ თუ თავად ჩაასწორებ ფაილს Windows-ის ტექსტ-რედაქტორში, გადააკონვერტირე LF-ზე (`dos2unix entrypoint.sh`).

3. **`permission denied` entrypoint.sh-ზე**
   → `chmod +x entrypoint.sh` და ხელახლა `docker compose build`.

4. **DB connection refused**
   → entrypoint.sh ელოდება Postgres-ის readiness-ს `healthcheck`-ით, ასე რომ ეს არ უნდა მოხდეს, მაგრამ თუ მოხდა — `docker compose down -v && docker compose up --build` სუფთა დასაწყისიდან.

5. **`docker compose` ბრძანება ვერ მოიძებნა**
   → თუ ძველი Docker გაქვს, ბრძანებაა `docker-compose` (ტირით), არა `docker compose`.

---

## 🔑 ავთენტიკაცია (JWT)

### რეგისტრაცია
```
POST /api/auth/register/
{
  "username": "newmember",
  "email": "newmember@example.com",
  "password": "StrongPass123!",
  "password2": "StrongPass123!",
  "phone_number": "555-1111",
  "address": "Tbilisi"
}
```
რეგისტრაციის შემდეგ Celery ასინქრონულად აგზავნის "Welcome" email-ს (console backend-ით — ნახე `celery_worker` კონტეინერის ლოგებში).

### Login
```
POST /api/auth/login/
{ "username": "newmember", "password": "StrongPass123!" }
```
→ აბრუნებს `access` და `refresh` ტოკენებს.

### Token Refresh
```
POST /api/auth/token/refresh/
{ "refresh": "<refresh_token>" }
```

### დაცული Endpoint-ის გამოძახება
ჰედერში დაამატე:
```
Authorization: Bearer <access_token>
```

---

## 🧪 ტესტირება Swagger-ით + ModHeader გაფართოებით

1. გახსენი http://localhost:8000/api/docs/
2. გააკეთე `register` და `login` Swagger-იდან, აიღე `access` ტოკენი
3. დააინსტალირე **ModHeader** ბრაუზერის გაფართოება
4. დაამატე header: `Authorization: Bearer <access_token>`
5. გადადი Swagger-ში დაცულ endpoint-ებზე (`/api/books/`, `/api/loans/` და ა.შ.) და გამოსცადე CRUD ოპერაციები

---

## ⚡ Throttling

- **Anonymous**: 20 request/წუთი
- **Authenticated**: 60 request/წუთი
- **Registration**: 5 request/საათში (დამატებითი დაცვა spam-რეგისტრაციისგან)

კონფიგურირებულია `config/settings.py`-ში, `REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]`.

---

## 🗃️ Cache

`GET /api/books/` (book list) **cache-irebulia 5 წუთის განმავლობაში** Redis-ში (`django-redis`).
- უნიკალური cache key გენერირდება query string-ისა და `Authorization` header-ის მიხედვით (`vary_on_headers`)
- Timeout: 300 წამი (`CACHE_TTL` ცვლადი `library/views.py`-ში)

---

## ⏱️ Celery Tasks

| Task | აღწერა |
|---|---|
| `accounts.tasks.send_registration_email` | რეგისტრაციის შემდეგ welcome email |
| `library.tasks.send_review_thank_you_email` | რევიუს დატოვების შემდეგ მადლობის email |
| `library.tasks.check_overdue_loans` | გადავადებული გასესხებების შემოწმება + email შეტყობინება (გამოსატესტებლად: `docker compose exec web python manage.py shell` და გამოიძახე `check_overdue_loans.delay()`) |

Celery Worker-ის ლოგების ნახვა:
```bash
docker compose logs -f celery_worker
```

---

## 🧪 ტესტების გაშვება

```bash
docker compose exec web python manage.py test
```
მოიცავს:
- **Model tests** — `library/tests/test_models.py`
- **API tests** — `library/tests/test_api.py`
- **Authentication tests** — `accounts/tests/test_auth.py`

---

## 📂 პროექტის სტრუქტურა

```
library_project/
├── config/              # Django settings, urls, celery, wsgi
├── accounts/            # Member model, registration, JWT login/logout
├── library/             # Author, Genre, Book, Loan, Review + CRUD API
├── docker-compose.yml
├── Dockerfile
├── entrypoint.sh
├── requirements.txt
├── .env / .env.example
├── .gitignore
└── manage.py
```

---

## 📝 Git-ზე ატვირთვის შენიშვნა

`.env` ფაილი **არ ატვირთო** GitHub-ზე — `.gitignore`-ში უკვე გამორთულია. Repository-ში ატვირთე მხოლოდ `.env.example`. README-ში ან PR აღწერაში ახსენე რომ `.env` უნდა შექმნას `cp .env.example .env`-ით გაშვებამდე.
