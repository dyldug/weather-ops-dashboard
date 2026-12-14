# Weather UI comparison drafts

Studio and Observatory share the same application logic. Three visual directions were originally explored. The Portfolio repository is unchanged.

- `?draft=studio`: cream and lavender, editorial space, playful asterisk. Closest to the portfolio palette.
- Archived Field Notes: sage and paper; retired after review.
- `?draft=observatory`: dark ink and lavender, an instrument-panel hierarchy and compact detail grid.

Studio and Observatory are the selected light/dark themes. The header’s sun/moon theme icon cycles Light → Dark → Automatic and switches without losing the current city and remembers manual preferences. Hover or keyboard focus shows the current setting below the icon. The previous theme bar is removed. Auto compares the computer’s current time with the displayed city’s sunrise/sunset: dark thirty minutes before sunset, light at sunrise. Missing solar data falls back to system preference. Legacy Studio/Observatory draft links remain usable; Field Notes is retired.

City-local ticking time is separate from forecast observation time. The initial view shows the next 24 hourly forecast entries; select a day in the seven-day view for its hourly detail. Sunrise/sunset are shown in local time and marked in their containing hourly slot. UV and cloud cover are model forecasts. Clothing and umbrella suggestions are simple rules, not personalized advice. Missing fields show a dash. Shared favorite cards scroll by touch, keyboard focus and explicit arrow controls; selecting one loads its stored coordinates. Weather glyphs respect reduced-motion settings.

Review phone readability, hierarchy, forecast density, and which details to combine. No paid API or external icon service is required.

## Review update

Field Notes is retired from the selector after user review. Studio and Observatory remain as light/dark moods. Favorite arrows now select the next/previous saved city with wraparound, load its forecast and animate the weather card. One or zero favorites disables the arrows. Favorite cards are compact; celestial/cloud layers are offset; guidance symbols use consistently centered SVGs. Reduced-motion users receive no slide animation.

The header links to the GitHub repository, Dylan’s email app, and LinkedIn. No email is sent by the application. Theme scheduling has boundary tests (`npm test`), including timezone conversion and missing solar data.
