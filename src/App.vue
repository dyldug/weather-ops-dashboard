<script setup>
import { ref } from 'vue'

const query = ref('')
const activeCity = ref('Tel Aviv')
const errorMessage = ref('')

function searchWeather() {
  const city = query.value.trim()

  if (!city) {
    errorMessage.value = 'Enter a city before checking the weather.'
    return
  }

  errorMessage.value = ''
  activeCity.value = city
}
</script>

<template>
  <main class="dashboard">
    <header class="page-header">
      <p class="eyebrow">Weather Ops Dashboard</p>
      <h1>Local weather overview</h1>
      <p class="subtitle">
        A Vue dashboard that will grow into a containerized, monitored platform.
      </p>
    </header>

    <form class="city-search" @submit.prevent="searchWeather">
      <label for="city">Search for a city</label>

      <div class="search-row">
        <input
          id="city"
          v-model="query"
          type="text"
          placeholder="For example: Tel Aviv"
        />
        <button type="submit">Check weather</button>
      </div>
      <p v-if="errorMessage" class="form-error" role="alert">
        {{ errorMessage }}
      </p>
    </form>

    <section class="weather-card" aria-label="Current weather for Tel Aviv">
      <p class="city">{{ activeCity }}</p>
      <p class="temperature">22°C</p>
      <p class="condition">Clear sky</p>

      <dl class="weather-details">
        <div>
          <dt>Wind</dt>
          <dd>14 km/h</dd>
        </div>
        <div>
          <dt>Humidity</dt>
          <dd>62%</dd>
        </div>
        <div>
          <dt>Updated</dt>
          <dd>Mock data</dd>
        </div>
      </dl>
    </section>
  </main>
</template>