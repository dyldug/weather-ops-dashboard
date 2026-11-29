<script setup>
import { onMounted, ref } from 'vue'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL

const query = ref('Ashdod')
const weather = ref(null)
const errorMessage = ref('')
const isLoading = ref(false)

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

async function searchWeather() {
  const city = query.value.trim()

  if (!city) {
    errorMessage.value = 'Enter a city before checking the weather.'
    return
  }

  errorMessage.value = ''
  isLoading.value = true

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/weather?city=${encodeURIComponent(city)}`,
    )
    const data = await response.json()

    if (!response.ok) {
      throw new Error(data.detail || 'Unable to load weather data.')
    }

    weather.value = data
  } catch (error) {
    errorMessage.value = error.message
  } finally {
    isLoading.value = false
  }
}

onMounted(() => {
  searchWeather()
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

    <form class="city-search" @submit.prevent="searchWeather">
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
  </main>
</template>