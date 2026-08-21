# LittleLemon

Django REST API for the Meta Back-End Developer capstone project: a restaurant
menu, cart, and ordering system with role-based access for Customers,
Delivery crew, and Managers.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Auth

Token auth via [Djoser](https://djoser.readthedocs.io/):

- `POST /auth/users/` — register
- `POST /auth/token/login/` — obtain auth token
- `POST /auth/token/logout/` — invalidate token
- `GET /auth/users/me/` — current user

Pass the token on subsequent requests: `Authorization: Token <token>`.

## API endpoints

| Endpoint | Roles | Notes |
| --- | --- | --- |
| `GET/POST /api/categories` | any authenticated / Manager | POST is Manager-only |
| `GET/POST /api/menu-items` | any authenticated / Manager | POST is Manager-only; supports `?search=`, `?ordering=`, `?category=`, `?featured=` |
| `GET/PUT/PATCH/DELETE /api/menu-items/{id}` | any authenticated / Manager | write ops are Manager-only |
| `GET/POST/DELETE /api/cart/menu-items` | Customer | operates on the current user's cart |
| `GET/POST /api/orders` | Customer / Delivery crew / Manager | GET is scoped by role; POST checks out the current user's cart |
| `GET/PUT/PATCH/DELETE /api/orders/{id}` | owner / Delivery crew (assigned) / Manager | Delivery crew may only update `status`; DELETE is Manager-only |
| `GET/POST /api/groups/manager/users` | Manager | manage the Manager group |
| `DELETE /api/groups/manager/users/{id}` | Manager | remove a user from the Manager group |
| `GET/POST /api/groups/delivery-crew/users` | Manager | manage the Delivery crew group |
| `DELETE /api/groups/delivery-crew/users/{id}` | Manager | remove a user from the Delivery crew group |

Anonymous requests are throttled at 20/min, authenticated requests at 100/min
(see `REST_FRAMEWORK` in `littlelemon/settings.py`).
