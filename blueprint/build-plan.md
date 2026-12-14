# Build Plan

Seeded by `/adopt`. Items 1–23 are already shipped. Items 24+ are the roadmap.
The Floko UI + key feature port is prioritised first, then the remaining
pre-existing items.

Run `/feature` to spec the next unchecked item, or `/feature 24` to start the
Floko design system. Keep completed items checked and append new features as
the project grows. Do not renumber completed features; their archived specs
refer to those IDs.

## Your features

- [x] 1. **Auth and users** - email/password register and login, JWT, customer/organizer/admin roles
- [x] 2. **Events** - organizer CRUD with draft/published/cancelled status, public listing and detail
- [x] 3. **Ticket types** - multiple priced tiers per event with quantity and max per order
- [x] 4. **Orders** - order creation with inventory reservation, My Orders
- [x] 5. **Stripe payments** - Checkout Session and webhook fulfilment that issues tickets
- [x] 6. **Guest event views** - public event pages and booking UI
- [x] 7. **Organizer dashboard** - manage events, ticket types, guests, hosts, questions, messages
- [x] 8. **Calendars** - organizer calendars with slug pages, followers, new-event notifications
- [x] 9. **Event agendas and FAQ** - agenda items and reorderable FAQ per event
- [x] 10. **Notifications** - in-app notification bell and list, follower emails
- [x] 11. **User profiles** - profile editing, avatars, public profile pages
- [x] 12. **Event images** - upload and remove event cover images
- [x] 13. **Geocoded locations** - Places Autocomplete on the form, map embed on the event page
- [x] 14. **Event search** - search input on the events listing
- [x] 15. **QR tickets and check-in** - per-ticket codes, QR display in My Tickets, door scan check-in with stats
- [x] 16. **Admin area** - UI for the admin role to manage users, roles, and events
- [x] 17. **Organizer analytics** - sales, revenue, and attendance reporting on the dashboard
- [x] 18. **Ticket emails** - email order confirmation with QR tickets after payment
- [x] 19. **Luma-style hosting** - auto-create personal calendar on register; remove ORGANIZER role gate from calendar and event creation so any authenticated user can host
- [x] 20. **Refunds and cancellations** - refund paid orders via Stripe and handle event cancellation for ticket holders
- [x] 21. **Forgot password** - password reset flow via email
- [x] 22. **Discount codes** - organizer-created promo codes that reduce ticket price at checkout
- [x] 23. **Waitlist** - allow attendees to join a waitlist when an event or ticket type is sold out
- [x] 24. **Floko design system and header** - purple/magenta brand, CSS variables, dark mode, card styles, sticky header with nav, theme toggle, and primary CTA
- [x] 25. **Directory homepage** - Floko-style hero, richer EventCard, filter bar (search + category/region/price/format when data exists)
- [ ] 26. **Event detail refresh** - booking card layout and clearer info hierarchy matching Floko
- [ ] 27. **Categories and tags** - tag events so search and discovery can filter by category
- [ ] 28. **Room vibe** - event fields for room size, noise level, and style; display on cards and event page
- [ ] 29. **Event privacy** - private/unlisted events (link-only or invite-only) vs public
- [ ] 30. **City and region hubs** - city/region pages and filtering (optional; skip if you stay fully general)
- [ ] 31. **Organiser followers** - follow organisers (in addition to existing calendar follows)
- [ ] 32. **Event comments** - comments on event pages with moderation
- [ ] 33. **Recurrence** - recurring event series
- [ ] 34. **Early bird pricing** - time-limited lower price on ticket types
- [ ] 35. **Fee modes** - pass-to-attendee vs absorb (and optional low-fee display)
- [ ] 36. **Groups directory** - groups listing and detail pages
- [ ] 37. **Venues directory** - venues listing and detail pages
- [ ] 38. **Blog** - simple blog listing and posts
- [ ] 39. **Friday digest** - newsletter signup and weekly digest emails
- [ ] 40. **Sponsors and advertise** - sponsor slots, logos, and advertise flow
- [ ] 41. **Payouts** - organizer payout tracking and status (or Stripe Connect onboarding if you go that route)
- [ ] 42. **Invoices** - downloadable invoices/receipts for completed orders
- [ ] 43. **Profile social links** - add website and social links to user profiles
- [ ] 44. **Add-ons** - optional purchasable extras (e.g. paddle board, merch) attached to an event or order
- [ ] 45. **Invitations** - invite specific people to an event (email or link)
- [ ] 46. **Message templates** - reusable message templates for organizer-to-guest emails