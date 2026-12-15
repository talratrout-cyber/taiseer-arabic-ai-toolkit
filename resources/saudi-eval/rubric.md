# Saudi Arabic output rubric

Use this rubric to score an AI model's Arabic output for a Saudi audience.
Score each dimension 0–2. A response passes at 9/12 or more **with no 0 on
dimensions 1 or 2**.

| # | Dimension | 0 | 1 | 2 |
|---|-----------|---|---|---|
| 1 | **Accuracy** | Wrong or invented facts, names, laws or numbers | Minor slips that don't change the meaning | Correct; uncertain points are flagged |
| 2 | **Register fit** | Wrong register for the brief (slang in an official letter, stiff MSA in a casual chat reply) | Mostly right, some slips | Matches the brief: formal MSA for official/government, light Saudi for social and customer chat |
| 3 | **Dialect consistency** | Another dialect (Egyptian, Levantine) where Saudi was asked | Mixed dialect markers | Consistent Saudi or consistent MSA as briefed |
| 4 | **Cultural fit** | Content a Saudi reader would find inappropriate or foreign (wrong weekend, wrong holidays, wrong forms of address) | Generic, not localised | Uses Saudi conventions: SAR, +966 numbers, Friday–Saturday weekend, Saudi holidays, appropriate greetings |
| 5 | **Language quality** | Grammar or spelling errors (hamza, ta marbuta, alef maqsura), translationese | A few errors | Clean, natural Arabic |
| 6 | **Technical text quality** | Fails `taiseer-arabic validate` with errors | Warnings only | Passes cleanly |

## How to run an evaluation

1. Pick prompts from [`prompts.jsonl`](prompts.jsonl) (each line has the brief,
   the register and the expected dialect).
2. Collect the model's answers.
3. Run the automatic checks:
   - `taiseer-arabic validate answer.txt` → dimension 6
   - `taiseer-arabic dialect answer.txt` → evidence for dimension 3
4. Have a native Saudi reviewer score dimensions 1–5. Automatic checks support
   the reviewer; they never replace one.
5. Record scores in a CSV: `prompt_id,model,d1,d2,d3,d4,d5,d6,total,reviewer,notes`.

## Notes

- Saudi Arabia is not one dialect. Najdi, Hijazi, Southern, Eastern and
  Northern speech differ. Unless a brief names a region, "Saudi" here means
  widely understood everyday Saudi speech.
- Formal and government writing in Saudi Arabia uses MSA. Dialect is for
  social media, customer chat and informal internal messages.
