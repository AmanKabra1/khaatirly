export type Diet = "veg" | "nonveg" | "egg" | "jain";
export type OrderStatus = "placed" | "accepted" | "cooking" | "ready" | "served" | "cancelled";

export interface Option { name: string; price_paise: number }
export interface Category { id: string; name: string; position: number }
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
  lines: { name: string; qty: number; options: string[]; note: string; unit_price_paise: number }[];
}
export interface Table { id: string; label: string; qr_token: string; pin: string | null; card_pin: string | null }
export interface Staff { id: string; name: string; login: string; role: string }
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
}
export interface GuestOffer extends Omit<Offer, "active"> {
  visits_left: number;
  gift: "waiting" | "given" | null;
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
}
export interface WaiterLoad { id: string; name: string; on_duty: boolean; load: number }
export interface Board { orders_per_waiter: number; waiters: WaiterLoad[]; tasks: Task[] }
export interface MyWork { on_duty: boolean; tasks: Task[] }
export interface ServiceSettings { self_start: boolean; orders_per_waiter: number }
