<script setup lang="ts">
import type {
  AgendaItemRead,
  CheckoutSessionRead,
  DiscountCheckRead,
  MyWaitlistRead,
  EventAccessRead,
  EventRead,
  FaqItemRead,
  OrderRead,
  PublicHostRead,
  RegistrationQuestionRead,
  TicketTypeRead,
} from '~/types/api'

const route = useRoute()
const router = useRouter()
const { apiFetch } = useApi()
const { isAuthenticated } = useAuth()
const { formatDate, formatDateTime, formatTime, formatPrice } = useFormat()

const eventId = Number(route.params.id)

const EVENT_PLACEHOLDER =
  'https://images.unsplash.com/photo-1470229722913-7c0e2dbbafd3?auto=format&fit=crop&w=900&q=80'

const { data, pending, error } = await useAsyncData(
  `event-${eventId}`,
  async () => {
    const [event, ticketTypes, agenda, faq, questions, hosts] =
      await Promise.all([
        apiFetch<EventRead>(`/events/${eventId}`),
        apiFetch<TicketTypeRead[]>(`/events/${eventId}/ticket-types`),
        apiFetch<AgendaItemRead[]>(`/events/${eventId}/agenda`),
        apiFetch<FaqItemRead[]>(`/events/${eventId}/faq`),
        apiFetch<RegistrationQuestionRead[]>(`/events/${eventId}/questions`),
        apiFetch<PublicHostRead[]>(`/events/${eventId}/hosts`),
      ])
    return { event, ticketTypes, agenda, faq, questions, hosts }
  },
  { server: false },
)

// What the current user may do with this event (drives the Manage and
// Check-in links). Isolated + fail-safe so it never breaks the public page.
const noAccess: EventAccessRead = { can_manage: false, can_check_in: false }
const { data: access } = await useAsyncData(
  `event-${eventId}-can-manage`,
  async () => {
    try {
      return await apiFetch<EventAccessRead>(`/events/${eventId}/can-manage`)
    } catch {
      return noAccess
    }
  },
  { server: false, default: () => noAccess },
)

// ---- waitlist ----
// Sold-out ticket types the signed-in user is waiting for.
const waitlisted = ref<number[]>([])
const waitlistBusy = ref<number | null>(null)
const waitlistErrors = reactive<Record<number, string>>({})

const canWaitlist = computed(() => {
  const event = data.value?.event
  return !!event && event.status === 'published' && new Date(event.start_datetime) > new Date()
})

async function loadWaitlist() {
  if (!isAuthenticated.value) {
    waitlisted.value = []
    return
  }
  try {
    const mine = await apiFetch<MyWaitlistRead>(`/events/${eventId}/waitlist/me`)
    waitlisted.value = mine.ticket_type_ids
  } catch {
    // Not critical: the buttons still work, and an error shows if they fail.
  }
}

onMounted(loadWaitlist)
watch(isAuthenticated, loadWaitlist)

async function toggleWaitlist(t: TicketTypeRead) {
  delete waitlistErrors[t.id]
  if (!isAuthenticated.value) {
    router.push({ path: '/login', query: { redirect: route.fullPath } })
    return
  }
  const joined = waitlisted.value.includes(t.id)
  waitlistBusy.value = t.id
  try {
    await apiFetch(`/events/${eventId}/ticket-types/${t.id}/waitlist`, {
      method: joined ? 'DELETE' : 'POST',
    })
    waitlisted.value = joined
      ? waitlisted.value.filter((id) => id !== t.id)
      : [...waitlisted.value, t.id]
  } catch (e: any) {
    waitlistErrors[t.id] =
      typeof e?.data?.detail === 'string'
        ? e.data.detail
        : 'Could not update the waitlist. Please try again.'
  } finally {
    waitlistBusy.value = null
  }
}

// Registration answers keyed by question id.
const answers = reactive<Record<number, string>>({})
watch(
  () => data.value?.questions,
  (questions) => {
    for (const q of questions ?? []) {
      if (!(q.id in answers)) answers[q.id] = ''
    }
  },
  { immediate: true },
)

// Group agenda items by calendar day so multi-day schedules read clearly.
const agendaByDay = computed(() => {
  const groups = new Map<string, AgendaItemRead[]>()
  for (const item of data.value?.agenda ?? []) {
    const day = formatDate(item.start_time)
    if (!groups.has(day)) groups.set(day, [])
    groups.get(day)!.push(item)
  }
  return Array.from(groups, ([day, items]) => ({ day, items }))
})

// Per-ticket-type selected quantity, keyed by id.
const quantities = reactive<Record<number, number>>({})

watch(
  () => data.value?.ticketTypes,
  (types) => {
    for (const t of types ?? []) {
      if (!(t.id in quantities)) quantities[t.id] = 0
    }
  },
  { immediate: true },
)

function maxFor(t: TicketTypeRead): number {
  return Math.max(0, Math.min(t.max_per_order, t.quantity_available))
}

function step(t: TicketTypeRead, delta: number) {
  const next = (quantities[t.id] ?? 0) + delta
  quantities[t.id] = Math.min(maxFor(t), Math.max(0, next))
}

const image = computed(
  () => data.value?.event.image_url || EVENT_PLACEHOLDER,
)

// ---- discount code ----
// The server prices the order; this preview mirrors its per-ticket rule in
// whole pence (percent rounds half-up, never below £0).
const codeInput = ref('')
const codeInputEl = ref<HTMLInputElement | null>(null)
const appliedCode = ref<DiscountCheckRead | null>(null)
const codeError = ref('')
const codeChecking = ref(false)

watch(codeInput, () => { codeError.value = '' })

function unitPence(price: string): number {
  const pence = Math.round(parseFloat(price) * 100)
  const code = appliedCode.value
  if (!code) return pence
  const amount = parseFloat(code.amount)
  if (code.kind === 'percent') return Math.max(0, Math.round((pence * (100 - amount)) / 100))
  return Math.max(0, pence - Math.round(amount * 100))
}

async function applyCode() {
  codeError.value = ''
  if (!isAuthenticated.value) {
    router.push({ path: '/login', query: { redirect: route.fullPath } })
    return
  }
  const code = codeInput.value.trim()
  if (!code) {
    codeError.value = 'Enter a discount code.'
    codeInputEl.value?.focus()
    return
  }
  codeChecking.value = true
  try {
    appliedCode.value = await apiFetch<DiscountCheckRead>(
      `/events/${eventId}/discount-codes/check`,
      { method: 'POST', body: { code } },
    )
  } catch (e: any) {
    codeError.value =
      typeof e?.data?.detail === 'string'
        ? e.data.detail
        : 'Could not check that code. Please try again.'
    codeInputEl.value?.focus()
  } finally {
    codeChecking.value = false
  }
}

function removeCode() {
  appliedCode.value = null
  codeInput.value = ''
  codeError.value = ''
}

function describeCode(code: DiscountCheckRead): string {
  return code.kind === 'percent'
    ? `${Number(code.amount)}% off each ticket`
    : `${formatPrice(code.amount)} off each ticket`
}

const subtotalPence = computed(() =>
  (data.value?.ticketTypes ?? []).reduce(
    (sum, t) => sum + (quantities[t.id] ?? 0) * Math.round(parseFloat(t.price) * 100),
    0,
  ),
)

const totalPence = computed(() =>
  (data.value?.ticketTypes ?? []).reduce(
    (sum, t) => sum + (quantities[t.id] ?? 0) * unitPence(t.price),
    0,
  ),
)

const total = computed(() => totalPence.value / 100)
const discountTotal = computed(() => (subtotalPence.value - totalPence.value) / 100)

const totalCount = computed(() =>
  Object.values(quantities).reduce((a, b) => a + b, 0),
)

const purchasing = ref(false)
const purchaseError = ref('')
const purchaseNotice = ref('')

async function buy() {
  purchaseError.value = ''
  purchaseNotice.value = ''

  if (!isAuthenticated.value) {
    router.push({ path: '/login', query: { redirect: route.fullPath } })
    return
  }

  const items = (data.value?.ticketTypes ?? [])
    .filter((t) => (quantities[t.id] ?? 0) > 0)
    .map((t) => ({ ticket_type_id: t.id, quantity: quantities[t.id] }))

  if (!items.length) return

  // Validate required registration questions before reserving inventory.
  const questions = data.value?.questions ?? []
  const missing = questions.find(
    (q) => q.required && !(answers[q.id] ?? '').trim(),
  )
  if (missing) {
    purchaseError.value = `Please answer: ${missing.label}`
    return
  }

  const answersPayload = questions
    .map((q) => ({ question_id: q.id, value: (answers[q.id] ?? '').trim() }))
    .filter((a) => a.value !== '')

  purchasing.value = true
  try {
    // 1) Create a pending order (reserves inventory).
    const order = await apiFetch<OrderRead>('/orders', {
      method: 'POST',
      body: {
        items,
        answers: answersPayload,
        discount_code: appliedCode.value?.code ?? null,
      },
    })

    // Nothing to pay: the tickets were issued straight away.
    if (order.status === 'paid') {
      await router.push({ path: '/my-tickets', query: { booked: '1' } })
      return
    }

    // 2) Create a Stripe Checkout Session and redirect to it.
    try {
      const session = await apiFetch<CheckoutSessionRead>(
        `/payments/orders/${order.id}/checkout-session`,
        { method: 'POST' },
      )
      window.location.href = session.checkout_url
    } catch (e: any) {
      // Payments not configured (503) or gateway error — the order still
      // exists as pending, so point the user to My Tickets to complete it.
      if (e?.response?.status === 503) {
        purchaseNotice.value =
          'Your order was reserved, but online payment is not available right now. ' +
          'You can complete it later from My Tickets.'
      } else {
        purchaseError.value =
          e?.data?.detail || 'Could not start checkout. Please try again.'
      }
    }
  } catch (e: any) {
    purchaseError.value =
      e?.data?.detail || 'Could not create your order. Please try again.'
  } finally {
    purchasing.value = false
  }
}
</script>

<template>
  <section>
    <div class="container max-w-screen-xl px-4 py-6 mx-auto md:py-12">
      <div v-if="pending" class="text-gray-500">Loading event…</div>
      <div v-else-if="error || !data" class="py-20 text-center">
        <p class="text-xl font-semibold">Event not found</p>
        <NuxtLink to="/events" class="inline-block mt-4 text-purple-600 hover:text-purple-700">
          ← Back to all events
        </NuxtLink>
      </div>

      <div v-else class="space-y-14">
        <div class="grid gap-10 lg:grid-cols-5">
        <!-- image -->
        <div class="lg:col-span-3">
          <div class="relative flex items-center justify-center p-5 rounded-2xl bg-gray-100 lg:sticky top-10 sm:p-10 dark:bg-gray-800">
            <img :src="image" :alt="data.event.title" class="object-cover w-full shadow-2xl rounded-xl" />
          </div>
        </div>

        <!-- details -->
        <div class="lg:col-span-2">
          <!-- manage / check-in links (only for users with that access) -->
          <div v-if="access.can_manage || access.can_check_in" class="flex flex-wrap gap-2 mb-5">
            <NuxtLink
              v-if="access.can_manage"
              :to="`/dashboard/events/${data.event.id}`"
              class="inline-flex items-center gap-1.5 px-4 py-1.5 text-sm font-semibold text-purple-600 transition duration-200 border rounded-full border-purple-200 hover:bg-purple-50 dark:border-gray-700 dark:text-purple-400 dark:hover:bg-gray-800"
            >
              <i class="bx bx-cog"></i> Manage event
            </NuxtLink>
            <NuxtLink
              v-if="access.can_check_in"
              :to="`/dashboard/events/${data.event.id}/check-in`"
              class="inline-flex items-center gap-1.5 px-4 py-1.5 text-sm font-semibold text-purple-600 transition duration-200 border rounded-full border-purple-200 hover:bg-purple-50 dark:border-gray-700 dark:text-purple-400 dark:hover:bg-gray-800"
            >
              <i class="bx bx-qr-scan"></i> Check-in
            </NuxtLink>
          </div>

          <div class="space-y-5">
            <h1 class="text-4xl font-bold">{{ data.event.title }}</h1>
            <p v-if="data.event.description" class="text-gray-600 dark:text-gray-400">
              {{ data.event.description }}
            </p>
          </div>

          <!-- when & where -->
          <div class="mt-8 space-y-4">
            <div class="flex items-center space-x-3">
              <span class="flex items-center justify-center w-10 h-10 text-purple-600 rounded-full bg-purple-50 dark:bg-gray-800 dark:text-purple-400">
                <i class="text-xl bx bx-calendar"></i>
              </span>
              <div>
                <div class="text-sm text-gray-400">Starts</div>
                <div class="font-semibold">{{ formatDateTime(data.event.start_datetime) }}</div>
              </div>
            </div>
            <div class="flex items-center space-x-3">
              <span class="flex items-center justify-center w-10 h-10 text-purple-600 rounded-full bg-purple-50 dark:bg-gray-800 dark:text-purple-400">
                <i class="text-xl bx bx-time"></i>
              </span>
              <div>
                <div class="text-sm text-gray-400">Ends</div>
                <div class="font-semibold">{{ formatDateTime(data.event.end_datetime) }}</div>
              </div>
            </div>
            <!-- online: name the format and link straight to the room -->
            <div v-if="data.event.is_online" class="flex items-center space-x-3">
              <span class="flex items-center justify-center w-10 h-10 text-purple-600 rounded-full bg-purple-50 dark:bg-gray-800 dark:text-purple-400">
                <i class="text-xl bx bx-video"></i>
              </span>
              <div class="min-w-0">
                <div class="text-sm text-gray-400">Where</div>
                <div class="font-semibold">Online event</div>
                <a
                  v-if="data.event.location"
                  :href="data.event.location"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="text-sm font-medium text-purple-600 break-all hover:underline dark:text-purple-400"
                >{{ data.event.location }}</a>
              </div>
            </div>

            <!-- in person: address, plus a map marker when we have coordinates -->
            <div v-else class="space-y-3">
              <div class="flex items-center space-x-3">
                <span class="flex items-center justify-center w-10 h-10 text-purple-600 rounded-full bg-purple-50 dark:bg-gray-800 dark:text-purple-400">
                  <i class="text-xl bx bx-map"></i>
                </span>
                <div>
                  <div class="text-sm text-gray-400">Where</div>
                  <div class="font-semibold">{{ data.event.location || 'To be announced' }}</div>
                </div>
              </div>
              <EventMap
                :lat="data.event.lat"
                :lng="data.event.lng"
                :label="data.event.location"
              />
            </div>
          </div>

          <!-- hosts -->
          <div v-if="data.hosts.length" class="mt-8">
            <div class="mb-3 text-sm text-gray-400">Hosted by</div>
            <div class="flex flex-wrap gap-2">
              <template v-for="(host, i) in data.hosts" :key="i">
                <!-- linked host → profile -->
                <NuxtLink
                  v-if="host.user_id"
                  :to="`/users/${host.user_id}`"
                  class="flex items-center gap-2 px-3 py-1.5 transition duration-200 rounded-full bg-gray-100 hover:bg-purple-100 dark:bg-gray-800 dark:hover:bg-gray-700"
                >
                  <span class="flex items-center justify-center w-6 h-6 text-xs font-bold text-white bg-purple-600 rounded-full">
                    {{ (host.name || host.email).charAt(0).toUpperCase() }}
                  </span>
                  <span class="text-sm font-medium">{{ host.name || host.email }}</span>
                </NuxtLink>
                <!-- pending host (no account yet) → plain text -->
                <div
                  v-else
                  class="flex items-center gap-2 px-3 py-1.5 rounded-full bg-gray-100 dark:bg-gray-800"
                >
                  <span class="flex items-center justify-center w-6 h-6 text-xs font-bold text-white bg-purple-600 rounded-full">
                    {{ (host.name || host.email).charAt(0).toUpperCase() }}
                  </span>
                  <span class="text-sm font-medium">{{ host.name || host.email }}</span>
                </div>
              </template>
            </div>
          </div>

          <!-- tickets -->
          <div class="mt-12 overflow-hidden border rounded-2xl dark:border-gray-800">
            <div class="p-6 space-y-4">
              <h2 class="text-2xl font-bold">Tickets</h2>

              <p v-if="!data.ticketTypes.length" class="text-gray-500">
                Tickets are not on sale yet. Check back soon.
              </p>

              <div
                v-for="t in data.ticketTypes"
                :key="t.id"
                class="flex items-center justify-between p-4 rounded-xl bg-gray-100 dark:bg-gray-800"
              >
                <div class="space-y-1">
                  <div class="font-semibold">{{ t.name }}</div>
                  <div v-if="t.description" class="text-sm text-gray-500">{{ t.description }}</div>
                  <div class="font-bold text-purple-600 dark:text-purple-400">{{ formatPrice(t.price) }}</div>
                  <div class="text-xs text-gray-400">
                    <span v-if="t.quantity_available > 0">{{ t.quantity_available }} available</span>
                    <span v-else class="text-red-500">Sold out</span>
                  </div>
                </div>

                <!-- sold out: waitlist instead of the stepper -->
                <div
                  v-if="t.quantity_available <= 0 && canWaitlist"
                  class="flex flex-col items-end gap-1 text-right"
                >
                  <p v-if="waitlisted.includes(t.id)" class="text-sm font-medium" role="status">
                    You're on the waitlist
                  </p>
                  <button
                    type="button"
                    class="px-4 py-2 text-sm font-semibold transition duration-200 border rounded-full disabled:opacity-50 hover:bg-white dark:border-gray-600 dark:hover:bg-gray-700"
                    :class="waitlisted.includes(t.id) ? '' : 'text-purple-600 border-purple-200 dark:text-purple-400'"
                    :disabled="waitlistBusy === t.id"
                    :aria-describedby="waitlistErrors[t.id] ? `waitlist-error-${t.id}` : undefined"
                    @click="toggleWaitlist(t)"
                  >
                    <span v-if="waitlistBusy === t.id">Saving…</span>
                    <span v-else-if="waitlisted.includes(t.id)">Leave</span>
                    <span v-else>Join waitlist</span>
                  </button>
                  <p
                    v-if="waitlistErrors[t.id]"
                    :id="`waitlist-error-${t.id}`"
                    role="alert"
                    class="text-sm text-red-500"
                  >{{ waitlistErrors[t.id] }}</p>
                </div>

                <!-- quantity stepper -->
                <div v-else class="flex items-center space-x-3">
                  <button
                    type="button"
                    class="flex items-center justify-center w-8 h-8 text-lg font-bold transition duration-200 bg-white border rounded-full disabled:opacity-40 hover:bg-purple-50 dark:bg-gray-700 dark:border-gray-600 dark:hover:bg-gray-600"
                    :disabled="(quantities[t.id] ?? 0) <= 0"
                    aria-label="Decrease quantity"
                    @click="step(t, -1)"
                  >−</button>
                  <span class="w-6 font-semibold text-center">{{ quantities[t.id] ?? 0 }}</span>
                  <button
                    type="button"
                    class="flex items-center justify-center w-8 h-8 text-lg font-bold transition duration-200 bg-white border rounded-full disabled:opacity-40 hover:bg-purple-50 dark:bg-gray-700 dark:border-gray-600 dark:hover:bg-gray-600"
                    :disabled="(quantities[t.id] ?? 0) >= maxFor(t)"
                    aria-label="Increase quantity"
                    @click="step(t, 1)"
                  >+</button>
                </div>
              </div>
            </div>

            <div v-if="data.ticketTypes.length" class="p-6 space-y-4 bg-gray-100 dark:bg-gray-800">
              <!-- registration questions -->
              <div v-if="data.questions.length && totalCount > 0" class="pb-4 space-y-4 border-b border-gray-200 dark:border-gray-700">
                <h3 class="font-semibold">Your details</h3>
                <div v-for="q in data.questions" :key="q.id" class="space-y-1.5">
                  <label :for="`q-${q.id}`" class="text-sm font-medium">
                    {{ q.label }}<span v-if="q.required" class="text-red-500"> *</span>
                  </label>
                  <textarea
                    v-if="q.field_type === 'textarea'"
                    :id="`q-${q.id}`"
                    v-model="answers[q.id]"
                    rows="3"
                    class="w-full px-3 py-2 border rounded-lg border-gray-200 focus:outline-none focus:ring-2 focus:border-purple-600 dark:bg-gray-900 dark:border-gray-700"
                  ></textarea>
                  <input
                    v-else
                    :id="`q-${q.id}`"
                    v-model="answers[q.id]"
                    :type="q.field_type === 'url' ? 'url' : 'text'"
                    :placeholder="q.field_type === 'url' ? 'https://…' : ''"
                    class="w-full h-11 px-3 border rounded-lg border-gray-200 focus:outline-none focus:ring-2 focus:border-purple-600 dark:bg-gray-900 dark:border-gray-700"
                  />
                </div>
              </div>

              <!-- discount code -->
              <div class="space-y-1.5">
                <div v-if="appliedCode" class="flex items-center justify-between gap-3">
                  <p class="text-sm" role="status">
                    <span class="font-mono font-semibold">{{ appliedCode.code }}</span> applied:
                    {{ describeCode(appliedCode) }}
                  </p>
                  <button
                    type="button"
                    class="text-sm font-semibold text-purple-600 underline dark:text-purple-400"
                    @click="removeCode"
                  >Remove</button>
                </div>
                <form v-else novalidate class="space-y-1.5" @submit.prevent="applyCode">
                  <label for="discount-code" class="text-sm font-medium">Have a discount code?</label>
                  <div class="flex gap-2">
                    <input
                      id="discount-code"
                      ref="codeInputEl"
                      v-model="codeInput"
                      type="text"
                      maxlength="40"
                      autocomplete="off"
                      :aria-invalid="codeError ? 'true' : undefined"
                      :aria-describedby="codeError ? 'discount-code-error' : undefined"
                      class="w-full h-11 px-3 uppercase border rounded-lg border-gray-200 focus:outline-none focus:ring-2 focus:border-purple-600 dark:bg-gray-900 dark:border-gray-700"
                    />
                    <button
                      type="submit"
                      class="px-5 font-semibold transition duration-200 border rounded-full shrink-0 hover:bg-gray-200 dark:border-gray-600 dark:hover:bg-gray-700 disabled:opacity-50"
                      :disabled="codeChecking"
                    >{{ codeChecking ? 'Checking…' : 'Apply' }}</button>
                  </div>
                  <p v-if="codeError" id="discount-code-error" role="alert" class="text-sm text-red-500">{{ codeError }}</p>
                </form>
              </div>

              <div v-if="appliedCode && discountTotal > 0" class="space-y-1 text-sm text-gray-500">
                <div class="flex items-center justify-between">
                  <span>Subtotal</span>
                  <span>{{ formatPrice(subtotalPence / 100) }}</span>
                </div>
                <div class="flex items-center justify-between">
                  <span>Discount</span>
                  <span>−{{ formatPrice(discountTotal) }}</span>
                </div>
              </div>

              <div class="flex items-center justify-between">
                <span class="font-medium text-gray-500">Total</span>
                <span class="text-2xl font-bold">{{ formatPrice(total) }}</span>
              </div>

              <p v-if="purchaseError" class="text-sm text-red-500">{{ purchaseError }}</p>
              <p v-if="purchaseNotice" class="text-sm text-purple-600 dark:text-purple-400">
                {{ purchaseNotice }}
                <NuxtLink to="/my-tickets" class="underline">View My Tickets</NuxtLink>
              </p>

              <button
                type="button"
                class="w-full py-4 font-semibold text-white transition duration-200 bg-purple-600 rounded-full disabled:opacity-50 disabled:cursor-not-allowed hover:bg-purple-700"
                :disabled="totalCount === 0 || purchasing"
                @click="buy"
              >
                <span v-if="purchasing">Processing…</span>
                <span v-else-if="!isAuthenticated">Sign in to buy</span>
                <span v-else>Buy {{ totalCount }} ticket{{ totalCount === 1 ? '' : 's' }}</span>
              </button>
            </div>
          </div>
        </div>
        </div>

        <!-- agenda / schedule -->
        <div v-if="agendaByDay.length">
          <h2 class="text-3xl font-bold">Schedule</h2>

          <div v-for="group in agendaByDay" :key="group.day" class="mt-8">
            <h3 v-if="agendaByDay.length > 1" class="mb-4 text-lg font-semibold text-purple-600 dark:text-purple-400">
              {{ group.day }}
            </h3>

            <ol class="space-y-4">
              <li
                v-for="item in group.items"
                :key="item.id"
                class="flex flex-col gap-4 p-5 border rounded-2xl sm:flex-row dark:border-gray-800"
              >
                <!-- time column -->
                <div class="flex-shrink-0 sm:w-32">
                  <div class="font-bold text-purple-600 dark:text-purple-400">{{ formatTime(item.start_time) }}</div>
                  <div v-if="item.end_time" class="text-sm text-gray-400">until {{ formatTime(item.end_time) }}</div>
                </div>

                <!-- content -->
                <div class="flex-1 min-w-0">
                  <h4 class="text-lg font-semibold">{{ item.title }}</h4>
                  <div class="flex flex-wrap items-center gap-x-4 gap-y-1 mt-1 text-sm text-gray-500">
                    <span v-if="item.speaker_name" class="inline-flex items-center gap-1.5">
                      <i class="bx bx-user"></i>{{ item.speaker_name }}
                    </span>
                    <span v-if="item.location" class="inline-flex items-center gap-1.5">
                      <i class="bx bx-map-pin"></i>{{ item.location }}
                    </span>
                  </div>
                  <p v-if="item.description" class="mt-2 text-gray-600 dark:text-gray-400">
                    {{ item.description }}
                  </p>
                </div>
              </li>
            </ol>
          </div>
        </div>

        <!-- FAQ -->
        <div v-if="data.faq.length">
          <h2 class="text-3xl font-bold">Event FAQ</h2>
          <dl class="mt-6 divide-y dark:divide-gray-800">
            <div v-for="item in data.faq" :key="item.id" class="py-5 first:pt-0">
              <dt class="text-lg font-semibold">{{ item.question }}</dt>
              <dd class="mt-2 text-gray-600 dark:text-gray-400 whitespace-pre-line">{{ item.answer }}</dd>
            </div>
          </dl>
        </div>
      </div>
    </div>
  </section>
</template>
