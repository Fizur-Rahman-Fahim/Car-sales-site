# Data Model

The following diagram reflects the implemented Django models. `TimeStampedModel`
adds `created_at` and `updated_at` to cars, bookings, payments, and engagement
records.

```mermaid
erDiagram
    USER ||--|| PROFILE : has
    USER ||--o{ CAR : creates
    USER ||--o{ BOOKING : places
    USER ||--o{ TEST_DRIVE_REQUEST : requests
    USER ||--o{ WISHLIST_ITEM : saves
    USER ||--o{ AUDIT_LOG : acts
    USER ||--o{ BOOKING : cancels
    BRAND ||--o{ CAR : brands
    CATEGORY ||--o{ CAR : classifies
    CAR ||--o{ CAR_IMAGE : displays
    CAR ||--o{ CAR_FEATURE : includes
    FEATURE ||--o{ CAR_FEATURE : describes
    CAR ||--o{ BOOKING : reserved_for
    CAR ||--o{ TEST_DRIVE_REQUEST : requested_for
    CAR ||--o{ WISHLIST_ITEM : saved_in
    BOOKING ||--o{ PAYMENT : paid_by

    USER {
        uuid id PK
        string email UK
        string full_name
        string phone
        string role
        string auth_provider
        string google_sub UK
        boolean is_verified
        boolean is_active
        boolean is_staff
    }
    PROFILE {
        int id PK
        uuid user_id FK,UK
        string avatar
        string avatar_url
        string address
        string city
        text bio
    }
    BRAND {
        int id PK
        string name UK
        string slug UK
        string logo
        boolean is_active
    }
    CATEGORY {
        int id PK
        string name UK
        string slug UK
    }
    FEATURE {
        int id PK
        string name UK
    }
    CAR_FEATURE {
        uuid car_id FK
        int feature_id FK
    }
    CAR {
        uuid id PK
        int brand_id FK
        int category_id FK
        uuid created_by_id FK
        string title
        string slug UK
        int model_year
        decimal price
        string status
        boolean is_deleted
    }
    CAR_IMAGE {
        int id PK
        uuid car_id FK
        string image
        boolean is_primary
        int position
    }
    BOOKING {
        uuid id PK
        uuid user_id FK
        uuid car_id FK
        uuid cancelled_by_id FK
        string booking_no UK
        string status
        decimal price_snapshot
        decimal booking_percentage
        decimal booking_amount
        decimal remaining_amount
        datetime expires_at
    }
    PAYMENT {
        uuid id PK
        uuid booking_id FK
        string tran_id UK
        decimal amount
        string currency
        string status
        decimal refund_amount
        json raw_response
    }
    WISHLIST_ITEM {
        uuid id PK
        uuid user_id FK
        uuid car_id FK
    }
    TEST_DRIVE_REQUEST {
        uuid id PK
        uuid user_id FK
        uuid car_id FK
        date preferred_date
        string status
    }
    AUDIT_LOG {
        int id PK
        uuid actor_id FK
        string action
        string target_type
        string target_id
        json metadata
        datetime created_at
    }
    EMAIL_DELIVERY {
        int id PK
        string event_key UK
        datetime claimed_at
        datetime sent_at
    }
```

Important database invariants:

- Only one pending or confirmed booking can exist for a car.
- Only one paid payment can exist for a booking.
- Only one primary image can exist per car.
- A user can save a car to their wishlist only once.
- There is no `quantity` field; each car record represents one physical vehicle.
- Review and site-settings models are not currently implemented.
