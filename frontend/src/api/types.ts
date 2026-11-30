export type UserRole = "customer" | "staff" | "admin";

export interface UserProfile {
  avatar: string | null;
  avatar_url: string;
  address: string;
  city: string;
  bio: string;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  phone: string;
  role: UserRole;
  is_verified: boolean;
  profile: UserProfile;
}

export interface AdminUser {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  is_verified: boolean;
  date_joined: string;
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface Brand {
  id: number;
  name: string;
  slug: string;
  logo: string | null;
}

export interface Category {
  id: number;
  name: string;
  slug: string;
}

export interface Feature {
  id: number;
  name: string;
}

export interface CarImage {
  id: number;
  image: string;
  alt_text: string;
  is_primary: boolean;
  position: number;
}

export interface Car {
  id: string;
  slug: string;
  brand: number;
  brand_name: string;
  category: number;
  category_name: string;
  title: string;
  model_year: number;
  price: string;
  fuel_type: "petrol" | "diesel" | "octane" | "hybrid" | "electric" | "cng";
  transmission: "manual" | "automatic";
  mileage_km: number;
  engine_cc: number | null;
  color: string;
  condition: "new" | "used";
  description: string;
  features: number[];
  images: CarImage[];
  status: "available" | "booked" | "sold" | "hidden";
  is_featured: boolean;
}

export interface Booking {
  id: string;
  booking_no: string;
  user_id: string;
  car: string;
  car_title: string;
  car_slug: string;
  car_brand: string;
  status:
    | "pending_payment"
    | "confirmed"
    | "cancelled"
    | "expired"
    | "completed";
  price_snapshot: string;
  booking_percentage: string;
  booking_amount: string;
  remaining_amount: string;
  expires_at: string;
  confirmed_at: string | null;
  cancelled_at: string | null;
  completed_at: string | null;
  cancel_reason: string;
  created_at: string;
  updated_at: string;
}

export interface AdminPayment {
  id: string;
  booking: string;
  booking_no: string;
  tran_id: string;
  amount: string;
  currency: string;
  status:
    | "initiated"
    | "paid"
    | "failed"
    | "cancelled"
    | "refund_pending"
    | "refunded"
    | "partially_refunded"
    | "refund_failed";
  refund_amount: string | null;
  refund_status: string | null;
  paid_at: string | null;
  created_at: string;
  customer_name: string;
  car_title: string;
}

export interface DashboardStats {
  inventory: {
    total: number;
    available: number;
    booked: number;
    sold: number;
    hidden: number;
  };
  bookings: {
    total: number;
    pending_payment: number;
    confirmed: number;
    completed: number;
    cancelled: number;
    expired: number;
  };
  users: {
    total: number;
    customer: number;
    staff: number;
    admin: number;
  };
  payments: {
    gross_paid: string;
  };
  monthly_paid_sales: Array<{
    month: string;
    amount: string;
    transactions: number;
  }>;
}

export interface PaymentInitiated {
  gateway_url: string;
  payment_id: string;
}

export interface WishlistItem {
  id: string;
  car_id: string;
  car_slug: string;
  car_title: string;
  car_brand: string;
  car_price: string;
  car_status: Car["status"];
  car_image: string;
  created_at: string;
}

export interface TestDriveRequest {
  id: string;
  car: string;
  car_slug: string;
  car_title: string;
  car_brand: string;
  preferred_date: string;
  preferred_time_slot: string;
  phone: string;
  message: string;
  status: "pending" | "approved" | "rejected" | "completed" | "cancelled";
  admin_note?: string;
  created_at: string;
  updated_at: string;
}
