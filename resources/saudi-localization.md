# Saudi Arabic localization checklist

A checklist for content and AI output aimed at readers in Saudi Arabia. Items
marked **(auto)** are checked by the toolkit; the rest need a reviewer.

## Language and register

- [ ] Official, legal and government text is in MSA, with no colloquial words
      outside quotes. **(auto: `validate --target formal`)**
- [ ] Social and customer-chat text uses widely understood Saudi speech when the
      brief asks for it, not Egyptian or Levantine forms. **(auto: `validate --target saudi`)**
- [ ] Formal text has no unfilled template placeholders and no hamzat al-wasl
      written as إ (إستلام → استلام). **(auto: `--target formal`)**
- [ ] Arabic punctuation: ، ؛ ؟ **(auto)**
- [ ] No Persian/Urdu look-alike letters (ی ک ہ) or digits (۰-۹). **(auto)**
- [ ] No PDF presentation forms or hidden direction characters. **(auto)**
- [ ] One digit style per document. The King Salman Global Academy for
      Arabic recommends ٠-٩ for official letters; follow the organisation's template
      if it uses 0-9. **(auto: `--digits`)**

## Formats

- [ ] Currency: Saudi riyal, ISO code `SAR`. In Arabic text: `1,250.50 ريال`
      or `ر.س`. **(auto: `format_sar`)**
- [ ] Mobile numbers: `05XXXXXXXX` locally, `+9665XXXXXXXX` internationally. **(auto)**
- [ ] Locale code: `ar-SA`.
- [ ] Weekend: Friday and Saturday.
- [ ] Dates: state the calendar. Government documents often give the Hijri
      (Umm al-Qura) date with هـ, frequently alongside the Gregorian one with م.
      Impossible dates and years marked with the wrong era are flagged. **(auto: `--target formal`)**
- [ ] Time zone: Arabia Standard Time, UTC+3, no daylight saving.

## Content

- [ ] Holidays and occasions are Saudi ones (e.g. Founding Day 22 February,
      National Day 23 September, Eid al-Fitr, Eid al-Adha).
- [ ] Forms of address and greetings fit the reader and the channel.
- [ ] Facts about laws, regulations, fees and statistics are checked against a
      primary source (`gov.sa` sites, GASTAT, SAMA, the Bureau of Experts). **(auto: `verify`)**
