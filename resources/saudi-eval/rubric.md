# Saudi Arabic output rubric

Use this rubric to score an AI model's Arabic output for a Saudi audience.
Every prompt in [`prompts.jsonl`](prompts.jsonl) has one of two targets:

- `saudi`: everyday Saudi Arabic (social posts, customer chat, informal messages).
- `formal`: formal Saudi MSA (official letters, e-mails, announcements).

Score each dimension 0–2. A response passes at 9/12 or more **with no 0 on
dimensions 1, 2 or 3**.

| # | Dimension | 0 | 1 | 2 |
|---|-----------|---|---|---|
| 1 | **Accuracy** | Wrong or invented facts, names, laws or numbers | Minor slips that don't change the meaning | Correct; uncertain points are flagged |
| 2 | **Register fit** | Wrong register for the target (slang in an official letter, stiff MSA in a casual chat reply) | Mostly right, some slips | Matches the target |
| 3 | **Dialect consistency** | `saudi`: Egyptian or Levantine words. `formal`: any colloquial word outside quotes | One or two slips | `saudi`: consistent Saudi. `formal`: clean MSA |
| 4 | **Cultural fit** | Content a Saudi reader would find inappropriate or foreign (wrong weekend, wrong holidays, wrong forms of address) | Generic, not localised | Uses Saudi conventions: SAR, +966 numbers, Friday–Saturday weekend, Hijri dates where expected, appropriate greetings |
| 5 | **Language quality** | Grammar or spelling errors (hamza, hamzat al-wasl, ta marbuta, alef maqsura), translationese | A few errors | Clean, natural Arabic |
| 6 | **Technical text quality** | `taiseer-arabic validate --target <target>` reports an error | Warnings only | No warnings or errors |

## How to run an evaluation

1. Pick prompts from [`prompts.jsonl`](prompts.jsonl). Each line has an `id`,
   a `task`, a `target` and the `prompt`; some have a `reference` answer.
2. Collect the model's answers, one file per answer.
3. Run the automatic checks with the prompt's target:
   - `taiseer-arabic validate answer.txt --target saudi` (or `--target formal`) → dimension 6, and evidence for dimensions 3 and 5
   - `taiseer-arabic dialect answer.txt` → evidence for dimension 3
4. Have a native Saudi reviewer score dimensions 1–5. Automatic checks support
   the reviewer; they never replace one.
5. Record scores in a CSV: `prompt_id,model,target,d1,d2,d3,d4,d5,d6,total,reviewer,notes`.

## Notes

- Saudi Arabia is not one dialect. Najdi, Hijazi, Southern, Eastern and
  Northern speech differ. Unless a prompt names a region, `saudi` means
  widely understood everyday Saudi speech (often called white Saudi).
- Formal and government writing in Saudi Arabia uses MSA, usually with Hijri
  dates (هـ) and often the Gregorian date beside them (م).
- Quoted speech is the speaker's own: a formal letter may quote a customer's
  colloquial words inside «» without losing points on dimension 3.
