<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
import WeatherGlyph from './components/WeatherGlyph.vue'
import GuideIcon from './components/GuideIcon.vue'
import { advice, condition, hourlyCondition, round } from './weather'
import { automaticTheme } from './theme'

const API = import.meta.env.VITE_API_BASE_URL ?? ''
const designs = [
  {
    id: 'studio',
    name: '01 / The studio',
    note: 'Soft lavender, open space, a little play.',
  },
  {
    id: 'observatory',
    name: '03 / Observatory',
    note: 'A quieter instrument panel after dark.',
  },
]
const themeOptions = [
  { id: 'auto', name: 'Auto' },
  { id: 'light', name: 'Light' },
  { id: 'dark', name: 'Dark' },
]
function initialTheme() {
  const params = new URLSearchParams(location.search)
  const linked =
    params.get('theme') ||
    { studio: 'light', observatory: 'dark' }[params.get('draft')]
  let stored
  try {
    stored = localStorage.getItem('weather-ops-theme')
  } catch {
    /* Storage may be disabled. */
  }
  const preference = linked || stored
  return themeOptions.some((item) => item.id === preference)
    ? preference
    : 'auto'
}
const theme = ref(initialTheme())
const colorPreference = window.matchMedia('(prefers-color-scheme: dark)')
const systemDark = ref(colorPreference.matches)
function updateSystemTheme(event) {
  systemDark.value = event.matches
}

const query = ref('Ashdod')
const weather = ref(null)
const loading = ref(false)
const error = ref('')
const favoritesError = ref('')
const favorites = ref([])
const busy = ref(false)
const view = ref('hours')
const selectedDay = ref('')
const now = ref(new Date())
const pins = ref(null)
const slideDirection = ref(1)
let timer
let controller
let sequence = 0

const resolvedTheme = computed(() =>
  theme.value === 'auto'
    ? automaticTheme(now.value, weather.value, systemDark.value)
    : theme.value,
)
const draft = computed(() =>
  resolvedTheme.value === 'dark' ? 'observatory' : 'studio',
)
const themeDescription = computed(() =>
  theme.value === 'auto'
    ? `Auto · ${weather.value?.location.name || 'system preference'} · dark 30 minutes before sunset`
    : `${theme.value === 'dark' ? 'Observatory' : 'Studio'} · manual mode`,
)

const clock = computed(() =>
  new Intl.DateTimeFormat('en-GB', {
    timeZone: weather.value?.location.timezone || 'UTC',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  }).format(now.value),
)
const localDate = computed(() =>
  new Intl.DateTimeFormat('en-GB', {
    timeZone: weather.value?.location.timezone || 'UTC',
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  }).format(now.value),
)
const activeDay = computed(
  () =>
    weather.value?.days?.find((d) => d.date === selectedDay.value) ||
    weather.value?.days?.[0],
)
const hours = computed(() => {
  const all = weather.value?.hourly || []
  return selectedDay.value
    ? all.filter((h) => h.time.startsWith(selectedDay.value))
    : all.filter((h) => h.time >= weather.value.current.local_time).slice(0, 24)
})
const tips = computed(() =>
  advice(
    weather.value?.current.feels_like_c ?? weather.value?.current.temperature_c,
    activeDay.value?.rain_probability,
    activeDay.value?.uv_max,
  ),
)
const saved = computed(
  () =>
    weather.value &&
    favorites.value.some(
      (p) =>
        p.latitude === weather.value.location.latitude &&
        p.longitude === weather.value.location.longitude,
    ),
)
const high = computed(
  () => activeDay.value?.high_c ?? weather.value?.today.temperature_high_c,
)
const low = computed(
  () => activeDay.value?.low_c ?? weather.value?.today.temperature_low_c,
)

function chooseTheme(id) {
  theme.value = id
  try {
    localStorage.setItem('weather-ops-theme', id)
  } catch {
    /* Keep the control usable without storage. */
  }
  const url = new URL(location.href)
  url.searchParams.delete('draft')
  url.searchParams.delete('theme')
  history.replaceState(null, '', url)
}
async function jsonRequest(path, options = {}) {
  const response = await fetch(`${API}${path}`, options)
  const data =
    response.status === 204 ? null : await response.json().catch(() => null)
  if (!response.ok)
    throw new Error(
      typeof data?.detail === 'string'
        ? data.detail
        : 'The service could not complete that request. Please retry.',
    )
  if (data === null && response.status !== 204)
    throw new Error(
      'The service returned an unreadable response. Please retry.',
    )
  return data
}
async function search(pin = null) {
  const city = (pin?.name || query.value).trim()
  if (!city) {
    error.value = 'Give us a city to look up.'
    return
  }
  controller?.abort()
  controller = new AbortController()
  const signal = controller.signal
  const id = ++sequence
  const deadline = setTimeout(
    () => controller?.signal === signal && controller.abort(),
    30000,
  )
  loading.value = true
  error.value = ''
  try {
    const params = new URLSearchParams({ city })
    if (pin?.id) params.set('location_id', pin.id)
    const result = await jsonRequest(`/api/weather?${params}`, { signal })
    if (id !== sequence) return
    weather.value = result
    query.value = result.location.name
    selectedDay.value = ''
    await nextTick()
    const activePin = pins.value?.querySelector('.pin.active')
    activePin?.scrollIntoView({
      behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches
        ? 'auto'
        : 'smooth',
      block: 'nearest',
      inline: 'center',
    })
  } catch (e) {
    if (id === sequence)
      error.value =
        e.name === 'AbortError'
          ? 'That took too long. Your last forecast is still here. Try again?'
          : e.message
  } finally {
    clearTimeout(deadline)
    if (id === sequence) loading.value = false
  }
}
async function loadFavorites() {
  try {
    favorites.value = await jsonRequest('/api/locations')
    favoritesError.value = ''
  } catch (e) {
    favoritesError.value = e.message
  }
}
async function save() {
  if (!weather.value || busy.value || saved.value) return
  busy.value = true
  favoritesError.value = ''
  try {
    const { name, country, latitude, longitude } = weather.value.location
    await jsonRequest('/api/locations', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, country, latitude, longitude }),
    })
    await loadFavorites()
    await nextTick()
    pins.value?.scrollTo({ left: pins.value.scrollWidth, behavior: 'smooth' })
  } catch (e) {
    favoritesError.value = e.message
    if (e.message.includes('already saved')) await loadFavorites()
  } finally {
    busy.value = false
  }
}
async function remove(pin) {
  if (busy.value) return
  busy.value = true
  favoritesError.value = ''
  try {
    await jsonRequest(`/api/locations/${pin.id}`, { method: 'DELETE' })
    favorites.value = favorites.value.filter((p) => p.id !== pin.id)
  } catch (e) {
    favoritesError.value = e.message
  } finally {
    busy.value = false
  }
}
function selectDay(day) {
  selectedDay.value = day.date
  view.value = 'hours'
}
function shiftPins(direction) {
  if (loading.value || favorites.value.length < 2) return
  slideDirection.value = direction
  const index = favorites.value.findIndex(
    (pin) =>
      pin.latitude === weather.value?.location.latitude &&
      pin.longitude === weather.value?.location.longitude,
  )
  const next =
    index < 0
      ? direction > 0
        ? 0
        : favorites.value.length - 1
      : (index + direction + favorites.value.length) % favorites.value.length
  search(favorites.value[next])
}
function dayLabel(date) {
  return new Intl.DateTimeFormat('en-GB', {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
    timeZone: 'UTC',
  }).format(new Date(`${date}T12:00:00Z`))
}
function solar(time) {
  return time?.slice(11, 16) || 'Unavailable'
}
function sunMarker(hour) {
  const d = weather.value?.days?.find((item) => hour.time.startsWith(item.date))
  if (d?.sunrise?.slice(0, 13) === hour.time.slice(0, 13))
    return `Sunrise ${solar(d.sunrise)}`
  if (d?.sunset?.slice(0, 13) === hour.time.slice(0, 13))
    return `Sunset ${solar(d.sunset)}`
  return ''
}
onMounted(() => {
  colorPreference.addEventListener('change', updateSystemTheme)
  search()
  loadFavorites()
  timer = setInterval(() => {
    now.value = new Date()
  }, 1000)
})
onUnmounted(() => {
  colorPreference.removeEventListener('change', updateSystemTheme)
  clearInterval(timer)
  controller?.abort()
})
</script>

<template>
  <div class="app-shell" :data-draft="draft">
    <a class="skip-link" href="#weather">Skip to weather</a>
    <div class="draft-switch" role="group" aria-label="Color theme">
      <span class="mono">ONE STUDIO, TWO MOODS</span>
      <button
        v-for="option in themeOptions"
        :key="option.id"
        :aria-pressed="theme === option.id"
        @click="chooseTheme(option.id)"
      >
        {{ option.name }}
      </button>
      <small class="theme-description">{{ themeDescription }}</small>
    </div>
    <div class="wrap">
      <header class="site-header">
        <a class="wordmark" href="#"
          >weather<span>/</span>ops<span class="cursor">_</span></a
        >
        <nav class="contact-links" aria-label="Project and contact links">
          <a
            href="https://github.com/dyldug/weather-ops-dashboard"
            target="_blank"
            rel="noreferrer"
            >GitHub ↗</a
          >
          <a href="mailto:Dylan.dugadko@gmail.com">Email ↗</a>
          <a
            href="https://www.linkedin.com/in/dylan-dugadko"
            target="_blank"
            rel="noreferrer"
            >LinkedIn ↗</a
          >
        </nav>
        <span class="edition mono"
          >FORECAST / FIELD GUIDE <span aria-hidden="true">✳</span></span
        >
      </header>
      <main id="weather">
        <section class="intro">
          <div>
            <p class="eyebrow mono">LOOK UP. HEAD OUT.</p>
            <h1>
              Whatever the sky<br />has <em>in mind.</em
              ><span class="title-star" aria-hidden="true">✳</span>
            </h1>
            <p class="intro-note">
              A forecast, a little foresight, and fewer “should’ve brought a
              jacket” moments.
            </p>
          </div>
          <form class="search-box" @submit.prevent="search()">
            <label class="mono" for="city">WHERE ARE WE HEADING?</label>
            <div class="search-input">
              <span aria-hidden="true">⌕</span
              ><input
                id="city"
                v-model="query"
                placeholder="Explore a city"
                autocomplete="off"
                maxlength="100"
              /><button class="search-submit" type="submit" :disabled="loading">
                {{ loading ? 'Looking…' : 'Let’s look ↗' }}
              </button>
            </div>
            <p class="tiny">City names work best. Forecasts by Open-Meteo.</p>
          </form>
        </section>
        <p v-if="error" class="notice error" role="alert">
          {{ error }}
          <button @click="search()" :disabled="loading">Retry</button>
        </p>
        <p v-if="loading" class="notice" role="status">
          Looking at the skies{{
            weather
              ? '. Your previous forecast stays visible while we check.'
              : '…'
          }}
        </p>
        <p v-if="weather?.status?.stale" class="notice" role="status">
          A recent forecast, while the provider catches its breath. Data may be
          up to 15 minutes old.
        </p>
        <section class="pins-section" aria-labelledby="pins-heading">
          <div class="section-top">
            <h2 id="pins-heading" class="mono">
              YOUR LITTLE CORNERS OF THE WORLD
            </h2>
            <div>
              <button
                class="round-button"
                aria-label="Previous favorite city"
                :disabled="loading || favorites.length < 2"
                @click="shiftPins(-1)"
              >
                ←</button
              ><button
                class="round-button"
                aria-label="Next favorite city"
                :disabled="loading || favorites.length < 2"
                @click="shiftPins(1)"
              >
                →
              </button>
            </div>
          </div>
          <p v-if="favoritesError" class="notice error" role="alert">
            {{ favoritesError }}
            <button @click="loadFavorites">Reload pins</button>
          </p>
          <div ref="pins" class="pins-track">
            <article
              v-for="pin in favorites"
              :key="pin.id"
              class="pin"
              :class="{
                active:
                  weather?.location.latitude === pin.latitude &&
                  weather?.location.longitude === pin.longitude,
              }"
            >
              <button
                class="pin-select"
                @click="search(pin)"
                :disabled="loading"
              >
                <span aria-hidden="true">⌖</span
                ><span
                  ><strong>{{ pin.name }}</strong
                  ><small>{{ pin.country || 'Saved location' }}</small></span
                ><span aria-hidden="true">↗</span>
              </button>
              <button
                class="pin-remove"
                :aria-label="`Unpin ${pin.name}`"
                :disabled="busy"
                @click="remove(pin)"
              >
                ×
              </button>
            </article>
            <p v-if="!favorites.length" class="pin-empty">
              A favorite place belongs here. Search, then pin it.
            </p>
          </div>
          <p class="tiny">
            Swipe to explore your pins. Shared favorites for this demo.
          </p>
        </section>
        <template v-if="weather">
          <section class="weather-layout" :aria-busy="loading">
            <div class="city-stage">
              <Transition
                :name="slideDirection > 0 ? 'city-next' : 'city-previous'"
                mode="out-in"
              >
                <article
                  class="current-card"
                  :key="`${weather.location.latitude},${weather.location.longitude}`"
                >
                  <div class="card-bar">
                    <span class="mono">THE SKY, RIGHT NOW</span
                    ><button
                      class="pin-action"
                      :disabled="busy || saved || loading"
                      @click="save"
                    >
                      {{ saved ? '✓ Pinned' : '+ Pin this city' }}
                    </button>
                  </div>
                  <div class="place-row">
                    <div>
                      <h2>{{ weather.location.name }}<span>.</span></h2>
                      <p>
                        {{ weather.location.country }}
                        <span class="tiny"
                          >/ {{ weather.location.timezone }}</span
                        >
                      </p>
                    </div>
                    <div class="local-clock">
                      <time>{{ clock }}</time><span>{{ localDate }}</span
                      ><small>City-local clock</small>
                    </div>
                  </div>
                  <div class="temperature-row">
                    <div>
                      <span class="temperature"
                        >{{ round(weather.current.temperature_c)
                        }}<sup>°</sup></span
                      >
                      <p class="condition">
                        {{ condition(weather.current.weather_code) }}
                      </p>
                      <p class="tiny">
                        Feels like {{ round(weather.current.feels_like_c) }}°C ·
                        forecast observed
                        {{ solar(weather.current.local_time) }}
                      </p>
                    </div>
                    <WeatherGlyph
                      :code="weather.current.weather_code"
                      :night="weather.current.is_day === 0"
                    />
                  </div>
                  <dl class="current-details">
                    <div>
                      <dt>HIGH / LOW</dt>
                      <dd>
                        {{ round(weather.today.temperature_high_c) }}° /
                        {{ round(weather.today.temperature_low_c) }}°
                      </dd>
                    </div>
                    <div>
                      <dt>WIND</dt>
                      <dd>
                        {{ round(weather.current.wind_speed_kmh) }}
                        <small>km/h</small>
                      </dd>
                    </div>
                    <div>
                      <dt>HUMIDITY</dt>
                      <dd>
                        {{ round(weather.current.humidity_percent)
                        }}<small>%</small>
                      </dd>
                    </div>
                    <div>
                      <dt>CLOUD COVER</dt>
                      <dd>
                        {{ round(weather.current.cloud_cover_percent)
                        }}<small>%</small>
                      </dd>
                    </div>
                  </dl>
                </article>
              </Transition>
            </div>
            <aside class="field-guide">
              <p class="mono">
                A NOTE BEFORE YOU GO <span aria-hidden="true">↗</span>
              </p>
              <h2>Dress for the<br /><em>plot twist.</em></h2>
              <div class="tip">
                <GuideIcon name="clothes" />
                <p>{{ tips.clothes }}</p>
              </div>
              <div class="tip">
                <GuideIcon name="umbrella" />
                <p>{{ tips.umbrella }}</p>
              </div>
              <div class="tip">
                <GuideIcon name="sun" />
                <p>{{ tips.sun }}</p>
              </div>
              <p class="tiny">
                Simple suggestions using current feels-like temperature and
                {{ selectedDay ? 'the selected day’s' : 'today’s' }} rain / UV
                forecast. Use your own judgment.
              </p>
            </aside>
          </section>
          <section class="forecast-section">
            <div class="section-top forecast-title">
              <div>
                <p class="mono">A LITTLE FURTHER AHEAD</p>
                <h2>Make room for <em>the weather.</em></h2>
              </div>
              <div class="view-tabs" aria-label="Forecast view">
                <button
                  :aria-pressed="view === 'hours'"
                  @click="view = 'hours'"
                >
                  Hourly / 24h</button
                ><button :aria-pressed="view === 'week'" @click="view = 'week'">
                  Next 7 days
                </button>
              </div>
            </div>
            <template v-if="view === 'week'"
              ><div class="week-grid">
                <button
                  v-for="day in weather.days"
                  :key="day.date"
                  class="day-card"
                  @click="selectDay(day)"
                >
                  <span class="mono">{{
                    dayLabel(day.date)
                  }}</span><WeatherGlyph :code="day.weather_code ?? 0" /><strong
                    >{{ round(day.high_c) }}°
                    <span>{{ round(day.low_c) }}°</span></strong
                  ><small>{{ condition(day.weather_code) }}</small
                  ><span class="day-extra"
                    >☂ {{ day.rain_probability ?? '—' }}% · UV
                    {{ day.uv_max ?? '—' }}</span
                  >
                </button>
              </div>
              <p class="tiny">
                Select a day for its hourly forecast and sun times.
              </p></template
            >
            <template v-else
              ><div class="hour-header">
                <span class="mono"
                  >{{ selectedDay ? dayLabel(selectedDay) : 'NEXT 24 HOURS' }} /
                  CITY-LOCAL TIME</span
                ><button
                  v-if="selectedDay"
                  class="text-button"
                  @click="selectedDay = ''"
                >
                  Back to next 24 hours ↗
                </button>
              </div>
              <div class="hours-track">
                <article
                  v-for="hour in hours"
                  :key="hour.time"
                  class="hour-card"
                >
                  <time>{{ hour.time.slice(11, 16) }}</time><WeatherGlyph
                    :code="hour.weather_code ?? 0"
                    :night="hour.is_day === 0"
                  /><strong>{{ round(hour.temperature_c) }}°</strong
                  ><span>{{
                    hourlyCondition(hour.weather_code, hour.is_day)
                  }}</span
                  ><small v-if="sunMarker(hour)" class="sun-event">{{
                    sunMarker(hour)
                  }}</small
                  ><small>☂ {{ hour.rain_probability ?? '—' }}%</small
                  ><small>Cloud {{ hour.cloud_cover_percent ?? '—' }}%</small
                  ><small>UV {{ hour.uv_index ?? '—' }}</small>
                </article>
              </div>
              <p v-if="!hours.length" class="notice">
                Hourly data is unavailable for this forecast.
              </p></template
            >
            <div class="sun-strip">
              <span class="mono"
                >{{ selectedDay ? dayLabel(selectedDay) : 'TODAY' }} / THE LIGHT
                REPORT</span
              ><span
                >↗ Sunrise
                <strong>{{ solar(activeDay?.sunrise) }}</strong></span
              ><span
                >↘ Sunset <strong>{{ solar(activeDay?.sunset) }}</strong></span
              ><span
                >Peak UV <strong>{{ activeDay?.uv_max ?? '—' }}</strong></span
              ><span
                >High / low
                <strong>{{ round(high) }}° / {{ round(low) }}°</strong></span
              >
            </div>
          </section>
        </template>
        <div v-else-if="!loading" class="empty-state">
          <span aria-hidden="true">✳</span>
          <h2>A whole world of weather.</h2>
          <p>Pick a city to get started.</p>
        </div>
      </main>
      <footer>
        <a class="wordmark" href="#">weather<span>/</span>ops_</a>
        <p>
          Built with curiosity. Forecasts by
          <a href="https://open-meteo.com/" target="_blank" rel="noreferrer"
            >Open-Meteo ↗</a
          >
        </p>
        <span class="mono">{{
          designs.find((d) => d.id === draft)?.note
        }}</span>
      </footer>
    </div>
  </div>
</template>
