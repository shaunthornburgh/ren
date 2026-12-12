<script setup lang="ts">
import type {
  DiscountCodeCreate,
  DiscountCodeRead,
  DiscountCodeUpdate,
  DiscountKind,
} from '~/types/api'

const props = defineProps<{ eventId: number }>()

const { apiFetch } = useApi()
const { formatDateTime, formatPrice } = useFormat()

const base = `/events/${props.eventId}/discount-codes`
const { data: codes, pending, refresh } = await useAsyncData(
  `event-${props.eventId}-discount-codes`,
  () => apiFetch<DiscountCodeRead[]>(base),
  { server: false, default: () => [] as DiscountCodeRead[] },
)

// One form for create and edit. When editing, only the limits can change.
const editingId = ref<number | null>(null)
const showForm = ref(false)
const saving = ref(false)
const formError = ref('')
const listError = ref('')
const busyId = ref<number | null>(null)

type Field = 'code' | 'amount' | 'max_uses' | 'expires_at'
const errors = reactive<Partial<Record<Field, string>>>({})
const fieldRefs: Partial<Record<Field, HTMLInputElement | null>> = {}

const blank = () => ({
  code: '',
  kind: 'percent' as DiscountKind,
  amount: '',
  max_uses: null as number | null,
  expires_at: '',
})
const form = reactive(blank())

// Clear a field's error as soon as it's edited.
for (const field of ['code', 'amount', 'max_uses', 'expires_at'] as Field[]) {
  watch(() => form[field], () => { delete errors[field] })
}
watch(() => form.kind, () => { delete errors.amount })

const inputClass =
  'w-full h-11 px-3 border rounded-lg border-gray-200 focus:outline-none focus:ring-2 focus:border-purple-600 dark:bg-gray-900 dark:border-gray-700 disabled:opacity-60'

function toLocalInput(iso?: string | null): string {
  if (!iso) return ''
  const d = new Date(iso)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function describe(c: DiscountCodeRead): string {
  return c.kind === 'percent'
    ? `${Number(c.amount)}% off each ticket`
    : `${formatPrice(c.amount)} off each ticket`
}

function resetErrors() {
  formError.value = ''
  for (const key of Object.keys(errors) as Field[]) delete errors[key]
}

function startCreate() {
  Object.assign(form, blank())
  editingId.value = null
  resetErrors()
  showForm.value = true
}

function startEdit(c: DiscountCodeRead) {
  Object.assign(form, {
    code: c.code,
    kind: c.kind,
    amount: String(Number(c.amount)),
    max_uses: c.max_uses,
    expires_at: toLocalInput(c.expires_at),
  })
  editingId.value = c.id
  resetErrors()
  showForm.value = true
}

function cancel() {
  showForm.value = false
  editingId.value = null
  resetErrors()
}

function validate(): boolean {
  if (editingId.value === null) {
    if (!/^[A-Za-z0-9_-]{3,40}$/.test(form.code.trim())) {
      errors.code = 'Use 3 to 40 letters, numbers, hyphens or underscores.'
    }
    const amount = Number(form.amount)
    if (form.kind === 'percent') {
      if (form.amount === '' || !Number.isInteger(amount) || amount < 1 || amount > 100) {
        errors.amount = 'Enter a whole percentage from 1 to 100.'
      }
    } else if (form.amount === '' || !(amount > 0) || amount > 10000) {
      errors.amount = 'Enter an amount between £0.01 and £10,000.'
    }
  }
  if (form.max_uses !== null && String(form.max_uses) !== '') {
    if (!Number.isInteger(Number(form.max_uses)) || Number(form.max_uses) < 1) {
      errors.max_uses = 'Enter a whole number of at least 1, or leave it blank.'
    }
  }
  if (form.expires_at && new Date(form.expires_at) <= new Date()) {
    errors.expires_at = 'Choose a time in the future, or leave it blank.'
  }
  const first = (['code', 'amount', 'max_uses', 'expires_at'] as Field[]).find((f) => errors[f])
  if (first) {
    nextTick(() => fieldRefs[first]?.focus())
    return false
  }
  return true
}

async function save() {
  resetErrors()
  if (!validate()) return

  const maxUses =
    form.max_uses === null || String(form.max_uses) === '' ? null : Number(form.max_uses)
  const expiresAt = form.expires_at ? new Date(form.expires_at).toISOString() : null

  saving.value = true
  try {
    if (editingId.value !== null) {
      const body: DiscountCodeUpdate = { max_uses: maxUses, expires_at: expiresAt }
      await apiFetch(`${base}/${editingId.value}`, { method: 'PATCH', body })
    } else {
      const body: DiscountCodeCreate = {
        code: form.code.trim(),
        kind: form.kind,
        amount: Number(form.amount).toFixed(2),
        max_uses: maxUses,
        expires_at: expiresAt,
      }
      await apiFetch(base, { method: 'POST', body })
    }
    await refresh()
    cancel()
  } catch (e: any) {
    formError.value =
      typeof e?.data?.detail === 'string'
        ? e.data.detail
        : 'Could not save the discount code. Please try again.'
  } finally {
    saving.value = false
  }
}

async function toggle(c: DiscountCodeRead) {
  listError.value = ''
  busyId.value = c.id
  try {
    await apiFetch(`${base}/${c.id}`, { method: 'PATCH', body: { is_active: !c.is_active } })
    await refresh()
  } catch (e: any) {
    listError.value = e?.data?.detail || 'Could not update the code. Please try again.'
  } finally {
    busyId.value = null
  }
}

async function remove(c: DiscountCodeRead) {
  listError.value = ''
  busyId.value = c.id
  try {
    await apiFetch(`${base}/${c.id}`, { method: 'DELETE' })
    await refresh()
  } catch (e: any) {
    listError.value = e?.data?.detail || 'Could not delete the code. Please try again.'
  } finally {
    busyId.value = null
  }
}
</script>

<template>
  <div class="space-y-4">
    <div class="flex items-center justify-between">
      <h2 class="text-2xl font-bold">Discount codes</h2>
      <button
        v-if="!showForm"
        type="button"
        class="px-5 py-2 font-semibold text-purple-600 transition duration-200 rounded-full bg-purple-50 hover:bg-purple-700 hover:text-white dark:bg-gray-800 dark:text-purple-400 dark:hover:bg-gray-700 dark:hover:text-gray-50"
        @click="startCreate"
      >+ Add discount code</button>
    </div>

    <p v-if="pending" class="text-gray-500">Loading discount codes…</p>
    <p v-else-if="!codes.length && !showForm" class="text-gray-500">
      No discount codes yet. Add one to offer guests a lower price.
    </p>

    <p v-if="listError" role="alert" class="text-sm text-red-500">{{ listError }}</p>

    <div v-if="codes.length" class="space-y-3">
      <div
        v-for="c in codes"
        :key="c.id"
        class="flex flex-wrap items-center justify-between gap-3 p-4 border rounded-xl dark:border-gray-800"
      >
        <div class="min-w-0">
          <div class="flex items-center gap-2">
            <span class="font-mono font-semibold truncate">{{ c.code }}</span>
            <span
              class="px-2 py-0.5 text-xs font-semibold rounded-full"
              :class="c.is_active ? 'bg-green-100 text-green-700 dark:bg-green-900/40 dark:text-green-300' : 'bg-gray-200 text-gray-600 dark:bg-gray-800 dark:text-gray-400'"
            >{{ c.is_active ? 'On' : 'Off' }}</span>
          </div>
          <div class="mt-1 text-sm text-gray-500">
            <span class="font-bold text-purple-600 dark:text-purple-400">{{ describe(c) }}</span>
            · used {{ c.uses_count }}{{ c.max_uses !== null ? ` of ${c.max_uses}` : '' }}
            · {{ c.expires_at ? `expires ${formatDateTime(c.expires_at)}` : 'no expiry' }}
          </div>
        </div>
        <div class="flex items-center gap-2">
          <button
            type="button"
            class="px-4 py-2 text-sm font-semibold transition duration-200 border rounded-full hover:bg-gray-100 dark:border-gray-700 dark:hover:bg-gray-800 disabled:opacity-50"
            :disabled="busyId === c.id"
            @click="toggle(c)"
          >{{ c.is_active ? 'Switch off' : 'Switch on' }}</button>
          <button
            type="button"
            class="px-4 py-2 text-sm font-semibold transition duration-200 border rounded-full hover:bg-gray-100 dark:border-gray-700 dark:hover:bg-gray-800"
            @click="startEdit(c)"
          >Edit limits</button>
          <button
            v-if="c.uses_count === 0"
            type="button"
            class="px-4 py-2 text-sm font-semibold text-red-600 transition duration-200 border rounded-full hover:bg-red-50 dark:border-gray-700 dark:hover:bg-gray-800 disabled:opacity-50"
            :disabled="busyId === c.id"
            @click="remove(c)"
          >Delete</button>
        </div>
      </div>
    </div>

    <form
      v-if="showForm"
      novalidate
      class="p-5 space-y-4 border rounded-2xl bg-gray-50 dark:bg-gray-800/40 dark:border-gray-800"
      @submit.prevent="save"
    >
      <h3 class="font-semibold">{{ editingId ? `Edit ${form.code}` : 'New discount code' }}</h3>
      <div class="grid gap-4 sm:grid-cols-2">
        <div class="space-y-1.5">
          <label for="dc-code" class="text-sm font-medium">Code</label>
          <input
            id="dc-code"
            :ref="(el) => { fieldRefs.code = el as HTMLInputElement }"
            v-model="form.code"
            type="text"
            placeholder="e.g. EARLYBIRD"
            :disabled="editingId !== null"
            :aria-invalid="errors.code ? 'true' : undefined"
            :aria-describedby="errors.code ? 'dc-code-error' : undefined"
            :class="[inputClass, 'uppercase']"
          />
          <p v-if="errors.code" id="dc-code-error" class="text-sm text-red-500">{{ errors.code }}</p>
        </div>
        <div class="space-y-1.5">
          <label for="dc-kind" class="text-sm font-medium">Discount type</label>
          <select id="dc-kind" v-model="form.kind" :disabled="editingId !== null" :class="inputClass">
            <option value="percent">Percentage off each ticket</option>
            <option value="fixed">Amount off each ticket (£)</option>
          </select>
        </div>
        <div class="space-y-1.5">
          <label for="dc-amount" class="text-sm font-medium">{{ form.kind === 'percent' ? 'Percentage (%)' : 'Amount (£)' }}</label>
          <input
            id="dc-amount"
            :ref="(el) => { fieldRefs.amount = el as HTMLInputElement }"
            v-model="form.amount"
            type="number"
            :min="form.kind === 'percent' ? 1 : 0.01"
            :max="form.kind === 'percent' ? 100 : 10000"
            :step="form.kind === 'percent' ? 1 : 0.01"
            :placeholder="form.kind === 'percent' ? '20' : '5.00'"
            :disabled="editingId !== null"
            :aria-invalid="errors.amount ? 'true' : undefined"
            :aria-describedby="errors.amount ? 'dc-amount-error' : undefined"
            :class="inputClass"
          />
          <p v-if="errors.amount" id="dc-amount-error" class="text-sm text-red-500">{{ errors.amount }}</p>
        </div>
        <div class="space-y-1.5">
          <label for="dc-max" class="text-sm font-medium">Max uses <span class="text-gray-400">(optional)</span></label>
          <input
            id="dc-max"
            :ref="(el) => { fieldRefs.max_uses = el as HTMLInputElement }"
            v-model="form.max_uses"
            type="number"
            min="1"
            step="1"
            placeholder="Unlimited"
            :aria-invalid="errors.max_uses ? 'true' : undefined"
            :aria-describedby="errors.max_uses ? 'dc-max-error' : 'dc-max-hint'"
            :class="inputClass"
          />
          <p v-if="errors.max_uses" id="dc-max-error" class="text-sm text-red-500">{{ errors.max_uses }}</p>
          <p v-else id="dc-max-hint" class="text-xs text-gray-500">Each order that uses the code counts once.</p>
        </div>
        <div class="space-y-1.5 sm:col-span-2">
          <label for="dc-expires" class="text-sm font-medium">Expires <span class="text-gray-400">(optional)</span></label>
          <input
            id="dc-expires"
            :ref="(el) => { fieldRefs.expires_at = el as HTMLInputElement }"
            v-model="form.expires_at"
            type="datetime-local"
            :aria-invalid="errors.expires_at ? 'true' : undefined"
            :aria-describedby="errors.expires_at ? 'dc-expires-error' : undefined"
            :class="inputClass"
          />
          <p v-if="errors.expires_at" id="dc-expires-error" class="text-sm text-red-500">{{ errors.expires_at }}</p>
        </div>
      </div>

      <p v-if="formError" role="alert" class="text-sm text-red-500">{{ formError }}</p>

      <div class="flex items-center gap-3">
        <button
          type="submit"
          class="px-5 py-2.5 font-semibold text-white transition duration-200 bg-purple-600 rounded-full disabled:opacity-50 hover:bg-purple-700"
          :disabled="saving"
        >{{ saving ? 'Saving…' : editingId ? 'Save limits' : 'Create code' }}</button>
        <button
          type="button"
          class="px-5 py-2.5 font-semibold text-gray-600 transition duration-200 rounded-full bg-gray-100 hover:bg-gray-200 dark:bg-gray-800 dark:text-gray-300 dark:hover:bg-gray-700"
          @click="cancel"
        >Cancel</button>
      </div>
    </form>
  </div>
</template>
