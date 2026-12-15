<template>
  <!-- Port of Floko's SponsorExamplesSection. Example placements only; Ren has
       no sponsor data yet. CTAs to pages Ren doesn't have yet (groups) are plain text. -->
  <section class="space-y-6">
    <div class="flex flex-wrap items-end justify-between gap-4">
      <div class="space-y-1.5 max-w-2xl">
        <span class="inline-flex items-center gap-1.5 rounded-full ren-gradient-bg px-3.5 py-1 text-xs font-bold text-white shadow-sm">
          <i class="text-sm bx bxs-magic-wand" aria-hidden="true"></i>
          <span>Live Example Placements</span>
        </span>
        <h2 class="text-2xl font-extrabold tracking-tight sm:text-3xl">
          See how your business stands out on Floko
        </h2>
        <p class="text-sm" style="color: var(--ink-secondary)">
          Real-format previews across all four Devon slots: Friday morning round-up headline
          sponsor, pinned group listing, venue showcase, and top-of-calendar event boost.
        </p>
      </div>
      <NuxtLink to="/advertise" class="inline-flex items-center gap-1.5 rounded-full px-5 py-2.5 text-xs font-bold text-white ren-gradient-bg shadow-md transition-transform hover:scale-[1.02]">
        <span>Book a slot from £10</span>
        <i class="text-sm bx bx-right-arrow-alt" aria-hidden="true"></i>
      </NuxtLink>
    </div>

    <div class="grid gap-6 md:grid-cols-2">
      <!-- Card 1: Friday newsletter sponsor -->
      <div :class="cardClass">
        <div class="space-y-3.5">
          <div class="flex items-center justify-between gap-2">
            <span :class="kickerClass">
              <i class="text-base bx bx-envelope text-[#ff5a7a]" aria-hidden="true"></i>
              <span>Friday Newsletter Sponsor</span>
            </span>
            <span :class="priceClass">£25 / week</span>
          </div>

          <div :class="frameClass">
            <div class="flex flex-wrap items-center justify-between gap-2 bg-gradient-to-r from-[#741de0] via-[#9b30e8] to-[#ff5a7a] px-4 py-2.5 text-white">
              <span class="inline-flex items-center gap-1.5 text-[11px] font-extrabold uppercase tracking-[0.11em]">
                <i class="text-sm bx bxs-star text-amber-300" aria-hidden="true"></i>
                <span>HEADLINE PARTNER · FRIDAY ROUND-UP</span>
              </span>
              <span class="rounded-full bg-white/20 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-white backdrop-blur-sm">
                Example
              </span>
            </div>

            <div
              class="p-4 sm:p-5 space-y-3.5 text-slate-900"
              style="background: radial-gradient(circle at 96% 8%, rgba(255, 90, 122, 0.12), transparent 44%), radial-gradient(circle at 4% 92%, rgba(116, 29, 224, 0.10), transparent 46%), #ffffff"
            >
              <div class="flex flex-wrap items-center justify-between gap-3 rounded-xl border-2 border-[#f3e8ff] bg-white px-4 py-4 shadow-sm">
                <img
                  src="/images/sponsors/adopstar-logo.png"
                  alt="Adopstar"
                  class="h-14 sm:h-16 w-auto max-w-[250px] object-contain"
                >
                <span class="rounded-full border border-[#ffc2cf] bg-gradient-to-r from-[#fff1f4] to-[#f6eeff] px-3 py-1 text-[10px] font-extrabold uppercase tracking-wider text-[#b91c3a]">
                  Devon Websites · SEO · Digital Growth
                </span>
              </div>

              <div class="space-y-1.5">
                <p class="text-base font-extrabold tracking-tight text-slate-950">
                  Adopstar: Websites, SEO &amp; Digital Marketing
                </p>
                <p class="text-xs leading-relaxed text-slate-700">
                  Devon's digital agency building fast, modern websites, local SEO, and
                  targeted campaigns that bring in real local enquiries.
                </p>
              </div>

              <div class="flex items-start gap-2.5 rounded-xl border border-[#ffc8d6] bg-gradient-to-r from-[#fff3f6] via-[#faf5ff] to-[#f4eeff] px-3.5 py-2.5 text-xs text-[#581c87]">
                <i class="text-base bx bx-gift shrink-0 text-[#e11d48]" aria-hidden="true"></i>
                <p>
                  <span class="font-extrabold text-[#be123c]">Subscriber Perk:</span> Free
                  15-minute website &amp; local SEO review for Devon business owners.
                </p>
              </div>

              <div class="flex flex-wrap items-center justify-between gap-3 pt-1">
                <a href="https://adopstar.com" target="_blank" rel="noopener noreferrer" :class="ctaClass">
                  <span>Visit adopstar.com</span>
                  <i class="text-sm bx bx-right-arrow-alt" aria-hidden="true"></i>
                </a>
                <span class="text-[11px] font-bold text-[#6d28d9]">
                  100% exclusive headline slot
                </span>
              </div>
            </div>
          </div>
        </div>

        <p :class="footClass" style="color: var(--ink-secondary)">
          Top of every Friday inbox · Above all event listings · 100% exclusive share of voice
          with Exeter &amp; Devon business owners.
        </p>
      </div>

      <!-- Card 2: Featured group -->
      <div :class="cardClass">
        <div class="space-y-3.5">
          <div class="flex items-center justify-between gap-2">
            <span :class="kickerClass">
              <i class="text-base bx bx-group text-[#ff5a7a]" aria-hidden="true"></i>
              <span>Featured Group</span>
            </span>
            <span :class="priceClass">£20 / week</span>
          </div>

          <div :class="frameClass">
            <div class="relative aspect-[2/1] w-full overflow-hidden bg-gradient-to-br from-[#ff7a2f] via-[#741de0] to-[#0d9488]">
              <div
                class="absolute inset-0 pointer-events-none opacity-60"
                style="background: radial-gradient(circle at 20% 20%, rgba(255, 255, 255, 0.35), transparent 45%), radial-gradient(circle at 85% 85%, rgba(20, 184, 166, 0.45), transparent 45%)"
              ></div>
              <div class="relative z-10 flex items-center justify-center h-full px-5 pb-4 pt-11">
                <div class="flex items-center justify-center rounded-2xl bg-[#12213a] px-6 py-3 shadow-xl ring-2 ring-white/90">
                  <img
                    src="/images/sponsors/run-logo.png"
                    alt="The Really Useful Network"
                    class="h-20 sm:h-24 w-auto max-w-[230px] object-contain"
                  >
                </div>
              </div>
              <span class="absolute left-3 top-3 z-20 inline-flex items-center gap-1 rounded-full bg-white px-3 py-1 text-[10px] font-extrabold uppercase tracking-wider text-[#741de0] shadow-md">
                <i class="text-xs bx bxs-star text-[#ff5a7a]" aria-hidden="true"></i>
                <span>FEATURED GROUP · PINNED TOP</span>
              </span>
              <span class="absolute right-3 top-3 z-20 rounded-full bg-black/45 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-white backdrop-blur-sm">
                Example
              </span>
            </div>

            <div class="p-4 space-y-3 sm:p-5 text-slate-900">
              <div class="space-y-1.5">
                <div class="flex flex-wrap items-center gap-1.5">
                  <span class="inline-flex items-center gap-1 rounded-full bg-[#f3e8ff] px-2.5 py-0.5 text-[11px] font-bold text-[#6d28d9]">
                    <i class="text-xs bx bx-map" aria-hidden="true"></i>
                    <span>Exeter &amp; Devon</span>
                  </span>
                  <span class="inline-flex items-center gap-1 rounded-full bg-[#fff1e6] px-2.5 py-0.5 text-[11px] font-bold text-[#c2410c]">
                    <i class="text-xs bx bx-coffee" aria-hidden="true"></i>
                    <span>Breakfast &amp; Coffee</span>
                  </span>
                </div>
                <p class="text-base font-extrabold tracking-tight text-slate-950">
                  The Really Useful Network (The RUN)
                </p>
                <p class="text-xs leading-relaxed text-slate-700">
                  Relaxed, supportive, and built around real relationships. The RUN is about
                  genuine connections, not awkward pitches.
                </p>
              </div>

              <div class="rounded-xl border border-[#ddd6fe] bg-[#f8f5ff] px-3.5 py-2 text-xs text-[#4c1d95]">
                <span class="font-extrabold">Who it's for:</span> People First, Always ·
                Open to local founders &amp; business owners
              </div>

              <div class="flex flex-wrap gap-1.5">
                <span
                  v-for="vibe in ['Big Room (40+)', 'Lively buzz', 'Relaxed open chat']"
                  :key="vibe"
                  class="rounded-full border border-[#99f6e4] bg-[#f0fdfa] px-2.5 py-0.5 text-[11px] font-bold text-[#0f766e]"
                >{{ vibe }}</span>
              </div>

              <div class="pt-1">
                <!-- /groups doesn't exist yet (Feature 29). -->
                <span :class="staticCtaClass">
                  <span>View group &amp; upcoming dates</span>
                  <i class="text-sm bx bx-right-arrow-alt" aria-hidden="true"></i>
                </span>
              </div>
            </div>
          </div>
        </div>

        <p :class="footClass" style="color: var(--ink-secondary)">
          Pinned right at the top of the Groups Directory with hero visual showcase, direct
          join/website links, and weekly newsletter spotlight.
        </p>
      </div>

      <!-- Card 3: Venue partner -->
      <div :class="cardClass">
        <div class="space-y-3.5">
          <div class="flex items-center justify-between gap-2">
            <span :class="kickerClass">
              <i class="text-base bx bx-building text-[#ff5a7a]" aria-hidden="true"></i>
              <span>Venue Partner</span>
            </span>
            <span :class="priceClass">£20 / week</span>
          </div>

          <div :class="frameClass">
            <div class="relative aspect-[2/1] w-full overflow-hidden">
              <img
                src="/images/sponsors/exeter-science-park.jpg"
                alt="Exeter Science Park modern conference venue"
                class="object-cover w-full h-full"
              >
              <div class="absolute inset-x-0 top-0 h-20 pointer-events-none bg-gradient-to-b from-black/55 via-black/20 to-transparent"></div>
              <div class="absolute inset-x-0 bottom-0 pointer-events-none h-14 bg-gradient-to-t from-black/50 to-transparent"></div>
              <span class="absolute left-3 top-3 inline-flex items-center gap-1 rounded-full ren-gradient-bg px-3 py-1 text-[10px] font-extrabold uppercase tracking-wider text-white shadow-md">
                <i class="text-xs bx bxs-star text-amber-300" aria-hidden="true"></i>
                <span>VENUE PARTNER</span>
              </span>
              <span class="absolute right-3 top-3 rounded-full bg-white/95 px-2.5 py-1 text-[10px] font-extrabold text-slate-900 shadow-sm">
                M5 J29 · Exeter EX5
              </span>
              <span class="absolute bottom-2.5 right-3 rounded-full bg-black/55 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-white backdrop-blur-sm">
                Example
              </span>
            </div>

            <div class="p-4 space-y-3 sm:p-5 text-slate-900">
              <div class="space-y-1.5">
                <p class="text-base font-extrabold tracking-tight text-slate-950">
                  Exeter Science Park
                </p>
                <p class="text-xs leading-relaxed text-slate-700">
                  Modern conference suites, bright meeting rooms, and networking spaces minutes
                  from Exeter &amp; the M5.
                </p>
              </div>

              <div class="grid grid-cols-2 gap-2">
                <span class="inline-flex items-center gap-1.5 rounded-xl border border-[#e9d5ff] bg-[#faf5ff] px-2.5 py-1.5 text-[11px] font-bold text-[#6d28d9]">
                  <i class="text-sm bx bx-group shrink-0 text-[#741de0]" aria-hidden="true"></i>
                  <span>12 to 120 guests</span>
                </span>
                <span class="inline-flex items-center gap-1.5 rounded-xl border border-[#bae6fd] bg-[#f0f9ff] px-2.5 py-1.5 text-[11px] font-bold text-[#0369a1]">
                  <i class="text-sm bx bx-car shrink-0 text-[#0284c7]" aria-hidden="true"></i>
                  <span>Free parking &amp; EV</span>
                </span>
                <span class="inline-flex items-center gap-1.5 rounded-xl border border-[#fed7aa] bg-[#fff7ed] px-2.5 py-1.5 text-[11px] font-bold text-[#c2410c]">
                  <i class="text-sm bx bx-coffee shrink-0 text-[#ea580c]" aria-hidden="true"></i>
                  <span>On-site café &amp; catering</span>
                </span>
                <span class="inline-flex items-center gap-1.5 rounded-xl border border-[#a7f3d0] bg-[#ecfdf5] px-2.5 py-1.5 text-[11px] font-bold text-[#047857]">
                  <i class="text-sm bx bx-tv shrink-0 text-[#059669]" aria-hidden="true"></i>
                  <span>Full AV included</span>
                </span>
              </div>

              <div class="pt-1">
                <a href="https://exetersciencepark.co.uk" target="_blank" rel="noopener noreferrer" :class="ctaClass">
                  <span>Enquire for event hire</span>
                  <i class="text-sm bx bx-right-arrow-alt" aria-hidden="true"></i>
                </a>
              </div>
            </div>
          </div>
        </div>

        <p :class="footClass" style="color: var(--ink-secondary)">
          Seen directly by local organisers choosing venues for breakfasts, workshops, awards &amp;
          expos.
        </p>
      </div>

      <!-- Card 4: Single-event boost -->
      <div :class="cardClass">
        <div class="space-y-3.5">
          <div class="flex items-center justify-between gap-2">
            <span :class="kickerClass">
              <i class="text-base bx bxs-zap text-[#ff5a7a]" aria-hidden="true"></i>
              <span>Single-Event Boost</span>
            </span>
            <span :class="priceClass">£10 / event</span>
          </div>

          <div :class="frameClass">
            <div class="relative aspect-[2/1] w-full overflow-hidden bg-[#1b2b3e]">
              <img
                src="/images/sponsors/run-event-banner.jpg"
                alt="The Really Useful Network Exeter at Exeter Racecourse"
                class="object-cover object-center w-full h-full"
              >
              <span class="absolute left-3 top-3 inline-flex items-center gap-1 rounded-full ren-gradient-bg px-3 py-1 text-[10px] font-extrabold uppercase tracking-wider text-white shadow-md">
                <i class="text-xs bx bxs-zap text-amber-300" aria-hidden="true"></i>
                <span>FEATURED EVENT</span>
              </span>
              <span class="absolute right-3 top-3 rounded-full bg-white/95 px-2.5 py-0.5 text-[10px] font-extrabold uppercase tracking-wider text-slate-900 shadow-sm">
                Example
              </span>
            </div>

            <div class="p-4 space-y-3 sm:p-5 text-slate-900">
              <div class="space-y-1.5">
                <div class="flex flex-wrap items-center gap-1.5">
                  <span class="inline-flex items-center gap-1 rounded-full bg-[#fff1f4] px-2.5 py-0.5 text-[11px] font-bold text-[#be123c]">
                    <i class="text-xs bx bx-calendar" aria-hidden="true"></i>
                    <span>Fri 11 Dec · 9:00 AM - 11:00 AM</span>
                  </span>
                  <span class="inline-flex items-center gap-1 rounded-full bg-[#f0fdfa] px-2.5 py-0.5 text-[11px] font-bold text-[#0f766e]">
                    <i class="text-xs bx bx-time" aria-hidden="true"></i>
                    <span>Top of Calendar</span>
                  </span>
                </div>
                <p class="text-base font-extrabold tracking-tight text-slate-950">
                  The Really Useful Network - Exeter
                </p>
                <p class="text-xs leading-relaxed text-slate-700">
                  A refreshing, low-pressure Exeter business networking morning focused on real
                  support, collaboration, and growth.
                </p>
              </div>

              <div class="flex flex-wrap gap-2 text-[11px] font-bold">
                <span class="inline-flex items-center gap-1 rounded-xl border border-[#e5d5ff] bg-[#faf5ff] px-2.5 py-1 text-[#5b21b6]">
                  <i class="text-sm bx bx-map text-[#741de0]" aria-hidden="true"></i>
                  <span>Exeter Racecourse, Kennford EX6</span>
                </span>
                <span class="inline-flex items-center gap-1 rounded-xl border border-[#fed7aa] bg-[#fff7ed] px-2.5 py-1 text-[#c2410c]">
                  <i class="text-sm bx bx-group text-[#ea580c]" aria-hidden="true"></i>
                  <span>The Really Useful Network</span>
                </span>
              </div>

              <div class="pt-1">
                <a
                  href="https://www.eventbrite.co.uk/e/the-really-useful-network-exeter-tickets-2000582158089"
                  target="_blank"
                  rel="noopener noreferrer"
                  :class="ctaClass"
                >
                  <span>Book your place</span>
                  <i class="text-sm bx bx-right-arrow-alt" aria-hidden="true"></i>
                </a>
              </div>
            </div>
          </div>
        </div>

        <p :class="footClass" style="color: var(--ink-secondary)">
          Pinned at the top of the homepage Featured Showcase strip + highlighted with photo
          inside Friday's round-up email.
        </p>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
// Shared Floko card styling, kept as strings so every card matches.
const cardClass = 'flex flex-col justify-between rounded-2xl border-2 border-[#d9c4ff] bg-white p-5 shadow-md transition-shadow hover:shadow-lg dark:border-[#4c2b8a] dark:bg-[#171226]'
const kickerClass = 'inline-flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-wide text-[#741de0] dark:text-[#d8b4fe]'
const priceClass = 'rounded-full ren-gradient-bg px-3 py-1 text-xs font-extrabold text-white shadow-sm'
const frameClass = 'overflow-hidden rounded-2xl border-2 border-[#e5d5ff] bg-white shadow-md'
const ctaClass = 'inline-flex items-center gap-1.5 rounded-full px-5 py-2.5 text-xs font-extrabold text-white ren-gradient-bg shadow-md transition-transform hover:scale-[1.03]'
// Same look for CTAs whose page doesn't exist yet, minus the hover affordance.
const staticCtaClass = 'inline-flex items-center gap-1.5 rounded-full px-5 py-2.5 text-xs font-extrabold text-white ren-gradient-bg shadow-md'
const footClass = 'mt-4 text-xs font-medium leading-relaxed'
</script>
