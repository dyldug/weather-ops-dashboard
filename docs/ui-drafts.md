# Weather UI comparison drafts

Three working visual directions share the same application logic. The Portfolio repository is unchanged.

- `?draft=studio`: cream and lavender, editorial space, playful asterisk. Closest to the portfolio palette.
- `?draft=fieldnotes`: sage and paper, serif headlines, offset field cards, reversed desktop card hierarchy.
- `?draft=observatory`: dark ink and lavender, an instrument-panel hierarchy and compact detail grid.

Use the top buttons to compare without losing the current city. No draft has been selected as final.

City-local ticking time is separate from forecast observation time. The initial view shows the next 24 hourly forecast entries; select a day in the seven-day view for its hourly detail. Sunrise/sunset are shown in local time and marked in their containing hourly slot. UV and cloud cover are model forecasts. Clothing and umbrella suggestions are simple rules, not personalized advice. Missing fields show a dash. Shared favorite cards scroll by touch, keyboard focus and explicit arrow controls; selecting one loads its stored coordinates. Weather glyphs respect reduced-motion settings.

Review phone readability, hierarchy, forecast density, and which details to combine. No paid API or external icon service is required.

## Review update

Field Notes is retired from the selector after user review. Studio and Observatory remain as light/dark moods. Favorite arrows now select the next/previous saved city with wraparound, load its forecast and animate the weather card. One or zero favorites disables the arrows. Favorite cards are compact; celestial/cloud layers are offset; guidance symbols use consistently centered SVGs. Reduced-motion users receive no slide animation.
