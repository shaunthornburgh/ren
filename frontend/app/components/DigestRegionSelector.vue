<script setup lang="ts">
// Port of Floko's DigestRegionSelector (compact mode, as the homepage digest
// card uses it): a multi-select dropdown, a 1-tap "Both Exeter & Bristol"
// pill, and helper text. Visual only until the Friday digest (Feature 33).
const props = defineProps<{ validationError?: string }>()
const selected = defineModel<string[]>({ required: true })

const DEFAULT_REGION = 'Exeter & Devon'
const BOTH = ['Exeter & Devon', 'Bristol & Somerset']

const open = ref(false)
const root = ref<HTMLElement | null>(null)
const triggerId = useId()
const menuId = useId()

const bothSelected = computed(() => BOTH.every(r => selected.value.includes(r)))
const exactlyBoth = computed(() => bothSelected.value && selected.value.length === BOTH.length)

const summary = computed(() => {
  const list = selected.value
  if (list.length === 0) return 'Select one or more areas'
  if (list.length === 1) return list[0]
  if (list.length === 2) return `${list[0]} + ${list[1]}`
  return `${list[0]} + ${list.length - 1} more`
})

function toggle(region: string) {
  const next = new Set(selected.value)
  if (next.has(region)) next.delete(region)
  else next.add(region)
  selected.value = REGIONS.filter(r => next.has(r))
}

function pickBoth() {
  selected.value = exactlyBoth.value ? [DEFAULT_REGION] : [...BOTH]
}

// Close on outside click and on Escape, like Floko.
function onPointerDown(e: MouseEvent) {
  if (root.value && !root.value.contains(e.target as Node)) open.value = false
}
function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape') open.value = false
}
watch(open, (isOpen) => {
  if (isOpen) {
    document.addEventListener('mousedown', onPointerDown)
    document.addEventListener('keydown', onKeydown)
  } else {
    document.removeEventListener('mousedown', onPointerDown)
    document.removeEventListener('keydown', onKeydown)
  }
})
onBeforeUnmount(() => {
  document.removeEventListener('mousedown', onPointerDown)
  document.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <div ref="root" class="space-y-2">
    <!-- dropdown trigger -->
    <div class="relative">
      <button
        :id="triggerId"
        type="button"
        :aria-expanded="open"
        aria-haspopup="listbox"
        :aria-controls="menuId"
        aria-label="Choose your Friday Round-Up areas"
        class="flex w-full items-center justify-between gap-2 rounded-xl px-3.5 py-2.5 text-left text-sm ren-input transition-colors"
        :class="{ 'ring-1 ring-red-500': props.validationError }"
        @click="open = !open"
      >
        <span class="flex items-center min-w-0 gap-2">
          <i class="bx bx-map shrink-0 text-base text-brand-purple-dark dark:text-[#c084fc]" aria-hidden="true"></i>
          <span class="font-medium truncate" :class="{ 'opacity-65': selected.length === 0 }">{{ summary }}</span>
        </span>
        <span class="flex items-center shrink-0 gap-1.5">
          <span
            v-if="selected.length > 1"
            class="rounded-full bg-[#741de0]/[.12] px-2 py-0.5 text-[11px] font-bold text-brand-purple-dark dark:bg-[#741de0]/30 dark:text-[#e9d5ff]"
          >{{ selected.length }} copies</span>
          <i
            class="text-base transition-transform bx bx-chevron-down"
            :class="{ 'rotate-180': open }"
            style="color: var(--ink-muted)"
            aria-hidden="true"
          ></i>
        </span>
      </button>

      <!-- multi-select menu -->
      <div
        v-if="open"
        :id="menuId"
        role="listbox"
        aria-multiselectable="true"
        aria-label="Regional Friday Round-Up editions"
        class="absolute left-0 right-0 z-30 mt-1.5 overflow-hidden rounded-2xl border shadow-xl"
        style="border-color: var(--border-strong); background-color: var(--bg-surface)"
      >
        <div class="p-2 border-b" style="border-color: var(--border); background-color: var(--bg-subtle)">
          <button
            type="button"
            class="flex w-full items-center justify-between gap-2 rounded-xl px-3 py-2 text-xs font-semibold transition-colors"
            :class="bothSelected
              ? 'bg-[#741de0] text-white'
              : 'bg-white/90 text-[#5b21b6] hover:bg-[#741de0]/10 dark:bg-white/10 dark:text-[#e9d5ff]'"
            @click="pickBoth(); open = false"
          >
            <span class="flex items-center gap-1.5 text-left">
              <i class="text-sm bx bxs-magic-wand shrink-0" aria-hidden="true"></i>
              <span>Both Exeter &amp; Devon + Bristol &amp; Somerset</span>
            </span>
            <i v-if="bothSelected" class="text-sm bx bx-check shrink-0" aria-hidden="true"></i>
          </button>
        </div>

        <div class="p-1.5 space-y-0.5">
          <button
            v-for="region in REGIONS"
            :key="region"
            type="button"
            role="option"
            :aria-selected="selected.includes(region)"
            class="flex w-full items-center justify-between gap-2 rounded-xl px-3 py-2 text-left text-sm transition-colors"
            :class="selected.includes(region)
              ? 'bg-[#741de0]/10 font-semibold text-[#5b21b6] dark:bg-[#741de0]/25 dark:text-[#e9d5ff]'
              : 'hover:bg-[var(--bg-subtle)]'"
            @click="toggle(region)"
          >
            <span class="flex items-center gap-2.5">
              <span
                class="flex items-center justify-center w-4 h-4 transition-colors border rounded shrink-0"
                :class="selected.includes(region)
                  ? 'border-[#741de0] bg-[#741de0] text-white'
                  : 'border-slate-300 bg-transparent dark:border-slate-600'"
              >
                <i v-if="selected.includes(region)" class="text-xs bx bx-check" aria-hidden="true"></i>
              </span>
              <span>{{ region }}</span>
            </span>
            <span
              v-if="region === DEFAULT_REGION && !selected.includes(region)"
              class="text-[11px]"
              style="color: var(--ink-muted)"
            >Popular</span>
          </button>
        </div>

        <div
          class="flex items-center justify-between gap-2 border-t px-3 py-2 text-[11px]"
          style="border-color: var(--border); background-color: var(--bg-subtle); color: var(--ink-muted)"
        >
          <span>{{
            selected.length === 0
              ? 'Pick at least 1 area'
              : selected.length === 1
                ? '1 regional copy every Friday'
                : `${selected.length} regional copies every Friday`
          }}</span>
          <button
            type="button"
            class="rounded-lg bg-[#741de0] px-2.5 py-1 text-[11px] font-semibold text-white hover:opacity-95"
            @click="open = false"
          >Done</button>
        </div>
      </div>
    </div>

    <!-- quick 1-tap pill -->
    <div class="flex flex-wrap items-center gap-1.5">
      <button
        type="button"
        :aria-pressed="bothSelected"
        class="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold transition-colors"
        :class="bothSelected
          ? 'border-[#741de0] bg-[#741de0] text-white'
          : 'border-[#741de0]/35 bg-[#741de0]/[.08] text-[#6318c2] hover:bg-[#741de0]/15 dark:border-[#c084fc]/40 dark:bg-[#741de0]/20 dark:text-[#e9d5ff]'"
        @click="pickBoth"
      >
        <i class="text-xs bx shrink-0" :class="bothSelected ? 'bx-check' : 'bxs-magic-wand'" aria-hidden="true"></i>
        <span>Both Exeter &amp; Bristol</span>
      </button>
    </div>

    <p v-if="props.validationError" class="text-xs font-medium text-red-600 dark:text-red-400" role="alert">
      {{ props.validationError }}
    </p>
    <p v-else class="text-[11px] leading-relaxed" style="color: var(--ink-muted)">
      Pick one or more areas to receive each regional Friday Round-Up copy. Online / UK-Wide
      events are automatically included in every regional digest (or pick Online / UK-Wide on
      its own for online-only).
    </p>
  </div>
</template>
