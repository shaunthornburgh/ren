// Types mirroring the FastAPI backend schemas (backend/app/schemas).

export type UserRole = 'customer' | 'organizer' | 'admin'
export type EventStatus = 'draft' | 'published' | 'cancelled'
export type OrderStatus = 'pending' | 'paid' | 'cancelled' | 'refunded'
export type TicketStatus = 'valid' | 'used' | 'cancelled'

export interface UserRead {
  id: number
  email: string
  full_name: string | null
  role: UserRole
  is_active: boolean
  display_name: string | null
  bio: string | null
  avatar_url: string | null
  created_at: string
}

// Admin-only update of another user's account (PATCH /admin/users/{id}).
export interface AdminUserUpdate {
  role?: UserRole
  is_active?: boolean
}

export interface UserProfileUpdate {
  display_name?: string | null
  bio?: string | null
  avatar_url?: string | null
}

// Public profile (no email or sensitive fields), with events they host.
export interface PublicUserProfile {
  id: number
  display_name: string
  bio: string | null
  avatar_url: string | null
  hosting_events: EventRead[]
}

export interface Token {
  access_token: string
  token_type: string
}

export interface EventRead {
  id: number
  title: string
  description: string | null
  start_datetime: string
  end_datetime: string
  // Formatted address when in person, joining URL when online.
  location: string | null
  is_online: boolean
  // Coordinates of the selected Google place; null for online events.
  lat: number | null
  lng: number | null
  image_url: string | null
  capacity: number | null
  calendar_id: number
  status: EventStatus
  organizer_id: number
  created_at: string
  updated_at: string
}

// Public listing entry (GET /events): lowest ticket price as a decimal
// string, or null when the event has no ticket types yet.
export interface EventListRead extends EventRead {
  min_price: string | null
}

// Any event plus its organizer's display name (GET /admin/events).
export interface AdminEventRead extends EventRead {
  organizer_name: string
}

export interface TicketTypeRead {
  id: number
  name: string
  description: string | null
  price: string // Decimal serialised as a string by the API
  quantity_available: number
  max_per_order: number
  event_id: number
  created_at: string
  updated_at: string
}

export interface TicketRead {
  id: number
  code: string // check-in code, encoded in the ticket's QR
  status: TicketStatus
  ticket_type_id: number
  owner_id: number
  order_id: number
  checked_in_at: string | null
  created_at: string
  updated_at: string
}

// ---- Check-in ----

export interface CheckInGuest {
  user_id: number
  email: string
  full_name: string | null
}

export interface CheckInResult {
  ticket_id: number
  code: string
  status: TicketStatus
  checked_in_at: string | null
  ticket_type_name: string
  event_id: number
  event_title: string
  guest: CheckInGuest
}

// `detail` of a 409 from POST /check-in (already used / cancelled).
export interface CheckInConflict {
  message: string
  reason: 'already_used' | 'cancelled'
  ticket: CheckInResult
}

// GET /events/{id}/can-manage — what the caller may do with an event.
export interface EventAccessRead {
  can_manage: boolean
  can_check_in: boolean
}

export interface CheckInStats {
  checked_in: number
  total: number
}

export interface OrderItemRead {
  id: number
  ticket_type_id: number
  quantity: number
  unit_price: string
}

// An event an order has tickets for (GET /my-orders only).
export interface OrderEventRead {
  event_id: number
  title: string
  start_datetime: string
  can_refund: boolean
}

export interface OrderRead {
  id: number
  status: OrderStatus
  total_amount: string
  refunded_amount: string
  refunded_at: string | null
  discount_code: string | null
  discount_amount: string
  user_id: number
  items: OrderItemRead[]
  tickets: TicketRead[]
  // Filled in by GET /my-orders only.
  events: OrderEventRead[]
  created_at: string
  updated_at: string
}

// POST /events/{id}/orders/{order_id}/refund and POST /orders/{id}/refund.
export interface RefundRead {
  order_id: number
  event_id: number
  amount_refunded: string
  order_status: OrderStatus
}

export interface CheckoutSessionRead {
  checkout_url: string
  session_id: string
}

// Event + aggregate stats, returned by GET /events/me for the dashboard.
export interface OrganizerEventRead extends EventRead {
  ticket_types_count: number
  tickets_sold: number
  tickets_remaining: number
  checked_in: number
  revenue: string
}

// GET /events/{id}/analytics. Money fields are decimal strings.
export interface TicketTypeAnalytics {
  ticket_type_id: number
  name: string
  price: string
  sold: number
  remaining: number
  checked_in: number
  revenue: string
}

export interface EventAnalytics {
  ticket_types: TicketTypeAnalytics[]
  totals: { sold: number; remaining: number; checked_in: number; revenue: string }
  attendance_rate: number | null
  orders: { paid: number; pending: number; cancelled: number; refunded: number }
}

// Payloads for creating/updating events (organizer dashboard).
export interface EventCreate {
  title: string
  description?: string | null
  start_datetime: string
  end_datetime: string
  location?: string | null
  is_online?: boolean
  lat?: number | null
  lng?: number | null
  image_url?: string | null
  capacity?: number | null
  calendar_id: number
  status?: EventStatus
}
export type EventUpdate = Partial<EventCreate>

// Payloads for creating/updating ticket types.
export interface TicketTypeCreate {
  name: string
  description?: string | null
  price: string
  quantity_available: number
  max_per_order?: number
}
export type TicketTypeUpdate = Partial<TicketTypeCreate>

// ---- Discount codes ----

export type DiscountKind = 'percent' | 'fixed'

export interface DiscountCodeRead {
  id: number
  code: string
  kind: DiscountKind
  amount: string // percent: whole number; fixed: pounds off each ticket
  max_uses: number | null
  uses_count: number
  expires_at: string | null
  is_active: boolean
  created_at: string
}

export interface DiscountCodeCreate {
  code: string
  kind: DiscountKind
  amount: string
  max_uses?: number | null
  expires_at?: string | null
}

export interface DiscountCodeUpdate {
  max_uses?: number | null
  expires_at?: string | null
  is_active?: boolean
}

// The terms of a valid code, returned by the booking box's Apply check.
export interface DiscountCheckRead {
  code: string
  kind: DiscountKind
  amount: string
}

// ---- Waitlist ----

// Which of an event's ticket types the signed-in user is waiting for.
export interface MyWaitlistRead {
  ticket_type_ids: number[]
}

// How many people wait on one ticket type (event managers only).
export interface WaitlistCountRead {
  ticket_type_id: number
  waiting: number
}

// A single line in a purchase request.
export interface OrderItemCreate {
  ticket_type_id: number
  quantity: number
}

// ---- Agenda / Schedule ----

export interface AgendaItemRead {
  id: number
  event_id: number
  start_time: string
  end_time: string | null
  title: string
  description: string | null
  speaker_name: string | null
  location: string | null
  sort_order: number
  created_at: string
  updated_at: string
}

export interface AgendaItemCreate {
  start_time: string
  end_time?: string | null
  title: string
  description?: string | null
  speaker_name?: string | null
  location?: string | null
  sort_order?: number
}
export type AgendaItemUpdate = Partial<AgendaItemCreate>

// ---- Event FAQ ----

export interface FaqItemRead {
  id: number
  event_id: number
  question: string
  answer: string
  sort_order: number
  created_at: string
  updated_at: string
}

export interface FaqItemCreate {
  question: string
  answer: string
  sort_order?: number
}
export type FaqItemUpdate = Partial<FaqItemCreate>

// ---- Registration questions ----

export type RegistrationFieldType = 'text' | 'textarea' | 'url'

export interface RegistrationQuestionRead {
  id: number
  event_id: number
  label: string
  field_type: RegistrationFieldType
  required: boolean
  sort_order: number
  created_at: string
  updated_at: string
}

export interface RegistrationQuestionCreate {
  label: string
  field_type?: RegistrationFieldType
  required?: boolean
  sort_order?: number
}
export type RegistrationQuestionUpdate = Partial<RegistrationQuestionCreate>

export interface RegistrationAnswerInput {
  question_id: number
  value: string
}

export interface RegistrationAnswerRead {
  question_id: number
  label: string
  value: string
}

// ---- Guests (organizer view of an event's attendees) ----

export interface GuestTicketLine {
  ticket_type_name: string
  quantity: number
}

export interface GuestRead {
  order_id: number
  status: OrderStatus
  created_at: string
  email: string
  full_name: string | null
  total_quantity: number
  items: GuestTicketLine[]
  answers: RegistrationAnswerRead[]
}

// ---- Event messages (organizer → guests) ----

export interface EventMessageRead {
  id: number
  subject: string
  body: string
  recipient_count: number
  created_at: string
}

export interface EventMessageCreate {
  subject: string
  body: string
}

// ---- Event hosts ----

export type HostRole = 'manager' | 'host'
export type HostStatus = 'pending' | 'accepted'

export interface EventHostRead {
  id: number
  event_id: number
  user_id: number | null
  email: string
  name: string | null
  role: HostRole
  show_on_page: boolean
  status: HostStatus
  is_creator: boolean
  created_at: string
  updated_at: string
}

export interface PublicHostRead {
  user_id: number | null
  name: string | null
  email: string
  role: HostRole
}

export interface EventHostCreate {
  email: string
  name?: string | null
  role?: HostRole
  show_on_page?: boolean
}

export interface EventHostUpdate {
  name?: string | null
  role?: HostRole
  show_on_page?: boolean
}

// ---- Calendars ----

export interface CalendarRead {
  id: number
  name: string
  slug: string
  description: string | null
  image_url: string | null
  is_public: boolean
  owner_id: number
  follower_count: number
  created_at: string
  updated_at: string
}

// Public calendar page payload: calendar + upcoming events + caller's state.
export interface CalendarWithEvents extends CalendarRead {
  upcoming_events: EventRead[]
  is_following: boolean
}

export interface CalendarCreate {
  name: string
  slug?: string | null
  description?: string | null
  image_url?: string | null
  is_public?: boolean
}
export type CalendarUpdate = Partial<Omit<CalendarCreate, 'slug'>>

export interface CalendarFollower {
  user_id: number
  email: string
  full_name: string | null
  followed_at: string
}

// Returned by the follow / unfollow endpoints.
export interface FollowState {
  following: boolean
  follower_count: number
}

// ---- Notifications ----

export type NotificationType = 'event_published' | 'waitlist_available'

export interface NotificationRead {
  id: number
  type: NotificationType
  title: string
  message: string | null
  event_id: number | null
  calendar_id: number | null
  is_read: boolean
  created_at: string
}
