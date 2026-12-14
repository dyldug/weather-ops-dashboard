export function condition(code) {
  if (code == null) return 'Forecast unavailable'
  if (code === 0) return 'Clear skies'
  if (code <= 2) return 'A little cloud, a little possibility'
  if (code === 3) return 'Cloudy skies'
  if (code === 45 || code === 48) return 'Fog rolling through'
  if (code >= 95) return 'Thunderstorms'
  if ((code >= 71 && code <= 77) || code === 85 || code === 86)
    return 'Snow in the air'
  if (code >= 51 && code <= 67) return 'Rain on the way'
  if (code >= 80 && code <= 82) return 'Passing showers'
  return 'Weather is doing its thing'
}
export function advice(temperature, rain, uv) {
  const clothes =
    temperature == null
      ? 'Check conditions before heading out.'
      : temperature < 5
        ? 'Warm coat, layers, and something for your hands.'
        : temperature < 15
          ? 'A jacket and a warm layer will earn their keep.'
          : temperature < 23
            ? 'Light layers. Keep a jacket within reach.'
            : 'Light, breathable clothes. Bring water.'
  return {
    clothes,
    umbrella:
      rain == null
        ? 'Rain probability unavailable. Check before heading out.'
        : rain >= 40
          ? 'An umbrella is a good plus-one today.'
          : 'Umbrella can probably sit this one out.',
    sun:
      uv == null
        ? 'UV forecast unavailable.'
        : uv >= 3
          ? 'Shade, sunscreen, and a hat for time outdoors.'
          : 'Low UV forecast. Enjoy the gentle light.',
  }
}
export const round = (value) => (value == null ? '—' : Math.round(value))

export function hourlyCondition(code, isDay) {
  if (code == null) return 'Unavailable'
  if (code === 0) return isDay === 0 ? 'Clear skies' : 'Sunny'
  if (code === 1) return isDay === 0 ? 'Mostly clear' : 'Mostly sunny'
  if (code === 2) return 'Partly cloudy'
  if (code === 3) return 'Cloudy'
  if (code === 45 || code === 48) return 'Foggy'
  if (code >= 51 && code <= 55) return 'Drizzle'
  if (code === 56 || code === 57) return 'Freezing drizzle'
  if (code >= 61 && code <= 65) return 'Rain'
  if (code === 66 || code === 67) return 'Freezing rain'
  if ((code >= 71 && code <= 77) || code === 85 || code === 86) return 'Snow'
  if (code >= 80 && code <= 82) return 'Rain showers'
  if (code >= 95 && code <= 99) return 'Thunderstorms'
  return 'Unavailable'
}
