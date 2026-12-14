import assert from 'node:assert/strict'
import test from 'node:test'
import { automaticTheme } from '../src/theme.js'

const forecast = {
  location: { timezone: 'Asia/Jerusalem' },
  days: [
    {
      date: '2026-12-14',
      sunrise: '2026-12-14T06:32',
      sunset: '2026-12-14T16:38',
    },
  ],
}
test('switches exactly thirty minutes before city sunset', () => {
  assert.equal(
    automaticTheme(new Date('2026-12-14T14:07:59Z'), forecast),
    'light',
  )
  assert.equal(
    automaticTheme(new Date('2026-12-14T14:08:00Z'), forecast),
    'dark',
  )
})
test('returns to light at city sunrise, independent of computer timezone', () => {
  assert.equal(
    automaticTheme(new Date('2026-12-14T04:31:59Z'), forecast),
    'dark',
  )
  assert.equal(
    automaticTheme(new Date('2026-12-14T04:32:00Z'), forecast),
    'light',
  )
})
test('falls back to system preference when the city date has no solar data', () => {
  assert.equal(
    automaticTheme(new Date('2026-12-15T12:00:00Z'), forecast, true),
    'dark',
  )
  assert.equal(automaticTheme(new Date(), null, false), 'light')
})
test('invalid timezone or polar/missing solar data does not break rendering', () => {
  assert.equal(
    automaticTheme(new Date(), { location: { timezone: 'invalid' } }, true),
    'dark',
  )
  assert.equal(
    automaticTheme(
      new Date('2026-12-14T12:00:00Z'),
      {
        ...forecast,
        days: [{ date: '2026-12-14', sunrise: null, sunset: null }],
      },
      true,
    ),
    'dark',
  )
})
