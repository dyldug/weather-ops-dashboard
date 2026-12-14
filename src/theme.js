// Provider sunrise/sunset strings are local to the forecast city, without offsets.
// Convert the computer's current instant to that same timezone before comparing.
export function automaticTheme(now, weather, systemDark = false) {
  const fallback = systemDark ? 'dark' : 'light'
  const timezone = weather?.location?.timezone
  if (!timezone) return fallback
  let parts
  try {
    parts = Object.fromEntries(
      new Intl.DateTimeFormat('en-CA', {
        timeZone: timezone,
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        hourCycle: 'h23',
      })
        .formatToParts(now)
        .map(({ type, value }) => [type, value]),
    )
  } catch {
    return fallback
  }
  const date = `${parts.year}-${parts.month}-${parts.day}`
  const today = weather?.days?.find((day) => day.date === date)
  const minutes = (time) => {
    if (
      typeof time !== 'string' ||
      !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(time)
    )
      return NaN
    return Number(time.slice(11, 13)) * 60 + Number(time.slice(14, 16))
  }
  const sunrise = minutes(today?.sunrise)
  const sunset = minutes(today?.sunset)
  if (!Number.isFinite(sunrise) || !Number.isFinite(sunset)) return fallback
  const current = Number(parts.hour) * 60 + Number(parts.minute)
  return current < sunrise || current >= sunset - 30 ? 'dark' : 'light'
}
