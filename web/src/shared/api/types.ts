export type Diet = "veg" | "nonveg" | "egg" | "jain";
export type OrderStatus = "pending" | "placed" | "accepted" | "cooking" | "ready" | "served" | "cancelled";

export interface Option { name: string; price_paise: number }
export interface Category { id: string; name: string; position: number; station?: string }
export interface Item {
  id: string;
  category_id: string;
  name: string;
  description: string;
  price_paise: number;
  diet: Diet;
  allergens: string[];
  options: Option[];
  sold_out: boolean;
}
export interface Menu { restaurant_name: string; categories: Category[]; items: Item[] }
export interface Order {
  id: string;
  status: OrderStatus;
  created_at: string;
  total_paise: number;
  cancel_reason: string | null;
  table: string | null;
  waiter: string | null;
  lines: { name: string; qty: number; options: string[]; note: string; unit_price_paise: number; station?: string; ready?: boolean }[];
}
export interface Table { id: string; label: string; area: string; qr_token: string; pin: string | null; card_pin: string | null }
export interface ProfileEdit { field: string; old: string; new: string; at: string }
export interface Staff {
  id: string;
  name: string;
  login: string;
  role: string;
  phone: string;
  changes: ProfileEdit[];
}
export interface Tokens {
  access_token: string;
  refresh_token: string;
  role: "owner" | "kitchen" | "waiter";
  name: string;
  restaurant_name: string;
  restaurant_code: string;
}
export interface GuestSession { token: string; table: string; restaurant_name: string }
export type RequestKind = "waiter" | "water" | "bill" | "cutlery" | "clean" | "help";
export interface ServiceRequest { id: string; kind: RequestKind; created_at: string; table: string | null }
export interface Wifi { wifi_name: string; wifi_password: string }
export interface Offer {
  id: string;
  title: string;
  details: string;
  kind: "offer" | "gift";
  from_visit: number;
  active: boolean;
  min_order_paise: number;
}
export interface GuestOffer extends Omit<Offer, "active"> {
  visits_left: number;
  gift: "waiting" | "given" | null;
  blocked: "order_first" | "table_taken" | "min_order" | null;
}
export interface LastDish { item_id: string; name: string; qty: number }
export interface Welcome { visit: number; last_order: LastDish[]; offers: GuestOffer[] }
export interface GiftDue { id: string; table: string; title: string }
export interface Task {
  kind: "order" | "request";
  id: string;
  table: string;
  title: string;
  status: string;
  created_at: string;
  waiter_id: string | null;
  bill_id: string | null;
  method: string | null;
}
export interface WaiterLoad { id: string; name: string; on_duty: boolean; load: number }
export interface Board { orders_per_waiter: number; waiters: WaiterLoad[]; tasks: Task[] }
export interface MyWork { on_duty: boolean; tasks: Task[] }
export interface ServiceSettings { self_start: boolean; orders_per_waiter: number; approve_orders: boolean }
export type PayMethod = "upi" | "cash" | "card";
export interface Bill {
  id: string;
  number: string;
  created_at: string;
  status: "unpaid" | "paid" | "void";
  method: PayMethod | null;
  table: string;
  restaurant_name: string;
  document: string;
  gstin: string | null;
  lines: { name: string; qty: number; amount_paise: number }[];
  subtotal_paise: number;
  discount_paise: number;
  discount_percent: number;
  gst_rate: number;
  cgst_paise: number;
  sgst_paise: number;
  total_paise: number;
  extra_taxes?: (ExtraTax & { amount_paise: number })[];
  upi_link: string | null;
  payer: string | null;
}
export interface DiaryEvent {
  id: string;
  day: string;
  title: string;
  kind: "booking" | "festival" | "event" | "holiday";
  full_day: boolean;
  guests: number | null;
  staff_note: string;
  food_note: string;
}
export interface Expense {
  id: string;
  day: string;
  title: string;
  kind: "market" | "staff" | "rent" | "gas" | "other";
  amount_paise: number;
}
export interface BillRecord {
  id: string;
  number: string;
  table: string;
  status: "unpaid" | "paid";
  method: PayMethod | null;
  total_paise: number;
  payer: string | null;
  started_by: string;
  started_at: string;
  received_by: string | null;
  paid_at: string | null;
}
export interface Month {
  month: string;
  today: string;
  income_paise: number;
  spend_paise: number;
  days: { day: string; income_paise: number; spend_paise: number }[];
  bills: BillRecord[];
  expenses: Expense[];
  events: DiaryEvent[];
  country: string;
  festivals: Festival[];
}
export interface BillingSettings {
  gst_type: "regular" | "composition" | "unregistered";
  gst_rate: 5 | 18;
  gstin: string;
  upi_id: string;
  discount_percent: number;
  discount_min_paise: number;
  games_on: boolean;
  extra_taxes: ExtraTax[];
}
export interface ExtraTax { name: string; percent: number }
export interface GameState {
  joined: boolean;
  round_id: string | null;
  seconds_left: number;
  clues: string[];
  choices: { id: string; name: string }[];
  guessed: boolean;
  points_won: number;
  answer: string | null;
  scores: { nickname: string; points: number; you: boolean }[];
}
export interface Profile {
  name: string;
  role: "owner" | "kitchen" | "waiter";
  login: string;
  phone: string;
  restaurant_name: string;
  restaurant_code: string;
}
export interface Festival { day: string; name: string }
export interface Happening { at: string; table: string; what: string; by: string | null }
export interface Activity {
  staff: { name: string; role: string; on_duty: boolean | null; now: string[]; done_today: number }[];
  happenings: Happening[];
}
