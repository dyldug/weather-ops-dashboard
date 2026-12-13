<script setup>
import { computed, onMounted, ref } from 'vue'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? ''
let searchController
let searchSequence = 0

const query = ref('Ashdod')
const weather = ref(null)
const errorMessage = ref('')
const isLoading = ref(false)
const savedLocations = ref([])
const locationsError = ref('')
const locationsLoading = ref(false)
const locationsBusy = ref(false)
const alreadySaved = computed(
  () =>
    weather.value &&
    savedLocations.value.some(
      (location) =>
        location.latitude === weather.value.location.latitude &&
        location.longitude === weather.value.location.longitude,
    ),
)

function weatherCondition(code) {
  const conditions = {
    0: 'Clear sky',
    1: 'Mainly clear',
    2: 'Partly cloudy',
    3: 'Overcast',
    45: 'Fog',
    48: 'Rime fog',
    51: 'Light drizzle',
    53: 'Moderate drizzle',
    55: 'Heavy drizzle',
    61: 'Slight rain',
    63: 'Moderate rain',
    65: 'Heavy rain',
    71: 'Slight snow',
    73: 'Moderate snow',
    75: 'Heavy snow',
    80: 'Rain showers',
    81: 'Moderate rain showers',
    82: 'Violent rain showers',
    95: 'Thunderstorm',
  }

  return conditions[code] ?? 'Unknown conditions'
}

async function searchWeather(savedLocation = null) {
  const city = query.value.trim()

  if (!city) {
    errorMessage.value = 'Enter a city before checking the weather.'
    return
  }

  searchController?.abort()
  const sequence = ++searchSequence
  const controller = new AbortController()
  searchController = controller
  const timeout = setTimeout(() => controller.abort(), 30000)
  errorMessage.value = ''
  isLoading.value = true

  try {
    const params = new URLSearchParams({ city })
    if (savedLocation?.id) params.set('location_id', savedLocation.id)
    const response = await fetch(`${API_BASE_URL}/api/weather?${params}`, {
      signal: controller.signal,
    })
    const data = await response.json().catch(() => {
      throw new Error(
        'The weather service returned an invalid response. Please retry.',
      )
    })

    if (!response.ok) {
      throw new Error(data.detail || 'Unable to load weather data.')
    }

    if (sequence === searchSequence) weather.value = data
  } catch (error) {
    if (sequence === searchSequence)
      errorMessage.value =
        error.name === 'AbortError'
          ? 'The weather request timed out. Please retry.'
          : error.message
  } finally {
    clearTimeout(timeout)
    if (sequence === searchSequence) isLoading.value = false
  }
}

async function locationsRequest(path = '', options = {}) {
  const response = await fetch(`${API_BASE_URL}/api/locations${path}`, options)
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new Error(
      typeof body?.detail === 'string'
        ? body.detail
        : 'Saved location request failed.',
    )
  }
  return response.status === 204 ? null : response.json()
}

async function loadSavedLocations() {
  locationsLoading.value = true
  locationsError.value = ''
  try {
    savedLocations.value = await locationsRequest()
  } catch (error) {
    locationsError.value = error.message
  } finally {
    locationsLoading.value = false
  }
}

async function saveLocation() {
  if (!weather.value || locationsBusy.value) return
  locationsBusy.value = true
  locationsError.value = ''
  try {
    const { name, country, latitude, longitude } = weather.value.location
    const saved = await locationsRequest('', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, country, latitude, longitude }),
    })
    savedLocations.value.push(saved)
  } catch (error) {
    locationsError.value = error.message
  } finally {
    locationsBusy.value = false
  }
}

async function removeLocation(id) {
  locationsBusy.value = true
  locationsError.value = ''
  try {
    await locationsRequest(`/${id}`, { method: 'DELETE' })
    savedLocations.value = savedLocations.value.filter(
      (location) => location.id !== id,
    )
  } catch (error) {
    locationsError.value = error.message
  } finally {
    locationsBusy.value = false
  }
}

function selectLocation(location) {
  query.value = location.name
  searchWeather(location)
}

onMounted(() => {
  searchWeather()
  loadSavedLocations()
})
</script>

<template>
  <main class="dashboard">
    <header class="page-header">
      <p class="eyebrow">Weather Ops Dashboard</p>
      <h1>Local weather overview</h1>
      <p class="subtitle">
        Vue frontend connected to a FastAPI weather service.
      </p>
    </header>

    <form class="city-search" @submit.prevent="searchWeather()">
      <label for="city">Search for a city</label>

      <div class="search-row">
        <input
          id="city"
          v-model="query"
          type="text"
          placeholder="For example: Ashdod"
          :disabled="isLoading"
        />
        <button type="submit" :disabled="isLoading">
          {{ isLoading ? 'Loading…' : 'Check weather' }}
        </button>
      </div>

      <p v-if="errorMessage" class="form-error" role="alert">
        {{ errorMessage }}
      </p>

      <p v-if="isLoading" class="loading-message" role="status">
        Loading weather for {{ query }}…
      </p>
    </form>

    <p v-if="weather?.status?.stale" role="status">
      Provider unavailable. Showing a recent cached forecast.
    </p>
    <section v-if="weather" class="weather-card" aria-live="polite">
      <p class="city">
        {{ weather.location.name }}
        <span v-if="weather.location.country">
          , {{ weather.location.country }}
        </span>
      </p>

      <p class="temperature">
        {{ Math.round(weather.current.temperature_c) }}°C
      </p>

      <p class="condition">
        {{ weatherCondition(weather.current.weather_code) }}
      </p>

      <button
        class="save-location"
        type="button"
        @click="saveLocation"
        :disabled="
          isLoading || locationsLoading || locationsBusy || alreadySaved
        "
      >
        {{ alreadySaved ? 'Location saved' : 'Save location' }}
      </button>

      <dl class="weather-details">
        <div>
          <dt>Humidity</dt>
          <dd>{{ weather.current.humidity_percent }}%</dd>
        </div>
        <div>
          <dt>Wind</dt>
          <dd>{{ weather.current.wind_speed_kmh }} km/h</dd>
        </div>
        <div>
          <dt>High / Low</dt>
          <dd>
            {{ Math.round(weather.today.temperature_high_c) }}° /
            {{ Math.round(weather.today.temperature_low_c) }}°
          </dd>
        </div>
        <div>
          <dt>Local time</dt>
          <dd>{{ weather.current.local_time.replace('T', ' ') }}</dd>
        </div>
      </dl>
    </section>

    <p v-else-if="!isLoading && !errorMessage" class="empty-state">
      Search for a city to load current weather.
    </p>
    <section class="saved-locations" aria-labelledby="saved-heading">
      <h2 id="saved-heading">Saved locations</h2>
      <p>Shared favorites, stored in PostgreSQL.</p>
      <p v-if="locationsError" class="form-error" role="alert">
        {{ locationsError }}
      </p>
      <button
        v-if="locationsError"
        type="button"
        @click="loadSavedLocations"
        :disabled="locationsLoading || locationsBusy"
      >
        Reload locations
      </button>
      <p v-if="locationsLoading" role="status">Loading saved locations…</p>
      <p v-else-if="!locationsError && !savedLocations.length">
        No saved locations yet.
      </p>
      <ul v-if="savedLocations.length" class="locations-list">
        <li v-for="location in savedLocations" :key="location.id">
          <button
            type="button"
            @click="selectLocation(location)"
            :disabled="isLoading"
          >
            {{ location.name
            }}{{ location.country ? `, ${location.country}` : '' }}
          </button>
          <button
            type="button"
            class="remove-location"
            @click="removeLocation(location.id)"
            :aria-label="`Remove ${location.name}`"
            :disabled="locationsBusy || locationsLoading"
          >
            Remove
          </button>
        </li>
      </ul>
    </section>
  </main>
</template>
