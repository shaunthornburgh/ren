<script setup lang="ts">
// The token is in this page's URL, so never send it to other sites as a Referer.
useHead({ meta: [{ name: 'referrer', content: 'no-referrer' }] })

const config = useRuntimeConfig()
const route = useRoute()
const router = useRouter()
const { logout } = useAuth()

const token = computed(() => {
  const t = route.query.token
  return typeof t === 'string' && t ? t : ''
})

const password = ref('')
const confirm = ref('')
const passwordError = ref('')
const confirmError = ref('')
const errorMsg = ref('')
const loading = ref(false)

// Clear a field's error as soon as the user edits it.
watch(password, () => { passwordError.value = '' })
watch(confirm, () => { confirmError.value = '' })

function validate(): boolean {
  if (password.value.length < 8 || password.value.length > 128) {
    passwordError.value = 'Use between 8 and 128 characters.'
  }
  if (confirm.value !== password.value) {
    confirmError.value = "The passwords don't match."
  }
  return !passwordError.value && !confirmError.value
}

async function onSubmit() {
  errorMsg.value = ''
  if (!validate()) return
  loading.value = true
  try {
    await $fetch('/auth/reset-password', {
      baseURL: config.public.apiBase,
      method: 'POST',
      body: { token: token.value, password: password.value },
    })
    // Every existing session was signed out, including this browser's.
    logout()
    router.push({ path: '/login', query: { reset: '1' } })
  } catch (e: any) {
    errorMsg.value =
      e?.status === 400
        ? e?.data?.detail || 'This reset link is invalid or has expired.'
        : 'Something went wrong. Please try again.'
  } finally {
    loading.value = false
  }
}

const inputClass =
  'w-full h-12 px-4 border rounded-xl border-gray-200 focus:outline-none focus:ring-2 focus:border-purple-600 dark:bg-gray-800 dark:border-gray-800'
</script>

<template>
  <section class="flex items-center justify-center px-4 py-12 md:py-20">
    <div class="w-full max-w-md p-8 space-y-6 border rounded-2xl dark:border-gray-800">
      <div class="space-y-2 text-center">
        <h1 class="text-3xl font-bold">Choose a new password</h1>
        <p class="text-gray-500 dark:text-gray-400">You'll be signed out everywhere and can sign in with the new one.</p>
      </div>

      <div v-if="!token" role="alert" class="space-y-2 text-sm">
        <p class="text-red-500">This reset link is invalid or has expired.</p>
        <NuxtLink to="/forgot-password" class="font-medium text-purple-600 hover:text-purple-700">Request a new link</NuxtLink>
      </div>

      <form v-else class="space-y-4" novalidate @submit.prevent="onSubmit">
        <div class="space-y-1.5">
          <label for="new-password" class="text-sm font-medium">New password</label>
          <input
            id="new-password"
            v-model="password"
            type="password"
            required
            minlength="8"
            maxlength="128"
            autocomplete="new-password"
            :aria-invalid="passwordError ? 'true' : undefined"
            :aria-describedby="passwordError ? 'new-password-error' : 'new-password-hint'"
            :class="inputClass"
          />
          <p v-if="passwordError" id="new-password-error" class="text-sm text-red-500">{{ passwordError }}</p>
          <p v-else id="new-password-hint" class="text-xs text-gray-400">At least 8 characters.</p>
        </div>
        <div class="space-y-1.5">
          <label for="confirm-password" class="text-sm font-medium">Confirm new password</label>
          <input
            id="confirm-password"
            v-model="confirm"
            type="password"
            required
            minlength="8"
            maxlength="128"
            autocomplete="new-password"
            :aria-invalid="confirmError ? 'true' : undefined"
            :aria-describedby="confirmError ? 'confirm-password-error' : undefined"
            :class="inputClass"
          />
          <p v-if="confirmError" id="confirm-password-error" class="text-sm text-red-500">{{ confirmError }}</p>
        </div>

        <div v-if="errorMsg" role="alert" class="space-y-1 text-sm">
          <p class="text-red-500">{{ errorMsg }}</p>
          <NuxtLink to="/forgot-password" class="font-medium text-purple-600 hover:text-purple-700">Request a new link</NuxtLink>
        </div>

        <button
          type="submit"
          class="w-full py-3 font-semibold text-white transition duration-200 bg-purple-600 rounded-full disabled:opacity-50 hover:bg-purple-700"
          :disabled="loading"
        >{{ loading ? 'Saving…' : 'Save new password' }}</button>
      </form>
    </div>
  </section>
</template>
