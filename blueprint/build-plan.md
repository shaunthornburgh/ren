# Build Plan

Seeded by `/adopt`. Items 1–25 are already shipped. Items 26+ are the roadmap.
The priority is full visual parity with Floko Events, page by page, then the
remaining data features.

Run `/feature` to spec the next unchecked item, or `/feature 26` to start the
homepage exact match. Keep completed items checked and append new features as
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
- [x] 26. **Homepage exact match** - port the Floko homepage layout, hero, filters, digest section, and cards exactly; use Ren data where it exists and static/placeholder content elsewhere
  - [x] 26a. **Homepage hero and directory** - Floko hero, photo collage, full filter row (region, category, price, format, date, noise, room size), Inter/Plus Jakarta fonts, and directory event cards
  - [x] 26b. **Homepage lower sections** - Friday digest card, Featured Networking Events, sponsor examples, value strip, founder story, Floko-style footer, and coming-soon pages for nav/footer links
- [x] 27. **Rebrand Ren to Floko** - replace the Ren wordmark, name, and remaining public “Ren” copy with Floko (header logo, footer, page titles, meta). Keep routes and backend names.
- [ ] 28. **Event detail exact match** - port the Floko event page layout, booking card, and sections exactly
- [ ] 29. **Groups page** - Groups listing and detail pages matching Floko (static UI first if needed)
- [ ] 30. **Venues page** - Venues listing and detail pages matching Floko (static UI first if needed)
- [ ] 31. **Blog** - Blog listing and post pages matching Floko
- [ ] 32. **Advertise and sponsors** - Advertise page and sponsor sections matching Floko
- [ ] 33. **Friday digest** - Digest signup and page matching Floko
- [ ] 34. **Organiser portal styling** - Organiser login, dashboard, and related pages matching Floko’s organiser UI
- [ ] 35. **Auth pages styling** - Login, register, forgot/reset password matching Floko’s look
- [ ] 36. **Categories and tags** - tag events so category filters work with real data
- [ ] 37. **Room vibe** - event fields for room size, noise level, and style; wire the existing filter UI
- [ ] 38. **City and region hubs** - city/region pages and real region filtering
- [ ] 39. **Event privacy** - private/unlisted events (link-only or invite-only) vs public
- [ ] 40. **Organiser followers** - follow organisers (in addition to existing calendar follows)
- [ ] 41. **Event comments** - comments on event pages with moderation
- [ ] 42. **Recurrence** - recurring event series
- [ ] 43. **Early bird pricing** - time-limited lower price on ticket types
- [ ] 44. **Fee modes** - pass-to-attendee vs absorb (and optional low-fee display)
- [ ] 45. **Payouts** - organizer payout tracking and status (or Stripe Connect onboarding if you go that route)
- [ ] 46. **Invoices** - downloadable invoices/receipts for completed orders
- [ ] 47. **Profile social links** - add website and social links to user profiles
- [ ] 48. **Add-ons** - optional purchasable extras (e.g. paddle board, merch) attached to an event or order
- [ ] 49. **Invitations** - invite specific people to an event (email or link)
- [ ] 50. **Message templates** - reusable message templates for organizer-to-guest emails